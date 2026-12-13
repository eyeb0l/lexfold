"""A two-period arithmetic comparison for CTA 2009 s 1179CA(1), Steps 2–3 only."""
from collections import Counter
from fractions import Fraction
from itertools import product

from documents import require


def compare(before, since, european_before, uk_before, uk_since):
    """Hold Step 1 fixed. Each argument is a non-negative whole number of units."""
    values = (before, since, european_before, uk_before, uk_since)
    require(all(type(n) is int and n >= 0 for n in values), "Invalid expenditure")
    require(max(european_before, uk_before) <= before and uk_since <= since, "Amount exceeds pool")
    total = before + since
    limit = Fraction(4 * total, 5)
    # Apply the deductions and then deduct any excess over the ceiling.
    ordinary = total - ((before - uk_before) + (since - uk_since))
    changed = total - ((before - european_before) + (since - uk_since))
    final = [n - max(0, n - limit) for n in (ordinary, changed)]
    # Independently compute the change by intersecting the interval with [0, limit].
    lo, hi = sorted((european_before, uk_before))
    surviving = min(hi - lo, max(0, limit - uk_since - lo))
    require(final[1] - final[0] == (surviving if european_before >= uk_before else -surviving),
            "Difference disagrees with interval calculation")
    return (ordinary, changed), tuple(final)


def results():
    counts = Counter()
    for before, since in product(range(10), repeat=2):
        for euro, uk in product(range(before + 1), repeat=2):
            for later in range(since + 1):
                (a, b), (x, y) = compare(before, since, euro, uk, later)
                case = ("same_input" if a == b else "masked" if x == y else
                        "unchanged_difference" if y - x == b - a else "partial")
                counts[case] += 1
    worked = []
    for euro, uk, later in ((90, 60, 60), (90, 75, 80), (90, 80, 90), (60, 90, 60)):
        steps = compare(100, 100, euro, uk, later)
        worked.append({"before": 100, "since": 100, "european_before": euro, "uk_before": uk,
                       "uk_since": later, "step_2": list(steps[0]), "step_3": list(map(str, steps[1]))})
    return {"worked": worked, "finite_check": dict(counts)}


if __name__ == "__main__":
    print(results())
