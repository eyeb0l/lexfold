"""Incidence model for the English examples. Membership and procedure are separate inputs."""
from collections import Counter
from itertools import combinations_with_replacement
from math import comb


def assess(rows):
    """One mapping per flat, from each qualifying holder to admission in that capacity.

    An empty mapping means that the flat has no qualifying tenant, not that the
    evidence is missing. Use different completions for genuinely unknown facts.
    """
    if not isinstance(rows, (list, tuple)) or not rows:
        raise ValueError("Supply at least one flat")
    qualifying = represented = additional = partial = 0
    names = Counter()
    for row in rows:
        if not isinstance(row, dict) or any(
            not isinstance(name, str) or not name.strip() or name != name.strip()
            or type(joined) is not bool for name, joined in row.items()
        ):
            raise ValueError("Use a mapping from distinct holder identifiers to booleans")
        if not row:
            continue
        qualifying += 1
        admitted = {p for p in row if row[p]}
        names.update(admitted)
        if admitted:
            additional += len(admitted) - 1
            if admitted == row.keys():
                represented += 1
            else:
                partial += 1
    flats = len(rows)
    repeats = sum(k - 1 for k in names.values())
    if len(names) + repeats - additional - partial != represented:
        raise ValueError("Check incidence totals")
    return dict(flats=flats, qualifying=qualifying, represented=represented,
                people=len(names), repeats=repeats, additional=additional, partial=partial,
                premises=qualifying >= max(2, (2 * flats + 2) // 3),
                membership=represented == 2 if qualifying == 2 else represented >= (flats + 1) // 2,
                enough=represented >= max(2, (flats + 1) // 2))


def invitation(*, member, agreed, days):
    """Fixed entitlement facts at the invitation stage and whole days before claim.

    None represents a known omission. A day is measured from effective giving,
    never from dispatch. Do not infer service or a remedy from these fields.
    """
    if type(member) is not bool or type(agreed) is not bool:
        raise TypeError("Membership and agreement are separate yes or no facts")
    if days is not None and (type(days) is not int or days < 0):
        raise ValueError("Use whole days before the claim, or None for an omission")
    if member:
        return "member"
    if agreed:
        return "agreed"
    if days is None:
        return "omitted"
    return "in time" if days >= 14 else "late"


def default_interval(days):
    """Only the elapsed time in s 107(2)(b), assuming an outstanding default."""
    if type(days) is not int or days < 0:
        raise ValueError("Use whole days since giving the default notice")
    return days > 14


def grid():
    # Three people, each absent, holding without membership or holding with it.
    # The least significant ternary digit identifies A. Keep the people labelled.
    profiles = []
    for i in range(27):
        row = {}
        for person in "ABC":
            i, state = divmod(i, 3)
            if state:
                row[person] = state == 2
        profiles.append(row)
    for n in range(1, 5):
        for keys in combinations_with_replacement(range(len(profiles)), n):
            yield keys, [profiles[i] for i in keys]


def compare(counts):
    totals, trace = Counter(), []
    for codes, rows in grid():
        result = assess(rows)
        f, q, m = (result[k] for k in ("flats", "qualifying", "represented"))
        independent = counts(f, q, m)
        if not independent.items() <= result.items():
            raise ValueError(f"Original numerical model disagrees at {codes}")
        if result["premises"]:
            totals["eligible"] += 1
            minimum = max(2, (f + 1) // 2)
            if result["membership"] != result["enough"] or result["membership"] != (m >= minimum):
                raise ValueError(f"Recheck qualifying units at {codes}")
            if m < minimum <= result["people"]:
                totals["false_pass_by_people"] += 1
            if result["people"] < minimum <= m:
                totals["false_fail_by_people"] += 1
            if m < minimum <= m + result["partial"]:
                totals["false_pass_by_partial"] += 1
            if result["people"] == m and result["repeats"]:
                totals["offsetting_errors"] += 1
        fields = (q, m, result["people"], result["repeats"], result["additional"],
                  result["partial"], result["premises"], result["membership"], result["enough"])
        trace.append(",".join(map(str, codes)) + "|" + "|".join(map(str, fields)).lower())
    totals["blocks"] = len(trace)
    if len(trace) != comb(27 + 4, 4) - 1:
        raise ValueError("Incomplete grid")
    return dict(totals), "\n".join(trace) + "\n"
