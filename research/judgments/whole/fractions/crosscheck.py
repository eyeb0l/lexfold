"""Enumerate choices on synthetic lists. No study readings enter these checks."""
from __future__ import annotations

from fractions import Fraction
from itertools import product


def require(ok, message):
    if not ok:
        raise ValueError(message)


def choices(digits):
    """Each position contributes (narrow hits, wide hits, positives) or nothing."""
    for included in product(*[((False,), (True,), (False, True))[d // 3] for d in digits]):
        kept = [d % 3 for d, yes in zip(digits, included, strict=True) if yes]
        yield kept.count(2), len(kept) - kept.count(0), len(kept)


def report(points):
    """Recover the four cells from an enumerated set of (hits, misses) pairs."""
    hits, misses = zip(*points, strict=True)
    h, m = min(hits), min(misses)
    u, v = max(hits) - h, max(misses) - m
    require(points == set(product(range(h, h + u + 1), range(m, m + v + 1))),
            "A count inside the rectangle cannot be reached")
    counts = f"{h},{m},{u},{v}"
    shares = {(a, a + b) for a, b in points if a + b}
    if not shares:
        return counts + " -", None
    low = (h, h + m + v) if h + m + v else (u, u)
    high = (h + u, h + u + m) if h + u + m else (0, v)
    actual = [Fraction(a, n) for a, n in shares]
    limits = min(actual), max(actual)
    require(low in shares and high in shares, "An endpoint is unattainable")
    require((Fraction(*low), Fraction(*high)) == limits, "An endpoint is not sharp")
    return f"{counts} {low[0]}/{low[1]} {high[0]}/{high[1]}", limits


def trial(digits):
    """Use the same choices for each search and calculate the gain by subtraction."""
    outcomes = list(choices(digits))
    narrow, first = report({(a, n - a) for a, b, n in outcomes})
    wide, second = report({(b, n - b) for a, b, n in outcomes})
    gain, extra = report({(b - a, n - (b - a)) for a, b, n in outcomes})
    if 5 in digits and 6 in digits:  # a definite hit for both and an unresolved miss for both
        require(second[0] - first[1] < extra[0] <= extra[1] < second[1] - first[0],
                "Subtracting the marginal endpoints should give strict outer bounds")
    tag = "".join(map(str, digits))
    return " | ".join((tag, narrow, wide, gain)), len(outcomes)


def reference():
    lines, assignments = [], 0
    for size in range(5):
        for digits in product(range(9), repeat=size):
            row, count = trial(digits)
            lines.append(row)
            assignments += count
    return "\n".join(lines) + "\n", len(lines), assignments
