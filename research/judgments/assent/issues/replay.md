# Checking the Rukhadze study

The [case note](README.md) presents one interpretation. The [protocol](protocol.md) set the questions and rules before the detailed reading. The thirteen precise formulations, paragraph choices and six answer categories developed during that reading. The case and its unanimous result were already known. The readings, the Python calculation and the Lean model share one authoring process. Agreement between implementations checks transcription and counting. It cannot detect a shared error in interpreting the law.

## Offline

From the repository root, with Python 3.11 or later, run the following commands.

```sh
python3 -B -S research/judgments/assent/issues/verify.py
python3 -B -S -m unittest discover -s research/judgments/assent/issues
```

The [ledger](ledger.py) joins four writers to the [byline register](../headings/register.json), rejects overlapping or qualified joins here, and checks every cited paragraph against its writer’s section. It cross-checks the four express votes for dismissal against [blue](../blue.json) and [green](../green.json). The two passes supply no labels on the other twelve issues. [Positions](positions.json) records 52 readings and 184 paragraph references to 116 distinct paragraphs. A reference can mark a contrary or limiting passage. No paragraph is assigned to Rose on *Murad* because her reasons contain no discussion of the result there.

[Results](results.json) stores the page map, counts, proof inventory and evidence hashes. The default check recomputes these from the stored inputs. It does not invoke Lean, read a fresh judgment or contact the Court. The [tests](test_issues.py) include moving a vote between writers without changing a total, importing someone else’s paragraph, losing a named agreement, changing a page break with the text length fixed, and reversing the conditional in paragraph 48.

## Reading the count

For a panel of size *N*, with *s* known affirmatives and *u* unknown seats, support is guaranteed to exceed half exactly when 2*s* > *N*. It can exceed half exactly when 2(*s* + *u*) > *N*. An observed reservation or silence is a known non-affirmative for that calculation. The unknown seats in the exercise arise only when we hide information.

Keep the four writers fixed on the preferred explanation. Allow each masked seat to favour enforcement, favour a remedy or withhold a preference. The [calculation](ledger.py) enumerates the eight subsets of the three actual joins. At each size, the totals are identical whichever names are known.

| Actual joins retained | Assignments | Enforcement majority | Remedy majority | Neither |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 27 | 1 | 7 | 19 |
| 1 | 9 | 1 | 1 | 7 |
| 2 | 3 | 1 | 0 | 2 |
| 3 | 1 | 1 | 0 | 0 |

A different exercise holds the joins fixed. On the proposed profit share, permit or withhold the inference separately for Briggs and Rose. With binary indicators *b* and *r* for those choices, the count is 2 + 4*b* + *r*. This treats each byline as a group. Separating one of the three judges from Briggs on this point would need a different attribution rule and fresh support in the text.

## Proof replay

Use the [project toolchain](../../../formal/lean-toolchain) and the executables named in the [shared verification suite](../../../formal/verify.py). The following command uses Lean 4.36.0 at commit `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`.

```sh
python3 -B -S research/judgments/assent/issues/verify.py --lean /path/to/lean
```

[Assent.lean](Assent.lean) imports only Init. It proves both general bounds, covers every assignment to the three named seats, and shows why no function of the seven dismissals and four writers’ preferences can return the correct majority for every assignment. Its last theorem checks all four ways of inferring application to the proposed deal. The [statement checks](Statements.lean) fix the types of all eleven theorems. [Trace.lean](Trace.lean) supplies 46 comparisons with Python, comprising thirteen issue rows, 27 assignments, two changes in how passages are read and four separate combinations of the inferences.

The [verifier](verify.py) first changes Briggs’s preference in a temporary copy. It requires the panel theorem to fail and proves its negation and the changed majority in the altered model. Then it adds a premise of type `True`. The revised theorem compiles on its own and fails the independent type check. The extra premise changes the signature without changing the logical force of the assertion. The original proof export is inspected for all eleven names and the standard Lean dependencies `propext`, `Classical.choice` and `Quot.sound`. The recorded run passed leanchecker, leanchecker-paranoid, lean4lean, nanoda_bin, con-leche and con-ron. These tools inspect the same export. None assesses the legal readings.

## Finding the passages

[The HTML judgment](https://supremecourt.uk/cases/judgments/uksc-2023-0062) and [the 113-page PDF](https://supremecourt.uk/uploads/uksc_2023_0062_judgment_a35adc34ac.pdf) were observed on 13 December 2026. The stored [lengths](lengths.json) and [mapping code](page_map.py) locate each numbered paragraph’s **start** on the printed page. Paragraph 238 starts on page 83 and subdivisions (vi) to (ix) start on page 84. Two occurrences of the label 42 in material quoted at 312 do not restart the judgment’s numbering.

The alignment omits the HTML term heading, the first two PDF pages and the numbered running folios. It applies Unicode NFKD, keeps letters and numbers and folds case. Both PDF extractions and the HTML then give the same sequence of 236,356 characters. This tests order and page boundaries. Punctuation or typography differences can disappear, and all versions can share a source error.

For example, [paragraph 13, page 6](https://supremecourt.uk/uploads/uksc_2023_0062_judgment_a35adc34ac.pdf#page=6) gives the liability judgment’s EWHC number as 2018. Paragraphs [241, page 85](https://supremecourt.uk/uploads/uksc_2023_0062_judgment_a35adc34ac.pdf#page=85), [265, page 93](https://supremecourt.uk/uploads/uksc_2023_0062_judgment_a35adc34ac.pdf#page=93) and [314, page 107](https://supremecourt.uk/uploads/uksc_2023_0062_judgment_a35adc34ac.pdf#page=107) give 2918 with the same parallel report. The [High Court judgment](https://caselaw.nationalarchives.gov.uk/ewhc/comm/2018/2918) identifies itself as [2018] EWHC 2918 (Comm). The register preserves the discrepancy.

With local copies matching the two recorded digests, put `uksc-2023-0062.html` in `observed/` and `uksc-2023-0062.pdf` in `editions/` under one directory. The recorded extraction used pypdf 6.16.1 and pypdfium2 5.7.1.

```sh
python3 -B research/judgments/assent/issues/verify.py --originals /path/to/court
```

The two replay options can be combined. Replacing the released results with `--record` requires both. The article and lower court decisions cited in the note were consulted separately and do not enter these mechanical checks. No court judgment text is distributed in this directory.
