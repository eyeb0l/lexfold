# The list that missed all eleven

[The chapter](essay.md) asks how well a rule using only selected information about matches could reproduce a fixed set of readings. This is a post hoc stress test of the [judgment study](../essay.md). It supplies no independent legal labels, estimate of future performance or assessment of another system.

## Reproduce the checks

From the repository root with Python 3.11 or later, run

```sh
python3 research/judgments/limits/test_limits.py
python3 research/judgments/limits/verify.py
python3 research/judgments/limits/verify.py --lean /path/to/lean
```

The first two commands use just the standard library and the published files. The first includes exhaustive checks of all 1,954 labelled set partitions on one to five rows, comparing against every constant-per-group rule. The second runs the parent study’s [offline rebuild](../verify.py), checks the projection in the Lean source, recomputes every group, assignment and comparison in Python and compares the record with [results.json](results.json). It does not recheck proof objects.

The third also needs the complete [pinned Lean 4.36.0 distribution](../../formal/README.md). It compiles [Language.lean](Language.lean), [Statements.lean](Statements.lean) and [Compare.lean](Compare.lean) in a temporary directory. The first file can also be checked on its own with Lean. No command downloads judgments or requires a publisher service. Use `--record` only with `--lean` to refresh the result after reviewing a change.

## Inputs

The [protocol](../protocol.md) and the [first](../coding.tsv) and [second](../second/decisions.tsv) decisions are unchanged. The unit is a neutral citation with at least one match. Of 130 in-period citations, 67 have 320 matches. For each, the first wide direct vote is `group == "decision"` in the [published records](../results.json). The second is `second.wide`. The field `direct` concerns only the overrule family. Contextual readings and the separate review of non-matches are outside this calculation.

In the Lean sample `.both` and `.neither` record 11 agreements on yes and 54 on no. The other two rows have a first no and second yes. The two Boolean switches control *Cobalt Data Centre* [2024] UKSC 40 and *Foodrise* [2026] UKSC 37 separately. Both off reproduces the agreed-positive convention. Both on reproduces the second reading. Each single switch gives a further sensitivity check. All four choices retain all 67 rows.

`lexicon` encodes the 16 distinct matched expressions in this sample after the original normalisation and case folding. Codes 10–12 mean forms of *overrule*, 20–26 *depart from*, 30–32 *disapprove*, 40 *wrongly decided* and 50–51 the two forms of *should … be followed*. The vectors use this family order. Repetitions count. No case identifier or position in a document enters any of the seven views as a separate feature. A matched expression can itself include a name between *depart* and *from*.

## Calculations and checks

- `bound` sums the smaller vote count in each group. `by_value` proves the decomposition from the original list, including repeated rows. The next three statements prove the lower bound, its attainment by a majority rule and monotonicity under refinement. A tie is assigned no in the comparison. The two one-number features, overrule presence and total hits, need not determine each other.
- `covers_all` and `least_reading` prove that opening groups containing a yes is optimal for full coverage on the labelled sample. This is a separate objective. The rule selects whole groups in advance. It has no adaptive access to the contents of selected judgments.
- `sharp_scores` checks both minima for all seven views under all four resolutions by kernel reduction. The final three theorems verify the period associated with every positive total, derive the consequence for any matching rule requiring equal totals, and apply it to the five detailed views. Non-overlap in these particular labels is a property of this dataset.
- The transfer calculation uses the other two periods as a single reference set. It opens an omitted judgment if the same feature occurred on a positive in that set. The inclusive variant also opens a feature absent from that set, even if repeated in the omitted year. Each judgment is tested once. The years are 2024, 2025 and 2026 to 1 December.
- [Python](comparison.py) groups the original expressions and family names using dictionaries, and builds the reference sets before inspecting each omitted year. Lean uses the numeric projection and filters rows. The verifier compares 1,876 lines of case identifiers, features, group sizes, votes, majority decisions and selections, plus 28 summary lines. Missing, extra and reordered lines fail. The JSON contains the group members, positive keys, majority disagreements and per-year totals. Its comparison digest covers the complete ordered transcript.
- Ten statement checks fix the claim types. A version requiring distinct rows in the shortest-list theorem must compile and then fail its statement check. Six altered functions must each compile and demonstrably contradict an example proved on the original. The proof export must contain every named theorem and only the three permitted standard axioms. The verifier submits the same export to six [checking programs](../../formal/README.md). To limit peak memory, the closed calculations are split by resolution and the two con-leche family checkers run with `--jobs=1`. They check the mathematics on the encoded data. They cannot verify that an editor interpreted a judgment correctly.
