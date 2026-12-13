"""Compare fixed search lists with paired readings. No new case classifications."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from math import comb, prod
from pathlib import Path
import re

from locations.verify import cohort, load, require

HERE = Path(__file__).resolve().parent
SCREEN = "3cb8793d8d4069f094c3cdc67079fd1b13bdf061c5e8338f8518b742aabb74ea"
LABELS = ("yes", "open", "none")
MODELS = ("paired", "challenged", "same_point")
BUCKETS = ("both", "added", "neither")
SEARCHES = ("narrow", "wide", "gain")
PERIODS = ("2025", "2024", "2026", "all")


def choices(web, paper, notes, agreement):
    """The first rule is planned. The others widen the unresolved class."""
    require(web in LABELS and paper in LABELS, "Unknown reading")
    known = web == paper and web != "open"
    base = web if known else "open"
    groups = {r["group"]: r for r in notes}
    require(len(groups) == len(notes), "Duplicate post hoc assessment")
    require((agreement is not None) == (base == "yes"), "Unpaired point comparison")
    if base == "yes":
        require(set(groups) in ({"objections"}, {"objections", "referee"}), "Challenge to a positive")
        review = groups["objections"]
        outcomes = [review[k] for k in ("web", "paper")]
        require(set(outcomes) <= {"holds", "open"} and agreement in {"same", "part", "distinct", "unclear"},
                "Unknown resolution of objection")
        challenged = "yes" if "holds" in outcomes else "open"
        same = "yes" if agreement == "same" and all(x == "holds" for x in outcomes) else "open"
    elif base == "none":
        require(set(groups) == {"challenge"}, "Missing challenge to a negative")
        challenge = groups["challenge"]["answer"]
        require(challenge in LABELS, "Unknown challenge")
        challenged = same = "none" if challenge == "none" else "open"
    else:
        require(set(groups) == {"referee"}, "Missing assessment of uncertain judgment")
        challenged = same = "open"
    return dict(zip(MODELS, (base, challenged, same), strict=True))


def bands(item):
    """Recover the lists from individual matches. Headings do not count as paragraphs."""
    families = {m["family"] for m in item["matches"]}
    require(families <= {"overrule", "depart", "disapprove", "wrong", "follow"}, "Unknown word family")
    narrow = "overrule" in families
    require(item["narrow"] is narrow and bool(families) == (item["group"] != "none"),
            "Search flag and matches disagree")
    require(not item["direct"] or (narrow and item["group"] == "decision"), "Directness")
    bucket = "both" if narrow else "added" if families else "neither"
    if families:
        response = item["second"]["context"]
    else:
        response = item["followup"]["reading"]
    prior = {"yes": "yes", "no": "none", "uncertain": "open", "none_found": "none"}[response]
    pins = set()
    for m in item["matches"]:
        number = re.fullmatch(r"(h?)([1-9]\d*)(?:\(\w+\))?", m["pin"])
        require(number, "Unrecognised pinpoint")
        if not number[1]:
            pins.add(int(number[2]))
    return bucket, prior, pins


def compare(case, item, notes, point):
    web, paper = case["web"], case["paper"]
    citation = item["citation"]
    require(web["citation"] == paper["citation"] == citation and
            item["key"] == citation.replace("[", "").replace("] UKSC ", "-") and
            str(item["year"]) == item["handed"][:4] and item["handed"] == case["html"]["handed"] and
            case["html"]["url"] in item["html"] and case["pdf"]["url"] == item["pdf"],
            "Inconsistent edition, citation or date")
    require(all(n["citation"] == citation and n["initial"] ==
                dict(web=web["answer"], paper=paper["answer"]) for n in notes), "Review and readings disagree")
    if point:
        require(point["citation"] == citation, "Wrong comparison of propositions")
    overlap = point["overlap"] if point else None
    decision = choices(web["answer"], paper["answer"], notes, overlap)
    bucket, prior, pins = bands(item)
    shared = sorted(set(web["pin"]) & set(paper["pin"]))
    return dict(key=item["key"], citation=citation, year=item["year"], search=bucket,
                narrow_direct=item["direct"], wide_direct=item["group"] == "decision",
                earlier=prior, web=web, paper=paper, shared=shared, point=overlap, models=decision,
                matches_in_pins={arm: sorted(set(case[arm]["pin"]) & pins) for arm in ("web", "paper")},
                reviews=[n["id"] for n in notes])


def opens(row, search):
    return row["search"] in {"narrow": {"both"}, "wide": {"both", "added"}, "gain": {"added"}}[search]


def counts(rows, search, answer):
    """Count each judgment once, including inclusions and misses with unresolved readings."""
    cells = Counter((answer(row), opens(row, search)) for row in rows)
    require(all(label in LABELS for label, _ in cells), "Unknown status")
    return {label: [cells[label, True], cells[label, False]] for label in LABELS}


def endpoints(cells):
    h, m = cells["yes"]
    u, v = cells["open"]
    low = [h, h + m + v] if h + m + v else [u, u]
    high = [h + u, h + u + m] if h + u + m else [0, v]
    return None if not h + m + u + v else dict(low=low, high=high)


def totals(rows, model):
    """Enumerate the joint counts. Within a bucket every choice of k yields the same counts."""
    table = Counter((r["models"][model], r["search"]) for r in rows)
    require(set(table) <= set(product(LABELS, BUCKETS)), "Unknown classification")
    fixed = [table["yes", b] for b in BUCKETS]
    spare = [table["open", b] for b in BUCKETS]
    n, w = (sum(opens(r, s) for r in rows) for s in ("narrow", "wide"))
    candidates = [[r["key"] for r in rows if r["search"] == b and r["models"][model] == "open"]
                  for b in BUCKETS]
    outcomes, signs, gaps = [], {}, []
    for i, j, k in product(*(range(value + 1) for value in spare)):
        a, b, c = map(sum, zip(fixed, (i, j, k), strict=True))
        outcomes.append((a, a + b, a + b + c))
        if not (n and w):
            continue
        gap = Fraction(a, n) - Fraction(a + b, w)
        gaps.append(gap)
        sign = "narrow" if gap > 0 else "wide" if gap < 0 else "equal"
        selected = [key for bucket, number in zip(candidates, (i, j, k), strict=True)
                    for key in bucket[:number]]
        example = signs.setdefault(sign, dict(resolutions=0, include=selected, hits=[a, a+b, a+b+c]))
        example["resolutions"] += prod(comb(size, num) for size, num in zip(spare, (i,j,k), strict=True))
    if n and w:
        require(sum(x["resolutions"] for x in signs.values()) == 2**sum(spare), "Uncounted resolution")
    searches = {}
    for name, take in zip(SEARCHES, (lambda a,b:a, lambda a,b:b, lambda a,b:b-a), strict=True):
        cells = counts(rows, name, lambda r: r["models"][model])
        pairs = {(take(a,b), total) for a,b,total in outcomes if total}
        bounds = endpoints(cells)
        if pairs:
            rates = [Fraction(*p) for p in pairs]
            require(bounds and min(rates) == Fraction(*bounds["low"]) and
                    max(rates) == Fraction(*bounds["high"]) and
                    all(tuple(p) in pairs for p in bounds.values()), "Bounds unattainable")
        else:
            require(bounds is None, "No possible positive")
        searches[name] = dict(cells=cells, coverage=bounds, shares=len({Fraction(*p) for p in pairs}))
    return dict(yes=sum(fixed), open=sum(spare), none=len(rows)-sum(fixed)-sum(spare),
                resolutions=2**sum(spare), triples=len(outcomes), higher_yield=signs,
                narrow_advantage=[list(x.as_integer_ratio()) for x in (min(gaps),max(gaps))] if gaps else None,
                searches=searches)


def matrix(rows, x, y):
    pairs = Counter((x(r), y(r)) for r in rows)
    require(set(pairs) <= set(product(LABELS, LABELS)), "Invalid comparison")
    return {l: {r: pairs[l, r] for r in LABELS} for l in LABELS}


def report(rows):
    tab = matrix(rows, lambda r: r["web"]["answer"], lambda r: r["paper"]["answer"])
    old = matrix(rows, lambda r: r["earlier"], lambda r: r["models"]["paired"])
    points = Counter(r["point"] for r in rows if r["point"])
    searches = {}
    for s in SEARCHES:
        opened = [r for r in rows if opens(r, s)]
        by_arm = {k: counts(rows, s, lambda r: r[k]["answer"]) for k in ("web", "paper")}
        searches[s] = dict(opened=len(opened), readers=by_arm)
    require(searches["wide"]["opened"] == searches["narrow"]["opened"] + searches["gain"]["opened"],
            "Expected nested lists")
    return dict(judgments=len(rows), answers=tab, same=sum(tab[l][l] for l in LABELS), earlier=old,
                point=points, direct=dict(narrow=sum(r["narrow_direct"] for r in rows),
                                          wide=sum(r["wide_direct"] for r in rows)),
                lists=searches, models={model:totals(rows, model) for model in MODELS})


def study():
    source = load(HERE.parent/"results.json", SCREEN)
    require(source["primary_year"] == 2025 and source["end"] == "2026-12-01", "Study dates")
    pairs = cohort()
    comparisons = load(HERE/"agreements/results.json")
    details = load(HERE/"review/results.json")
    points = {r["citation"]:r for r in comparisons}
    require(len(points) == len(comparisons), "Duplicate point comparison")
    notes = defaultdict(list)
    for row in details["records"]:
        notes[row["citation"]].append(row)
    rows = [compare(c, item, notes.pop(item["citation"]), points.pop(item["citation"], None))
            for c, item in zip(pairs, source["records"], strict=True)]
    require(not notes and not points, "Unmatched reviews")
    periods = {}
    for year in PERIODS:
        group = [r for r in rows if year == "all" or str(r["year"]) == year]
        analysis = report(group)
        history = source["totals"] if year == "all" else source["by_year"][year]
        require(all(analysis["lists"][key]["opened"] == history[old]
                    for key, old in (("narrow", "narrow"), ("wide", "wider"))) and
                analysis["direct"] == dict(narrow=history["narrow_direct"], wide=history["wider_direct"]),
                "Original search totals")
        require(analysis["answers"] == details["summary"][year]["initial"], "Review coverage")
        periods[year] = analysis
    return dict(searches_sha256=SCREEN, readings_sha256=sha256((HERE/"seals.json").read_bytes()).hexdigest(),
                main=2025, until=source["end"], periods=periods, records=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Replace the derived comparison")
    args = parser.parse_args()
    data = study()
    expected = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    target = HERE/"results.json"
    if args.write:
        target.write_bytes(expected)
    require(target.read_bytes() == expected, "Revisit the paired comparison")
    for label, r in data["periods"].items():
        print(label, r["same"], "of", r["judgments"], "same answer.", r["models"]["paired"]["triples"],
              "distinct combinations of narrow hits, wide hits and total positives.")
