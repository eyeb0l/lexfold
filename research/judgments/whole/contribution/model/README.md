# Which day would each passage supply?

Suppose the amount was agreed on day 3 and paid on day 7. Looking only at payment gives a date four days later. Now remove the agreement altogether. Taking away the requirement for an admission still leaves the agreement search empty. The judicial reading gives day 7.

These are invented examples. The [study plan](../plan.md) sets out the passages in *URS v BDW* [2025] UKSC 21 and the assumptions for England and Wales. Take one payment for the same damage, with one person compensated, no judgment or award, and the relevant liabilities already established. A payment may still lie in the future. Days are natural numbers, including zero.

| What is being read | What goes into the comparison | What to check in [Contribution.lean](Contribution.lean) |
| --- | --- | --- |
| Original 1963 limb at [249] | The admission stays fixed. Every agreement shown fixes the sum in discharge. | `original_date`, `admission_change` |
| Later words at [228] | Look for the first binding agreement on the amount. Exclude mere offers. | `agreement_date`, `agreement_shortcut` |
| Judicial reading at [232] | Include actual compensatory payment as well. | `judicial_date`, `no_date`, `one_payment` |
| Payment as the only search | Omit agreements as a deliberate comparison. | `payment_date`, `payment_shortcut` |

## Where the shortcuts work

An agreement search gives the judicial answer exactly when each payment has an agreement **by that day**. Conversely, payment alone suffices exactly when each agreement has a payment by its day. A tie satisfies both. So does a history containing neither event, when both searches return nothing.

The [ten examples](results.json) separate two changes. Compare `admitted` and `reserved` to isolate the admission condition. Compare `payment-only` and `payment-delayed` to see how even complete agreement information can miss a difference. In `payment-first` the mechanical calculation takes day 3. Check whether the purported agreement on day 7 could still fix an amount to be paid. A note made later can evidence an earlier agreement. Record the agreement on its own day if established.

An empty answer means only that this reading supplies no day on the stipulated facts. In particular it gives no basis for treating an express reservation as defeating a historical claim. See the discussion of *Stott* at [251]–[255]. The model assumes absence where no event is supplied. Incomplete evidence, multiple payments, changing admissions, the classification of work, procedural steps and final deadlines all require separate analysis.

## Check the comparison

The general proofs range over arbitrary finite lists. The first-day tests require both an actual event on the proposed day and a bound on every rival day. Most results even hold for lists with different payment days. Only one payment day, possibly recorded repeatedly, is within the study.

[Python](dates.py) sorts and scans each history. [Lean](Trace.lean) computes minima and prints the ordered inputs and all four answers. The replay compares every field for the ten examples and 37,142 further cases. Those cases cover records of length zero to four, four event kinds on days 0, 1 and 2, both admission settings and at most one payment day. The counts describe this grid alone.

[Four controls](verify.py) test the comparison. Swapping the two days in `admitted` leaves the judicial answer unchanged but alters all three other answers. Adding an admission premise still compiles, yet fails the [separate statement](Statements.lean). Two further proofs refute ignoring payment and requiring agreement strictly before payment.

From the project root, use Python 3.11 or later. The last command also needs the [pinned Lean release and six export checkers](../../../../../docs/REPLAY.md).

```sh
python3 -BS research/judgments/whole/contribution/model/verify.py
python3 -BS -m unittest discover -s research/judgments/whole/contribution/model
python3 -BS research/judgments/whole/contribution/model/verify.py --lean /path/to/bin/lean
```

The first command checks the saved record and recalculates the comparisons in Python. Only the last reruns Lean and its controls. Add `--record` to that command to replace the record after reviewing a change.
