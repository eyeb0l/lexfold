"""Recreate the outward-link study from the archived evidence. No network access."""
from __future__ import annotations

import argparse
from collections import Counter
import gzip
import json
import re

from outward import (ANNUAL, HERE, HTTP, LEG, SITE, ancestors, load_json, profile, require,
                     sources, totals, words)
import chapters
import contexts
import film
import outward_evidence
import ranges

SUMMARY = HERE / "summary.json"
SURVEY = HERE / "survey.json.gz"


def join_notes(doc, root, panel, parents, outward, local):
    """A mistake on one occurrence is never a property of its URL alone."""
    key, rows = doc["key"], doc["rows"]
    for note in (r for r in outward + local if r["key"] == key):
        if note["suggested"].startswith(SITE + key + "#"):
            mark = note["suggested"].split("#")[1]
            outward_evidence.one(panel, mark)
            outward_evidence.one(root, mark)
    for note in (r for r in outward if r["key"] == key):
        row = rows[note["index"] - 1]
        require("warning" not in row and row["index"] == note["index"]
                and (row["href"], row["label"], row["source"]) ==
                (note["href"], note["label"], note["provision"]), "Check " + note["code"])
        row["warning"] = note["code"]
    for r in rows:
        if (r.get("issue") or r.get("fragment") or r.get("named", {}).get("reading") == "review"
                or r.get("below_section", {}).get("result") == "different"
                or r.get("short", {}).get("alternate") == "different"):
            require("warning" in r, "Screen result without a reading")
    for d in doc["directions"]:
        for v in d.get("links", []):
            if v["result"] == "different":
                require("warning" in rows[v["index"] - 1], "Range difference without a reading")

    internal = list(root.iter(LEG + "InternalLink"))
    for pair in doc["endpoints"]:
        named = re.search(r" of (section|paragraph) ([0-9]+)\b", pair["line"])
        for end in (pair["left"], pair["right"]):
            if end["kind"] == "outward":
                if pair["source"] == "section-105-5" and key == "ukpga/2025/26/enacted":
                    require("warning" in rows[end["index"] - 1], "Review direction endpoint")
                continue
            if end["kind"] != "local" or end["target_host"] == pair["host"]:
                continue
            if named:
                require(end["target_host"].endswith("-".join(named.groups())), "Check named provision")
                continue
            note, = [r for r in local if r["key"] == key and r["index"] == end["index"]]
            source = internal[end["index"] - 1]
            unit = next(n for n in ancestors(source, parents) if n.get("DocumentURI"))
            require(unit.get("DocumentURI").replace(HTTP, SITE) == note["provision"]
                    and end["label"] == note["label"] == words(source)
                    and end["sibling"] == [note["suggested"].split("#")[1]]
                    and note["href"] == "#" + end["ref"], "Check " + note["code"])
            end["warning"] = note["code"]


def rebuild():
    pages, parallels = [], []
    outward, local = outward_evidence.notes()
    film_verified = False
    for key, page, xml, panel, root in sources():
        doc, nodes, parents = profile(key, panel, root)
        rows = doc["rows"]
        doc.update(page=page, xml=xml)
        if key == film.KEY:
            record = dict(film.comparison(root, nodes, rows, parents), page=page, xml=xml)
            require(record == load_json(film.FILM), "Film comparison differs")
            film_verified = True
        parallels.extend(chapters.extracts(key, root, panel, nodes, rows, parents))
        contexts.analyse(key, nodes, rows, parents)
        doc["directions"] = list(ranges.ranges(root, rows, nodes, parents))
        doc["endpoints"] = list(ranges.endpoints(root, parents))
        require([(e["source"], e["line"]) for e in doc["directions"]]
                == [(e["source"], e["line"]) for e in doc["endpoints"]], "Check range coverage")
        ranges.check_endpoints(panel, rows, doc["endpoints"])
        join_notes(doc, root, panel, parents, outward, local)
        pages.append(doc)
    chapters.check(parallels)
    require(film_verified and len(pages) == len({p["key"] for p in pages}) == 73, "Review scope")
    rows = [r for d in pages for r in d["rows"]]
    ends = [e[side] for d in pages for e in d["endpoints"] for side in ("left", "right")]
    original = {(r["key"], r["index"]) for r in load_json(ANNUAL / "results.json")["flags"]}
    marked_ends = {(d["key"], e[side]["index"]) for d in pages for e in d["endpoints"]
                   for side in ("left", "right") if e[side]["kind"] == "local"}
    require(len(original) == 54 and len(marked_ends) == 281 and not original & marked_ends,
            "Check overlap with the earlier internal-link study")
    for data, readings in [(rows, outward), (ends, local)]:
        require(Counter(v["warning"] for v in data if "warning" in v) ==
                Counter(r["code"] for r in readings), "Warning coverage")
    summary = totals(pages)
    require(summary["anchors"] == {"marker": 3614, "crest": 73, "formula": 6,
                                   "local": 19976, "outward": 6040}, "Panel census changed")
    summary["review"] = [{"code": r["warning"], "reading": r.get("issue", "fragment")}
                         for r in summary["review"]]
    summary.update(contexts.summary(rows))
    summary["ranges"] = ranges.summary(pages)
    summary["evidence"] = outward_evidence.verify()
    summary["evidence"]["outward_texts"] = len({r["key"] for r in outward})
    summary["evidence"]["cases"] = dict(Counter(r["case"] for r in outward))
    marked = {r["href"] for r in outward}
    summary["evidence"]["also_used_without_warning"] = dict(Counter(
        r["href"] for r in rows if r["href"] in marked and "warning" not in r))
    return summary, pages


def encoded(data, pretty=False):
    return (json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2 if pretty else None,
                       separators=None if pretty else (",", ":")) + "\n").encode("utf-8")


def main(record=False):
    summary, pages = rebuild()
    result, inventory = encoded(summary, pretty=True), encoded(pages)
    if record:
        SUMMARY.write_bytes(result)
        SURVEY.write_bytes(gzip.compress(inventory, compresslevel=9, mtime=0))
    require(SUMMARY.read_bytes() == result, "Unexpected counts")
    require(gzip.decompress(SURVEY.read_bytes()) == inventory, "Unexpected survey")
    count = summary["evidence"]
    print(f'{summary["texts"]} texts, {summary["total_anchors"]:,} anchors and '
          f'{summary["anchors"]["outward"]:,} outward references. '
          f'Checked {sum(count["outward"].values())} outward and {count["local"]} local notes '
          f'against {count["single_views"]} separate views.')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="Recreate summary.json and survey.json.gz")
    main(parser.parse_args().record)
