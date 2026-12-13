"""Reconstruct P1 timing and text from the frozen whole CLML, offline."""

import argparse
from collections import Counter, defaultdict
from datetime import date
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"
DAY = "2025-01-01"
SITE = "http://www.legislation.gov.uk/"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
START, END = "RestrictStartDate", "RestrictEndDate"
SKIP = {"Versions", "Metadata", "Commentaries", "Footnotes", "ExplanatoryNotes",
        "BlockExtract", "BlockAmendment"}
QUOTES = {"BlockAmendment", "InlineAmendment", "BlockExtract"}
STOP = {LEG + t for t in SKIP | QUOTES | {
    "CommentaryRef", "FootnoteRef", "MarginNoteRef", "Pnumber", "P1", "Title"
}}
ATTRS = (START, END, "RestrictExtent", "Status", "Match", "Concurrent",
         "AltVersionRefs", "RestrictOutput", "Description")
# Deliberately chosen witnesses, including all occurrences of repeated identifiers.
CASES = {
    "asp/2002/13": {"schedule-1-paragraph-32B"},
    "ukpga/1971/77": {"section-12", "section-13", "section-15", "schedule-5-paragraph-4",
                      "schedule-4A-paragraph-1", "schedule-4A-paragraph-5"},
    "ukpga/1988/50": {"section-104"},
    "ukpga/1990/8": {"section-12", "section-21", "section-23B"},
    "ukpga/1990/43": {"section-36", "section-78X", "schedule-5-paragraph-8"},
    "ukpga/2000/8": {"schedule-19-paragraph-18"},
    "ukpga/2000/36": {"section-11A", "schedule-4-paragraph-1"},
    "ukpga/2003/1": {"schedule-2-paragraph-14", "section-590"},
    "ukpga/2006/46": {"schedule-9-paragraph-9"},
    "ukpga/2010/15": {"schedule-11-paragraph-5"},
    "ukpga/2020/17": {"schedule-22-paragraph-101"},
    "ukpga/2023/50": {"section-71"},
    "ukpga/2023/54": {"section-1"},
    "uksi/1998/3132": {"rule-2.1-5-2"},
}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def source(key):
    return f"https://www.legislation.gov.uk/{key}/{DAY}/data.xml"


def shape(start, end):
    if not start or not end:
        return "start_only" if start else "end_only" if end else "neither"
    if start == end:
        return "equal"
    return "inverted" if start > end else "increasing"


def timing(path):
    """Read each dated element as a pair. Keep competing selections separate."""
    dated = [a for a in path if START in a or END in a]
    for a in dated:
        for field in (START, END):
            value = a.get(field)
            if value:
                check(date.fromisoformat(value).isoformat() == value, f"Bad date {value!r}")
    pair = dated[0] if dated else {}
    start, end = pair.get(START), pair.get(END)
    starts = [a[START] for a in dated if a.get(START)]
    ends = [a[END] for a in dated if a.get(END)]

    def nearest(field):
        return next((a.get(field) for a in path if field in a), None)

    labels = [a for a in path if "Status" in a]
    return {
        "start": start, "end": end, "shape": shape(start, end),
        "date_element": pair.get("element"), "date_up": pair.get("up"),
        "empty_date_attribute": any(a.get(f) == "" for f in (START, END) for a in dated),
        "ended": bool(end and end <= DAY), "future": bool(start and start > DAY),
        "outer_end_by_day": any(a.get(END) and a[END] <= DAY for a in dated[1:]),
        "outer_future_start": any(a.get(START) and a[START] > DAY for a in dated[1:]),
        "split_shape": shape(nearest(START), nearest(END)),
        "intersection_shape": shape(max(starts, default=None), min(ends, default=None)),
        "extent": nearest("RestrictExtent"), "match": nearest("Match"),
        "status": nearest("Status"), "status_up": labels[0]["up"] if labels else None,
        "conflicting_status": len({a["Status"] for a in labels}) > 1,
    }


def body(node, omit_repeal=False):
    """Collect characters in Text once, keeping tails of excluded inline elements."""
    def parts(n, inside):
        if (n is not node and n.tag in STOP) or (omit_repeal and n.tag == LEG + "Repeal"):
            return
        inside = inside or n.tag == LEG + "Text"
        if inside:
            yield n.text or ""
        for c in n:
            yield from parts(c, inside)
            if inside:
                yield c.tail or ""
        if n.tag == LEG + "Text":
            yield "\n"

    return " ".join("".join(parts(node, False)).split())


def kind(text):
    if not text.strip():
        return "blank"
    if not text.strip(" .…"):
        return "dots"
    return "letters" if any(c.isalpha() for c in text) else "other"


def text_record(node):
    text = body(node)
    tags = {n.tag for n in node.iter()}
    return {
        "body": kind(text), "unfiltered": kind(" ".join("".join(node.itertext()).split())),
        "without_repeal": kind(body(node, True)) if LEG + "Repeal" in tags else kind(text),
        "runs": len(re.findall(r"[A-Za-z]+", text)),
        "modal": bool(re.search(r"\b(must|may|shall)\b", text)),
        "markup": sorted(t for t in QUOTES | {"Repeal"} if LEG + t in tags),
        "body_sha256": sha256(text.encode()).hexdigest(),
    }


def inspect(root, key):
    check(root.tag == LEG + "Legislation" and root.get("DocumentURI") == SITE + key + "/" + DAY
          and root.get("IdURI") == SITE + "id/" + key, f"Wrong root for {key}")
    parents = {c: n for n in root.iter() for c in n}
    for position, node in enumerate(root.iter(LEG + "P1"), 1):
        chain = [node]
        while chain[-1] in parents:
            chain.append(parents[chain[-1]])
        scope = "sample" if node.get("IdURI") else "unaddressed"
        path = []
        for up, n in enumerate(chain):
            tag = n.tag.removeprefix(LEG)
            if not n.tag.startswith(LEG):
                scope = "foreign_wrapper"
            elif tag in SKIP:
                scope = tag
            attrs = {f: n.attrib[f] for f in ATTRS if f in n.attrib}
            if attrs or tag == "Version":
                path.append({"up": up, "element": tag, "id": n.get("id"), **attrs})
        if scope == "sample":
            uri = node.get("DocumentURI", "")
            check(node.get("IdURI").startswith(SITE + "id/" + key + "/")
                  and uri.startswith(SITE + key + "/") and uri.endswith("/" + DAY),
                  f"Unexpected address at {key} P1 {position}")
        numbers = node.findall(LEG + "Pnumber")
        check(len(numbers) == 1, f"Expected one printed mark at {key} P1 {position}")
        yield {
            "instrument": key, "source": source(key), "p1": position, "scope": scope,
            "id": node.get("id"), "IdURI": node.get("IdURI"), "DocumentURI": node.get("DocumentURI"),
            "Pnumber": " ".join("".join(numbers[0].itertext()).split()),
            "path": path, **timing(path), **text_record(node),
        }


def compare(rows, record, digest):
    key = record["id"]
    check(record["source"] == source(key) and record["sha256"] == digest, f"Wrong source for {key}")
    selected = [r for r in rows if r["scope"] == "sample"]
    for r, saved in zip(selected, record["provisions"], strict=True):
        fields = {
            "uri": r["IdURI"].removeprefix(SITE + "id/"),
            "versionStart": r["start"], "versionEnd": r["end"],
            "extent": r["extent"] or "", "editorialStatus": r["status"] or "",
            "invertedSourceInterval": r["shape"] == "inverted",
        }
        for field, value in fields.items():
            check(type(saved[field]) is type(value) and saved[field] == value,
                  f"{key} P1 {r['p1']} differs at {field}")


def inventory(data=DATA):
    keys = [k for line in (data / "sample.txt").read_text().splitlines()
            if line.strip() and not line.startswith("#") for k in line.split()[1:]]
    files = {k: data / "raw" / (k.replace("/", "-") + ".xml.gz") for k in keys}
    check(len(keys) == len(files) and set(files.values()) == set((data / "raw").glob("*.xml.gz")),
          "Sample and archived inputs differ")
    with gzip.open(data / "corpus.json.gz") as stream:
        corpus = json.load(stream)
    check(corpus["cutoff"] == DAY and corpus["missing"] == []
          and [r["id"] for r in corpus["records"]] == keys, "Corpus inventory differs")
    results, digests = [], {}
    for key, record in zip(keys, corpus["records"], strict=True):
        raw = gzip.decompress(files[key].read_bytes())
        digests[key] = sha256(raw).hexdigest()
        rows = list(inspect(ET.fromstring(raw), key))
        compare(rows, record, digests[key])
        results.extend(rows)
    return results, digests


def frequency(rows, field):
    return Counter(r[field] if r[field] is not None else "absent" for r in rows)


def table(rows, first, second):
    out = defaultdict(Counter)
    for r in rows:
        out[r[first] or "absent"][r[second] or "absent"] += 1
    return out


def repetitions(rows, field):
    ids = Counter((r["instrument"], r[field]) for r in rows if r[field])
    return {"present": sum(ids.values()), "groups_by_size": Counter(str(n) for n in ids.values() if n > 1)}


def describe(rows):
    return {
        "count": len(rows), "body": frequency(rows, "body"),
        "unfiltered": frequency(rows, "unfiltered"), "without_repeal": frequency(rows, "without_repeal"),
        "shape_by_body": table(rows, "shape", "body"), "match_by_body": table(rows, "match", "body"),
        "status_by_body": table(rows, "status", "body"), "status_by_match": table(rows, "status", "match"),
        "date_element": frequency(rows, "date_element"), "extent": frequency(rows, "extent"),
        "markup": Counter(tag for r in rows for tag in r["markup"]),
        "with_embedded_material": sum(bool(QUOTES.intersection(r["markup"])) for r in rows),
        "shape_by_match": table(rows, "shape", "match"),
        "long_modal_increasing_without_markers": sum(
            not r["markup"] and r["shape"] == "increasing" and r["runs"] >= 100
            and r["modal"] for r in rows),
        "modal": sum(r["modal"] for r in rows),
        "minimum_runs": {str(n): sum(r["runs"] >= n for r in rows) for n in (1, 20, 50, 100)},
        "outer_end_by_day": sum(r["outer_end_by_day"] for r in rows),
        "outer_future_start": sum(r["outer_future_start"] for r in rows),
        "split_shape": frequency(rows, "split_shape"),
        "intersection_shape": frequency(rows, "intersection_shape"),
    }


def screens(sample):
    """Benchmark against observable XML outcomes, without assuming legal effect."""
    checks = {
        "P1_end": lambda r: r["ended"] and r["date_up"] == 0,
        "nearest_end": lambda r: r["ended"],
        "any_end": lambda r: r["ended"] or r["outer_end_by_day"],
        "Repeal_element": lambda r: "Repeal" in r["markup"],
        "Repealed_status": lambda r: r["status"] == "Repealed",
        "Prospective_status": lambda r: r["status"] == "Prospective",
        "false_match": lambda r: r["match"] == "false",
    }
    out = {}
    for name, select in checks.items():
        hits = [r for r in sample if select(r)]
        out[name] = {"hits": len(hits), "ended": sum(r["ended"] for r in hits),
                     "future": sum(r["future"] for r in hits), "body": frequency(hits, "body")}
    return out


def report(rows, digests):
    sample = [r for r in rows if r["scope"] == "sample"]
    ended = [r for r in sample if r["ended"]]
    future = [r for r in sample if r["future"]]
    cases = [r for r in rows if r["id"] in CASES.get(r["instrument"], ())]
    versions = [r for r in rows if r["scope"] == "Versions"]
    reused = {(r["instrument"], r["IdURI"]) for r in versions if r["IdURI"]}
    check({(r["instrument"], r["id"]) for r in cases}
          == {(k, i) for k in CASES for i in CASES[k]}, "Missing demonstration case")
    fields = ("id", "IdURI", "DocumentURI")
    return {
        "cutoff": DAY, "sha256_xml": digests, "physical_p1": len(rows), "scope": frequency(rows, "scope"),
        "identifiers": {key: {f: repetitions(items, f) for f in fields}
                        for key, items in [("physical", rows), ("sample", sample)]},
        "sample": describe(sample), "screens": screens(sample),
        "alternatives": {
            "shape": frequency(versions, "shape"), "body": frequency(versions, "body"),
            "same_IdURI_as_ended": [r["IdURI"] for r in ended if (r["instrument"], r["IdURI"]) in reused],
        },
        "diagnostics": {
            "empty_marks": sum(not r["Pnumber"] for r in sample),
            "repealed_with_letters": [r["IdURI"] for r in sample
                                      if r["status"] == "Repealed" and r["body"] == "letters"],
            "blank_or_dots_with_unfiltered_letters": sum(
                r["body"] in ("blank", "dots") and r["unfiltered"] == "letters" for r in sample),
            "empty_date_attribute": sum(r["empty_date_attribute"] for r in sample),
            "no_date_on_path": sum(r["date_up"] is None for r in sample),
            "starts_on_day": sum(r["start"] == DAY for r in sample),
            "ends_on_day": sum(r["end"] == DAY for r in sample),
            "ended_and_future": sum(r["future"] for r in ended),
            "status_inherited": frequency([r for r in sample if r["status_up"]], "status"),
            "conflicting_status": frequency([r for r in sample if r["conflicting_status"]], "status"),
            "status_and_pair_different_level": frequency(
                [r for r in sample if r["status"] and r["date_up"] != r["status_up"]], "status"),
            "additional_outer_ends": frequency(
                [r for r in sample if r["outer_end_by_day"] and not r["ended"]], "instrument"),
            "additional_outer_starts": frequency(
                [r for r in sample if r["outer_future_start"] and not r["future"]], "instrument"),
            "no_signal": frequency([r for r in sample if not r["ended"] and not r["future"]
                                    and not r["status"] and r["match"] != "false"], "body"),
        },
        "ended": {**describe(ended), "instrument": frequency(ended, "instrument"),
                  "range": [min(r["end"] for r in ended), max(r["end"] for r in ended)]},
        "future": {**describe(future), "instrument": frequency(future, "instrument")},
        "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--write", action="store_true", help="replace the reviewed report")
    actions.add_argument("--rows", action="store_true", help="emit each physical P1 as JSON after replay")
    args = parser.parse_args()
    rows, digests = inventory()
    result = report(rows, digests)
    path = HERE / "results.json"
    encoded = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.write:
        path.write_bytes(encoded.encode())
    else:
        check(path.read_bytes() == encoded.encode(), "Recomputed report differs from results.json")
    if args.rows:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
    else:
        print(f"{len(digests)} documents, {len(rows)} physical P1s, {result['sample']['count']} in scope, "
              f"{result['ended']['count']} end by {DAY}, {result['future']['count']} start later")


if __name__ == "__main__":
    main()
