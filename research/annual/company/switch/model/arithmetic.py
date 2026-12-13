"""Replay the deductions in rational pence and test the algebra independently."""
from __future__ import annotations

from collections import Counter
from dataclasses import astuple, dataclass, replace
from datetime import date, timedelta
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CUTOFF = date(2025, 11, 26)
PREVIOUS = CUTOFF - timedelta(days=1)
LIMIT = Fraction(80, 100)
RATE = Fraction(34, 100)


def require(condition, message):
    if not condition:
        raise ValueError(message)


@dataclass(frozen=True)
class Costs:
    old_world: int
    old_europe: int
    old_uk: int | None
    new_world: int
    new_uk: int

    def __post_init__(self):
        for value in (self.old_world, self.old_europe, self.new_world, self.new_uk):
            require(type(value) is int and value >= 0, "Expected non-negative whole pence")
        require(self.old_europe <= self.old_world and self.new_uk <= self.new_world,
                "Expenditure exceeds its worldwide total")
        require(self.old_uk is None or
                (type(self.old_uk) is int and 0 <= self.old_uk <= self.old_world), "Invalid old UK amount")


def deduct_excess(world, remaining):
    excess = remaining - LIMIT * world
    return remaining - excess if excess > 0 else Fraction(remaining)


def calculate(x, start):
    """Apply Steps 1–4 by deducting the excluded amounts and then any excess."""
    old = x.old_europe if start >= CUTOFF else x.old_uk
    require(old is not None, "Original Step 2 requires the old UK amount")
    e = deduct_excess(x.old_world, x.old_europe)
    world = x.old_world + x.new_world
    excluded = (x.old_world - old) + (x.new_world - x.new_uk)
    pooled = deduct_excess(world, world - excluded)
    current = deduct_excess(x.new_world, x.new_uk)
    return e, current, pooled, current - e, pooled - e


def project(base):
    return None if base < 0 else RATE * base


def whole(value):
    require(value.denominator == 1, "Inexact scaling")
    return int(value)


def unique(items):
    require(len(dict(items)) == len(items), "Duplicate key")
    return dict(items)


def worked():
    data = json.loads((HERE / "cases.json").read_text(encoding="utf-8"), object_pairs_hook=unique)
    require(set(data) == {"unit", "cases"} and data["unit"] == "GBP", "Case units")
    fixtures = {}
    for row in data["cases"]:
        label = row["id"]
        x = Costs(*(row[key] for key in Costs.__annotations__))
        require((x.old_uk is None) == (label == "company-b"), "Unknown old UK amount")
        expected = dict(id=label, **vars(x), original=None)
        for name, day in (("revised", CUTOFF), ("original", PREVIOUS)):
            if day == PREVIOUS and x.old_uk is None:
                continue
            e, c, p, only4, both = calculate(x, day)
            expected.update(old_e=whole(e), current_only=whole(c), step4_only=whole(only4))
            expected[name] = dict(step1_only=whole(p), both=whole(both), difference=whole(both - c),
                                  projected=None if both < 0 else whole(project(both)))
        require(json.dumps(expected, sort_keys=True) == json.dumps(row, sort_keys=True),
                "Changed amounts for " + label)
        require(label not in fixtures, "Duplicate case")
        fixtures[label] = Costs(*(v * 100 if v is not None else None for v in astuple(x)))
    require(list(fixtures) == ["reversal", "common-input", "hidden", "larger-uk", "negative", "company-b"],
            "Case inventory")
    return fixtures


def histories():
    """The tiny grid includes zero totals. Only the named histories represent examples."""
    for w, n in product(range(6), repeat=2):
        for e, u, v in product(range(w + 1), range(w + 1), range(n + 1)):
            yield "small", Costs(w, e, u, n, v)
    # Move each of the five inputs one penny either side of simultaneous equality.
    for offsets in product((-1, 0, 1), repeat=5):
        centre = (50000000, 40000000, 40000000, 30000000, 24000000)
        yield "near", Costs(*(v + d for v, d in zip(centre, offsets)))
    for x in worked().values():
        if x.old_uk is None:
            # Sensitivity probes only. None of these is attributed to Company B.
            for u in (0, 20000000, 80000000, 90000000, 100000000):
                yield "unknown", replace(x, old_uk=u)
        else:
            yield "example", x
    large = 10**24
    yield "large", Costs(5*large, 4*large+1, 4*large-1, 5*large, 4*large-1)


def check(x, original, revised):
    """Compare the direct deductions with the claims, including equality cases."""
    e, c, _, _, new = revised
    a = x.old_europe - LIMIT * x.old_world
    b = x.new_uk - LIMIT * x.new_world
    expected = min(abs(a), abs(b)) if a * b < 0 else 0
    require(new - c == expected, "Crossing law")
    require(c <= new <= max(x.new_uk, LIMIT * x.new_world) <= x.new_world, "Revised bounds")
    ceiling = LIMIT * (x.old_world + x.new_world)
    lower, upper = sorted([x.old_europe, x.old_uk])
    change = min(upper - lower, max(0, ceiling - lower - x.new_uk))
    require(new - original[-1] == (change if x.old_europe >= x.old_uk else -change),
            "Change of measure")
    for q, (prior, current, pooled, only4, both) in ((x.old_uk, original), (x.old_europe, revised)):
        require((prior, current, only4) == (e, c, c - e), "Version changed an unaffected quantity")
        require(both - c == min(q - e + (x.new_uk - c), ceiling - e - c), "Two limits")
        require((both < c) == (q + x.new_uk - c < e) and (both < 0) == (q + x.new_uk < e),
                "Loss thresholds")
        distinct = len({current, pooled, only4, both}) == 4
        require(distinct == (e > 0 and pooled > current and both != current), "Identification")


def wire(start, x, amounts):
    request = ",".join(map(str, (start.toordinal(), *astuple(x))))
    fifths = [str(whole(v * 5)) for v in amounts]
    projected = ["-" if v < 0 else str(whole(project(v) * 250)) for v in amounts[1:]]
    return request, ",".join(fifths + projected)


def report():
    groups = Counter()
    inputs, answers = [], []
    for group, x in histories():
        groups[group] += 1
        first, second = calculate(x, PREVIOUS), calculate(x, CUTOFF)
        check(x, first, second)
        for day, result in ((PREVIOUS, first), (CUTOFF, second)):
            request, answer = wire(day, x, result)
            inputs.append(request + "\n")
            answers.append(answer + "\n")
    require(len(inputs) == len(set(inputs)), "Repeated probe")
    requests, trace = "".join(inputs), "".join(answers)
    summary = dict(opt_in_starts=[PREVIOUS.isoformat(), CUTOFF.isoformat()], histories=dict(groups),
                   rows=len(inputs), requests_sha256=sha256(requests.encode()).hexdigest(),
                   trace_sha256=sha256(trace.encode()).hexdigest())
    return summary, requests, trace
