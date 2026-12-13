"""Recompute each cumulative cap from the raw rows. All inputs are whole pennies."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def cap(costs):
    return min(sum(u for _, u in costs), Fraction(4 * sum(w for w, _ in costs), 5))


def fifths(amount):
    scaled = 5 * amount
    require(scaled.denominator == 1, "Output off the fifth-penny scale")
    return int(scaled)


def calculate(costs, flags):
    """One old pair and one pair per subsequent period. End with a claim."""
    require(len(costs) >= 2 and len(flags) == len(costs) - 1, "Period count")
    require(all(type(c) is bool for c in flags) and flags[-1], "Claim flags")
    require(all(type(w) is type(u) is int and 0 <= u <= w for w, u in costs), "Cost pair")
    totals = [cap(costs[:i]) for i in range(1, len(costs)+1)]
    opening, end = totals[0], totals[-1]
    chosen = [i for i, flag in enumerate(flags, 1) if flag]
    amounts = [totals[i] for i in chosen]
    kept = amounts[0] - opening
    lapsed = amounts[0] - (opening if chosen[0] == 1 else 0)
    for earlier, later in zip(amounts, amounts[1:]):
        kept += later - earlier
        lapsed += later - earlier
    increments = [later - earlier for earlier, later in zip(totals, totals[1:])]
    adjacent = sum(increments[i-1] for i in chosen)
    skipped = [delta for delta, flag in zip(increments, flags, strict=True) if not flag]
    shortfall = sum(skipped)
    require(kept == end - opening and lapsed - kept == (0 if flags[0] else opening),
            "Cumulative claim comparison")
    require(kept - adjacent == shortfall and min(increments) >= 0 and
            ((shortfall == 0) == all(delta == 0 for delta in skipped)), "Skipped increases")
    result = [opening, end, kept, lapsed, adjacent, shortfall]
    if len(costs) == 3:
        later = cap(costs[1:])
        carry, restart = end - totals[1], later - totals[1]
        w, r = costs[0]
        first = r - Fraction(4*w, 5)
        second = sum(u - Fraction(4*n, 5) for n, u in costs[1:])
        gain = min(abs(first), abs(second)) if first*second < 0 else 0
        upper = max(r, Fraction(4*w, 5))
        require(carry - restart == opening + gain and kept - later == gain, "Pooling gain")
        require(opening <= carry - restart <= upper and
                ((carry - restart == upper) == (first*(first + second) <= 0)), "Endpoints")
        require(((carry > 0 and restart > 0) == (later > totals[1])), "Sign check")
        result.extend([totals[1], carry, restart, later])
    return tuple(map(fifths, result))


def worked():
    basis = json.loads((HERE / "../../model/cases.json").read_text(encoding="utf-8"))
    data = json.loads((HERE / "../results.json").read_text(encoding="utf-8"))
    require(data["units"] == basis["unit"] == "GBP", "Worked units")
    for row in basis["cases"]:
        costs = ((row["old_world"]*100, row["old_europe"]*100), (row["new_world"]*100, row["new_uk"]*100))
        result = calculate(costs, (True,))
        require(result[:3] == tuple(500 * n for n in
                [row["old_e"], row["revised"]["step1_only"], row["revised"]["both"]]),
                "Earlier result for " + row["id"])
        yield "earlier", costs, (True,)
    costs = tuple((100*w, 100*u) for w, u in (data["costs"][s] for s in
                  ["AP1_global_European", "AP2_global_UK", "AP3_global_UK"]))
    ref = data["calculations"]
    first = ref["AP2"]
    full, restart = (ref["AP3"][s] for s in ["with_AP1", "without_AP1"])
    for flag in [False, True]:
        flags = (flag, True)
        e, end, kept, lapsed, prev, missed, ap2, ap3, reset, subtotal = calculate(costs, flags)
        require((e, end, ap2, ap2 - e, ap3, reset, subtotal, kept, subtotal - e) ==
                tuple(500*n for n in [
                    ref["old_E"], full["capped"], first["capped"], first["base"],
                    full["claimed_AP2"], restart["claimed_AP2"], restart["capped"],
                    full["unclaimed_AP2_if_E_deducted"], restart["unclaimed_AP2_if_E_deducted"]]),
                "Third-period example")
        require(kept == 1600000*500 and prev == (kept if flag else 900000*500) and
                lapsed == (kept if flag else full["unclaimed_AP2"]*500) and
                missed == (0 if flag else 700000*500) and
                subtotal == restart["unclaimed_AP2"]*500, "Effect of omitting AP2")
        yield "extension", costs, flags


def histories():
    yield from worked()
    for n, worlds in [(2, range(5)), (3, range(5)), (3, [5]), (4, range(3)), (5, range(2))]:
        choices = [(w, u) for w in worlds for u in range(w+1)]
        for amounts in product(choices, repeat=n):
            for flags in product((False, True), repeat=n-2):
                yield f"{n}_periods", amounts, flags + (True,)
    for step in (1, 17, 64, 127):
        huge = 10**30
        amounts = [(huge + i, i*huge//127) for i in range(128)]
        yield "large", amounts, tuple(i % step == 0 or i == 127 for i in range(1, 128))


def report():
    requests, answers = [], []
    groups, signs = Counter(), Counter()
    for group, costs, flags in histories():
        output = calculate(costs, flags)
        groups[group] += 1
        if len(costs) == 3 and flags[0]:
            reset = output[8]
            signs["positive" if reset > 0 else "negative" if reset < 0 else "zero"] += 1
        inputs = [len(flags), *costs[0]]
        for pair, flag in zip(costs[1:], flags, strict=True):
            inputs.extend([*pair, int(flag)])
        requests.append(",".join(map(str, inputs)) + "\n")
        answers.append(",".join(map(str, output)) + "\n")
    require(len(requests) == len(set(requests)), "Repeated request")
    before, after = "".join(requests), "".join(answers)
    return dict(groups=dict(groups), rows=len(requests), restart_with_claim=dict(signs),
                requests_sha256=sha256(before.encode()).hexdigest(),
                trace_sha256=sha256(after.encode()).hexdigest()), before, after
