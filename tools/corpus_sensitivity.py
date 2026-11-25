"""Compare full-title matches in XHTML table cells with the published body-text graph.

This is a separate lexical channel. A title in a table of derivations is
historical provenance and must never be treated as a live legal dependency by
virtue of this match. Run with Python 3, using the frozen XML and baseline.
"""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
L = "{http://www.legislation.gov.uk/namespaces/legislation}"
X = "{http://www.w3.org/1999/xhtml}"
EXCLUDED = {
    L + name
    for name in (
        "Metadata",
        "Commentaries",
        "Footnotes",
        "Versions",
        "ExplanatoryNotes",
        "BlockAmendment",
        "BlockExtract",
    )
}
CELL = {X + "th", X + "td"}


def cell_text(node):
    fragments = [node.text or ""]
    for child in node:
        # Nested cells are visited separately, outside this text buffer.
        if child.tag not in EXCLUDED and child.tag not in CELL:
            fragments.append(cell_text(child))
        fragments.append(child.tail or "")
    return "".join(fragments)


def scan_tables(root, current, matcher, targets):
    results = []

    def visit(node, origin, provision, body):
        if node.tag in EXCLUDED:
            return
        body = body or node.tag in {L + "Body", L + "Schedules"}
        if node.tag == L + "P1":
            provision = node.get("IdURI", "").partition("/id/")[2] or None
        origin = node.get("IdURI", "").partition("/id/")[2] or origin
        if body and node.tag in CELL:
            text = " ".join(cell_text(node).split())
            for match in matcher.finditer(text):
                dest = targets[match.group(0).lower()]
                if dest != current:
                    results.append(
                        {
                            "source": current,
                            "target": dest,
                            "origin": provision or origin or current,
                            "inAddressableP1": bool(provision),
                            "cell": node.tag.removeprefix(X),
                            "matched": match.group(0),
                        }
                    )
        for child in node:
            visit(child, origin, provision, body)

    visit(root, None, None, False)
    return results


def analyse():
    payload = json.load(gzip.open(DATA / "corpus.json.gz"))
    records = payload["records"]
    titles = {r["title"].lower().removeprefix("the "): r["id"] for r in records}
    if len(titles) != len(records):
        raise ValueError("Duplicate or missing title in sensitivity sample")
    matcher = re.compile(
        r"(?<!\w)(?:"
        + "|".join(map(re.escape, sorted(titles, key=len, reverse=True)))
        + r")(?!\w)",
        re.I,
    )
    graph = json.loads((DATA / "analysis.json").read_text())["graph"]
    baseline = {(r["source"], r["target"]) for r in graph if r["inSample"]}
    origins = {
        (e["source"], e["target"], address)
        for e in graph
        if e["inSample"]
        for address in e["methods"].get("SampleTitle", [])
    }
    hits = []
    for record in records:
        xml_file = DATA / "raw" / (record["id"].replace("/", "-") + ".xml.gz")
        xml = gzip.decompress(xml_file.read_bytes())
        if sha256(xml).hexdigest() != record["sha256"]:
            raise ValueError(f"Baseline and frozen file differ for {xml_file.name}")
        hits.extend(scan_tables(ET.fromstring(xml), record["id"], matcher, titles))
    subsets = {
        "addressable_p1": [h for h in hits if h["inAddressableP1"]],
        "without_addressable_p1": [h for h in hits if not h["inAddressableP1"]],
        "all_cells": hits,
    }
    comparisons = {}
    for name, rows in subsets.items():
        pairs = {(h["source"], h["target"]) for h in rows}
        triples = {(h["source"], h["target"], h["origin"]) for h in rows}
        comparisons[name] = dict(
            matches=len(rows),
            unique_origin_target_links=len(triples),
            previously_unreported_origin_target_links=len(triples - origins),
            unique_pairs=len(pairs),
            additional_pairs=sorted(pairs - baseline),
            union_pairs=len(baseline | pairs),
        )
    return dict(
        baseline_pairs=len(baseline),
        cutoff=payload["cutoff"],
        comparison=comparisons,
        cell_hits=hits,
    )


if __name__ == "__main__":
    result = analyse()
    (DATA / "sensitivity.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )
    for scope, counts in result["comparison"].items():
        print(
            scope,
            counts["matches"],
            "matches;",
            len(counts["additional_pairs"]),
            "additional instrument pairs;",
            counts["union_pairs"],
            "in the union",
        )
