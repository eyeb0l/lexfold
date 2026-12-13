"""Follow selected editorial links in a sealed set of legislation.gov.uk responses."""
from __future__ import annotations

from collections import Counter
from datetime import datetime
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / "evidence"
PREVIOUS = HERE.parent / "display/evidence"
NOTES = HERE.parent / "notes/results.json"
HOST = "https://www.legislation.gov.uk"
DAY = "2025-01-01"
X = "{http://www.w3.org/1999/xhtml}"
PLANS = {
    "protocol.md": "ce43236e8433c88cde96d501ff57bef9ea4b2d701896aab637f5b4c630d8ecda",
    "extension.md": "9d2bd92882eaabd24eeff66ea1f116f316669b1df29a0dfffa35e960c681b6c7",
}
MANIFEST = "57b8c98d0a732e04943326b93cff49d4fefc7b3e782bc67f995f533b9ce4533e"
NOTES_RECEIPT = "94df7a5b3ba10bf3de3f4fd01d93b76723fecab80b0e1ef6e79f5df77baa4839"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sealed(path, digest):
    raw = path.read_bytes()
    if path.suffix == ".gz":
        raw = gzip.decompress(raw)
    require(sha256(raw).hexdigest() == digest, f"Source changed at {path.name}")
    return raw


def words(node):
    return " ".join("".join(node.itertext()).split())


def matching(root, name):
    return [n for n in root.iter() if name in n.get("class", "").split()]


def single(items, label):
    require(len(items) == 1, f"Expected one {label}, got {len(items)}")
    return items[0]


def parse_page(file, record):
    """A 200 code alone cannot tell us which version or page was returned."""
    node = ET.fromstring(sealed(file, record["sha256"]))
    require(node.tag == X + "html", "Expected XHTML")
    xml = [e.get("href") for e in node.iter(X + "link")
           if e.get("rel") == "alternate" and e.get("href", "").endswith("/data.xml")]
    expected = urlsplit(record["effective"]).path + "/data.xml"
    require(xml == [expected], f"Page identity changed at {expected}")
    return node


def chain(record):
    trace = record["chain"]
    require(trace and trace[0]["url"] == record["url"] and trace[-1]["url"] == record["effective"],
            "Misdirected chain")
    require(all(n["url"].startswith(HOST + "/") and n["http"] == 303 for n in trace[:-1]),
            "Unexpected redirect")
    times = [datetime.fromisoformat(n["observed"]) for n in trace]
    require(all(t.tzinfo is not None for t in times) and sorted(times) == times, "Unordered responses")
    require(record["http"] == trace[-1]["http"] and record["observed"] == trace[-1]["observed"]
            and trace[-1]["url"].startswith(HOST + "/"), "Inconsistent final response")
    if "/id/" in record["url"]:
        require(len(trace) >= 2 and trace[1]["url"] == record["url"].replace("/id/", "/"),
                "First redirect does not preserve identifier")
    else:
        require(len(trace) == 1 and record["http"] == 200, "Expected the requested page")


def captures(directory, manifest):
    by_url, documents = {}, {}
    successes = set()
    for key, rec in manifest.items():
        chain(rec)
        url = rec["url"]
        require(url not in by_url, "Two requests for the same initial address")
        by_url[url] = rec
        if rec["http"] == 200:
            require(rec["file"] == key + ".gz" and "/" not in key, "Unexpected file name")
            documents[url] = parse_page(directory / rec["file"], rec)
            successes.add(rec["file"])
        else:
            require(rec["http"] == 404 and rec.get("failure") == "HTTP 404" and "file" not in rec,
                    "Inconsistent failed request")
    require({p.name for p in directory.glob("*.gz")} == successes, "Unexpected capture")
    return by_url, documents


def location(label):
    section = re.fullmatch(r"s\. (\d+)\((\d+)\)", label)
    if section:
        return "section-" + "-".join(section.groups())
    part = re.fullmatch(r"Sch\. (\d+) para\. (\d+)(?:\(([a-z]|\d+)\))?", label)
    require(part, f"Cannot parse {label}")
    return f"schedule-{part[1]}-paragraph-{part[2]}" + ("-" + part[3] if part[3] else "")


def numbered(root, anchor):
    # A heading may have both a nested span and its parent marked with the
    # same id. Require a unique enclosing legislative paragraph, not a count of spans.
    choices = [p for p in root.iter(X + "p")
               if "LegClearFix" in p.get("class", "").split()
               and any(e.get("id") == anchor for e in p.iter())]
    return words(single(choices, "paragraph " + anchor))


def instruction(node, anchor):
    """Return the instruction together with its short lead-in where needed."""
    match = re.fullmatch(r"(schedule-\d+-paragraph-\d+)-([a-z]|\d+)", anchor)
    prefixes = []
    if match:
        prefixes = [numbered(node, match[1])]
    elif anchor.startswith("section-24-") and anchor != "section-24-12":
        prefixes = [numbered(node, "section-24-12")]
    return prefixes + [numbered(node, anchor)]


def normalise(text):
    return text.replace("U.K.", "").replace("“ ", "“").replace(" ”", "”").strip()


def enacted(uri, ref, docs):
    """Resolve the printed reference independently from the supplied link."""
    stem = uri.replace(HOST + "/id/", "").split("/")[:3]
    act = HOST + "/" + "/".join(stem)
    marker = location(ref)
    keys = [u for u in docs if u.startswith(act + "/") and u.endswith("/enacted")
            and (marker + "-").startswith(u[len(act) + 1:-len("/enacted")].replace("/", "-") + "-")]
    url = single(keys, ref + " as enacted")
    page = docs[url]
    lines = instruction(page, marker)
    link = url if len([e for e in page.iter() if e.get("id") == marker]) != 1 else url + "#" + marker
    return {"url": link, "anchor": marker, "instruction": lines}


def observation(page, note, label, uri):
    note_id = "commentary-" + note
    item = single([n for n in matching(page, "LegCommentaryItem") if n.get("id") == note_id], note_id)
    number = words(single(matching(item, "LegCommentaryType"), "F number"))
    require(re.fullmatch(r"F\d+", number), "Expected a textual amendment")
    named = single([a for a in matching(item, "LegCitation") if words(a) == label], "label " + label)
    require(urljoin(HOST, named.get("href")) == uri, "Printed reference matched but supplied address moved")
    line = single(matching(item, "LegCommentaryText"), "wording")
    return number, words(line), named.get("href")


def landing(record, page, marker):
    """Distinguish a returned page, a fragment in it and an unresolved request."""
    url = record["effective"]
    if record["http"] != 200:
        require(record["http"] == 404 and page is None, "Missing or unexpected failure")
        return "missing", []
    target = urlsplit(url)
    if target.fragment:
        require(target.fragment == marker, "Fragment moved")
        hits = [n for n in page.iter() if n.get("id") == marker]
        if not hits:
            return "absent", []
        require(len(hits) == 1, "Ambiguous fragment")
        return "fragment", instruction(page, marker)
    require(target.path.split("/", 4)[-1].replace("/", "-") == marker, "Unexpected whole destination")
    return "whole", instruction(page, marker)


def subject_page(act, subject):
    paragraph = re.match(r"Sch\. 4A para\. (\d+)", subject)
    section = re.match(r"[Ss]\. (\d+[A-Z]*)", subject)
    require(section or paragraph, "Unrecognised subject " + subject)
    path = "schedule/4A/paragraph/" + paragraph[1] if paragraph else "section/" + section[1]
    return "/".join((HOST, act, path, DAY))


def inspect_note(act, group, entry, docs, responses):
    uri = group["uri"].replace("http:", "https:")
    host = subject_page(act, entry["subject"])
    require(not entry["pages"] or entry["pages"] == [host], "Unexpected previous use")
    note = entry["note"]
    label, encoded = entry["printed"], group["encoded"]
    mark, text, path = observation(docs[host], note, label, uri)
    require(entry["subject"] in text, f"Note subject changed at {note}")
    marker = location(encoded)
    require(uri.endswith("/" + marker.replace("-", "/")) and entry["section_ref"] == marker,
            "Invalid encoded position")
    initial = enacted(uri, label, docs)
    response = responses[uri]
    mode, lines = landing(response, docs.get(uri), marker)
    if mode == "missing":
        require(uri.endswith("/2017/32/schedule/8/paragraph/17/5"), "Unexpected 404")
        official = docs[initial["url"].split("#")[0]]
        require(not any(n.get("id") == marker for n in official.iter()), "Position found as enacted")
        verdict = "missing"
    else:
        require(mode in ("fragment", "whole"), "Missing target")
        check = enacted(uri, encoded, docs)
        require([normalise(s) for s in check["instruction"]] == [normalise(s) for s in lines],
                f"Opening line differs from first edition at {marker}")
        if initial["anchor"] == marker:
            verdict = "same"
        elif marker == "section-24-12":
            require("subsections (13) and (14)" in lines[-1] and label == "s. 24(14)",
                    "Missing introductory words")
            verdict = "lead"
        else:
            verdict = "other"
    return dict(act=act, title=words(docs[host].find(".//" + X + "title")),
                host=host + "#commentary-" + note, note=note, mark=mark, subject=entry["subject"],
                printed=label, text=text, path=path, requested=uri, encoded=encoded,
                response=response["http"], final=response["effective"], mode=mode,
                reached=lines, enacted=initial, result=verdict)


def tax_controls(items, docs, responses):
    """Additional observations. These requests are outside the initial ten."""
    by_side = {r["subject"][-2]: r for r in items}
    require(set(by_side) == set("abcd") and len(items) == 4, "Missing control position")
    url = HOST + "/ukpga/2003/1/section/114/2025-01-01"
    rows = []
    for letter in "abcd":
        note = by_side[letter]
        panel = single([n for n in matching(docs[url], "LegCommentaryItem")
                        if n.get("id") == "commentary-" + note["note"]], "note")
        path = note["uri"].replace("http:", "https:")
        mark, _, _ = observation(docs[url], note["note"], note["printed"], path)
        source = single([a for a in matching(panel, "LegCitation") if words(a) == note["subject"]], "host link")
        topic = urljoin(HOST, source.get("href"))
        require(re.fullmatch(r"/id/ukpga/2003/1/section/114/2/[a-d]", urlsplit(topic).path),
                "Invalid link to the amended page")
        sides = []
        for href, prefix in ((topic, "section-114-2-"), (path, "schedule-2-paragraph-19-")):
            rec = responses[href]
            mode, lines = landing(rec, docs.get(href), prefix + href[-1])
            first = numbered(docs[url], "section-114-" + ("2-" if letter != "d" else "") + letter)
            require(first.startswith("(" + letter + ")") and mark in first, "Wrong note number")
            sides.append(dict(link=href, suffix=href[-1], final=rec["effective"], http=rec["http"],
                              mode=mode, wording=lines))
        rows.append(dict(letter=letter, note=note["note"], mark=mark, subject=note["subject"],
                         label=note["printed"], affected=sides[0], instruction=sides[1]))
    return rows


def study(data, previous, manifest):
    responses, documents = captures(EVIDENCE, manifest)
    selected = [(act, case, row) for act, family in data["instruments"].items()
                for case in family["examples"] if not case["control"] for row in case["references"]]
    old = {u for _, _, row in selected for u in row["pages"]}
    for rec in previous.values():
        if rec["url"] in old:
            require(rec["url"] not in documents and rec["http"] == 200, "Unusable or repeated previous page")
            documents[rec["url"]] = parse_page(PREVIOUS / rec["file"], rec)
    rows = [inspect_note(act, group, entry, documents, responses) for act, group, entry in selected]
    require(len(rows) == len({r["note"] for r in rows}) == 35 and len(old) == 7, "Incomplete study")
    extra = tax_controls(data["instruments"]["ukpga/2003/1"]["section_114"], documents, responses)
    sought = {e["requested"] for e in rows}
    tax = {r[k]["link"] for r in extra for k in ("affected", "instruction")}
    require(len(sought) == 10 and len(tax - sought) == 6, "Unexpected identifier count")
    used = {e["host"].split("#")[0] for e in rows}
    used |= {e["enacted"]["url"].split("#")[0] for e in rows}
    require(used | sought | tax == set(responses) | old, "Unreported request")
    results = Counter(r["result"] for r in rows)
    require(results == {"same": 7, "other": 26, "lead": 1, "missing": 1}, "Check changed instructions")
    require("".join(e["affected"]["suffix"] for e in extra) == "acbd"
            and "".join(e["instruction"]["suffix"] for e in extra) == "acbd", "Paired exchange changed")
    return dict(day=DAY, manifest=MANIFEST, initial=len(sought), previous=len(old),
                new_hosts=len({r["host"].split("#")[0] for r in rows})-len(old),
                response_counts=Counter(responses[u]["http"] for u in sought),
                findings=results, rows=rows, controls=extra)


def replay():
    for path, digest in PLANS.items():
        sealed(HERE / path, digest)
    data = json.loads(sealed(NOTES, NOTES_RECEIPT))
    previous = json.loads(sealed(PREVIOUS / "manifest.json", (PREVIOUS.parent / "manifest.sha256").read_text().split()[0]))
    manifest = json.loads(sealed(EVIDENCE / "manifest.json", MANIFEST))
    return study(data, previous, manifest)


def main():
    expected = replay()
    rendered = json.dumps(expected, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if sys.argv[1:] == ["--print"]:
        sys.stdout.write(rendered)
        return
    require(not sys.argv[1:], "Use --print or supply no arguments")
    require(rendered.encode() == (HERE / "results.json").read_bytes(), "Publication differs from evidence")
    print("35 notes, 10 initial addresses and six further controls match the archived responses.")


if __name__ == "__main__":
    main()
