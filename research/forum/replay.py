"""Recheck the publisher evidence in a private directory. Network only with --fetch."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import urljoin
from xml.etree import ElementTree as ET

from verify import HERE, PREFIX, read, require, traces

# Use the same article boundaries and whitespace rules as the UKSC study.
sys.path.insert(0, str(HERE.parent / "judgments"))
from screen import MONTHS, body, norm
sys.path.pop(0)

AGENT = "LexfoldResearch/1.0 (public reasons and practice directions, limited research)"
RAW = {"url", "file", "http", "bytes", "observed", "sha256"}


def day(text):
    d, m, y = text.split()
    return date(int(y), MONTHS.index(m) + 1, int(d)).isoformat()


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def listing(raw):
    root = ET.fromstring(raw)
    urls = [x.text for x in root.iterfind("./{*}url/{*}loc")
            if x.text and "/cases/judgments/" in x.text]
    require(urls and len(urls) == len(set(urls)) and all(
        u.startswith(PREFIX) and re.fullmatch(r"jcpc-\d{4}-\d{4}(?:-[a-z])?", u[len(PREFIX):])
        for u in urls), "Check sitemap for repeated or unexpected URLs")
    return urls


def projection(raw):
    header, lines = body(raw)
    text = " ".join(lines)
    return dict(case=header["case-id"], citation=header["neutral-citation-number"],
                date=day(header["judgment-date"]), body_sha256=digest(text),
                characters=len(text), traces=traces(text))


def cover(text):
    """Read the eight Board covers. Omit only the sequel number from Jardine (No 2)."""
    m = re.fullmatch(
        r".*?Privy Council Appeal Nos?:? (.*?) JUDGMENT (.*?)"
        r" From (.*?) before (.*?) JUDGMENT GIVEN ON "
        r"(\d+ \w+ \d{4}) Heard on (.+)", norm(text))
    require(m is not None, "Check Board front page")
    appeal, caption, origin, panel, given, heard = m.groups()
    if appeal == "0077 of 2024":
        require(caption.endswith(" No 2 (Bermuda)"), "Check sequel number")
        caption = caption.removesuffix(" No 2 (Bermuda)") + " (Bermuda)"
    judges = re.split(r" (?=(?:Lord|Lady|Sir) )", panel)
    return dict(appeal=appeal, parties_sha256=digest(caption), origin=origin, panel=judges,
                date=day(given), heard=heard)


def pin_text(page, marker):
    """Use the text after a numbered start up to the next marker or the page break."""
    if not marker:  # Footnote or continuation on the indicated page.
        return norm(page)
    heading = re.escape(marker) + (r"\." if marker.isdecimal() else "")
    found = list(re.finditer(r"(?m)^[ \t]*" + heading + r"[ \t]+", page))
    require(len(found) == 1, f"Missing or ambiguous paragraph {marker}")
    tail = page[found[0].end():]
    return norm(re.split(r"(?m)^[ \t]*\d+\.\d*[ \t]+", tail, maxsplit=1)[0])


def pdf(raw, specification):
    import pypdfium2 as pdfium
    pages = []
    with pdfium.PdfDocument(raw) as doc:
        for page in doc:
            text = page.get_textpage().get_text_bounded()
            pages.append(text.replace("\r\n", "\n").replace("\r", "\n"))
            page.close()
    cite = specification["citation"]
    require(cite in norm(pages[0]), f"Check cover for {cite}")
    if cite.startswith("["):
        given = date.fromisoformat(specification["date"])
        require(f"{given.day} {MONTHS[given.month-1]} {given.year}" in norm(pages[0]),
                f"Check date for {cite}")
    fields = dict(pages=len(pages), pins=[])
    if "direction" in specification:
        fields["traces"] = traces(norm(" ".join(pages[2:])))  # Omit cover and appearances.
        fields.update(cover(pages[0]))
    if cite == "[2025] UKPC 34":
        # On physical PDF page 23, the final block is footnote 1.
        chunks = re.split(r"(?m)^1[ \t]+", pages[22])
        require(len(chunks) == 2, "Check Jardine footnote")
        note = norm(chunks[-1])
        fields["note1"] = dict(page=23, sha256=digest(note), traces=traces(note))
    for pin in specification["pins"]:
        p, para = pin["page"], pin.get("start")
        require(1 <= p <= len(pages), "Outside PDF page range")
        text = pin_text(pages[p-1], para)
        require(pin["anchor"] in text, f"Check {cite}, PDF page {p}, {para}")
        fields["pins"].append({**pin, "page_sha256": digest(norm(pages[p-1]))})
    return fields


def html(raw, row):
    from bs4 import BeautifulSoup
    doc = BeautifulSoup(raw.decode("utf-8"), "html.parser")
    require(len(doc.find_all("article")) == 1, "Expected one article")
    article = doc.article

    def text(el):
        return norm(el.get_text(" "))

    def item(tag):
        nodes = article.find_all("p", id=tag)
        # The application page prints the case number in both its header and summary.
        count = 2 if tag == "case-id" else 1
        require(len(nodes) == count and len({text(n) for n in nodes}) == 1,
                f"Missing or conflicting field {tag}")
        return text(nodes[0])

    if row["file"] in ("aabar.html", "cross.html"):
        justices = text(article).split("Justices ", 1)[1].split(" Permission to Appeal decision date", 1)[0]
        reasons = item("pta-outcome-details")
        return dict(citation=item("case-id"), date=day(item("pta-decision-date")),
                    panel=re.split(r" (?=(?:Lord|Lady) )", justices), decision=item("pta-outcome"),
                    reasons_sha256=digest(reasons), reasons_traces=traces(reasons))
    links = [urljoin(row["url"], a["href"]) for a in article.find_all("a", href=True)]
    fields = dict(links=[u for u in links if u.startswith(PREFIX)
                         or (u.endswith(".pdf") and "press_summary" not in u)])
    if row["file"] == "doherty-index.html":
        fields["date"] = day(item("date-published"))
    if row["file"] in ("rubis.html", "willers.html"):
        fields["citations"] = [text(el) for el in article.find_all("p", id="neutral-citation-number")]
    return fields


def download(row, dest):
    path = dest / row["file"]
    start = ["curl", "--silent", "--show-error", "--compressed", "--max-time", "55",
             "--proto", "=https", "--user-agent", AGENT, "--write-out", "%{http_code}",
             "--output", str(path)]
    capture = subprocess.run(start + [row["url"]], capture_output=True, text=True)
    require(not capture.returncode and capture.stdout == "200",
            f"Stopped for {row['url']}, HTTP {capture.stdout}, {capture.stderr.strip()}")
    raw = path.read_bytes()
    receipt = dict(url=row["url"], file=path.name, http=200, bytes=len(raw),
                   sha256=sha256(raw).hexdigest(),
                   observed=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    (dest / (path.name + ".json")).write_text(json.dumps(receipt, indent=2) + "\n")


def replay(sources, dest, fetch=False, strict=False):
    require(not dest.resolve().is_relative_to(HERE.parents[1]), "Use a private directory")
    pages = sources["html"]
    records = [sources["index"], *sources["documents"].values(), *pages]
    if fetch:
        dest.mkdir(parents=True, exist_ok=True)
        require(not any(dest.iterdir()), "Fetch needs an empty directory")
    changed = []
    for i, row in enumerate(records):
        if fetch:
            if i:
                time.sleep(1.2)
            download(row, dest)
        name = row["file"]
        raw = (dest / name).read_bytes()
        if sha256(raw).hexdigest() != row["sha256"] or len(raw) != row["bytes"]:
            require(not strict and not name.endswith(".pdf"), f"Source bytes changed at {name}")
            changed.append(name)
        if name == "sitemap.xml":
            require(sorted(listing(raw)) == sorted(p["url"] for p in pages), "Sitemap frame changed")
            continue
        if name.endswith(".pdf"):
            fields = pdf(raw, row)
        elif row["url"].startswith(PREFIX):
            fields = projection(raw)
            require(set(row) == set(fields) | RAW, "Unexpected page fields")
        else:
            fields = html(raw, row)
        for k, value in fields.items():
            require(row[k] == value, f"Changed {k} at {name}")
    print(len(records), "publisher files rechecked,", len(changed), "different raw HTML or XML files")
    if changed:
        print("Same audited fields, different bytes:", ", ".join(changed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--fetch", action="store_true", help="Retrieve fixed URLs in an empty directory")
    parser.add_argument("--strict", action="store_true", help="Also require byte-identical HTML and XML")
    args = parser.parse_args()
    replay(read()["sources"], args.folder.resolve(), args.fetch, args.strict)
