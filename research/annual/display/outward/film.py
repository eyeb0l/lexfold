"""Identify the two directions and compare every outward reference in their ranges."""
from __future__ import annotations

import json
import re
from outward import HERE, LEG, SITE, ancestors, name, profile, require, sources, words

KEY = "ukpga/2025/8/enacted"
BASE = SITE + "ukpga/2009/4/section/"
FILM = HERE / "film.json"
INSTRUCTION = re.compile(
    r"Section ([0-9]+[A-Z]+) of CTA 2009 \(British certification condition: (.*?)\) "
    r"is amended as set out in subsections \(([0-9]+)\) to \(([0-9]+)\)\."
)


def direction(root, i):
    node, = root.findall(f".//*[@id='section-27-{i}']")
    text = words(node.find(LEG + "P2para"))
    match = INSTRUCTION.fullmatch(text)
    require(match is not None, "Scope words changed")
    target, label, start, end = match.groups()
    indices = [int(start), int(end)]
    pointers = [link.get("Ref") for link in node.iter(LEG + "InternalLink")]
    require(pointers == ["section-27-" + str(j) for j in indices], "Check the endpoints")
    return {"order": i, "instruction": text, "section": target, "topic": label,
            "first": indices[0], "last": indices[1], "local": pointers}


def comparison(root, nodes, rows, parents):
    references = dict(zip(nodes, rows, strict=True))
    directions = [direction(root, i) for i in [2, 7]]
    require([r["section"] for r in directions] == ["1179DJ", "1179FC"], "Different CTA sections")
    require([(r["first"], r["last"]) for r in directions] == [(3, 6), (8, 11)], "Different ranges")
    groups = []
    for order in directions:
        group = []
        for i in range(order["first"], order["last"] + 1):
            sub, = root.findall(f".//*[@id='section-27-{i}']")
            content = sub.find(LEG + "P2para")
            items = []
            for n in content.iter():
                if n not in references:
                    continue
                row = references[n]
                require(row["kind"] == "ExternalLink" and row["href"] == BASE + "1179FC"
                        and row["source"] == SITE + f"ukpga/2025/8/section/27/{i}/enacted",
                        "Check the outward address")
                line = next(p for p in ancestors(n, parents) if name(p) == "Text")
                require(line is content.find(LEG + "Text"), "Review nested reference")
                items.append({"index": row["index"], "label": row["label"], "href": row["href"],
                              "title": n.get("Title"), "section": row["href"].split("/")[-1]})
            group.append({"subsection": i, "instruction": words(content.find(LEG + "Text")),
                          "complete": words(content), "links": items})
        groups.append(group)
    pairs = []
    for a, b in zip(*groups, strict=True):
        left = [{k: v for k, v in r.items() if k != "index"} for r in a["links"]]
        right = [{k: v for k, v in r.items() if k != "index"} for r in b["links"]]
        require(left == right and left and a["instruction"] == b["instruction"], "Review pair")
        pairs.append({"film": a, "game": b, "same_body": a["complete"] == b["complete"]})
    require([p["same_body"] for p in pairs] == [True, False, True, False], "Check complete text")
    require([[item["index"] for p in group for item in p["links"]] for group in groups]
            == [list(range(53, 61)), list(range(63, 71))], "Check occurrence list")
    return {"key": KEY, "governing": directions, "pairs": pairs,
            "timing": [words(root.find(f".//*[@id='section-27-{i}']/" + LEG + "P2para")) for i in [14, 15]]}


def rebuild():
    for key, page, xml, panel, root in sources():
        if key == KEY:
            d, nodes, parents = profile(key, panel, root)
            return dict(comparison(root, nodes, d["rows"], parents), page=page, xml=xml)
    raise ValueError("Finance Act missing")


if __name__ == "__main__":
    require(json.loads(FILM.read_text(encoding="utf-8")) == rebuild(), "Film register changed")
    print("Finance Act 2025 s.27. Two directions, four matched pairs, 16 outward links.")
