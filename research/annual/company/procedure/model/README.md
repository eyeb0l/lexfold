# What can three filing dates tell us?

**Three patterns of certificate dates distinguish the five proposed checks. Under the stated assumptions every distinguishing set must include all three patterns.** This holds for any fixed choice among the five, given an accurate yes or no answer to the date question alone. It does not identify a service from an upload receipt, a refusal for an unknown reason or the outcome of a claim.

This is the mathematical part of the [filing study](../protocol.md). It uses the [earlier timing model](../../timing/README.md) and the [independent challenge](../../referee/README.md). The examples are invented. We made no submission and observed no filing service.

## Five answers to one question

Read the three bits in order. **E** means that the identified interim certificate had effect on the last day of the period, **U** on the day the additional form was sent and **F** on the day the claim-bearing return was filed. Each 1 means yes. A check passes if its column says yes.

| E U F | E or F | F | (E or F) and U | E or U | U |
| --- | --- | --- | --- | --- | --- |
| **100** | Yes | No | No | Yes | No |
| **110** | Yes | No | Yes | Yes | Yes |
| **010** | No | No | No | Yes | Yes |
| 111 | Yes | Yes | Yes | Yes | Yes |
| 000 | No | No | No | No | No |
| 011 | Yes | Yes | Yes | Yes | Yes |

Read down the first three rows. The five columns give **110, 000, 010, 111 and 011**, all different. To see why none of these rows can be dispensed with, remove one at a time.

* Without 100, **E or U** always agrees with **U**.
* Without 110, **F** always agrees with **(E or F) and U**.
* Without 010, **(E or F) and U** always agrees with **U**.

The other three rows check agreement. They cannot separate these five. Of the 64 subsets of the six observations, eight distinguish the checks. Each contains all three required rows. [The proof](Filing.lean) covers lists in any order, including repetitions. This is a result about a fixed set of tests that separates every pair. A particular answer can sometimes narrow the possibilities sooner. For example, a no at 110 singles out F. No single yes identifies any one check.

## Six dated histories

All six use an accounting period from 30 October to 31 December 2024 and a first claim filed on 20 March 2025. In each example, assume the identified interim is supplied, the production is unfinished at period end, all necessary elections and other conditions are met, and there is no retrospective erasure. Treat the last effective day as inclusive. Each case concerns only that earlier period. An upload date only stipulates when the document is sent.

* **100 and 110.** Assume a pre-existing game interim runs from 1 February 2022 through 31 January 2025. Send the form on 3 February 2025 for 100 or 15 January 2025 for 110. Everything else stays fixed. Either way the interim has expired by filing.
* **010.** For a synthetic film, assume the interim takes effect on 2 January 2025 and is supplied on 15 January. Assume actual completion on 31 January and a final issued on 3 March, ending interim effect that day. The film was unfinished in the period in question. The comparison leaves any route involving the final and the separate completion-period assessment unresolved.
* **111 and 000.** Positive and negative controls use other three-year game interims, ending on 31 March 2025 and 30 November 2024 respectively. Both forms are sent on 15 January 2025.
* **011.** Vary only the date of the film final, moving it to 3 April. The interim still has effect at filing. This tests the limits of the five-way comparison. A sixth check using **E alone** mimics **E or F** on the first three rows and both controls. Only 011 exposes it among the six.

The [case data](cases.json) give the dates, three bits and five answers in table order. A superseding final is issued on the day after `through`. The three-year terms, completion and issue dates are assumptions. The proofs establish how the dates fit together. They do not establish whether a document could in fact be supplied, whether an instruction would bar its use or whether credit is due.

## Where the argument stops

The upload follows period end and occurs by filing. With one uninterrupted interval begun by upload, F implies U. That is the only restriction on the bit patterns needed for necessity. It excludes 001 and 101. Each of the other six has a dated witness.

Allow the interval to begin after upload and **001 can replace 110**. For example, effect might start on 1 February after a 15 January upload. That mathematical counterexample makes no assumption that such a filing is available. Even without the start assumption, effect at both endpoints forces effect on the intervening upload day for one interval. Allow a gap and resumed effect, and **101 can replace 100**. These are counterexamples to necessity outside the study. Sufficiency still holds.

[The imported definitions](../../timing/Timing.lean) select the transition by the claim date and period start. With first claim at filing on or after 20 March 2025 and period start by 30 October 2024, `timing_date` equates the first check to the earlier date limb absent erasure. The proof makes no use of the upload date. `timing_route` additionally accounts for suitability and erasure. `unchanged_dates` shows that a positive date result can coexist with a missing certificate or failure on reassessment at completion.

The [replay](results.json) adds a hypothetical 15 January upload to seven [earlier examples](../../timing/cases.json). Compare the three expiry examples. On 19 March the former date limb passes but cessation defeats reliance. On 20 March the transitional route survives. Moving the start to 31 October selects the ordinary amended rule and the date limb fails. Moving only the effective date back to 1 February 2022 leaves all three earlier results unchanged. For former and ordinary cases, the first column shows what the transitional check would have returned on the same observations.

## Reproduce

Use Python 3.10 or newer from this directory. The third command needs [Lean 4.36.0 and the project checkers](../../../../formal/).

```sh
python3 -B -S -m unittest test_filing
python3 -B -S verify.py
python3 -B -S verify.py --lean /path/to/lean
```

The 17 tests include invalid dates, a missing upload condition and variations around the last active and first inactive days. The second command checks the frozen register offline without executing Lean. The third recompiles the imported model, [15 statements](Filing.lean), [their separately stated types](Statements.lean) and the [trace reader](Trace.lean). It exports the proof dependencies, checks the toolchain and three standard axioms and runs all six checkers. Deliberate changes omit the upload condition, add a premise and extend expiry by a day. Eleven malformed rows must also fail. Use `--record` with `--lean` only to refresh the register deliberately.

The [calendar comparison](calendars.py) covers **4,038 rows**. It counts eight raw triples, six histories, seven earlier examples, three repeats with an earlier grant and 4,014 diagnostic calendars. Those calendars include other regimes and 729 grants after upload. The raw triples also test 101 directly. Counts describe coverage of these calculations and carry no statistical meaning.
