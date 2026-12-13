"""Recompute the FOI distribution study from the archived quarterly counts."""

from argparse import ArgumentParser
import csv
from fractions import Fraction
from io import StringIO
import json
from pathlib import Path
import sys
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from analyse import panel_csv
    from capture import DATA, QUARTERS, require
    from observations import ARCHIVE, extract, read_file
finally:
    sys.path.pop(0)

TARGET = ("Q3 2024", "Q3 2025")
TIMING = ("met", "extended", "late")
OUTCOMES = ("full", "partial", "withheld", "advice", "absent", "pending")


def load():
    item = json.loads((DATA / "manifest.json").read_text())["quarterly"]["Q2 2026"]["data"]
    require(item["raw_sha256"] == item["sha256"], "Expected the complete final CSV")
    source = extract(read_file(item), QUARTERS)
    panel = {q: {k: z for k, (_, z) in rows.items()} for q, rows in source.items()}
    names = set(panel[QUARTERS[0]])
    require(
        len(names) == 39 and ARCHIVE in names and all(set(r) == names for r in panel.values()),
        "Unmatched body or quarter",
    )
    require(
        panel_csv(panel).encode() == (HERE.parent / "panel.csv").read_bytes(),
        "Quarterly panel disagrees with the archived CSV",
    )
    return panel


class Band(NamedTuple):
    n: int
    lo: int
    hi: int


def band(z, mode, closed=False):
    selected = {"broad": z.full + z.partial, "full": z.full}[mode]
    outside = min(z.late, z.processed - z.met) if closed else z.late
    return Band(z.processed + z.pending, max(0, selected - outside), min(selected, z.timely))


def endpoint(z, mode, end):
    if end == "closed_lo":
        return band(z, mode, closed=True).lo
    return getattr(band(z, mode), end)


def fill(slots, capacities):
    for capacity in capacities:
        take = min(slots, capacity)
        yield take
        slots -= take
    require(slots == 0, "Insufficient capacity")


def table(z, end):
    """One 3 by 6 table attaining BOTH lower or BOTH upper overlap counts."""
    broad, full = (endpoint(z, mode, end) for mode in ("broad", "full"))
    outcomes = tuple(getattr(z, key) for key in OUTCOMES)
    timely = (full, broad - full, *fill(z.timely - broad, outcomes[2:]))
    met = tuple(fill(z.met, timely))
    extended = tuple(t - m for t, m in zip(timely, met, strict=True))
    late = tuple(n - t for n, t in zip(outcomes, timely, strict=True))
    cells = met + extended + late
    check_table(z, end, cells)
    return cells


def check_table(z, end, cells):
    require(len(cells) == 18 and min(cells) >= 0, "Bad table size or negative count")
    require(end == "lo" or cells[5] == 0, "Unexpected pending case in deadline met")
    require(
        [sum(cells[i:i + 6]) for i in (0, 6, 12)] == [z.met, z.extended, z.late]
        and [sum(cells[i::6]) for i in range(6)] == [getattr(z, key) for key in OUTCOMES],
        "Changed row or column margin",
    )
    full = cells[0] + cells[6]
    broad = full + cells[1] + cells[7]
    require(
        (full, broad) == tuple(endpoint(z, mode, end) for mode in ("full", "broad")),
        "Wrong joint endpoint",
    )


def best_fall(a, b, early_n, late_n):
    """Maximise the contribution to the aggregate, given a strict local fall."""
    best = None
    for x in range(a.lo, a.hi + 1):
        # A tie is insufficient. Integer counts require a.n * y <= b.n * x - 1.
        y = min(b.hi, (x * b.n - 1) // a.n)
        if y >= b.lo:
            option = (early_n * y - late_n * x, x, y)
            if best is None or option > best:
                best = option
    return best


def frontier(pairs):
    """Sharp upper changes with a lower limit on the number of falling bodies."""
    early_n = sum(a.n for a, b in pairs.values())
    late_n = sum(b.n for a, b in pairs.values())
    best, costs = 0, []
    for name, (a, b) in pairs.items():
        free = early_n * b.hi - late_n * a.lo
        best += free
        choice = best_fall(a, b, early_n, late_n)
        if choice is not None:
            score, x, y = choice
            costs.append((free - score, name, x, y))
    costs.sort()
    scores = [best]
    for cost, *_ in costs:
        scores.append(scores[-1] - cost)
    return [Fraction(s, early_n * late_n) for s in scores], costs


def changes(pairs, lower):
    """All lower changes use early highs and late lows. Reverse for upper."""
    early_n = sum(a.n for a, b in pairs.values())
    late_n = sum(b.n for a, b in pairs.values())
    early, late = 0, 0
    fixed_early = fixed_late = equal = Fraction()
    falls = large = 0
    for a, b in pairs.values():
        x, y = (a.hi, b.lo) if lower else (a.lo, b.hi)
        early += x
        late += y
        delta = Fraction(y, b.n) - Fraction(x, a.n)
        falls += delta < 0
        large += delta <= Fraction(-1, 20)
        fixed_early += a.n * delta
        fixed_late += b.n * delta
        equal += delta
    return dict(
        actual=Fraction(late, late_n) - Fraction(early, early_n),
        fixed_early=fixed_early / early_n,
        fixed_late=fixed_late / late_n,
        equal=equal / len(pairs),
        falls=falls,
        falls_ge_5pp=large,
    )


def compare(pairs):
    low, high = (changes(pairs, lower) for lower in (True, False))
    scores, costs = frontier(pairs)
    require(
        scores[0] == high["actual"] and len(costs) == low["falls"]
        and sum(cost == 0 for cost, *_ in costs) == high["falls"],
        "Inconsistent constraints on falling bodies",
    )
    weights = ("actual", "fixed_early", "fixed_late", "equal")
    result = {key: [low[key], high[key]] for key in weights}
    for key in ("falls", "falls_ge_5pp"):
        result[key] = [high[key], low[key]]
    cap = max((i for i, score in enumerate(scores) if score > 0), default=None)
    result["max_falls_if_rise"] = cap
    result["best_change_at_cap"] = scores[cap] if cap is not None else None
    result["best_change_one_more"] = (
        scores[cap + 1] if cap is not None and cap < len(costs) else None
    )
    if ARCHIVE in pairs:
        switches = []
        for omit in pairs:
            others = {k: p for k, p in pairs.items() if k != omit}
            if (changes(others, True)["actual"] > 0) != (low["actual"] > 0):
                switches.append(omit)
        result["omissions_changing_guaranteed_rise"] = sorted(switches)
    return result, costs


def example(panel, low, swap):
    """Read one common assignment on both measures directly from its tables."""
    early, late = (panel[q] for q in TARGET)
    rows = {}
    for k in early:
        a, b = (low, "hi") if swap and k == ARCHIVE else ("hi", low)
        rows[k] = table(early[k], a), table(late[k], b)
    result = {}
    both = set(rows)
    for mode, width in (("broad", 2), ("full", 1)):

        def selected(t):
            return sum(t[:width]) + sum(t[6:6 + width])

        counts = [sum(map(selected, ts)) for ts in zip(*rows.values(), strict=True)]
        changes_by_body = {
            k: Fraction(selected(y), sum(y)) - Fraction(selected(x), sum(x))
            for k, (x, y) in rows.items()
        }
        fell = {k for k, d in changes_by_body.items() if d < 0}
        both &= fell
        result[mode] = dict(
            counts=counts,
            falls=len(fell),
            falls_ge_5pp=sum(d <= Fraction(-1, 20) for d in changes_by_body.values()),
        )
    result["both_fell"] = len(both)
    return result


def spreadsheet(header, rows):
    out = StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return out.getvalue().encode()


def outputs(panel):
    results, choices = [], []
    for start, end in zip(QUARTERS, QUARTERS[4:]):
        entry = dict(start=start, end=end)
        for mode in ("broad", "full"):
            pairs = {
                k: (band(panel[start][k], mode), band(panel[end][k], mode))
                for k in sorted(panel[start])
            }
            entry[mode] = {}
            others = {k: p for k, p in pairs.items() if k != ARCHIVE}
            for scope, group in (("all", pairs), ("others", others)):
                entry[mode][scope], costs = compare(group)
                if (start, end) == TARGET:
                    for rank, (cost, name, x, y) in enumerate(costs, 1):
                        choices.append((mode, scope, rank, name, x, y, cost))
        if (start, end) == TARGET:
            entry["examples"] = {
                low: {
                    "minimum": example(panel, low, False),
                    "swap_archive": example(panel, low, True),
                }
                for low in ("lo", "closed_lo")
            }
        results.append(entry)
    tables = (
        (q, name, side, *table(z, side))
        for q in QUARTERS
        for name, z in sorted(panel[q].items())
        for side in (("lo", "hi", "closed_lo") if q in TARGET else ("lo", "hi"))
    )
    return {
        "results.json": (json.dumps(results, indent=2, default=str) + "\n").encode(),
        "witness.csv": spreadsheet(
            ["quarter", "body", "endpoint", *(f"{t}_{o}" for t in TIMING for o in OUTCOMES)],
            tables,
        ),
        "choices.csv": spreadsheet(
            ["outcome", "group", "rank", "body", "early", "late", "loss_numerator"],
            choices,
        ),
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="Replace the three local outputs")
    args = parser.parse_args()
    for name, content in outputs(load()).items():
        path = HERE / name
        if args.record:
            path.write_bytes(content)
        require(path.read_bytes() == content, f"Recalculation differs for {name}")
    print("Checked 1,014 endpoint tables and 8 year-on-year pairs for both outcomes and groups")


if __name__ == "__main__":
    main()
