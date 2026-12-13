"""Record the endpoint only where a paragraph number can be tied to this citation."""
from __future__ import annotations

from collections import Counter
import csv
import re

from bylines import require


GROUP = re.compile(r"\bpara(?:s|graphs?)?\.?\s+(\d+(?:(?:\s*[-–,]\s*| and | to )\d+)*)", re.I)


def groups(s):
    return [] if s == "-" else s.split("|")


def expand(spec):
    numbers = set()
    for group in groups(spec):
        for segment in group.split(","):
            require(re.fullmatch(r"[1-9]\d*(?:-[1-9]\d*)?", segment), "Malformed interval")
            endpoints = list(map(int, segment.split("-")))
            require(endpoints[0] <= endpoints[-1] <= 999, "Invalid range")
            numbers.update(range(endpoints[0], endpoints[-1]+1))
    return sorted(numbers)


def evidence(path):
    with path.open(encoding="utf-8", newline="") as f:
        data = list(csv.DictReader(f, delimiter="\t"))
    rows = {(r["source"], int(r["ordinal"])):r for r in data}
    require(len(rows) == len(data), "Duplicate target reading")
    return rows


def check_groups(record, paragraph, citation):
    """Check the transcription of the numbers. A judgement call assigns their subject."""
    require(paragraph.count(citation) == 1, "Unclear span for target citation")
    suffix = paragraph.split(citation)[1]
    observed = [re.sub(r"\s+", "", g.replace(" and ", ",").replace(" to ", "-").replace("–", "-"))
                for g in GROUP.findall(suffix)]
    require(groups(record["pins"]) + groups(record["other"]) == observed,
            "Check the citing paragraph and assignments")


def selected_sets(numbers, bounds, locations):
    chosen = set()
    for n in numbers:
        require(n in locations, "Unrecorded paragraph number")
        members = [i for i, b in enumerate(bounds, 1)
                   if b["first"] <= n <= b["last"] and n not in b["gaps"]
                   and b["first_block"] <= locations[n] <= b["last_block"]]
        require(len(members) == 1, "Ambiguous target paragraph")
        chosen.add(members[0])
    return sorted(chosen)


def attach(hits, records, register, locations, notes):
    """Annotate all citations into a judgment with several sets of reasons."""
    confirmed = set()
    for hit in hits:
        hit.update(target_pins="", target_sets="")
        if hit["kind"] != "citation":
            continue
        target = records[hit["item"]]
        case = register[target["citation"]]
        if len(case["bylines"]) == 1:
            continue
        key = hit["source"], hit["ordinal"]
        require(key in notes and key not in confirmed, f"Revisit target coverage {key}")
        confirmed.add(key)
        item = notes[key]
        require(item["target"] == hit["item"] and item["reason"], "Target or observation missing")
        numbers = expand(item["pins"])
        chosen = selected_sets(numbers, case["bylines"], locations[case["url"]])
        for url in case["editions"]:
            bounds = case["variants"].get(url, case)["bylines"]
            require(chosen == selected_sets(numbers, bounds, locations[url]), "Check variant paragraph")
        hit.update(target_pins=item["pins"], target_sets=",".join(map(str, chosen)) or "-")
    require(confirmed == set(notes), "Unexpected target readings")


def original_sites(cites, original, positions, bounds, notes, records):
    """Check each recorded span in each citing edition. The other 77 sites are out of scope."""
    for hit in cites:
        key = hit["source"], hit["ordinal"]
        if key not in notes:
            continue
        require(hit["pin"].isdigit(), "Check new heading or subparagraph")
        n = int(hit["pin"])
        by = bounds[hit["opinion"]-1]
        stop = positions[n+1]-1 if n < by["last"] else by["text_end"]
        paragraph = " ".join(original[positions[n]-1:stop])
        check_groups(notes[key], paragraph, records[hit["item"]]["citation"])


def summary(hits):
    tested = [r for r in hits if r["target_sets"]]
    pinned = [r for r in tested if r["target_sets"] != "-"]
    sets = {(r["item"], s) for r in pinned for s in r["target_sets"].split(",")}
    return dict(passages=len(tested), pairs=len({(r["source"],r["item"]) for r in tested}),
                cases=len({r["item"] for r in tested}), numbered=len(pinned),
                opinions=len(sets), sets=sum(len(r["target_sets"].split(",")) for r in pinned),
                by_position=dict(Counter(r["target_sets"] for r in tested)),
                after=dict(Counter(r["target_sets"] for r in tested if r["timing"]=="after")),
                later_writers=sorted({case for case, n in sets if n != "1"}))
