"""Read the detached-list register against the original whole instruments."""
from __future__ import annotations

from collections import Counter
from functools import cache
import gzip
from hashlib import sha256
from itertools import groupby
import json
from operator import itemgetter
import re
from string import ascii_lowercase
import sys

from library import ROOT, read

VERIFICATION = ROOT / "research/verification"
# The standalone verifier also adds its sibling research directory on import.
_paths = sys.path[:]
try:
    sys.path.insert(0, str(VERIFICATION))
    from detached import verify as study
finally:
    sys.path[:] = _paths
    del _paths

FIELDS = "instrument position id branch nearest_extent flags group ending labels".split()
LEG = study.LEG
check = study.check


def _locations(data, result):
    header, _, table = data.partition(b"\n")
    check(header == "\t".join(FIELDS).encode(), "Unexpected detached list headings")
    check(sha256(table).hexdigest() == result["outside_rows_sha256"], "Detached list digest mismatch")
    records = [dict(zip(FIELDS, line.split("\t"), strict=True)) for line in table.decode().splitlines()]
    check(len(records) == result["counts"]["outside"] == 158, "Check the detached list count")
    return records


def _marker(ordered, index, item):
    """Keep explicit insertions such as (aa), and already decorated overrides."""
    mark = item.get("NumberOverride")
    if not mark:
        marks = {"alpha": ascii_lowercase, "roman": ("i", "ii", "iii", "iv", "v")}
        mark = marks[ordered.get("Type")][index]
    decoration = ordered.get("Decoration")
    check(decoration in {"parens", "none"}, "Unexpected list decoration")
    return f"({mark})" if decoration == "parens" else mark


def _transcript(node):
    """Keep block boundaries and nested marks, with inline tails in reading order."""
    lines = []
    for child in node:
        if child.tag == LEG + "Text":
            if words := study.words(child):
                lines.append(words)
        elif child.tag == LEG + "OrderedList":
            for index, item in enumerate(child):
                lines.append(_marker(child, index, item) + " " + _transcript(item))
        elif child.tag in study.LEVELS:
            mark, para = child
            lines.append(f"({study.words(mark)}) " + _transcript(para))
        elif child.tag in {LEG + "Para", LEG + "UnorderedList", LEG + "ListItem"}:
            lines.append(_transcript(child))
        else:
            raise ValueError("Unexpected block in detached list transcript: " + child.tag)
    check(lines, "Empty block in detached list transcript")
    return "\n".join(lines)


def _address(key, node):
    """The atlas indexes IdURI. Dated DocumentURI can also specify a territory."""
    base = key + "/" + node.get("id").replace("-", "/")
    check(node.get("IdURI") == study.SITE + "id/" + base, "Check identifier for " + base)
    dated = node.get("DocumentURI", "")
    for suffix in ("", "/england+wales"):
        if dated == study.SITE + base + suffix + "/" + study.DAY:
            return base, base + suffix
    raise ValueError("Check dated address for " + base)


def _document(doc, records, review):
    key = doc["id"]
    filename = key.replace("/", "-") + ".xml.gz"
    root = study.source(doc, gzip.decompress((study.DATA / "raw" / filename).read_bytes()))
    title = " ".join(root.findtext(".//" + study.DC + "title").split())
    check(title == doc["title"], "Check instrument title for " + key)
    atlas = Counter(p["uri"] for p in doc["provisions"])
    addresses = Counter(n.get("DocumentURI") for n in root.iter() if n.tag in study.LEVELS)
    wanted = {int(r["position"]): r for r in records}
    check(len(wanted) == len(records), "Repeated position in " + key)
    rows = []
    for position, (node, i, ancestors) in enumerate(study.positions(root), 1):
        if position not in wanted:
            continue
        row = wanted.pop(position)
        mark = row["id"]
        name = key + " " + mark
        check(row["instrument"] == key and node.get("id") == mark and node.tag != LEG + "P1"
              and [c.tag for c in node] == [LEG + "Pnumber", node.tag + "para"]
              and not study.excluded(node, ancestors) and addresses[node.get("DocumentURI")] == 1,
              "Wrong numbered entry at " + name)
        parent = ancestors[-1]
        run, bridges = study.neighbours(parent, i)
        check(len(run) == 1 and not bridges, "Expected one immediate definition list at " + name)
        flags = study.matches(node, parent, i)
        group = study.challenge(node, i, ancestors, flags, run, addresses, review)
        review[group] += 1
        extent = next(a.get("RestrictExtent") for a in (node, *reversed(ancestors)) if a.get("RestrictExtent"))
        labels = study.terms(run)
        check(row["branch"] == study.name(ancestors[1]) and row["nearest_extent"] == extent
              and row["flags"] == ",".join(sorted(flags)) and row["group"] == group
              and row["ending"] == " ".join(study.body(node).split())[-90:]
              and row["labels"] == " | ".join(labels)[:90], "Detached list record differs at " + name)

        provision, = (a for a in ancestors if a.tag == LEG + "P1")
        origin, parent_path = _address(key, provision)
        anchor, path = _address(key, node)
        check(atlas[origin] == 1 and anchor.startswith(origin + "/")
              and parent_path[len(origin):] == path[len(anchor):], "Check atlas parent for " + name)
        items = run[0]
        check(all(c.tag == LEG + "ListItem" for c in items), "Unknown list content at " + name)
        additions = [
            dict(entry=index, extent=edit.get("Extent"), text=study.words(edit))
            for index, item in enumerate(items, 1)
            for edit in item.iter(LEG + "Addition") if edit.get("Extent")
        ]
        rows.append(dict(
            id=key.replace("/", "-") + "-" + mark, instrument=key, parent=origin,
            parent_path=parent_path, path=path, mark=mark, position=position, title=title,
            extent=extent, group=group, exact="seed_shape" in flags, opening=_transcript(node[1]),
            labels=labels, entries=[_transcript(item) for item in items], additions=additions,
        ))
    check(not wanted, "Missing numbered entry in " + key)
    return rows


@cache
def rows() -> list[dict]:
    """Join only the 16 affected instruments, in the study's physical order."""
    result = read(study.HERE / "results.json")
    records = _locations((study.HERE / "locations.tsv").read_bytes(), result)
    with gzip.open(study.DATA / "corpus.json.gz") as source:
        corpus = json.load(source)
    check(corpus["cutoff"] == result["edition"] == study.DAY, "Check detached list edition")
    docs = {d["id"]: d for d in corpus["records"]}
    originals = read(VERIFICATION / "sameday/wording/results.json")["instruments"]
    counts = Counter(r["instrument"] for r in records)
    check(counts == {k: v["outside"] for k, v in result["affected"].items()},
          "Check detached lists by instrument")
    review, output = Counter(), []
    for key, group in groupby(records, itemgetter("instrument")):
        doc = docs[key]
        check(doc["sha256"] == originals[key]["sha256"][0], "Original capture changed for " + key)
        output.extend(_document(doc, list(group), review))
    check(review == result["exploratory"], "Check detached list classifications")
    check(sum(r["exact"] for r in output) == result["counts"]["seed_shape"]
          and review["registered"] == result["counts"]["intro_outside"],
          "Check registered detached list counts")
    check(len({r["id"] for r in output}) == len(output)
          and all(re.fullmatch(r"[a-z][A-Za-z0-9-]*", r["id"]) for r in output),
          "Unsafe or repeated detached list identifier")
    return output
