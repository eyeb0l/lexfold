# Can two links agree and still take the reader to the wrong paragraph?

Start at the fuel for a car in [section 114(2)(b)](../evidence/4.html.gz). F3 prints a reference to that row and another to [Schedule 2 paragraph 19(b)](../evidence/15.html.gz). Both supplied paths end in (c). The instruction at 19(c) really does concern (c), the row about a van. The same exchange runs the other way at F6.

| Printed position | Attached note | Letters in the two citations | Letters in the two paths | Host named by the instruction at the second path |
| --- | --- | --- | --- | --- |
| (a) | F2 | a, a | a, a | a |
| (b) | F3 | b, b | c, c | c |
| (c) | F6 | c, c | b, b | b |
| (d) | F8 | d, d | d, d | d |

The two captures are the Income Tax (Earnings and Pensions) Act 2003 at 1 January 2025 and the Finance Act 2017 as enacted. The [record](results.json) keeps the path, title and printed text of each citation, together with its marker, return link identifier and heading identifier. Paragraph (d) has the heading identifier `section-114-d`. We read its printed letter within subsection (2). The [extension](../extension.md) distinguishes these observations from requests to the service. The proof concerns the positions encoded in the paths. It makes no claim about redirects, fragment handling, commencement or legal effect.

## Which questions survive the exchange?

All four instructions replace “the cash equivalent of” with “an amount in respect of”. A reader asking for the replacement words gets the same answer from either middle instruction. A reader asking which paragraph that instruction amends gets a different answer.

Suppose a check inventories the pairs without their row names. It requires every expected pair exactly once. Each row also passes a comparison between the two destinations. We can additionally check a property at every position, such as the replacement words, and compare selected destinations directly with their own printed positions.

[The proof](Destinations.lean) gives the following limits for any set of rows, given one expected instruction per host. Different hosts may share an instruction.

* **Inventory.** The tables with the required pairs are exactly the common permutations of the two columns. With this inventory, matching the first destination to the row certifies both. Checking the second alone also works if different hosts require different instructions.
* **Named question.** A checked row is fixed. Any unchecked row can carry the pair of any unchecked row with the same property. Swapping just those two rows constructs a witness. The answer is determined exactly when it is constant on the possible pairs. If two answers differ, every predictor restricted to the report in `report_iff` must fail on some passing table.
* **Whole table.** For each property value leave at most one row unchecked. This condition is necessary and sufficient for every passing table to agree with the expected table. If all rows have the same property, three successful direct checks suffice for four positions. A duplicated pair would defeat this inference without the inventory requirement.

Here checking either (b) or (c) exposes the observed exchange. Checking only (a) and (d) leaves exactly two possible answers for the pair at (b). The last two claims, `missed_iff` and `middle_question`, distinguish detecting this particular error from certifying the whole table. They assume the independent reading of the four instructions is correct.

## Reproduce the comparison

[Python](arrows.py) locates each printed row and the marker immediately before the substitution, follows its internal identifier to the note, checks the return link and reads each label separately from the full address. It reads the opening of paragraph 19 and the named host and substitution in each instruction independently. [Lean](Trace.lean) prints the same row fields, translating the model’s two named phrases into text. The proof starts from the transcribed data. The parser, the transcription and the identification of the applicable passages remain separate checks.

The trace also compares 65,536 assignments of four letters to eight paths, including duplicates. There are 576 with both separate inventories, 256 with agreement within every row and 24 with the complete paired inventory. Of the 24, only one aligns everywhere. For each common permutation there are 16 possible binary property assignments and 16 sets of individual checks. The further 6,144 comparisons test the passing tables, the possible pairs at every position and the condition for uniqueness. Python collects answers from surviving tables while Lean evaluates the proved criteria. These are counts in the grid, with no estimate of prevalence.

[Five controls](verify.py) include an extra premise rejected by the [fixed statements](Statements.lean), a trace that copies the printed labels into the path fields and three explicit counterexamples. The counterexamples test shared instructions, duplicate destinations and a property that distinguishes every row. The [tests](test_destinations.py) also vary the original markup and check every equality pattern on four rows.

Run from the repository root with Python 3.11 or later. The last command also needs the [pinned Lean release and six export checkers](../../../../../docs/REPLAY.md).

```sh
python3 -BS research/verification/intervals/destinations/model/verify.py
python3 -BS -m unittest discover -s research/verification/intervals/destinations/model
python3 -BS research/verification/intervals/destinations/model/verify.py --lean /path/to/bin/lean
```

The first command checks the offline record and recalculates the comparisons. Only the last repeats the proof checks and controls. Add `--record` to that command to replace the record after reviewing changes.
