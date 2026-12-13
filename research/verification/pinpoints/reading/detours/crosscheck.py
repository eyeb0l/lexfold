"""Reconstruct the two graphs without using the HTML study's graph or path routines."""
from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
DATE = "2025-01-01"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    text = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(text.encode()).hexdigest()


def inputs():
    paths = (ROOT / "data/analysis.json", ROOT / "data/passages.json", HERE.parent / "results.json")
    return tuple(json.loads(path.read_bytes()) for path in paths)


def projection(analysis, passages, reading):
    """Bind the named vertices, in-sample evidence and ordered excerpt readings only."""
    require(passages["cutoff"] == DATE, "Unexpected edition")
    vertices = {}
    for row in analysis["summary"]:
        key = row["id"]
        require(key not in vertices and row["source"].endswith(f"/{key}/{DATE}/data.xml"),
                f"Duplicate or undated instrument {key}")
        vertices[key] = row["title"]
    edges = {}
    for row in analysis["graph"]:
        x, y = row["source"], row["target"]
        require(x in vertices and row["inSample"] is (y in vertices), "Inconsistent sample membership")
        if y not in vertices:
            continue
        methods = row["methods"]
        require((x, y) not in edges and methods and methods.keys() <= {"SampleTitle", "Citation"},
                f"Duplicate or unrecognised evidence for {x} to {y}")
        for locations in methods.values():
            require(isinstance(locations, list) and locations and len(locations) == len(set(locations))
                    and all(p.startswith(x + "/") for p in locations), f"Bad locations for {x} to {y}")
        edges[x, y] = {method: sorted(locations) for method, locations in methods.items()}

    mentions = []
    origins = defaultdict(set)
    for n, (hit, result) in enumerate(zip(passages["passages"], reading["records"], strict=True), 1):
        require(type(result["n"]) is int and result["n"] == n, f"Out of order at mention {n}")
        require(result["match"] in {"pin", "body", "absent"}, f"Unrecognised reading at mention {n}")
        x, y = hit["source"], hit["target"]
        require((x, y) in edges, f"Unlisted pair at mention {n}")
        origins[x, y].add(hit["origin"])
        mentions.append(dict(n=n, source=x, target=y, origin=hit["origin"], anchor=hit["anchor"],
                             title=hit["snippet"][1], match=result["match"]))
    for pair, methods in edges.items():
        require(sorted(origins[pair]) == methods.get("SampleTitle", []),
                f"Title locations differ for {pair}")
    return dict(cutoff=DATE, vertices=vertices, mentions=mentions,
                edges=[dict(source=x, target=y, methods=edges[x, y]) for x, y in sorted(edges)])


def support(data):
    """Count a token per tag location and per title occurrence. Cancel only absent titles."""
    counts = Counter({(e["source"], e["target"]): len(e["methods"].get("Citation", []))
                      for e in data["edges"]})
    absent = defaultdict(list)
    for hit in data["mentions"]:
        pair = hit["source"], hit["target"]
        counts[pair] += 1
        if hit["match"] == "absent":
            absent[pair].append(hit["n"])
    require(all(n > 0 for n in counts.values()), "An original arrow has no support")
    remaining = counts.copy()
    remaining.subtract({pair: len(nums) for pair, nums in absent.items()})
    require(all(n >= 0 for n in remaining.values()), "Removed too much support")
    return set(counts), set(+remaining), dict(absent)


def distances(vertices, edges):
    """Floyd–Warshall on a matrix. A zero diagonal takes precedence over loops."""
    size = len(vertices)
    index = {x: i for i, x in enumerate(vertices)}
    require(len(index) == size, "Duplicate vertex")
    table = [[size + 1] * size for _ in vertices]
    for x, y in edges:
        table[index[x]][index[y]] = 1
    for i in range(size):
        table[i][i] = 0
    for k, tail in enumerate(table):
        for row in table:
            first = row[k]
            if first >= size:
                continue
            for j, last in enumerate(tail):
                if first + last < row[j]:
                    row[j] = first + last
    return {(x, y): table[i][j] for i, x in enumerate(vertices) for j, y in enumerate(vertices)
            if table[i][j] < size}


def factorise(vertices, kept, removed):
    """Predict the old distances from the new ones and identify every minimising lost arrow."""
    require(len({y for _, y in removed}) <= 1, "The formula needs a common target")
    prediction = kept.copy()
    via = {}
    for x, y in product(vertices, repeat=2):
        routes = {a: kept[x, a] + 1 + kept[t, y] for a, t in removed
                  if (x, a) in kept and (t, y) in kept}
        if routes and ((x, y) not in kept or min(routes.values()) < kept[x, y]):
            best = prediction[x, y] = min(routes.values())
            via[x, y] = sorted(a for a, steps in routes.items() if steps == best)
    return prediction, via


def lean_evidence(vertices, original, retained, source):
    """Match the literal table offline and prepare an independent semantic comparison for Lean."""
    index = {x: i for i, x in enumerate(vertices)}
    lines = [f"abbrev Instrument := Fin {len(vertices)}", "", "def rows : List (List Nat) := ["]
    for i, x in enumerate(vertices):
        row = sorted(index[y] for s, y in original if x == s)
        end = "," if i + 1 < len(vertices) else "]"
        lines.append(f"  {row}{end}  -- {i} {x}")
    require(source.count("\n".join(lines) + "\n") == 1, "The Lean adjacency table differs")
    (a, t), (b, u) = sorted(original - retained)
    cut = f"original x y ∧ ¬((x = {index[a]} ∨ x = {index[b]}) ∧ y = {index[t]})"
    require(t == u and source.count(cut) == 1, "The Lean deletion differs")
    return "".join(f"{i},{j},{(x, y) in original},{(x, y) in retained}\n".lower()
                   for i, x in enumerate(vertices) for j, y in enumerate(vertices))


def summary(matrix):
    finite = sorted([x, y, d] for (x, y), d in matrix.items() if x != y)
    histogram = Counter(d for x, y, d in finite)
    return dict(reachable=len(finite), distances={str(k): v for k, v in sorted(histogram.items())},
                pairs_sha256=digest(finite))


def replay(data, reported, source):
    vertices = sorted(data["vertices"])
    original, retained, absent = support(data)
    removed = original - retained
    require(len(removed) == 2, "Revisit the two deleted arrows")
    before, after = distances(vertices, original), distances(vertices, retained)
    predicted, via = factorise(vertices, after, removed)
    require(before == predicted, "The one-target formula disagrees with the original matrix")
    require(before.keys() == after.keys(), "Reachability changed")
    require(all(0 <= after[key] - d <= 1 for key, d in before.items()), "Distance outside the bound")
    require(all(len(v) == 1 for v in via.values()), "Check for tied detours")
    changes = [dict(source=x, target=y, before=before[x, y], after=after[x, y], via=via[x, y][0])
               for x, y in sorted(via)]
    require({k for k in before if before[k] != after[k]} == via.keys(), "Wrong change list")

    def witness(x, y):
        hits = [r["n"] for r in data["mentions"]
                if r["source"] == x and r["target"] == y and r["match"] == "pin"]
        require(hits, f"No located excerpt for {x} to {y}")
        return hits[0]

    routes = []
    for x, y in sorted(removed):
        middles = [z for z in vertices if (x, z) in retained and (z, y) in retained]
        require(len(middles) == 1, f"Expect one two-step route for {x} to {y}")
        z, = middles
        routes.append(dict(source=x, target=y, instead=[x, z, y], absent=absent[x, y],
                           witnesses=[witness(x, z), witness(z, y)],
                           longer=sum(c["via"] == x for c in changes)))

    counts = Counter(r["match"] for r in data["mentions"])
    old, new = summary(before), summary(after)
    comparison = dict(mentions=counts["pin"] + counts["body"], direct=len(retained),
                      reachable=new["reachable"], lost=old["reachable"] - new["reachable"],
                      longer=len(changes), extra=dict(Counter(str(c["after"] - c["before"]) for c in changes)),
                      removed=[{k: r[k] for k in ("source", "target", "instead")} for r in routes])
    require(digest(comparison) == digest({k: reported[k] for k in comparison}),
            "Independent replay disagrees with the HTML graph")
    trace = lean_evidence(vertices, original, retained, source)
    changed_support = [dict(source=x, target=y, absent=nums, retained=(x, y) in retained)
                       for (x, y), nums in sorted(absent.items())]
    experiment = dict(cutoff=DATE, projection_sha256=digest(data), vertices=len(vertices),
                      mentions=dict(sorted(counts.items())), direct=len(original),
                      tagged=sum("Citation" in e["methods"] for e in data["edges"]),
                      affected=changed_support, html=comparison, routes=routes,
                      before=old, after=new, changes=changes)
    return experiment, trace
