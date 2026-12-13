"""Check two date predictions against the individual dated HTML pages, offline."""

import argparse
from collections import Counter
from datetime import date, datetime, timedelta
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import verify as intervals

INITIAL = HERE.parents[1] / "pinpoints" / "reading" / "evidence"
INITIAL_SHA = "bf4b2cec284727b33bec0437c0e47d5633aebcface2e7735b93ee5fb714b57a3"
PLAN_SHA = "1775618b1a9980c56389f30f10458c71ce9c9de79d44fe05e7d7dce9c8d0c17f"
SITE = "https://www.legislation.gov.uk/"
DAY = intervals.DAY
XHTML = "{http://www.w3.org/1999/xhtml}"
check = intervals.check
IGNORE = {
    "LegAnnotations", "LegAnnotationsGroupHeading", "LegCommentaryItem", "LegCommentaryLink",
    "LegExtentRestriction", "LegChangeDelimiter", "LegFootnote", "LegFootnoteRef",
    "LegFootnotes", "LegFootnotesContainer", "LegMarginNoteRef", "eniw", "enNote",
    "LegBlockNotYetInForceHeading",
}
MARK = re.compile(r"Leg(?:P\d+|SN\d+|ListItem|Level\d+|Table|Part|Chapter|Schedule)No\w*")
TITLE = re.compile(r"Leg(?:S?P\d+Group|Pblock|Table|Chapter|Schedule|Part|TitleBlock)Title\w*")
CONTAINER = re.compile(r"LegP1Container(?:First)?")
BLOCKS = {XHTML + tag for tag in
          ("p", "li", "div", "br", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6")}


def digest(raw):
    return sha256(raw).hexdigest()


def serial(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()


def frame():
    """Keep the original occurrence and derive the public address independently."""
    rows, hashes = intervals.inventory()
    report = serial(intervals.report(rows, hashes))
    check(report == (HERE.parent / "results.json").read_bytes(), "The source interval report changed")
    selected = {}
    for row in rows:
        if row["scope"] != "sample" or not (row["ended"] or row["future"]):
            continue
        check(row["ended"] != row["future"], "Two predictions at one address")
        url = SITE + row["IdURI"].removeprefix(intervals.SITE + "id/") + "/" + DAY
        check(url.startswith(SITE + "ukpga/") and url not in selected, f"Unexpected address {url}")
        selected[url] = row
    check(len(selected) == 842 and sum(x["ended"] for x in selected.values()) == 561,
          "The date selection differs")
    return selected, digest(report)


def stamp(event):
    """A transport failure has no HTTP response and is recorded with status zero."""
    when = datetime.fromisoformat(event["observed"])
    code = event["http"]
    check(when.utcoffset() == timedelta(0) and type(code) is int and (code == 0 or 100 <= code < 600),
          "Expected UTC and HTTP status or zero")
    return when


def check_receipt(key, entry, url):
    """No successful attempt may be discarded or counted twice."""
    attempts = [*entry.get("previous", []), entry]
    times = []
    for item in attempts:
        trace = item["chain"]
        check(item["url"] == url and trace and trace[0]["url"] == url, f"Wrong request at {key}")
        check(all(hop["url"].startswith(SITE) for hop in trace) and
              all(300 <= hop["http"] < 400 for hop in trace[:-1]), f"Invalid redirect at {key}")
        check(trace[-1] == {"url": item["effective"], "http": item["http"], "observed": item["observed"]},
              f"Wrong final response at {key}")
        times.extend(stamp(hop) for hop in trace)
        if "failure" in item:
            check(item["failure"] and "file" not in item and "sha256" not in item,
                  f"A failure cannot supply a body at {key}")
        else:
            check(item is entry and item["http"] == 200 and item["file"] == key + ".gz"
                  and re.fullmatch(r"[0-9a-f]{64}", item["sha256"]), f"Wrong capture at {key}")
    check(times == sorted(set(times)), f"Unordered observations at {key}")


def archive(selection, directory, partial):
    """A partial run takes a snapshot of the incoming manifest, never the live file list."""
    plan = (HERE / "protocol.md").read_bytes()
    check(digest(plan) == PLAN_SHA and
          (HERE / "protocol.sha256").read_text() == PLAN_SHA + "  protocol.md\n", "Plan changed")
    first = (INITIAL / "manifest.json").read_bytes()
    check(digest(first) == INITIAL_SHA, "Initial page register changed")
    index = {}
    for key, item in json.loads(first).items():
        url = item["url"]
        if url in selection:
            check(url not in index and item["http"] == 200 and item["file"] == key + ".gz",
                  "Check the initial capture at " + url)
            stamp(item)
            index[url] = ("initial", key, item)
    check(len(index) == 32 and sum(selection[url]["ended"] for url in index) == 17,
          "The initial observations differ")
    requests = sorted(selection.keys() - index.keys())
    raw = (directory / "manifest.json").read_bytes()
    manifest = json.loads(raw)
    keys = {f"{i}.html" for i in range(1, len(requests) + 1)}
    if partial:
        check(manifest.keys() <= keys, "Unexpected partial manifest key")
    else:
        check(manifest.keys() == keys, "The follow-up must account for every request")
        check((HERE / "manifest.sha256").read_text() == digest(raw) + "  evidence/manifest.json\n",
              "Follow-up register changed")
        check({p.name for p in directory.glob("*.gz")} ==
              {m["file"] for m in manifest.values() if "file" in m}, "Capture inventory differs")
    for i, url in enumerate(requests, 1):
        key = f"{i}.html"
        item = manifest.get(key)
        if key in manifest:
            check_receipt(key, item, url)
        index[url] = ("additional", key, item)
    return index, {"protocol": PLAN_SHA, "initial": INITIAL_SHA, "additional": digest(raw)}


def content(folder, entry):
    path = folder / entry["file"]
    check(path.resolve().parent == folder.resolve(), "The archive path must be local")
    raw = gzip.decompress(path.read_bytes())
    check(digest(raw) == entry["sha256"], "Response changed at " + entry["url"])
    return raw


def words(node):
    return " ".join("".join(node.itertext()).split())


def classes(node):
    return node.get("class", "").split()


def marked(node, key):
    return [element for element in node.iter() if key in classes(element)]


def warning_date(label):
    matched = re.fullmatch(r"Valid from (\d{2})/(\d{2})/(\d{4})", label)
    if matched:
        day, month, year = map(int, matched.groups())
        return date(year, month, day).isoformat()
    return None


def appearance(text):
    kind = intervals.kind(text)
    if kind == "dots" and "…" not in text and text.count(".") < 3:
        return "other"
    return kind


def projection(snippet, start):
    """Assign every retained character to one role and the surrounding warning blocks."""
    warnings, segments = [], []

    def add(text, role, labels):
        if text:
            segments.append((role, text, labels))

    def walk(node, role="body", labels=()):
        kinds = classes(node)
        if IGNORE.intersection(kinds) or node.tag in {XHTML + "script", XHTML + "style"}:
            return
        if "LegBlockNotYetInForce" in kinds:
            headings = [x for x in node if "LegBlockNotYetInForceHeading" in classes(x)]
            check(len(headings) == 1 and words(headings[0]), "Check warning heading")
            heading = words(headings[0])
            warnings.append(heading)
            labels = (*labels, warning_date(heading))
        if any(MARK.fullmatch(c) for c in kinds):
            role = "number"
        elif any(TITLE.fullmatch(c) for c in kinds) or (
                re.fullmatch(r"h[1-6]", node.tag.removeprefix(XHTML))
                and not any(CONTAINER.fullmatch(c) for c in kinds)):
            # A P1Container heading can carry dots in the tail of its number.
            role = "heading"
        if node.tag in BLOCKS:
            add("\n", role, labels)
        add(node.text, role, labels)
        for child in node:
            walk(child, role, labels)
            add(child.tail, role, labels)
        if node.tag in BLOCKS:
            add("\n", role, labels)

    walk(snippet)
    check(len(marked(snippet, "LegBlockNotYetInForceHeading")) == len(warnings),
          "Unassigned warning heading")

    def join(roles):
        return " ".join("".join(t for kind, t, _ in segments if kind in roles).split())

    def coverage(roles):
        flags = {start is not None and start in labels for kind, t, labels in segments
                 if kind in roles and t.strip()}
        if not flags:
            return "empty"
        if len(flags) == 2:
            return "part"
        return "whole" if True in flags else "none"

    text = join({"body"})
    heading = join({"heading"})
    number = join({"number"})
    kind = appearance(text)
    detail = kind
    if kind in ("blank", "dots"):
        label = "heading" if heading else "number" if number else ""
        if label:
            detail = label + ("_and_dots" if kind == "dots" else "_only")
    return {
        "body": kind, "display": detail, "heading": appearance(heading), "number": bool(number),
        "with_headings": appearance(join({"body", "heading"})),
        "runs": len(re.findall("[A-Za-z]+", text)), "body_sha256": digest(text.encode()),
        "warnings": warnings, "coverage": coverage({"body"}),
        "labelled_coverage": coverage({"body", "heading", "number"}),
        "words_outside_blocks": any(kind == "body" and not labels and any(c.isalpha() for c in t)
                                    for kind, t, labels in segments),
        "extents": sorted({words(n) for n in marked(snippet, "LegExtentRestriction")}),
    }


def document(raw, url, effective, start, inspect=False):
    """Only a dated XML alternate for this address licenses counting a body."""
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return "unreadable", None
    head = root.find(XHTML + "head")
    if root.tag != XHTML + "html" or head is None:
        return "unreadable", None
    links = [(n.get("rel"), urljoin(effective, n.get("href", ""))) for n in head.findall(XHTML + "link")]
    if ("alternate", url + "/data.xml") not in links:
        return "unconfirmed_address", None
    snippets = [n for n in root.iter() if n.get("id") == "viewLegSnippet"]
    if len(snippets) != 1:
        return "no_unique_snippet", None
    snippet, = snippets
    result = projection(snippet, start)
    result["canonical"] = [href for rel, href in links if rel == "canonical"] == [url.rsplit("/", 1)[0]]
    result["timeline"] = [words(el) for n in root.iter() if n.get("id") == "changesOverTime"
                          for el in n.iter() if {"warning", "stopDate"}.intersection(classes(el))]
    # Additional reading after the predictions. Do not count the date alone
    # as a warning or feed this field back into either prediction.
    intros = [el for section in root.findall(".//*[@id='infoSection']")
              for el in section.iter(XHTML + "p") if "intro" in classes(el)]
    line = " ".join("".join(intros[0].itertext()).split()) if len(intros) == 1 else ""
    prefix = "Point in time view as at 01/01/2025."
    result["qualification"] = line[len(prefix):].strip() if line.startswith(prefix) else None
    # Dates in the notes and timeline remain evidence for reading, outside the body count.
    notes = [words(el) for el in marked(snippet, "LegCommentaryText")]
    result["note_count"] = len(notes)
    if inspect:
        result["notes"] = notes
    return "verified", result


def observe(url, row, source, directory, inspect=False):
    group, key, entry = source
    item = {
        "url": url, "group": group, "receipt": key, "test": "end" if row["ended"] else "start",
        "instrument": row["instrument"], "p1": row["p1"],
        "xml": {k: row[k] for k in ("body", "extent", "match", "status", "start", "end", "shape")},
        "territorial_path": row["DocumentURI"].replace("http:", "https:", 1) != url,
        "response": "pending",
    }
    if entry is None:
        return item
    item["http"] = entry["http"]
    if "failure" in entry:
        item["response"] = {0: "transport", 404: "not_found", 410: "gone", 200: "incomplete"}.get(
            entry["http"], "http_failure")
        return item
    raw = content(INITIAL if group == "initial" else directory, entry)
    result, html = document(raw, url, entry.get("effective", url), row["start"], inspect)
    item["response"] = result
    if html is not None:
        item["html"] = html
        if row["ended"]:
            item["target"] = html["body"] == "dots"
            item["second_prediction"] = row["match"] == "false"
        else:
            item["target"] = html["coverage"] == "whole"
            item["second_prediction"] = row["status"] == "Prospective"
    return item


def freq(values):
    return dict(sorted(Counter(values).items()))


def score(rows):
    """The first rule predicts success in every case. Count both directions of error."""
    return {
        "verified": len(rows),
        "first_misses": sum(not r["target"] for r in rows),
        "second_misses": sum(r["target"] != r["second_prediction"] for r in rows),
        "both_right": sum(r["target"] and r["second_prediction"] for r in rows),
        "first_only": sum(r["target"] and not r["second_prediction"] for r in rows),
        "second_only": sum(not r["target"] and not r["second_prediction"] for r in rows),
        "both_wrong": sum(not r["target"] and r["second_prediction"] for r in rows),
    }


def describe(rows, test):
    checked = [r for r in rows if r["response"] == "verified"]
    pages = [r["html"] for r in checked]
    result = {
        "selected": len(rows), "response": freq(r["response"] for r in rows),
        "prediction": score(checked),
        "display": freq(p["display"] for p in pages),
        "body": freq(p["body"] for p in pages),
        "with_headings": freq(p["with_headings"] for p in pages),
        "at_least_20_runs": sum(p["runs"] >= 20 for p in pages),
        "words_outside_blocks": sum(p["words_outside_blocks"] for p in pages),
        "xml_words": sum(r["xml"]["body"] == "letters" for r in checked),
        "xml_words_to_dots": sum(r["xml"]["body"] == "letters" and r["html"]["body"] == "dots"
                                 for r in checked),
        "xml_to_html": {kind: freq(r["html"]["body"] for r in checked if r["xml"]["body"] == kind)
                        for kind in sorted({r["xml"]["body"] for r in checked})},
        "timeline": freq(label for p in pages for label in p["timeline"]),
        "timeline_and_words": freq(label for p in pages if p["body"] == "letters"
                                   for label in p["timeline"]),
        "xml_field": freq(r["xml"]["match" if test == "end" else "status"] or "absent"
                          for r in checked),
        "shape": {shape: score([r for r in checked if r["xml"]["shape"] == shape])
                  for shape in sorted({r["xml"]["shape"] for r in checked})},
        "without_equal_or_inverted": score([r for r in checked if r["xml"]["shape"] not in
                                             ("equal", "inverted")]),
        "without_territorial_paths": score([r for r in checked if not r["territorial_path"]]),
    }
    if test == "start":
        result.update(
            coverage=freq(p["coverage"] for p in pages),
            labelled_coverage=freq(p["labelled_coverage"] for p in pages),
            headings=freq(label for p in pages for label in p["warnings"]),
            any_matching_label=sum(any(warning_date(s) == r["xml"]["start"]
                                       for s in r["html"]["warnings"]) for r in checked),
            prospective_label=sum("Prospective" in p["warnings"] for p in pages),
            prospective_status_and_label=sum(r["xml"]["status"] == "Prospective" and
                                             "Prospective" in r["html"]["warnings"] for r in checked),
        )
    else:
        result.update(
            with_headings_misses=sum(p["with_headings"] != "dots" for p in pages),
            dots_without_number_or_heading=sum(p["display"] == "dots" for p in pages),
        )
    return result


def summary(records):
    groups = {}
    for group in ("initial", "additional", "combined"):
        rows = [r for r in records if group == "combined" or r["group"] == group]
        groups[group] = {test: describe([r for r in rows if r["test"] == test], test)
                         for test in ("end", "start")}
    return groups


def report(directory, partial=False, inspect=None):
    selected, source_hash = frame()
    receipts, hashes = archive(selected, directory, partial)
    hashes["interval_report"] = source_hash
    if inspect:
        url = SITE + inspect.strip("/") + "/" + DAY
        check(url in selected, "Use a selected path such as ukpga/1971/77/section/15")
        return observe(url, selected[url], receipts[url], directory, inspect=True)
    rows = [observe(url, selected[url], receipts[url], directory) for url in sorted(selected)]
    acts = {}
    for act in sorted({r["instrument"] for r in rows}):
        in_act = [r for r in rows if r["instrument"] == act]
        acts[act] = {"test": in_act[0]["test"], "selected": len(in_act),
                     "prediction": score([r for r in in_act if r["response"] == "verified"])}
        check(len({r["test"] for r in in_act}) == 1, "Separate end and start by Act")
    return {"cutoff": DAY, "sha256": hashes, "summary": summary(rows), "acts": acts, "records": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--write", action="store_true", help="replace results after reviewing every receipt")
    source.add_argument("--partial", type=Path, metavar="FOLDER", help="inspect incoming capture without a seal")
    diagnostic = parser.add_mutually_exclusive_group()
    diagnostic.add_argument("--inspect", metavar="PROVISION", help="print one record with the publisher’s notes")
    diagnostic.add_argument("--json", action="store_true", help="print the full report to standard output")
    args = parser.parse_args()
    if args.inspect and args.write:
        parser.error("An individual observation cannot replace the full report")
    data = report(args.partial or HERE / "evidence", args.partial is not None, args.inspect)
    encoded = serial(data)
    if not args.partial and not args.inspect:
        path = HERE / "results.json"
        if args.write:
            path.write_bytes(encoded)
        else:
            check(path.read_bytes() == encoded, "Recomputed report differs from results.json")
    if args.inspect or args.json:
        sys.stdout.buffer.write(encoded)
    else:
        for group, pair in data["summary"].items():
            for signal, record in pair.items():
                tally = record["prediction"]
                field = "Match" if signal == "end" else "Status"
                print(f"{group} {signal}: {tally['verified']}/{record['selected']} verified, "
                      f"misses by date {tally['first_misses']}, by {field} {tally['second_misses']}")


if __name__ == "__main__":
    main()
