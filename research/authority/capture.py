"""Replay the evidence from files or publisher URLs. Requires pypdf. See README.md."""

import argparse
import gzip
import io
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from verify import (
    APPROVED_HOSTS,
    EVIDENCE,
    RECEIPTS,
    RECORDS,
    WINDOWS,
    citations,
    digest,
    normalise,
    read,
    require,
    verify,
    xml_capture,
)

# Pin the start page as well as the number. Earlier nested quotations in De Mello
# include another [79] and [84]. Document-wide paragraph matching is unsafe.
# PDF page numbers start at 1 and include each cover.
DOCUMENTS = {
    "bear": (
        "UKEATS/0047/13/BI",
        "THE HONOURABLE MR JUSTICE LANGSTAFF",
        {79: 40, 81: 41},
    ),
    "agnew": (
        "[2023] UKSC 33",
        "LORD KITCHIN AND LADY ROSE",
        {73: 25, 78: 26, 121: 36, 122: 37, 123: 37, 130: 39},
    ),
    "demello": (
        "[2024] EAT 53",
        "HIS HONOUR JUDGE AUERBACH",
        {69: 26, 70: 26, 79: 28, 84: 31},
    ),
    "deksne": ("[2024] EAT 171", "ANDREW BURNS KC", {5: 5, 15: 8, 17: 9}),
    "afshar": ("3306435/2020", "Employment Judge Hyams", {2: 4}),
    "axa": ("[2011] UKSC 46", "LORD HOPE", {2: 3, 10: 6, 65: 30}),
    "odonnell": ("[2020] NICA 36", "STEPHENS LJ", {103: 35}),
    "jwanczuk": (
        "[2025] UKSC 42",
        "LORD REED AND LADY SIMLER",
        {47: 16, 102: 34, 111: 37, 153: 50},
    ),
    "augustine": ("[2026] UKSC 30", "LADY SIMLER", {56: 20, 87: 30}),
}
# These paragraphs end at a heading before the next numbered paragraph.
# One heading switches author. Another repeats the very word we test for.
HEADINGS = {
    ("agnew", 78): r"^\(4\) Issues",
    ("agnew", 130): r"^\(5\) Remaining",
    ("axa", 65): r"^LORD BROWN",
    ("jwanczuk", 153): r"^13\. Issue 4",
}


def marker(key, n):
    if key == "odonnell":
        number = rf"\[{n}\]"
    elif key == "afshar":
        number = str(n)
    else:
        number = rf"{n}\."
    return re.compile(rf"^{number}[ \t]+(?=\S)", re.MULTILINE)


def paragraph(key, pages, number):
    first = DOCUMENTS[key][2][number]
    start = list(marker(key, number).finditer(pages[first - 1]))
    require(
        len(start) == 1,
        f"{key} [{number}]: expected one paragraph start on page {first}",
    )
    content = pages[first - 1][start[0].end() :]
    stop = marker(key, number + 1)
    if heading := HEADINGS.get((key, number)):
        stop = re.compile(heading, re.MULTILINE)
    for page in range(first, len(pages) + 1):
        end = stop.search(content)
        if end:
            return normalise(content[: end.start()])
        if page < len(pages):
            content += "\n" + pages[page]
    require(
        (key, number) == ("augustine", 87), f"{key} [{number}]: missing next paragraph"
    )
    return normalise(content)


def inspect(key, blob, data):
    import pypdf

    require(blob.startswith(b"%PDF-"), f"{key}: not a PDF")
    reader = pypdf.PdfReader(io.BytesIO(blob))
    pages = [page.extract_text() for page in reader.pages]
    identity, author, locators = DOCUMENTS[key]
    require(identity in normalise(pages[0]), f"{key}: wrong case number")
    require(author in normalise(" ".join(pages[:4])), f"{key}: wrong opinion heading")
    paragraphs = {n: paragraph(key, pages, n) for n in locators}
    row = {"sha256": digest(blob), "pages": len(pages), "extracts": {}}
    if key == "agnew":
        row["workingTime"] = {}
        for number in (73, 78):
            text = paragraphs[number]
            row["workingTime"][f"[{number}]"] = {
                "paragraphSHA256": digest(text),
                "seriesCount": len(re.findall(r"\bseries\b", text, re.IGNORECASE)),
                "regulations": re.findall(r"regulation (\d+\(2\)\(a\))", text),
            }
    for event, ref in citations(data):
        if ref["source"] != key:
            continue
        pin = ref["pinpoint"]
        number = int(pin[1:-1])
        text = paragraphs[number]
        quote = ref["quote"]
        page = int(urlsplit(ref["href"]).fragment.removeprefix("page="))
        require(
            text.count(quote) == 1 and normalise(pages[page - 1]).count(quote) == 1,
            f"{key} {pin}: no unique match on stated page and in paragraph",
        )
        offset = text.index(quote)
        row["extracts"][pin] = {
            "event": event["id"],
            "page": page,
            "paragraphStartPage": locators[number],
            "paragraphSHA256": digest(text),
            "characters": len(text),
            "offset": offset,
            "excerpt": text[offset : offset + len(quote)],
        }
    if key in WINDOWS:
        first, last = WINDOWS[key]
        span = " ".join(paragraphs[i] for i in range(first, last + 1))
        # An unordered set permits an offline token-presence query without archiving
        # full judgments or reprinting the complete passages.
        terms = sorted({digest(word) for word in re.findall(r"[a-z]+", span.lower())})
        row["window"] = {
            "paragraphs": [first, last],
            "sha256": digest(span),
            "vocabulary": terms,
        }
    return row


def fetch(url):
    parts = urlsplit(url)
    require(
        parts.scheme == "https" and parts.netloc in APPROVED_HOSTS,
        f"unexpected URL {url}",
    )
    return subprocess.check_output(
        [
            "curl",
            "--silent",
            "--show-error",
            "--fail",
            "--max-time",
            "50",
            "--max-filesize",
            "8000000",
            "--proto",
            "=https",
            url,
        ]
    )


def collect(data, directory):
    import pypdf

    require(pypdf.__version__ == "6.16.1", "Use pypdf==6.16.1 for a byte comparison")
    result = {
        "observed": data["observed"],
        "sources": data["sources"],
        "xml": {},
        "judgments": {},
    }
    for key, source in data["sources"].items():
        if source["kind"] == "judgment":
            blob = (
                (directory / f"{key}.pdf").read_bytes()
                if directory
                else fetch(source["url"])
            )
            result["judgments"][key] = inspect(key, blob, data)
        else:
            blob = gzip.decompress((EVIDENCE / f"{key}.xml.gz").read_bytes())
            xml_capture(key, source, blob)
            if directory is None:
                live = fetch(source["url"] + "/data.xml")
                require(
                    live == blob,
                    f"{key}: publisher XML differs from the frozen edition",
                )
            result["xml"][key] = digest(blob)
    verify(data, result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--pdf-directory", type=Path, help="directory of source-id.pdf files"
    )
    mode.add_argument(
        "--fetch",
        action="store_true",
        help="request the nine publisher PDFs and 15 XML documents",
    )
    parser.add_argument(
        "--candidate", type=Path, help="write new receipts to a new, unused path"
    )
    args = parser.parse_args()
    result = collect(read(RECORDS), args.pdf_directory)
    if args.candidate:
        with args.candidate.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
        print(
            f"Wrote {args.candidate}. Inspect against the frozen evidence before accepting."
        )
    else:
        expected = read(RECEIPTS)
        for kind in ("judgments", "xml"):
            for name, receipt in result[kind].items():
                require(
                    receipt == expected[kind].get(name),
                    f"{name}: source or extraction changed",
                )
        require(result == expected, "source register changed")
        print(
            "All nine PDF hashes, judgment excerpts, word sets and XML receipts match."
        )
