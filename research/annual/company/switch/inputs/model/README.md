# Can the same totals give two answers?

**Yes. With current UK expenditure fixed at £600,000, the selected totals below allow revised Step 4 bases from £600,000 to £800,000.** Even a restriction that old UK expenditure cannot exceed old European expenditure leaves this range intact. Giving the uncapped old European amount instead of current UK expenditure can also leave more than one answer.

This is a test of the [specified inputs](../protocol.md). We have no observation of a live service. The result says nothing about what other information is available, what an actual calculation produces or whether a claim is valid. We use signed bases throughout and infer no tax liability or payment.

## Three histories, two comparisons

Assume one company, one unfinished game and one old period followed by the first elected period. Adopt the [earlier model](../../model/README.md) with both old amounts included and the revised Step 2 applicable. Hold classifications fixed across periods, with no exclusions, apportionment changes, timing differences or other claims. Treat the prior deduction flag as yes throughout. Use the old Step 2 as a separate comparison on the same costs.

The four amounts in the projection follow the descriptions in [HMRC's CREC081400](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec081400). In each history **CP3** is £1 million for the current period, **QE5** £2 million worldwide to date, **QE4** £1.2 million UK to date and **QE8** £800,000 for the old deduction. We treat each as exact. The current UK amount is a possible extra input, taking the meaning of [CT600P P35 column B](https://www.gov.uk/guidance/completing-the-ct600p-page-for-creative-industries-reliefs) in a one-game example. Neither the answer nor a credit derived from it is supplied.

All table entries are **£ thousands**. R is earlier European expenditure before the old cap, U earlier UK expenditure and V current UK expenditure.

| History | R | U | V | Revised Step 2 | Revised Step 4 | Original Step 4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 800 | 600 | 600 | 1,400 | 600 | 400 |
| B | 900 | 600 | 600 | 1,500 | 700 | 400 |
| C | 900 | 700 | 500 | 1,400 | 600 | 400 |

* **A and B** share V. R increases by £100,000 but the old deduction has already reached its cap. The revised Step 4 base increases by £100,000.
* **B and C** share R. Moving £100,000 of UK use into the earlier period leaves QE4 unchanged and reduces the revised base by £100,000.
* **A and C** share the sum R + V. Their revised answers agree despite both individual amounts changing.

B supplements [HMRC's Company B](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec061100) with **our assumption** about U. A and C are variations. One allocation of the old million has £600,000, £600,000 and £700,000 respectively satisfying both geographical tests. A further £200,000, £300,000 and £200,000 respectively satisfies only the European test. The balance meets neither. This checks the arithmetic of the classifications. It does not determine how actual supplies would be classified.

**Control.** In A and B raise V to £800,000, keeping U fixed. Both now have £1.4 million UK to date. The smaller R + V reaches the £1.6 million combined ceiling exactly. Both revised bases are £800,000. The [cases](cases.json) also test the other direction. Set R to £700,000 and UK expenditure to date to £1.2 million. The original answer is £500,000. Taking V as £600,000 or £300,000 gives revised answers of £600,000 or £300,000 respectively. The second choice requires U above R and drops out of the narrower domain.

## Exact limits

Write W = QE5 − CP3, N = CP3, T = QE4, E = QE8 and K = 80% of QE5. The assumed old deduction is E = min(R, 80% of W). For any proposed Step 2 sum S, the Step 4 base is **F(S) = min(S, K) − E**. The old measure gives F(T). The revised one gives F(R + V).

Start from totals that at least one history can produce. All five cost inputs are non-negative whole pennies. U and R each lie within W, and V within N. E and K can be fractional pennies. The endpoints below are sharp within these conditions. Further restrictions could remove histories.

1. **Find the range for R.** If supplied, use that value at both ends. Otherwise E below the old ceiling fixes R at E. At the ceiling, R can be any whole penny from the first penny at or above E through W.
2. **Find the range for V.** If supplied, use that value at both ends. Otherwise V runs from max(0, T − W) to min(T, N), since U = T − V.
3. **Add the lower ends to get L and the upper ends to get H.** If also requiring U ≤ R, replace L by max(L, T). This follows from T = U + V. With R given this raises the minimum V to max(0, T − R).

Every whole-penny sum S between L and H is possible. Choose R as the larger of its lower end and the difference between S and the upper end for V. Then V = S − R and U = T − V give a witness. Thus the revised endpoints are **F(L) and F(H)**. The exact width is

```
min(H − L, max(0, K − L)).
```

The answer is fixed exactly when L = H or L ≥ K. Both R and V together suffice, as does their sum. For a candidate base z within the bounds, z + E must be a whole penny or equal K. This extra condition is sufficient as well. For example, with W = 6p, N = 2p, T = V = 1p and E = 4.8p, R can be 5p or 6p. The two bases are 1.2p and 1.6p. The intervening 1.4p is impossible.

**When V is given and the earlier cap binds**, suppose W is a multiple of five pence and the two geographical measures are independent. The lower base simplifies to min(V, 80% of N). The width is the smaller of **20% of W** and **any shortfall of V below 80% of N**. A fractional ceiling requires the whole-penny procedure above.

## Could the old calculation be mistaken for the revised one?

The old answer is fixed by QE4, QE5 and QE8. It can match a revised answer exactly when it lies within the revised endpoints. It already meets the money-scale condition. If an observed exact result differs from F(T), the original formula cannot explain it on those inputs.

For history B the old answer is £400,000. The table gives **all revised endpoints in £ thousands** as different information is revealed.

| Extra figures | Independent measures | Also requiring U ≤ R |
| --- | ---: | ---: |
| Neither | 200–800 | 400–800 |
| V = 600 | 600–800 | 600–800 |
| R = 900 | 300–800 | 400–800 |
| R = 900 and V = 600 | 700 | 700 |

Supplying V excludes the old answer here. Supplying only R permits it. For example, U = £900,000 and V = £300,000 preserve all four totals and R, and give £400,000 under either rule. An explanation of how existing records, computations or breakdowns enter the calculation could supply the missing information. These results do not establish a need for another field.

## Reproduce

Use Python 3.10 or later from this directory. The last command also needs the [project's Lean toolchain](../../../../../formal/README.md).

```sh
python3 -B -S -m unittest test_inputs
python3 -B -S verify.py --offline
python3 -B -S verify.py --lean /path/to/lean
```

[The proofs](Inputs.lean) import [the earlier calculation](../../model/Switch.lean) directly and use fifths of a penny for the bases. [The comparison](compare.py) groups histories by their observations and finds the extrema by enumeration using the earlier rational arithmetic. It covers 3,920 histories with totals from 0p to 6p and 1,331 with £1 million in each period varied in £100,000 increments. The larger grid checks endpoints at scale. Its intermediate points are spaced £100,000 apart.

The four choices of extra information and two domains yield 21,504 groups. Of these 4,343 allow different revised bases. These designed counts estimate no population frequency. The [register](results.json) records 26,381 comparisons, taking representatives at both ends when the sum varies. The offline check rebuilds these figures without Lean. The full run checks 15 [separately stated claims](Statements.lean), the export and axiom set with six checkers, three deliberate errors and eight malformed replay rows.
