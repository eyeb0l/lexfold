"""Minimum deletions for the two simultaneous functional-dependency checks."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import replace
from itertools import product

from evidence import require
from grouping import DIRECTIONS, bins, differences, index


def conflicts(rows, mode):
    """Edges join *occurrences*, including repeated prints of the same pair."""
    links = set()
    for direction in DIRECTIONS:
        for group in bins(rows, direction, mode).values():
            for a, b in differences(group, direction, mode):
                require(a.code != b.code, "A row cannot disagree with itself")
                links.add(tuple(sorted((a.code, b.code))))
    return sorted(links)


def assignments(rows, mode):
    """Direct reconstruction by writing one value into each lookup slot."""
    slots = {direction: {} for direction in DIRECTIONS}
    for row in rows:
        for direction, rule in slots.items():
            key, value = index(row, direction, mode)
            if rule.setdefault(key, value) != value:
                return False
    return True


def disjoint(edges):
    """A greedy packing supplies a lower bound. Never assume the bound is sharp."""
    used, lower = set(), []
    for x, y in edges:
        if x not in used and y not in used:
            used.update((x, y))
            lower.append((x, y))
    return lower


def certify(rows, mode="full"):
    ids = {s.code for s in rows}
    require(len(rows) == len(ids), "Duplicate occurrence")
    edges = conflicts(rows, mode)
    witness = disjoint(edges)
    require(len(witness) <= 12, "Review enumeration size")
    # With exactly one removal per disjoint pair there is no spare
    # deletion. Every optimal candidate must be one of these choices if the
    # bound can be attained. Check the entire edge set before accepting it.
    options = []
    for choice in product(*witness):
        omitted = set(choice)
        if all(a in omitted or b in omitted for a, b in edges):
            require(assignments([s for s in rows if s.code not in omitted], mode),
                    "Edge cover left an inconsistent table")
            options.append(sorted(omitted))
    require(options, "Packing not sharp. A larger cover may be needed.")
    frequency = Counter(item for choice in options for item in choice)
    always = sorted(code for code, count in frequency.items() if count == len(options))
    optional = sorted(frequency.keys()-set(always))
    return dict(input=len(rows), edges=edges, witness=witness, tested=2**len(witness),
                remove=len(witness), maximum=len(rows)-len(witness),
                solutions=len(options), always=always, optional=optional, choices=sorted(options))


def challenge(sites, choices):
    rows = [s for s in sites if s.mark.complete]
    all_rows = certify(rows)
    editions = {s["key"]:len(s["html"]) for s in choices.values()}
    # Count every linked appeal as a new source, despite identical observed
    # pairs, to measure the effect of failing to group repeated decisions.
    copied = [replace(s, key=s.key+"x"+str(i+1))
              for s in rows for i in range(editions[s.key])]
    all_pages = certify(copied)
    folded = certify(rows, "fold_series")
    loose = certify([s for s in sites if s.r and s.mark.status != "bare report year"], "omit_division")
    why = defaultdict(list)
    for a, b in all_rows["edges"]:
        why[a].append(b)
        why[b].append(a)
    affected = {s.key for s in rows if s.code in why}
    outcome, pages = defaultdict(list), defaultdict(int)
    # Removing a judgment also removes all of its duplicate HTML editions.
    # A judgment absent from every conflict cannot alter the edge set.
    for key in sorted({s.key for s in rows}):
        if key in affected:
            result = certify([s for s in rows if s.key != key])
        else:
            result = all_rows
        outcome[result["remove"], result["solutions"]].append(key)
        single = result if editions[key] == 1 else all_rows
        pages[single["remove"], single["solutions"]] += editions[key]
    return dict(main=all_rows, spelling=folded, allow_missing=loose, count_each_url=all_pages,
                leave_one_url_out=[dict(remove=n, choices=c, pages=v)
                                   for (n,c),v in sorted(pages.items())],
                leave_one_judgment_out=[dict(remove=n, choices=c, omitted=keys)
                                        for (n, c), keys in sorted(outcome.items())])
