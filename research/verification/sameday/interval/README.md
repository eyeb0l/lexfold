# Two dates, two calculations

A handover on 27 June and a flight on 28 June put the same person on opposite sides of the change. Even with the governing rule settled, a release date alone can hide which calculation was used. Read [the legal problem](../transition/README.md) and [the calendar examples](essay.md) before using the results.

The [protocol](protocol.md) records what we had already read. This exercise explains an observed problem. It does not measure how often it occurred. [The legal objections](construction/README.md) matter particularly where the person remained in the UK or spent a further period out of custody.

## Which event was recorded?

Let `p` be the day the person leaves prison, `u` the day they leave the UK and `c` the appointed day. We assume positive ordinal days and `p ≤ u`. Keep the two date tests as separate yes or no questions. Choose either event for each one.

| On a crossing, where p < c ≤ u | Later test uses prison | Later test uses UK |
| --- | --- | --- |
| Saving uses prison | Yes, no | Yes, yes |
| Saving uses UK | No, no | No, yes |

Each cell gives the saving first. A single crossing distinguishes all four pairs. No number of other rows can do so. Looking at the later result alone loses the choice for the saving. Failure of both tests in the bottom left says nothing by itself about what other provisions do.

If the greatest *assumed* delay is `n` days, recording only prison departure leaves the side of UK exit open exactly when `p < c ≤ p + n`. With only UK exit, the corresponding condition is `1 < c ≤ u < c + n`. The extra restriction rules out a departure before ordinal day one. No general maximum delay is asserted.

## What a release date hides

Use one term with original release `r`, expiry `e` and a return to custody on `a`. Assume `p < a < e` and `p < r ≤ e`. Credit every relevant day. The older examples count a balance of `r − p` days starting **on** the return day, subject to the original expiry. Postponement adds `d = a − p − 1` whole intervening days to each endpoint. Before the cap both give the same release candidate, `r + d`.

The releases diverge by exactly the excess of that candidate over expiry, if any. The pairs of dates agree only if the delay is zero. These are comparisons on identical stipulated inputs. The old statutory definition refers to removal from the UK. Substituting a different event, changing which days count, a direction or an additional absence can take a case outside the comparison. Do not use it to calculate a sentence.

## Reproduce or challenge it

Run from the repository root. The first two commands use Python's standard library. For the last set `LEAN` to the executable in the [pinned distribution](../../../formal/README.md).

```sh
python3 -B -S research/verification/sameday/interval/verify.py
python3 -B -S -m unittest discover -s research/verification/sameday/interval
python3 -B -S research/verification/sameday/interval/verify.py --lean "$LEAN"
```

* [Dates.lean](Dates.lean) proves 14 claims under the displayed hypotheses. [Statements.lean](Statements.lean) checks their types. The full command exports the declarations and checks their dependencies and permitted assumptions, then passes the export to six checking programs from the Lean distribution. They share the formal specification.
* [Trace.lean](Trace.lean) evaluates the [interchange](interchange.md). A [second implementation](independent/README.md) counted day by day from that specification, without the Lean implementation. Of 1,629 date rows, 342 cross the appointed day. Of 8,190 calendar rows, 1,326 agree on both dates, 3,861 agree on release alone and 3,003 differ on both. These are deliberately constructed test grids. The universal results come from the proofs.
* The full command also drops a day, adds an unwarranted same-day assumption, and substitutes the prison date for the UK date in the input reader. They fail at different checks. A further 25 malformed inputs must be rejected. The [record](results.json) binds the input files, grid and results. A Python-only replay checks that record without rerunning Lean.
* [Guidance checks](guidance/README.md) compare the dates with the instructions. The worked examples omit some inputs, so their partial checks stay separate from the complete grid. Run the three sets of unit tests in this directory, `guidance` and `independent` separately, or select `verification/sameday/interval` with the [research runner](../../../../docs/REPLAY.md).
