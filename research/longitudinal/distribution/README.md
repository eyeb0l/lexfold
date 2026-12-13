# How many bodies could have gone backwards?

From July–September 2024 to July–September 2025 the share of eligible requests
recorded in time and either granted in full or partly withheld [rose by at
least 2.25 percentage points](../README.md). **Between 9 and 29 of the 39
reporting bodies could have seen their own share fall.**

## One possible set of returns

| Measure | Earlier | Later | Change in points | Bodies falling | Down at least five points |
| --- | ---: | ---: | ---: | ---: | ---: |
| In time and granted in full or partly withheld | 5,282 / 19,786 | 6,955 / 24,027 | +2.25 | 29 | 25 |
| In time and granted in full | 3,509 / 19,786 | 4,013 / 24,027 | −1.03 | 28 | 19 |

The [same tables](witness.csv) give both rows. Put as many of each body's
selected outcomes in time as possible in 2024 and as few as possible in 2025.
Ten bodies must improve on the broader measure. Nine must deteriorate.
Either direction fits the other 20. For full grants alone, 7 to 28 can fall.

Now reverse the assignments for **The National Archives alone**. The broader
rate rises by 5.86 points and the full-grant rate by 1.89 points. The same
29 and 28 bodies still fall, including **27 on both measures**. No published
count changes. The tables cannot identify which requests met both tests.

The first example places 201 unfinished cases in the 2025 deadline-met
column. A [follow-up check](design.md) restricts unfinished in-time cases to
the extension column. The minima become +3.09 and −0.25 points. The maximum
numbers of falls stay at 29 and 28, including 25 and 19 of at least five points.

## Whose workload counts?

| Weights used to calculate the change | Broader outcome, points | Full grants, points |
| --- | ---: | ---: |
| Each quarter's own eligible requests | +2.25 to +19.77 | −1.03 to +14.71 |
| Both quarters at 2024 shares | +3.69 to +20.63 | −0.24 to +14.93 |
| Both quarters at 2025 shares | −0.51 to +17.10 | −3.00 to +12.97 |
| Equal weight for each body | −7.89 to +6.74 | −6.17 to +7.32 |
| Each quarter's own requests, omitting the Archives | −16.68 to +4.63 | −12.94 to +6.70 |

The Archives' share fell from 39.25% to 31.29%. The guaranteed rise survives
at the earlier weights and disappears at the later ones. We also left out
each body in turn using the remaining requests. Only omitting the Archives
removes the guarantee. For full grants, omitting either the Home Office or
the Ministry of Defence would create a guarantee. Each omission changes the
population. A reporting label can also cover different work over time.

Among the 38 bodies outside the Archives, the broader rate can rise by up
to 0.564 points with **28 falls**. With **29 falls**, even the most
favourable assignment gives −0.054 points.

## Checks against other quarters

The [design](design.md) set aside the other seven year-on-year comparisons.
Three also guarantee a broader rise. All three allow at least 29 bodies to
fall. In each, the guarantee survives every single omission except the Archives.
From January–March 2025 to January–March 2026 as many as **37** can
fall, even as the panel moves from 6,352 / 22,915 to 6,385 / 20,581
(+3.30 points). Only the Archives and the Scotland Office must rise in that
pair. The comparisons reuse quarters. Their individual extremes need not
hold in one shared history.

## Check the calculation

For a body with `s` selected outcomes the feasible in-time count runs from
`max(0, s − late)` to `min(s, met + extended)`. The [original proof](../Overlap.lean)
covers every integer. The denominator includes pending requests and excludes
on-hold or lapsed cases. Each body-quarter can be filled separately. Using
early highs and later lows minimises every positively weighted change.
Reversing them maximises it. Switching one body at a time attains every
intermediate number of falls. Only endpoints are claimed for weighted rates.

For the extra condition that the panel rate rises, let `A, B` be the two
panel denominators, `a, b` one body's denominators and `x, y` its two joint
counts. Its contribution to the change is `(A y − B x) / (A B)`. A strict
local fall requires `a y ≤ b x − 1`. For each feasible `x` try the largest
allowed `y`, skipping infeasible pairs. Subtract the best such numerator
from the body's unconstrained maximum. The smallest `k` losses give the
greatest change compatible with at least `k` falls, since contributions add
and no body constrains another. Do this separately for each outcome.

- [Exact results](results.json) give changes as proportions. Multiply by 100
  for points. `others` excludes the Archives. `max_falls_if_rise` requires a
  strict gain. A null next bound means one more fall is infeasible here.
- [Common tables](witness.csv) split each return into three timing rows and
  six outcomes. Use `hi` early and `lo` late to minimise the change. Swap for
  the upper bound. The two summers also have `closed_lo` rows for the added
  restriction. The `hi` rows already meet it.
- [Ranked choices](choices.csv) give the two summers' best counts for a
  forced fall. Use the first `k` rows for the relevant outcome and group.
  For all remaining bodies use `lo` early and `hi` late. Losses are in units
  of `1 / (A B)`.

Run from the project root with Python 3.11 or later. The verifier compares
all three outputs byte for byte. Only `--record` rewrites them. The tests
read the [archived CSV](../evidence/2026-q2.csv.gz) by column position and
independently combine all feasible local count pairs by dynamic programming.

```sh
python3 -B -S research/longitudinal/distribution/verify.py
python3 -B -S -m unittest discover -s research/longitudinal/distribution -q
```

The [panel notes](../README.md#read-the-counts) describe the Cabinet Office
quarterly FOI returns and the Open Government Licence.
