# How many fixed questions distinguish the twelve checks?

Choose the whole list in advance. Each answer tells us whether the two date conditions hold. All other conditions stay fixed. The [study protocol](../protocol.md) explains the hypothetical checks. The proof concerns neither the correct legal reading nor how a public body answers an application.

| Steps that must take separate days | Minimum | Codes at the minimum, in any order | Codes required even in longer lists |
| --- | ---: | --- | --- |
| Neither | 4 | 0002, 0022, 0111, 1000 | 1000 |
| Full application before decision | 5 | 0001, 0002, 0022, 0112, 1000 | 0001, 0002, 1000 |
| Enquiry before full application | 5 | 0002, 0011, 0022, 0122, 1000 | 0022, 0122, 1000 |
| Both | 6 | 0001, 0002, 0012, 0022, 0122, 1000 | All six |

The first digit counts how many of the ordinary application and grant dates fall on or after 30 October 2024. Read the next three digits as enquiry, full application and decision. Each digit is 0 through 29 April 2025, 1 on 30 April or 2 from 1 May. The five dates occur in that order. The enquiry is on or after 30 October.

## Why the bounds hold

[Windows.lean](Windows.lean) reasons about lists of arbitrary length, including repetitions. Comparing the two ordinary dates with the same decision cut-off of 29 April forces 1000. Three further comparisons all require the ordinary grant to precede 30 October. Each needs a row from a different group.

| Comparison | Possible distinguishing rows |
| --- | --- |
| Full application against decision, by 29 April | 0001, 0002 |
| Full application by 29 against 30 April | 0011, 0012, 0111, 0112 |
| Enquiry against full application, by 30 April | 0022, 0122 |

A strict final step forces both rows of the first group. A strict enquiry step forces both rows of the third. At the minimum there is room for just one row in the middle group. Without 0002, comparing full application by 29 April with decision by 30 April needs 0011 or 0111. Comparing both by 30 April needs 0012 or 0112. Those cannot be the same row. A similar pair forces 0022. The remaining comparisons determine the middle row. Longer lists can behave differently. Allow all ties and 0001, 0011, 0012, 0112, 0122, 1000 work together.

The proof covers any natural-number appointed day D and consecutive inclusive cut-offs C and C+1. With k strict steps, a solution exists exactly when D is positive and D+k ≤ C. Its minimum size is 4+k. The construction places early events at D plus the number of strict steps so far, middle events on C+1 and late events at C+2 plus those steps. The [dated examples](../cases.json) use other representatives of the same codes. Calendar conversion is checked in Python.

## Reproduce

From this directory, run the first command for the frozen register. The second uses [Lean 4.36.0 and the six export checkers](../../../../formal/).

```sh
python3 -B -S verify.py
python3 -B -S verify.py --lean /path/to/lean
```

The full run checks [14 independently stated types](Statements.lean), compares 360 answers and all four catalogues with the fixed-list experiment, tests four changes to the checks and rejects an extra premise. It exports all 14 proofs with their dependencies. Use `--record` with `--lean` only to refresh [the register](results.json) deliberately. The separate adaptive experiment is outside these proofs.
