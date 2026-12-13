"""Two directional checks and controlled changes to observed occurrence groups."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import replace
from itertools import combinations

from evidence import require

FORWARD = "from_report"
REVERSE = "from_neutral_in_series"
DIRECTIONS = (FORWARD, REVERSE)
CONTROL = "[2019] Bus LR 1166"


def index(row, direction, mode="full"):
    """Keys retain differences relevant to that comparison. Always include the citation year."""
    n, r = row.n, row.r
    if mode == "fold_series" and row.mark.status != "bare report year":
        r = replace(r, series=r.variant)
    if mode == "omit_division":
        n = replace(n, division="")
    if direction == FORWARD:
        if mode == "court_by_court":
            return (r, n.court), n
        return r, n.num if mode == "number_only" else n
    require(direction == REVERSE, "Unknown direction")
    return (n if mode == "any_series" else (n, r.series)), r


def bins(rows, direction, mode="full"):
    items = defaultdict(list)
    for row in rows:
        key, _ = index(row, direction, mode)
        items[key].append(row)
    return items


def differences(items, direction, mode="full"):
    def label(item):
        return index(item, direction, mode)[1]
    return [(a, b) for a, b in combinations(items, 2) if label(a) != label(b)]


def describe(rows, direction, mode="full"):
    by_key = bins(rows, direction, mode)
    totals = Counter()
    warnings = []
    for key, group in by_key.items():
        decisions = {item.key for item in group}
        if len(group) > 1:
            totals["repeated_keys"] += 1
            totals["with_peer"] += len(group)
        if len(decisions) > 1:
            totals["in_multiple_decisions"] += 1
            totals["with_another_decision"] += len(group)
        edges = differences(group, direction, mode)
        if not edges:
            continue
        same = any(a.key == b.key for a, b in edges)
        cross = any(a.key != b.key for a, b in edges)
        opinion = any(a.key == b.key and a.opinion and a.opinion == b.opinion for a, b in edges)
        within = sorted({a.key for a, b in edges if a.key == b.key})
        here = {(a.key, a.opinion) for a, b in edges
                if a.key == b.key and a.opinion and a.opinion == b.opinion}
        totals["warnings"] += 1
        totals["sites_in_warnings"] += len(group)
        totals["within"] += int(same)
        totals["across"] += int(cross)
        totals["both"] += int(same and cross)
        totals["same_opinion"] += int(opinion)
        totals["decision_key_comparisons"] += len(within)
        totals["opinion_key_comparisons"] += len(here)
        display = group[0].r.label if direction == FORWARD else group[0].n.label
        warnings.append(dict(label=display, ids=[s.code for s in group], within=within,
                             across=cross, opinions=sorted(here), disagreeing_pairs=len(edges)))
    return dict(keys=len(by_key), repeated_keys=totals["repeated_keys"],
                with_peer=totals["with_peer"], in_multiple_decisions=totals["in_multiple_decisions"],
                with_another_decision=totals["with_another_decision"],
                warnings=totals["warnings"], sites_in_warnings=totals["sites_in_warnings"],
                within=totals["within"], across=totals["across"], both=totals["both"],
                same_opinion=totals["same_opinion"],
                decision_key_comparisons=totals["decision_key_comparisons"],
                opinion_key_comparisons=totals["opinion_key_comparisons"]), warnings


def sensitivities(sites):
    full = [s for s in sites if s.mark.complete]
    with_missing = [s for s in sites if s.r and s.mark.status != "bare report year"]
    # No affirmative mismatch on the division occurs in the observed broad groups.
    # If that changes, an unknown division cannot collapse two affirmative divisions.
    grouped = defaultdict(set)
    for site in with_missing:
        if site.n.division:
            grouped[site.n.broad].add(site.n.division)
    require(all(len(v) == 1 for v in grouped.values()), "Ambiguous omitted division")
    versions = {
        "all": (full, "full"),
        "no_control": ([s for s in full if s.r.label != CONTROL], "full"),
        "no_rukhadze": ([s for s in full if s.key != "2025-10"], "full"),
        "opinions_only": ([s for s in full if s.opinion], "full"),
        "regular_print": ([s for s in full if s.mark.standard], "full"),
        "no_joined_words": ([s for s in full if not s.mark.joined], "full"),
        "fold_series": (full, "fold_series"),
        "bare_scottish_year": ([s for s in sites if s.r and not s.n.missing], "full"),
        "allow_missing_division": (with_missing, "omit_division"),
        "number_only": (full, "number_only"),
        "court_by_court": (full, "court_by_court"),
        "any_series": (full, "any_series"),
    }
    output, warnings = {}, {}
    for name, (rows, mode) in versions.items():
        counts = dict(occurrences=len(rows), judgments=len({s.key for s in rows}))
        issues = {}
        for direction in DIRECTIONS:
            counts[direction], issues[direction] = describe(rows, direction, mode)
        output[name] = counts
        if name in {"all", "allow_missing_division", "any_series", "fold_series"}:
            warnings[name] = issues
    return output, warnings


def mutated(item, direction):
    # This is a fresh value in this collection, never an allegation about a real case.
    fresh = "99999"
    if direction == FORWARD:
        n = replace(item.n, num=fresh)
        changed = replace(item.mark, n=n, raw=n.label)
    else:
        require(direction == REVERSE, "Unknown direction")
        r = replace(item.r, page=fresh)
        changed = replace(item.mark, r=r, report_text=r.label)
    return replace(item, mark=changed)


def experiment(rows, direction):
    # Changes are confined to one fixed key. A fresh value cannot collide in
    # the opposite direction. Every other key therefore has identical rows.
    require(all(s.n.num != "99999" and s.r.page != "99999" for s in rows), "Mutation collision")
    groups = bins(rows, direction)
    summary = Counter()
    frequencies = Counter()
    for key, group in groups.items():
        if differences(group, direction):
            summary["excluded_keys"] += 1
            summary["excluded_sites"] += len(group)
            continue
        changed = [mutated(s, direction) for s in group]
        require(all(index(s, direction)[0] == key and index(s, direction)[1] != index(t, direction)[1]
                    for s, t in zip(changed, group, strict=True)), "Bad control")
        decisions = sorted({s.key for s in group})
        frequencies[len(group), len(decisions)] += 1
        summary["eligible_sites"] += len(group)
        summary["eligible_keys"] += 1
        for i, row in enumerate(group):
            observed = group[:i] + [changed[i]] + group[i+1:]
            edges = differences(observed, direction)
            require(len(edges) == len(group)-1, "Single-site control failed")
            summary["one_site"] += bool(edges)
            summary["one_site_within"] += any(a.key == b.key for a, b in edges)
            summary["one_site_across"] += any(a.key != b.key for a, b in edges)
        for decision in decisions:
            observed = [b if a.key == decision else a for a, b in zip(group, changed, strict=True)]
            hits = len(differences(observed, direction))
            m = sum(s.key == decision for s in group)
            require(hits == m * (len(group)-m), "One-judgment control failed")
            summary["decision_keys"] += 1
            summary["one_decision"] += hits > 0
        summary["whole_group"] += bool(differences(changed, direction))
    return dict(**summary, sizes=[[k, n, count] for (k, n), count in sorted(frequencies.items())])


def chronology_peers(rows, direction, handed):
    """Compare a new observation with peers available by different dates."""
    count = Counter()
    outward = []
    for _, group in bins(rows, direction).items():
        for site in group:
            before = handed[site.key]
            others = [other for other in group if other.code != site.code]
            bins_here = {
                "within": [p for p in others if p.key == site.key],
                "earlier": [p for p in others if handed[p.key] < before],
                "same_day": [p for p in others if handed[p.key] == before and p.key != site.key],
                "later": [p for p in others if handed[p.key] > before],
            }
            counts = {name: len(items) for name, items in bins_here.items()}
            other_values = {name: sum(index(o, direction)[1] != index(site, direction)[1]
                                      for o in items) for name, items in bins_here.items()}
            for kind, amounts in (("seen", counts), ("warning", other_values)):
                for k, n in amounts.items():
                    count[kind+"_"+k] += int(n > 0)
                count[kind+"_earlier_or_within"] += int(amounts["earlier"] + amounts["within"] > 0)
                count[kind+"_later_only"] += int(amounts["later"] > 0 and amounts["later"] == sum(amounts.values()))
            outward.append(dict(code=site.code, direction=direction, **counts,
                                **{"conflict_"+k: v for k, v in other_values.items()}))
    return dict(count), sorted(outward, key=lambda s: s["code"])
