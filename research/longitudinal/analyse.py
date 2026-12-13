"""Exact-count follow-up on Cabinet Office FOI returns, Q3 2023 to Q2 2026."""

from __future__ import annotations

from fractions import Fraction
import csv
from io import StringIO
import json
from dataclasses import replace

from capture import HERE, QUARTERS, require
from observations import ARCHIVE, NEW, reconstruct, total


def percent(fraction):
    """All sign and overlap decisions use fractions. Round only for JSON display."""
    return round(float(100 * fraction), 6)


def bounds(z, broad):
    """Limits on timely cases with selected outcomes, in counts.

    The first lower bound allows all late cases to have the selected outcome.
    If the entire first timeliness column must have finished, the number of
    processed cases *outside* it supplies another limit on missed matches.
    """
    selected = z.full + z.partial if broad else z.full
    lower = max(0, selected - z.late)
    restricted = max(lower, selected - (z.processed - z.met))
    upper = min(z.timely, selected)
    require(0 <= lower <= restricted <= upper <= z.eligible, "Infeasible margins")
    return lower, restricted, upper


def interval(rows, all_counts, broad):
    lo, closed, hi = (
        sum(a) for a in zip(*(bounds(z, broad) for z in rows), strict=True)
    )
    n = all_counts.eligible
    result = {"lo": lo, "closed_lo": closed, "hi": hi}
    result.update({k + "_pct": percent(Fraction(v, n)) for k, v in result.items()})
    pooled = bounds(all_counts, broad)
    require(
        pooled[0] <= lo and pooled[1] <= closed and pooled[2] >= hi,
        "Pooling cannot tighten the range",
    )
    result.update(pooled_lo=pooled[0], pooled_hi=pooled[2])
    return result


def summary(rows):
    rows = list(rows)
    a = total(rows)
    pending_floor = sum(max(0, r.pending - r.late) for r in rows)
    return dict(
        observations=len(rows),
        received=a.received,
        held=a.held,
        eligible=a.eligible,
        met=a.met,
        extensions=a.extended,
        late=a.late,
        timely=a.timely,
        timely_pct=percent(a.rate),
        processed=a.processed,
        pending=a.pending,
        pending_timely_min=pending_floor,
        full_count=a.full,
        partial_count=a.partial,
        broad=interval(rows, a, True),
        full=interval(rows, a, False),
    )


def change_interval(start, end, mode):
    def share(group, idx):
        return Fraction(group[mode][idx], group["eligible"])

    lower = share(end, "lo") - share(start, "hi")
    upper = share(end, "hi") - share(start, "lo")
    constrained_lower = share(end, "closed_lo") - share(start, "hi")
    constrained_upper = share(end, "hi") - share(start, "closed_lo")
    return dict(
        lo_pp=percent(lower),
        hi_pp=percent(upper),
        closed_lo_pp=percent(constrained_lower),
        closed_hi_pp=percent(constrained_upper),
        direction="up" if lower > 0 else "down" if upper < 0 else "undetermined",
    )


def compare(old, new, keys, pooled):
    start = total(old[k] for k in keys)
    end = total(new[k] for k in keys)
    delta = end.rate - start.rate
    shifts = {k: new[k].rate - old[k].rate for k in keys}

    def fixed(weights):
        return sum(weights[k] * shifts[k] for k in keys) / sum(weights[k] for k in keys)

    def without(counts, x):
        return Fraction(counts.timely - x.timely, counts.eligible - x.eligible)

    reversed_by = []
    flat_by = []
    for omit in keys:
        change = without(end, new[omit]) - without(start, old[omit])
        if delta * change < 0:
            reversed_by.append({"body": omit, "change_pp": percent(change)})
        elif change == 0:
            flat_by.append(omit)
    return dict(
        n=len(keys),
        change_pp=percent(delta),
        observed_direction="up" if delta > 0 else "down" if delta < 0 else "flat",
        first_weights_pp=percent(fixed({k: old[k].eligible for k in keys})),
        last_weights_pp=percent(fixed({k: new[k].eligible for k in keys})),
        pooled_weights_pp=percent(fixed(pooled)),
        equal_weights_pp=percent(sum(shifts.values()) / len(keys)),
        deadline_only_pp=percent(
            Fraction(end.met, end.eligible) - Fraction(start.met, start.eligible)
        ),
        all_received_pp=percent(
            Fraction(end.timely, end.received) - Fraction(start.timely, start.received)
        ),
        rose=sum(v > 0 for v in shifts.values()),
        fell=sum(v < 0 for v in shifts.values()),
        level=sum(v == 0 for v in shifts.values()),
        reversed_by=reversed_by,
        flat_by=flat_by,
    )


def annual_comparison(panel, annual):
    result = {}
    for y, observations in annual.items():
        # The annual 2024 section contains two extra zero-filled rows.
        active = [z for z in observations if z.eligible]
        require(
            len(active) == 39
            and all(z.received == 0 for z in observations if not z.eligible),
            f"Review annual reporting bodies in {y}",
        )
        quarterlies = [
            r for q, quarter in panel.items() if q.endswith(y) for r in quarter.values()
        ]
        by_body = {
            k: [q[k] for period, q in panel.items() if period.endswith(y)]
            for k in sorted(panel[QUARTERS[0]])
        }
        lost = {}
        for k, records in by_body.items():
            gap = (
                sum(bounds(r, True)[0] for r in records)
                - bounds(total(records), True)[0]
            )
            if gap:
                lost[k] = gap
        folded = summary(total(records) for records in by_body.values())
        kept = summary(quarterlies)
        for key in ("broad", "full"):
            require(
                kept[key]["lo"] >= folded[key]["lo"]
                and kept[key]["hi"] <= folded[key]["hi"],
                "Check the loss of timing detail",
            )
        result[y] = dict(
            annual=summary(active),
            quarterly_sum=kept,
            quarterly_by_body=folded,
            broad_lower_loss_by_body=lost,
            zero_rows=len(observations) - len(active),
        )
    return result


def alternate_snapshot(panel, changes):
    """Substitute the lone conflicting table to see what depends on its choice."""
    require(len(changes) == 1, "Reassess revised cells")
    row = changes[0]
    fields = row["changes"]
    require(
        set(fields)
        == {
            "Permitted extension to 20-day deadline",
            "Late response (i.e. 20-day deadline missed)",
        },
        "Reassess field changes",
    )
    q, k = row["period"], row["body"]
    old = panel[q][k]
    other = replace(
        old,
        extended=fields["Permitted extension to 20-day deadline"][0],
        late=fields["Late response (i.e. 20-day deadline missed)"][0],
    )
    other.check((q, k))
    alt = {**panel, q: {**panel[q], k: other}}
    reversals = []
    for a, b in zip(QUARTERS, QUARTERS[4:]):

        def gain(skip):
            return (
                total(v for n, v in alt[b].items() if n != skip).rate
                - total(v for n, v in alt[a].items() if n != skip).rate
            )

        if gain(None) * gain(ARCHIVE) < 0:
            reversals.append(b)
    return dict(
        quarter=q,
        changed_by=other.timely - old.timely,
        reversals=reversals,
        archive_pct=percent(other.rate),
        all_pct=percent(total(alt[q].values()).rate),
    )


def calculate(panel, annual, audit):
    bodies = sorted(panel[QUARTERS[0]])
    others = [k for k in bodies if k != ARCHIVE]
    sensitive = {NEW, *(x["parent"] for x in audit["scope_changes"])}
    require(sensitive <= set(others), "Check names of agencies' parent departments")
    retained = [k for k in others if k not in sensitive]
    pooled = {k: sum(q[k].eligible for q in panel.values()) for k in bodies}
    groups = {"all": bodies, "others": others, "stable_others": retained}
    series = []
    for q in QUARTERS:
        reports = {
            name: summary(panel[q][k] for k in keys) for name, keys in groups.items()
        }
        reports["archive"] = summary([panel[q][ARCHIVE]])
        series.append(dict(quarter=q, **reports))
    comparisons = []
    for earlier, later in zip(series, series[4:]):
        a, b = earlier["quarter"], later["quarter"]
        results = {}
        for label, members in groups.items():
            res = compare(panel[a], panel[b], members, pooled)
            for mode in ("broad", "full"):
                res[mode] = change_interval(earlier[label], later[label], mode)
            results[label] = res
        comparisons.append(dict(start=a, end=b, **results))
    flips = [
        c["end"]
        for c in comparisons
        if {c["all"]["observed_direction"], c["others"]["observed_direction"]}
        == {"up", "down"}
    ]
    return dict(
        quarters=series,
        comparisons=comparisons,
        reversals=flips,
        sensitivity_exclusions=sorted(sensitive),
        calendar_years=annual_comparison(panel, annual),
        alternate_snapshot=alternate_snapshot(panel, audit["count_differences"]),
        audit=audit,
    )


def panel_csv(panel):
    """One row per body and quarter, without rounded percentages or formulae."""
    f = StringIO(newline="")
    out = csv.writer(f, lineterminator="\n")
    fields = (
        "received",
        "held",
        "eligible",
        "met",
        "extended",
        "late",
        "timely",
        "processed",
        "pending",
        "advice",
        "absent",
        "resolvable",
        "full",
        "partial",
        "withheld",
        "eir",
    )
    out.writerow(
        [
            "quarter",
            "body",
            *fields,
            "broad_lo",
            "broad_closed_lo",
            "broad_hi",
            "full_lo",
            "full_closed_lo",
            "full_hi",
            "pending_timely_min",
        ]
    )
    for q in QUARTERS:
        for k, z in sorted(panel[q].items()):
            require(k[0].isalpha(), "Check body label for the spreadsheet export")
            out.writerow(
                [
                    q,
                    k,
                    *(getattr(z, field) for field in fields),
                    *bounds(z, True),
                    *bounds(z, False),
                    max(0, z.pending - z.late),
                ]
            )
    return f.getvalue()


def main():
    inputs = reconstruct()
    results = calculate(*inputs)
    require(
        panel_csv(inputs[0]).encode() == (HERE / "panel.csv").read_bytes(),
        "Body-quarter export differs from this edition",
    )
    recorded = json.loads((HERE / "results.json").read_text())
    require(
        results == {k: recorded[k] for k in results},
        "Recalculation differs from this edition",
    )
    print(
        f"Checked {len(results['quarters'])} quarters and {len(results['comparisons'])} annual changes"
    )


if __name__ == "__main__":
    main()
