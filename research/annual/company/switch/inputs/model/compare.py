"""Group complete histories by their visible totals, independently of the interval proofs."""
from collections import defaultdict
from dataclasses import astuple
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "model"))
try:
    from arithmetic import Costs, CUTOFF, PREVIOUS, calculate, require, unique, whole
finally:
    sys.path.pop(0)

LARGE_UNIT = 10000000  # £100,000 in pence
VIEWS = list(product((False, True), repeat=3))


class Row(NamedTuple):
    x: Costs
    e: int
    original: int
    revised: int

    @property
    def mixed(self):
        return self.x.old_europe + self.x.new_uk


def evaluate(x):
    """Reuse the exact rational deductions from the earlier comparison."""
    require(x.old_uk is not None, "Need both geographical measures for a full history")
    early, late = calculate(x, PREVIOUS), calculate(x, CUTOFF)
    return Row(x, whole(5 * late[0]), whole(5 * early[-1]), whole(5 * late[-1]))


def key(row, view):
    """Take only the four selected numbers and whichever extras are granted."""
    r, v, nested = view
    x = row.x
    require(not nested or x.old_uk <= x.old_europe, "Old UK exceeds old European amount")
    return (x.new_world, x.new_world + x.old_world, x.old_uk + x.new_uk, row.e,
            x.old_europe if r else None, x.new_uk if v else None)


def worked():
    data = json.loads((HERE / "cases.json").read_text(encoding="utf-8"), object_pairs_hook=unique)
    require(set(data) == {"unit", "old_world", "new_world", "cases"} and
            data["unit"] == "GBP" and data["old_world"] == data["new_world"] == 1000000,
            "Case totals and units")
    result = {}
    for case in data["cases"]:
        name = case["id"]
        require(set(case) == {"id", "old_europe", "old_uk", "new_uk", "old_e", "original", "revised"} and
                all(type(v) is int for k, v in case.items() if k != "id"), "Invalid case")
        x = Costs(data["old_world"]*100, case["old_europe"]*100, case["old_uk"]*100,
                  data["new_world"]*100, case["new_uk"]*100)
        row = evaluate(x)
        require(row[1:] == tuple(case[k] * 500 for k in ("old_e", "original", "revised")), name)
        require(name not in result, "Repeated case")
        result[name] = row
    require(list(result) == ["at-limit", "more-europe", "shifted-uk", "cap-met", "cap-exceeded",
                             "below-limit", "old-answer", "larger-uk"], "Case inventory")
    return result


def histories(totals, unit):
    for w, n in product(totals, repeat=2):
        for r, u, v in product(range(w + 1), range(w + 1), range(n + 1)):
            yield evaluate(Costs(w*unit, r*unit, u*unit, n*unit, v*unit))


def group(rows, view):
    by_totals = defaultdict(list)
    for row in rows:
        if view[2] and row.x.old_uk > row.x.old_europe:
            continue
        by_totals[key(row, view)].append(row)
    return by_totals


def inspect(rows, unit):
    """Calculate minima and maxima by enumeration. Then try to falsify the other claims."""
    ref = rows[0]
    cap = 4 * (ref.x.old_world + ref.x.new_world)
    require({row.original for row in rows} == {ref.original}, "UK-only answer changed")
    sums = {row.mixed for row in rows}
    low, high = min(sums), max(sums)
    require(sums == set(range(low, high + 1, unit)), "Missing intermediate sum")
    outcomes = {row.revised for row in rows}
    lower, upper = min(outcomes), max(outcomes)
    require((len(outcomes) == 1) == (low == high or cap <= 5 * low), "Identification")
    require(upper - lower == min(5 * (high-low), max(0, cap - 5*low)), "Range width")
    require((ref.original in outcomes) == (lower <= ref.original <= upper), "Old answer")
    # Work in fifths of a penny. Restore E before testing divisibility.
    start = lower + (-(lower + ref.e)) % (5 * unit)
    feasible = set(range(start, upper + 1, 5 * unit))
    if lower <= cap - ref.e <= upper:
        feasible.add(cap - ref.e)
    require(feasible == outcomes, "Attainable amounts")
    return low, high, lower, upper


def report():
    requests, answers = [], []
    summary = {}
    examples = worked()
    for name, totals, unit in (("pence", range(7), 1), ("scaled", [10], LARGE_UNIT)):
        histories_ = list(histories(totals, unit))
        if name == "scaled":
            require(set(examples.values()) <= set(histories_), "Examples missing from larger grid")
        groups = varying = shared = 0
        for view in VIEWS:
            for rows in group(histories_, view).values():
                lo, hi, lower, upper = inspect(rows, unit)
                groups += 1
                varying += lower != upper
                shared += lower <= rows[0].original <= upper
                # Test the formula from both ends when the hidden sum can vary.
                first = min(rows, key=lambda row: row.mixed)
                last = max(rows, key=lambda row: row.mixed)
                for row in ([first, last] if lo != hi else [first]):
                    requests.append(",".join(map(str, (*map(int, view), *astuple(row.x)))) + "\n")
                    answers.append(",".join(map(str, (*row[1:], lo, hi, lower, upper))) + "\n")
        summary[name] = dict(histories=len(histories_), groups=groups, differing_bases=varying,
                             old_answer_possible=shared)
    require(len(requests) == len(set(requests)), "Duplicate trace")
    inputs, outputs = "".join(requests), "".join(answers)
    summary.update(rows=len(requests), requests_sha256=sha256(inputs.encode()).hexdigest(),
                   trace_sha256=sha256(outputs.encode()).hexdigest())
    return summary, inputs, outputs
