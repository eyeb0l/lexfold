# Two convictions on the same day

The [study](essay.md) compares [DR-SENT-01](../../institutions/data.json) with section 2 of the Sentencing Act 2020. It then asks which surcharge table to consult for two offences dealt with together. The baseline is 1 January 2025 in England and Wales.

## Reproduce the checks

From the repository root, or after extracting `research-materials.zip` and `official-captures.zip` into the same directory, run these commands with Python 3.11 or later. They use the standard library and need no network access.

```sh
python3 -B -S research/models/convictions/verify.py
python3 -B -S -m unittest discover -s research/models/convictions -p 'test_*.py'
```

The first command checks the draft, sources, selected passages, examples, named claims, model files and regenerated calendar results against [the recorded run](results.json). The second runs [28 tests](test_convictions.py), including deliberate changes to private copies of the evidence. They also check the article’s legislation links and table, and the proof reader’s five examples, ten theorem headers and line numbers. Neither command executes Lean or renders the website.

To rebuild the proofs, use the complete [Lean 4.36.0 release](https://github.com/leanprover/lean4/releases/tag/v4.36.0), commit `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`. The [shared verifier](../../formal/README.md) uses six checking programs shipped with that release.

```sh
python3 -B -S research/models/convictions/verify.py --lean /path/to/lean-4.36.0/bin/lean
```

This builds in a temporary directory. [Statements.lean](Statements.lean) fixes the required types of all ten theorems. A weaker comparison that requires a known conviction date must still compile, then fail the original type check. For each of nine altered rules Lean must prove a concrete answer for the original and its negation for the variant. A compilation error cannot count as a counterexample. The six checkers examine the same proof export, allowing only `propext`, `Classical.choice` and `Quot.sound`. Use `--record` only with `--lean` after reviewing changes. It replaces the result file.

## Check the sources

[Eleven local captures](evidence/manifest.json) accompany [three shared captures](../../changes/evidence/manifest.json) and the [whole dated Sentencing Act](../../../data/raw/ukpga-2020-17.xml.gz). [records.py](records.py) checks the uncompressed bytes, identifiers, versions, provision numbers and selected wording. It compares sections 2, 42, 43 and 416 in the whole Act with the separate fragments. The shared source hashes are fixed independently of their receipts. A live re-fetch with `capture.py /path/to/new/directory` is optional and covers only the eleven local documents. Responses can change.

The checks include the introductory words of each saving. Reversing “do not apply” would leave both subparagraphs intact. The extractor requires table 2 in the relevant schedule, the adult table layout and the conditional discharge row with a pound sign. Table 3 for organisations gives exactly the same £21, £22 and £26. One test swaps in its contents under the adult heading. A check of the amount alone would pass.

## What the comparison establishes

[Entries.lean](Entries.lean) encodes two readings chosen by the authors. The first protects the original conviction even when the court must treat someone as just convicted. The draft uses the original date directly. We distinguish dealing with the offence from dealing later with its sentence. A hearing before commencement is outside the comparison. Otherwise, a missing original date or one after the hearing gets its own status. These are study conventions. Section 2 alone cannot establish that the Code applies.

The table comparison assumes one individual aged at least 18 at **each offence**, ordinary conditional discharges, convictions from 1 December 2020 and the same grouping throughout. Offences fall between 28 June 2019 and 1 January 2025 and precede or coincide with the relevant convictions. The model selects a schedule by index. It assumes the disposal is available under section 80. Section 42(5)(a) separately excludes absolute discharge, and section 42(3) requires a reduction, possibly to nil, in the specified insufficient-means cases. The proof decides neither liability nor the sum payable.

[Compare.lean](Compare.lean) and [replay.py](replay.py) generate 712 labelled rows. The full replay compares them exactly.

| Question | Inputs | Rows |
| --- | --- | ---: |
| Section 2 | Four hearing dates × eight conviction records × two kinds of dealing × both settings of the deeming flag | 128 |
| Schedule | Every ordered group of one to three offences on eight dates, including repetitions and 29 February | 584 |

Lean orders natural numbers written as YYYYMMDD. It does no calendar arithmetic or joint validation of the two sets of inputs. Python looks up each offence separately and takes the lowest schedule index. The tests independently check the groups by applying the successive savings. Python also visits every day in each of the 36 closed ranges formed by the eight endpoints, including equal pairs. Fifteen stay within one schedule. The 16–17 and 16–30 June 2022 examples are checked separately. These finite examples supply no estimate of how often the problem arises.
