"""Translate the frozen panel to a register of features and a Lean table."""
from __future__ import annotations

from collections import defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
_import_path = sys.path.copy()
try:
    sys.path.insert(0, str(ROOT))
    import panel
    from survey import BLOCK, LEVELS, audit, inputs, require
finally:
    sys.path[:] = _import_path

# The source quotation number, the source URL and the mark code are withheld.
COLUMNS = ("act", "source_path", "label", "target", "target_block", "target_path",
           "target_words", "local_words", "reading")


def sheet(name, codes):
    with (ROOT/"readings"/name).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t", strict=True)
        require(reader.fieldnames == ["code", "reading", "pages", "target", "reason"], "Reading columns")
        entries = list(reader)
    result = {r["code"]: r for r in entries}
    require(len(result) == len(entries) and result.keys() == codes, "Incomplete or duplicate readings")
    require(all(r["reading"] in {"inside", "outside"} and None not in r and all(r.values())
                for r in entries), "Missing or uncertain reading")
    return result


def local_text(block, path, parents):
    candidates = []
    for n in block.iter():
        if n.tag not in LEVELS:
            continue
        trail = [n, *audit.ancestors(n, parents)]
        stop = next(i for i, e in enumerate(trail) if e.tag == BLOCK)
        route = [[audit.name(e), audit.number(e)] for e in reversed(trail[:stop]) if e.tag in LEVELS]
        if trail[stop] is block and path == route:
            candidates.append(n)
    only, = candidates
    return audit.words(only)


def extract():
    prompts, cases = panel.confirm()
    first, second = [sheet(name, cases.keys()) for name in ("print.tsv", "second.tsv")]
    pages = json.loads((ROOT/"views.json").read_bytes())["rows"]
    views = {(r["key"], r["index"]): r for r in pages}
    require(len(views) == len(pages) == 63, "Repeated HTML occurrence")
    by_act = defaultdict(list)
    for prompt in prompts:
        by_act[prompt["act"] + "/enacted"].append(prompt)
    rows = {}
    for _, key, _, _, root in inputs():
        if key not in by_act:
            continue
        parents = {c: p for p in root.iter() for c in p}
        links = [x for x in root.iter(audit.LINK) if any(audit.name(e) in audit.REGIONS
                 and audit.name(parents[e]) == "Primary" for e in audit.ancestors(x, parents))]
        nodes = {n.get("id"): n for n in root.iter() if n.get("id")}
        for prompt in by_act[key]:
            code = prompt["code"]
            doc, case = cases[code]
            target, index = case["target"], case["index"]
            mark = links[index-1]
            trail = list(audit.ancestors(mark, parents))
            stop = next(i for i, n in enumerate(trail) if n.tag == BLOCK)
            path = [[audit.name(n), audit.number(n)] for n in reversed(trail[:stop]) if n.tag in LEVELS]
            require(path and " ".join(n for _, n in path) == prompt["numbers_inside"], "Source numbers")
            words = audit.words(nodes[mark.get("Ref")])
            require(doc["key"] == key and target["id"] == mark.get("Ref") and
                    sha256(words.encode()).hexdigest() == target["sha256"], "XML destination")
            reading = first[code]["reading"]
            require(reading == second[code]["reading"], "Unresolved scope " + code)
            local = case["block"] == target["block"]
            at_home = local_text(trail[stop], target["path"], parents)
            require(not local or at_home == words, "Different local text at a within-block target")
            row = dict(act=prompt["act"], index=index, source=prompt["source"], source_path=path,
                       source_block=case["block"], label=case["label"], paragraph=prompt["paragraph"],
                       target=target["id"], target_block=target["block"], target_path=target["path"],
                       target_words=words, local_words=at_home, reading=reading,
                       agreement=local == (reading == "inside"))
            if not local:
                hit = views.pop((key, index))
                alternative, = case["alternatives"]
                require((hit["ref"], hit["path"], hit["label"], hit["origin"], hit["same_words"]) ==
                        (row["target"], row["target_path"], row["label"], case["source"], alternative["equal"])
                        and alternative["path"] == row["target_path"] and alternative["block"] == row["source_block"],
                        "HTML or local comparison changed")
                require(alternative["equal"] == (at_home == words), "Local wording")
                row["same_words_local"] = alternative["equal"]
            if row["source"].endswith("/asp/2025/15/section/33/4/enacted"):
                # A separate, tightly limited check of the more specific readings.
                text = first[code]["target"]
                pin = re.fullmatch(r"Agricultural Holdings \(Scotland\) Act 2003 sch 3 para (\d+)\((\d+)\)", text)
                require(pin and text == second[code]["target"] and not local and reading == "inside",
                        "Review the two paragraph readings at section 33(4)")
                row["read_path"] = [["P1", pin[1]], ["P2", pin[2]]]
                require(row["read_path"] != row["target_path"] and
                        local_text(trail[stop], row["read_path"], parents), "Check the distinct local reading")
            rows[code] = row
    require(not views and rows.keys() == cases.keys(), "Occurrence coverage")
    require(sum("read_path" in r for r in rows.values()) == 5, "Section 33(4) coverage")
    return dict(sorted(rows.items()))


def feature(row, field):
    value = row[field]
    return tuple(map(tuple, value)) if isinstance(value, list) else value


def partition(rows):
    groups = defaultdict(list)
    for code, row in rows.items():
        groups[tuple(feature(row, k) for k in COLUMNS)].append(code)
    cells, pairs = [], []
    for key, codes in sorted(groups.items()):
        if len(codes) == 1:
            cells.append(codes)
            continue
        require(len(codes) == 2 and {rows[c]["agreement"] for c in codes} == {True, False},
                "Expected a singleton or opposing pair")
        a, b = sorted(codes, key=lambda c: not rows[c]["agreement"])
        cells.append([a, b])
        pairs.append(dict(act=key[0], target=key[3], same_paragraph=rows[a]["paragraph"] == rows[b]["paragraph"],
                          agree=a, disagree=b))
    return cells, pairs


def results(rows, pairs):
    words = sum(p["same_paragraph"] for p in pairs)
    yes = sum(r["agreement"] for r in rows.values())
    inside = sum(r["reading"] == "inside" for r in rows.values())
    counts = dict(marks=len(rows), agreements=yes, disagreements=len(rows)-yes,
                  inside=inside, outside=len(rows)-inside, pairs=len(pairs), same_paragraph=words,
                  min_wrong_without_paragraph=len(pairs), min_wrong_with_paragraph=words,
                  min_referred_with_paragraph=2*words)
    return dict(counts=counts, pairs=pairs, rows=rows)


def encode(rows, cells):
    """Enumerate distinct values within each column. Retain actual block ordinals."""
    lookup = {}
    for field in (*COLUMNS, "paragraph"):
        columns = ("local_words", "target_words") if field.endswith("_words") else (field,)
        values = sorted({feature(r, k) for r in rows.values() for k in columns})
        lookup[field] = {v: n for n, v in enumerate(values, 1)}
    lines = ["def sample : List Cell := ["]
    transcript = []
    for cell in cells:
        parts = []
        for code in cell:
            row = rows[code]
            require(re.fullmatch("[0-9a-f]{8}", code), "Non-canonical panel code")
            ids = [lookup[f][feature(row, f)] for f in COLUMNS]
            ids[4] = row["target_block"]
            ids[-1] = str(row["reading"] == "inside").lower()
            source = row["source_block"]
            unit = lookup["paragraph"][row["paragraph"]]
            parts.append(f"⟨0x{code}, {source}, {unit}, ⟨{', '.join(map(str, ids))}⟩⟩")
            transcript.append(" ".join(map(str, [int(code, 16), source, unit, *ids,
                                                  str(row["agreement"]).lower()])))
        lines.append(("  .single " if len(cell) == 1 else "  .pair ") + " ".join(parts))
    return lines[0] + "\n" + ",\n".join(lines[1:]) + "]\n", "\n".join(transcript) + "\n"
