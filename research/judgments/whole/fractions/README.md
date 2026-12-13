# How much of the positive set can a search open?

[Fractions.lean](Fractions.lean) proves six statements about a fixed list of judgments. Each judgment is included, excluded or unresolved. A search opens it or leaves it closed. Under the [study plan](../protocol.md), the two readings supply the provisional inclusion and exclusion decisions. The proof works for any input list. It does not assess the readings, the search vocabulary or the completeness of the collection.

A choice keeps every definite positive and drops every definite negative. Each unresolved judgment can go either way, even when other entries have identical recorded characteristics. This freedom is a modelling assumption. If decisions must move together, the bounds can cease to be attainable. Nothing here assumes statistical independence or assigns probabilities to the choices.

## Counts and shares

| Reading | Search opens | Search misses |
| --- | ---: | ---: |
| Definite positive | h | m |
| Unresolved | u | v |

Every whole number of hits from **h** to **h + u** can be combined with every whole number of misses from **m** to **m + v**. Choose the required numbers from the two disjoint groups of unresolved judgments. The denominator is the total number of positives under that choice. An empty choice contributes no share.

The minimum is **h / (h + m + v)**. Keep the unresolved misses and drop the unresolved hits. The maximum is **(h + u) / (h + u + m)**. Make the opposite choice. The proof compares fractions by cross multiplication, so no rounding or integer division is involved. It gives a choice attaining each endpoint. Intermediate fractions may be impossible.

If there are no definite positives, three cases need care.

* If only unresolved hits are available, every non-empty choice gives 1. The proof uses u / u for both endpoints.
* If only unresolved misses are available, every non-empty choice gives 0. The proof uses 0 / v for both endpoints.
* If no judgment could be positive, the share is undefined. The condition on `sharp` and `gain` rules this case out. The trace prints a dash.

With both kinds of unresolved judgment present and no definite positives, the ordinary formulas give 0 and 1.

## Comparing two searches

Suppose the wider search opens every judgment that the narrower search opens. For a single choice of positives, the difference in their shares equals the share opened by the wider search alone. Apply the same bounds to this last indicator. Its misses include judgments opened by both searches as well as those opened by neither.

Consider three **invented** entries. One definite positive is opened by both searches, another only by the wider search, and an unresolved judgment by neither.

| Choice for the unresolved judgment | Narrower | Wider | Gain |
| --- | ---: | ---: | ---: |
| Include | 1/3 | 2/3 | 1/3 |
| Exclude | 1/2 | 2/2 | 1/2 |

Subtracting the separate endpoints gives 2/3 − 1/2 = 1/6 and 1 − 1/3 = 2/3. Neither gain can occur. The actual gains are **1/3 and 1/2**.

There is a general obstruction even for searches that are not nested. If each has a definite hit and both miss one unresolved judgment, changing that one decision leaves both numerators fixed and changes their common denominator by one. Including it lowers both shares. Excluding it raises both. Consequently no choice can realise one search’s minimum and the other’s maximum. The result holds with the two searches exchanged. This is a sufficient condition for incompatible extremes, with no claim of necessity.

## What to check

[The English descriptions](descriptions.json) correspond to the [separate statements](Statements.lean) in order. `rectangle` describes all hit and miss counts, `nonempty` characterises when a share exists and `sharp` proves the bounds and attainment. `split_hits` proves the decomposition that justifies subtraction for nested searches. `gain` proves sharp bounds under a shared choice. `incompatible` proves the obstruction for opposite endpoints, even if the fractions could be written with different counts.

Run these commands from the repository root with Python 3.11 or later.

```sh
python3 -B -S research/judgments/whole/fractions/verify.py
python3 -B -S -m unittest discover -s research/judgments/whole/fractions
python3 -B -S research/judgments/whole/fractions/verify.py --lean /path/to/lean-4.36.0/bin/lean
```

The first command compares the inventory, source hashes and synthetic enumeration against the [recorded run](results.json). It does not execute Lean. The second runs seven focused tests. The third needs the [pinned Lean toolchain and export checkers](../../../formal/README.md). To check only the proofs, Lean 4.36.0 can check `Fractions.lean` directly with its standard library.

The full run compares [Lean’s output](Trace.lean) with [Python’s enumeration](crosscheck.py) on every ordered list of zero to four entries drawn from three readings and three nested search outcomes. These 7,381 synthetic lists admit 22,621 choices, including the empty ones. Python derives cell counts from attainable pairs and calculates each gain by subtracting hit counts on the same choice. It checks the extrema with exact fractions. The comparison uses no judgment data.

The run also checks witnesses against seven altered definitions, confirms that requiring a definite narrow hit would fail the independent statement for `gain`, inspects the proof export and replays it through six checkers. Only a successful run with `--lean` can replace the record using `--record`.
