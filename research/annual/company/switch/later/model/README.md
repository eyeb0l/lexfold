# Which amount survives a missed claim?

**A skipped claim need not change the sum of qualifying expenditure.** If the first actual claim deducts the old capped amount E, every later claim deducts the cumulative amount at the last actual claim and the costs stay in the calculation, the sum is the final cap less E. This holds however many intermediate claims are missed.

The [test plan](../test-plan.md) records the known examples before this proof. The [legal reading](../README.md) leaves the opening deduction uncertain if the first entitlement went unclaimed. The arithmetic below cannot settle that choice.

## Keep the dates and amounts separate

Use one company's continuing game and the revised geographical test. AP1 is the old period. AP2 is the first period of new entitlement. Each period supplies worldwide spending and the amount left by the geographical test, European in AP1 and UK thereafter. Assume uninterrupted entitlement, unchanged classifications and no corrections. The final period has an actual claim. The calculation stops at signed Step 4. It gives no advice on eligibility, tax credit, payment or filing.

Write **C** for the lower of cumulative geographical spending and 80% of cumulative worldwide spending. Then E is C at AP1. At the first new claim take C less E. At every later claim take the new C less the previous **claimed** C. Each intermediate C enters once positively and once negatively.

The [extension of Company B](../results.json) gives C of £800,000, £1,500,000 and £2,400,000 in succession. Suppose AP3 is claimed.

| Treatment | AP2 claimed, sum of AP2 and AP3 | AP2 missed, AP3 alone |
| --- | ---: | ---: |
| Keep the opening deduction until the first claim | £1,600,000 | £1,600,000 |
| Allow it to lapse if AP2 is missed | £1,600,000 | £2,400,000 |
| Always deduct the immediately preceding period’s C | £1,600,000 | £900,000 |

These alternatives agree on an uninterrupted run of claims. **If AP2 is missed, letting E lapse adds E once**, however many later claims are made. The two opening rules agree exactly when AP2 was claimed or E was zero. **Using the preceding period loses the sum of the increases in C in all unclaimed periods.** With non-negative spending those increases cannot be negative. There is no loss exactly when every skipped period left C unchanged. In the example the skipped increase was £700,000.

## What if Step 1 starts again?

Suppose AP2 was claimed. Keep the full AP2 deduction of £1,500,000 at Step 4 in AP3. Including AP1 gives £2,400,000 less £1,500,000. Dropping AP1 gives £1,550,000 less £1,500,000. **Both £900,000 and £50,000 pass a positive-amount test.** This occurs exactly when C computed on AP2 and AP3 alone exceeds C computed on AP1 and AP2.

To find the reduction, take two groups, AP1 alone and AP2 plus AP3 together. For each, compare its geographical spending with its own 80% ceiling. The [earlier pooling result](../../model/README.md) gives the following exact rule.

* If the groups lie strictly on opposite sides of their ceilings, the reduction equals E plus the smaller distance to a ceiling.
* Otherwise the reduction is E. It can never exceed the larger of the two AP1 limits. It reaches that upper bound if AP1 lies exactly at its ceiling, or the other group is on the opposite side by at least as much.

AP1 is £100,000 above its ceiling. AP2 and AP3 together are £50,000 below theirs. The reduction is therefore £800,000 plus £50,000.

**With AP2 unclaimed**, dropping AP1 costs and also omitting the opening deduction cancels only E. The same £50,000 pooling gain is lost, giving £1,550,000 against £1,600,000. This comparison is sensitive even to old costs with no geographical spending. Their 80% ceiling can leave room for later expenditure.

## Reproduce the checks

[Carry.lean](Carry.lean) imports [Switch.lean](../../model/Switch.lean) unchanged. All costs are non-negative whole pennies. The replay restricts each geographical figure to that period’s worldwide spending. The identities hold even without that restriction. Every capped amount and difference is in fifths of a penny. The claims proof uses induction over an arbitrary finite list of periods before the last claim. The checks on restarting Step 1 concern AP3. [Statements.lean](Statements.lean) specifies the theorem types separately. [Trace.lean](Trace.lean) evaluates concrete histories. [ledger.py](ledger.py) independently recomputes each cumulative cap as an exact fraction and selects claim dates by index.

Run from this directory with Python 3.10 or later. Only the last command requires the [pinned Lean release and checkers](../../../../../formal/README.md).

```sh
python3 -B -S -m unittest test_carry
python3 -B -S verify.py --offline
python3 -B -S verify.py --lean /path/to/lean
```

The [register](results.json) records 14,547 distinct rows. Six reproduce the earlier cases and two extend Company B. The grids include all permitted claim flags ending in a claim. For two and three periods, worldwide spending ranges from 0 to 4 pence per period, with an additional three-period grid at exactly 5 pence each. For four and five periods the maxima are 2 and 1 penny respectively. The geographical amount ranges from zero through that period’s total. Four further histories run to 128 periods with large integers. The sign counts include only AP3 restarts after an AP2 claim. These designed examples give no estimate of prevalence.

The offline check compares Python results, source hashes and statement inventory with the register. The Lean run also compares each row, checks the export in six checkers and tests three deliberate changes. Replacing the last claim with the preceding period must break reconciliation and admit a checked counterexample. An added premise must fail the separate type check. A reversed intermediate claim flag must change the replay. Nine malformed rows must be rejected. Use `--record` with `--lean` only after reviewing any differences.
