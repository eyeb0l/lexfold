# When can the missing letter change the figure?

**In one hypothetical history, using current costs alone gives a Step 4 base of £180,000. Bringing in both earlier amounts gives £130,000 under the original Step 2 and £240,000 under the revised one.** A second history gives £400,000 by all three routes. A matching answer can therefore conceal different instructions.

This is the conditional arithmetic in the [protocol](../protocol.md). It leaves open whether [Finance Act 2024 Schedule 2 paragraph 21](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/paragraph/21) applies to games and what would follow if it did not. None of the calculations identifies a filing position, a tax liability or a payment.

## What changes

Take one company and the same game. For the five invented histories assume production began on 1 December 2024, continued through the switch and ended on 30 September 2026. One old period of account runs to the day before the switch. A fresh one starts on **25 or 26 November 2025**. Each coincides with its accounting period. Assume no work or costs on the day that changes sides. Hold all other conditions fixed, including a qualifying old claim, a valid election for the second period, certification, the expenditure conditions and no other claims.

Both totals cover eligible production work done and paid for in sterling within the period. Assume no excluded costs, excess subcontractor payments, connected party profits, research and development relief or timing adjustments. The old total is [qualifying expenditure](https://www.legislation.gov.uk/ukpga/2009/4/section/1217CF) before the geographical restriction and ceiling. The new total is the current period's relevant global expenditure. The old [European test](https://www.legislation.gov.uk/ukpga/2009/4/section/1217AE) asks where goods or services were provided from. The [UK test](https://www.legislation.gov.uk/ukpga/2009/4/section/1179AB) asks where they were used or consumed. Either amount can be the smaller in the model. Classifications are stipulated.

[Finance Act 2026 section 32](https://www.legislation.gov.uk/ukpga/2026/11/section/32?timeline=false) inserts paragraph 24A. Subject to its conditions the revised Step 2 applies to elections for opt-in periods **beginning on or after 26 November 2025**. [Section 1179B(3)(b)](https://www.legislation.gov.uk/ukpga/2009/4/section/1179B) identifies the period by the return containing the election. Filing later for the same period cannot change this particular date test. The proof assumes that rule for choosing the date. It says nothing about whether a late election is valid.

## Four calculations

Let W and N be the old and new worldwide totals. Let R and U be the European and UK amounts within W, and V the UK amount within N. Write A = 80% of W and D = 80% of N. The old [section 1217CG](https://www.legislation.gov.uk/ukpga/2009/4/section/1217CG) amount **E = min(R, A)** is an expenditure figure. The current period alone gives **C = min(V, D)**. If Step 1 includes W, the amount surviving [Steps 2 and 3](https://www.legislation.gov.uk/ukpga/2009/4/section/1179CA) is **P(q) = min(q + V, A + D)**. Use q = U originally and q = R under the revision.

| Earlier amounts brought in | Step 1 total | Step 4 subtraction | Signed base |
| --- | --- | --- | --- |
| Neither | N | 0 | C |
| Step 1 alone | W + N | 0 | P(q) |
| Step 4 alone | N | E | C − E |
| Both | W + N | E | B(q) = P(q) − E |

The first row assumes that no other provision brings earlier expenditure or an earlier amount into the computation. The two middle rows isolate the operations in paragraph 21(3) and (4). Neither purports to be a separate statutory election. Step 2 can affect the answer here only if Step 1 already includes W.

## Five attempts to change the answer

All amounts in this table are **£ thousands**. The last two columns give B(U) and B(R). [The fixtures](cases.json) also give the two partial calculations and the differences from C in whole pounds.

| History | W | R | U | N | V | E | C | Original | Revised |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reversal | 500 | 475 | 350 | 300 | 180 | 400 | 180 | 130 | 240 |
| Common input | 400 | 260 | 260 | 600 | 570 | 260 | 480 | 540 | 540 |
| Hidden by the cap | 500 | 450 | 410 | 500 | 450 | 400 | 400 | 400 | 400 |
| Larger UK amount | 500 | 300 | 400 | 500 | 350 | 300 | 350 | 450 | 350 |
| Negative base | 500 | 450 | 100 | 200 | 100 | 400 | 100 | −200 | 150 |

* **Reversal.** The joint ceiling is £640,000. Originally £530,000 survives Step 2. With the revision £655,000 survives and £15,000 is cut at Step 3. Deduct £400,000 each time. The two differences from C are −£50,000 and +£60,000. The same reversal holds at every positive integer scale of the proportions in [`reversal_family`](Switch.lean).
* **Common input.** The earlier European and UK amounts agree. Here the earlier period is £60,000 below its ceiling and the later period £90,000 above. Both versions give a £60,000 increase over C.
* **Hidden by the cap.** Even the smaller earlier measure takes the combined amount above £800,000. Step 3 erases the change of measure. Subtracting E then leaves exactly C.
* **Larger UK amount.** The revision can reduce the result of bringing both amounts in, even though the revised result cannot fall below C.
* **Negative base.** Originally £200,000 survives Step 3 against E of £400,000. The signed remainder is −£200,000. Its difference from C is −£300,000. We assign no legal consequence to either sign.

For a non-negative base only, [section 1179FN](https://www.legislation.gov.uk/ukpga/2009/4/section/1179FN) supplies **34%** for the illustrative Step 5 multiplication. In the first row that gives £61,200 for C, £44,200 for B(U) and £81,600 for B(R). We stop before profit adjustments, redemption and payment. There is no rounding rule in this comparison.

## Why the results hold

Subtract E and C from each of the two limits on P(q). For either version,

```
B(q) − C = min(q − E + (V − C), (A − E) + (D − C)).
```

With q = R, the first term adds the amounts above the two separate ceilings. The second adds the room below them. Each is non-negative. There is a gain **exactly when one period is strictly above its own ceiling and the other strictly below**. It equals the smaller distance in money. Equality at either ceiling gives zero, as does a period with zero total and zero qualifying part. This avoids dividing by a possibly zero total.

The gain can use at most the distance between V and D. Since C is the smaller of these amounts, the revised base lies **between current UK costs and 80% of the current total**, endpoints included. If V ≤ N then

```
min(V, D) ≤ B(R) ≤ max(V, D) ≤ N.
```

The reversal row exceeds V (£240,000 against £180,000). The common-input row exceeds D (£540,000 against £480,000). Neither can exceed both. This [bound](Switch.lean) gives a way to reject the calculation on known inputs. A result inside the interval need not be correct.

With q = U the second term is still non-negative. **B(U) falls below C exactly when U + (V − C) < E.** A negative base requires the stronger condition U + V < E when C is positive. R exceeding U alone settles neither question. The revised upper bound can fail under the original rule. For a separate arithmetic test take W, R, U, N and V of £500,000, £300,000, £400,000, £100,000 and £90,000 respectively. B(U) reaches £180,000 while B(R) is £90,000.

The effect of switching from U to R has magnitude

```
min(|R − U|, max(0, A + D − min(R, U) − V)).
```

Any change is upwards if R exceeds U and downwards if R is smaller. The versions agree exactly when R = U or even the smaller measure reaches the combined ceiling with V. The proofs of [`substitution` and `boundary`](Switch.lean) cover both orders without a bound on expenditure.

## What one observation could establish

With inputs and version known, a single exact Step 4 answer distinguishes **all four** calculations if and only if **E > 0, P(q) > C and B(q) ≠ C**. Adding the earlier amount cannot lower P below C. If E vanishes, each pair differing only at Step 4 coincides. If P equals C, each pair differing only at Step 1 coincides. Otherwise the only possible remaining equality is between B and C. In the common-input row the four answers in table order are £480,000, £800,000, £220,000 and £540,000. In the hidden row £400,000 cannot decide between both and neither. Exact multiplication by 34% preserves distinctions for non-negative values. A rounded result or an eventual payment gives no such assurance.

[HMRC's Company B](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec061100) supplies W = N = £1 million, R = £900,000 and V = £600,000. It reports £2 million at Step 1 and £1.5 million at Step 2. **It leaves U unknown.** The following extension is ours, conditional on the old amount qualifying as assumed here. The revised ceiling is £1.6 million, E is £800,000, and the four signed bases are £600,000, £1.5 million, −£200,000 and £700,000. The last projects to £238,000, against £204,000 for current costs alone.

For every U between zero and £1 million the revised figures are unchanged. Under the original Step 2 the combined ceiling never cuts U + £600,000, so B(U) = U − £200,000. For example, an assumed U of £800,000 would reproduce C and £900,000 would reproduce the revised result. The example cannot identify the original result. It supplies no observed claim or payment.

## Reproduce

Run from this directory using Python 3.10 or later. Only the third command needs the [pinned Lean release and checkers](../../../../formal/README.md).

```sh
python3 -B -S -m unittest test_switch
python3 -B -S verify.py --offline
python3 -B -S verify.py --lean /path/to/lean
```

[Lean](Switch.lean) uses whole-penny inputs, signed fifths of a penny through Step 4 and 250ths of a penny for the 34% projection. [Python](arithmetic.py) subtracts excluded expenditure and then any excess using rational numbers. The [replay](Trace.lean) compares E, four bases and their four optional projections for each start date. The **4,330** rows cover 1,911 small histories, 243 simultaneous one-penny variations, five invented examples, five probes of the unknown Company B amount and one large-integer check, each on both dates. The grids include histories outside the legal conditions. Their counts measure coverage only.

The offline command checks the [register](results.json) and recomputes the arithmetic without running Lean. The full run compiles eleven proofs and their [separately stated types](Statements.lean), checks the export and its axiom set, and runs all six checkers. It also challenges the checks by capping separately, adding an unused `True` premise to a theorem and clipping negative output to zero. Eight malformed replay rows must fail. The proofs cover the formulas given the inputs. They cannot settle the disputed reference, validate the classifications or predict a taxpayer's outcome.
