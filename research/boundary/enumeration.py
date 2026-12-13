"""A deliberately slow reference. Complete every unknown before judging A and B."""

import json
from collections import Counter
from hashlib import sha256
from itertools import product

ORDER = ("neither", "split", "both")
BLOCKS = ((1, 2), ((0, 1), (0, 1, 2)))


def labels(record):
    """The assertion for one label is shared by every occurrence in the file."""
    gaps = record.count("?")
    for values in product("YN", repeat=gaps):
        choices = iter(values)
        yield tuple((next(choices) if x == "?" else x) == "Y" for x in record)


def evaluate(last, earlier, record):
    mask = 0
    for h in labels(record):
        a = all(h[i] for i in last)
        b = any(all(h[i] for i in s) for s in (*earlier, last))
        if a and not b:
            raise ValueError("A implies B")
        mask |= 4 if a else 2 if b else 1
    return mask


def result_names(mask):
    return [name for i, name in enumerate(ORDER) if mask & (1 << i)]


def patterns(n):
    for row in product("YN?", repeat=n):
        yield "".join(row)


def interactive():
    rows = {}
    for key in patterns(3):
        mask = evaluate(*BLOCKS, key)
        # Expand each completed block into homogeneous years. Check both
        # ten-year runs and retain the single shared value for all middle years.
        expanded = 0
        for first, middle, end in labels(key):
            cells = (first,) + (middle,) * 9 + (end,)
            expanded |= 4 if all(cells[-10:]) else 2 if all(cells[:10]) else 1
        if mask != expanded:
            raise ValueError(f"Block comparison disagrees at {key}")
        rows[key] = result_names(mask)
    return {
        "periods": [
            {"label": "First year", "years": 1},
            {"label": "Middle nine years", "years": 9},
            {"label": "Final year", "years": 1},
        ],
        "choices": {"Y": "Yes throughout", "N": "No throughout", "?": "Unknown"},
        "outcomes": {"neither": "Neither reading", "split": "B only", "both": "Both A and B"},
        "initial": "Y?Y",
        "rows": rows,
    }


def subsets(items):
    # Deterministic order for a byte-for-byte comparison with Compare.lean.
    for keep in product((False, True), repeat=len(items)):
        yield tuple(i for i, selected in zip(items, keep) if selected)


def frames():
    for n in range(1, 8):
        for k in range(1, n + 1):
            spans = tuple(tuple(range(i, i + k)) for i in range(n - k + 1))
            yield "segments", n, spans[-1], spans[:-1]
    spans = tuple(s for s in subsets((0, 1, 2)) if s)
    for last in spans:
        for others in subsets(tuple(s for s in spans if s != last)):
            yield "families", 3, last, others
    yield "blocks", 3, *BLOCKS
    yield "duplicate", 3, (2, 1, 2), ((1, 0), (1, 0), (2, 1))
    yield "empty", 3, (), ((0, 1), (2,))
    yield "contained", 3, (0, 1), ((), (0, 1, 2))


def minimal_certificate(last, others, record):
    """Independent prediction from the characterisation, even with nested spans."""
    family = {frozenset(s) for s in (*others, last)}
    yes = {i for i, x in enumerate(record) if x == "Y"}
    no = {i for i, x in enumerate(record) if x == "N"}
    return (
        frozenset(yes) in family
        and not any(s < yes for s in family)
        and len(no) == 1
        and no <= set(last)
    )


def compare():
    rows, counts, masks = [], Counter(), Counter()
    minimal = forced = completions = instances = 0
    for group, n, last, others in frames():
        instances += 1
        key = ".".join(map(str, last))
        other_keys = "/".join(".".join(map(str, s)) for s in others)
        outcomes = {r: evaluate(last, others, r) for r in patterns(n)}
        for r, mask in outcomes.items():
            counts[group] += 1
            completions += 2 ** r.count("?")
            masks["+".join(result_names(mask))] += 1
            rows.append(f"{group},{key},{other_keys},{r},{mask}\n")
            if mask == 2:
                forced += 1
            # Removing one observation suffices to detect redundancy. Every
            # subrecord has a superset of the original file's completions.
            irredundant = mask == 2 and all(
                outcomes[r[:i] + "?" + r[i + 1 :]] != 2 for i, x in enumerate(r) if x != "?"
            )
            if irredundant != minimal_certificate(last, others, r):
                raise ValueError(f"Minimality mismatch at {rows[-1]}")
            minimal += irredundant
    transcript = "".join(rows)
    summary = {
        "frames": instances,
        "records": len(rows),
        "completed_histories": completions,
        "by_family": dict(counts),
        "answers": dict(sorted(masks.items())),
        "forced_split": forced,
        "minimal_split": minimal,
        "transcript_sha256": sha256(transcript.encode()).hexdigest(),
    }
    return summary, transcript


def formatted(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def uncertain_ranges():
    """Permit one permanent loss across unit ranks. Test all inclusive cut bounds."""
    totals = Counter()
    for n in range(10, 26):
        # c counts how many consecutive labels still held before the loss.
        # These ranks do not stand for dates or any particular calendar.
        split = []
        spans = [tuple(range(i, i + 10)) for i in range(n - 9)]
        for c in range(n + 1):
            record = "Y" * c + "N" * (n - c)
            split.append(evaluate(spans[-1], spans[:-1], record) == 2)
        for lo in range(n + 1):
            for hi in range(lo, n + 1):
                actual = split[lo : hi + 1]
                possible = 10 < n and 10 <= hi and lo < n
                certain = 10 <= lo and hi < n
                if (any(actual), all(actual)) != (possible, certain):
                    raise ValueError(f"Loss-range comparison failed for {n}, {lo}, {hi}")
                totals["ranges"] += 1
                totals["possible"] += possible
                totals["certain"] += certain
    return dict(totals)


def compressed_families():
    """Compare every possible deletion of earlier spans on the three-label grid."""
    totals = Counter()
    records = []
    for key in patterns(3):
        yes = {i for i, m in enumerate(key) if m == "Y"}
        no = {i for i, m in enumerate(key) if m == "N"}
        histories = [{i for i, active in enumerate(h) if active} for h in labels(key)]
        records.append((key, yes, no, histories))
    for group, _, last, others in frames():
        if group != "families":
            continue
        original = [set(s) for s in (last, *others)]
        for subset in subsets(original[1:]):
            retained = [original[0], *subset]
            totals["catalogue_pairs"] += 1
            for key, yes, no, histories in records:
                # Test the two catalogues on every possible version of this file.
                actual = all(
                    any(s <= h for s in original) == any(t <= h for t in retained)
                    for h in histories
                )
                criterion = all(
                    any(t <= (s | yes) for t in retained) for s in original if s.isdisjoint(no)
                )
                if actual != criterion:
                    raise ValueError(f"Compression mismatch at {original}, {retained}, {key}")
                if not subset and actual != (evaluate(last, others, key) & 2 == 0):
                    raise ValueError(f"Truncation mismatch at {original}, {key}")
                totals["comparisons"] += 1
                totals["safe"] += actual
                totals["unsafe"] += not actual
    return dict(totals)
