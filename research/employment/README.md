# Who paid the helper?

[The article](essay.md) examines a published UK tax decision table alongside a dispute about the inputs to an online check in an English employment case. [The results](results.json) include the matched routes, every differing adjacent comparison, all 24 settings for the involvement questions, every partition of the hypothetical records and the proof receipts.

The publication cut-off is **1 December 2026**. We inspected the material on **13 December 2026**. The [HMRC release](https://www.gov.uk/government/publications/check-employment-status-for-tax-cest-2019-enhancement) dates the [logic workbook](https://assets.publishing.service.gov.uk/media/68120076eb665b24fe008558/Check_Employment_Status_For_Tax_tool_logic.ods) to **30 April 2025**. This is the publicly linked table we could verify. Neither it nor the [service guidance and update history](https://www.gov.uk/guidance/check-employment-status-for-tax) supplies a deployment record tying these cells to a particular live session. We did not run an older engine, submit a form or obtain anyone’s answers.

## Reproduce the study

Run from the repository root with Python 3.11 or later. The first two commands use the standard library and the files in the research archive. They need no network access or installed office suite.

```sh
python3 research/employment/test_employment.py
python3 research/employment/verify.py
python3 research/employment/verify.py --lean /path/to/lean
```

The 20 tests cover the workbook, a hand trace, changes to both final sheets at once, corrections, receipt drift and text boundaries. The default verifier recomputes the study and compares the source and proof files with the saved record. It does not recheck proof terms or retrieve the judgment.

The third command uses the complete [pinned Lean 4.36.0 distribution](../formal/README.md), commit `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`. It compiles in a temporary directory, checks [the independent statements](Locks.lean), compares [32 Lean rows](Compare.lean) with the workbook and replays all eight theorem roots through the six bundled checkers. The exported dependencies use only `propext` and `Quot.sound`. Add `--record` only to replace the checked result after a full proof run. This does not refresh the dated source receipts.

## Follow the answers

The [original spreadsheet](evidence/tool-logic.ods) has SHA-256 `effb7466fe8ac4b62ee42b8a4388f0f85bb3186cffc0953a9b38befc8c5196ae`. [The reader](workbook.py) verifies this digest and reads literal values in `content.xml`, collapsing whitespace. The populated cells and rows occur once. The repeated empty padding is excluded. The workbook contains no cell formulae to evaluate.

[The starting answers](example.json) are a fictional direct engagement with an identified worker. Every question sheet has one exact matching column, including its unselected questions. A null means that neither answer was selected, or that no option was selected on a longer question. It never means No. To get the second record change only `paid_helper` to Yes. The explicit routes and printed cells below are sufficient to check the result by hand.

| Sheet | Printed route or output | What to check |
| --- | --- | --- |
| `Personal_Service` | 8 and 7 | K4, K7, K12 give High at K13. J4, J7, J11 give Medium at J13. A substitute has never been sent and the client can refuse one. |
| `Control_` | 98 | Rows 2, 5, 9 and 13 are selected. The company can reassign the work and set method, hours and location. Row 17 gives High. |
| `Financial_Risk` | 75 | Rows 3, 5, 7, 8, 12 and 19. Only other costs are significant, the fee is per piece and there is no duty to correct work. Row 20 gives Medium. |
| `Worker_Involvement` | 3 | Rows 3, 5 and 6. No corporate benefits, no management duties for the company, introduced as working for it. F10 gives Medium. |
| `WC-_Restrictions`, `WC-_Rights`, `WC-_Series_of_Contracts`, `WC-_Working_Time`, `WC-Similar_Work` | 3, 4, 6, 1, 1 | Free to take other work without permission. No ownership rights. First contract, outside a series, with no extension. Most available time, with similar self-employed work for others in the preceding year. The five outputs are 3, 4, 2, 1, 1. |
| `WC_Summary` | Output 137 | Rows 2–6 give those five numbers. Row 7 gives Medium. All 144 possible output tuples occur once. |
| `Matrix_of_matrices` | 41 and 56 | AR14 is undecided and BG14 gives the joint employment label. Compare rows 2–13 first. |
| `Summary_of_Routes` | 41 and 56 | AP7 and BE7 give the same results. The summary starts its route columns two cells earlier. |

These are the headings in this workbook, including the trailing underscore in `Control_`. [HMRC’s example of substantial help](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11055), particularly bullets 2 and 4, supplies only the contrast about hiring and paying Jack. The cost assumption is independent of Jack’s fee, following [ESM11105, example, second bullet](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11105). The control assumptions include a choice of sites for the client. The work can be carried out at more than one. No one is asked to arrange facts to secure a result.

The same helper answer occurs in four matched pairs. Changing No to Yes leaves the personal service rating at Medium on 4 to 3 and 6 to 5. It moves from High to Medium on 8 to 7 and 10 to 9. Routes 11 to 13 have no helper answer selected. The workbook alone does not establish which person saw each question. [ESM11006](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11006), opening and hiring organisation paragraphs, distinguishes role wording from the extra information available about an identified worker. Our study does not model an unidentified worker, an early exit or the introductory eligibility questions.

## How far does the result travel?

[The comparison](compare_tables.py) matches all five bands and the outcome across `Matrix_of_matrices` and `Summary_of_Routes`. It treats the summary’s Part & Parcel as Worker Involvement and Business on own account as Worker's Contract. It reads the rating separately from any printed Emp or SE suffix. These are two views in one file. Agreement provides a transcription check only.

The 72 columns form a complete 2 × 2 × 2 × 3 × 3 table. As a sensitivity check we compare neighbours in five specified directions. Personal service and control each move from Medium to High, financial risk from Medium to Low, involvement from Low through Medium to High and contract from High through Medium to Low. These are directions chosen for analysis. There is no assumption that undecided lies halfway between two legal outcomes. Of 204 comparisons, 65 change the result. Only personal service route 56 to 41 moves from the employment label to undecided in these directions. The article follows the same comparison in reverse to ask what happens on paying for help. Neither the combinations nor the edges are weighted by actual usage.

For involvement alone, the six partial columns in `Worker_Involvement` give an exact partition when every unselected field is allowed to take any of its answers. The first two routes produce High. Routes 3 and 5 give Medium, routes 4 and 6 Low. Compare [ESM11125, benefits](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11125), [ESM11130, first two paragraphs and Terry’s example](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11130) and [ESM11135, Cora’s four examples](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11135). An introduction can carry other information even where it makes no difference to the output. [ESM11170](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11170) describes the actual outputs and retention options.

[The Lean argument](Corrections.lean) assumes a complete record before the context and correction are chosen. A reviewer may leave both fields alone or set benefits, management or both to No, independently of their original values. It does not model changes to the introduction, new positive evidence, an unknown answer or disagreements over the correct classification. A set-to-No operation is a stress test. A disputed fact ordinarily needs enquiry.

The Python calculation groups the 16 possible complete records by equality of the results they would give under every permitted operation in all 24 settings. Four operations give 1,536 lookups. The two pairs of introduction answers reduce to a single distinction for these purposes. [The proof](Corrections.lean) gives an explicit way to store and read each summary. For the lower bound it constructs an injection from 3, 7 or 8 values into **any** representation that can reproduce the required answers under a table distinguishing the bands. Each value has a witness. No single fixed setting distinguishes all three bands. Of the 276 pairs of settings, 12 distinguish all three, six even after excluding both settings in the article. The lower bound need not hold for a single case with fixed other ratings or where asking again is allowed.

Two weaker statements must compile and then fail the original type checks. Requiring both positive answers for High or ignoring a single correction must break the named proof. Reversing both responses for Medium in the article’s two rows must still pass every theorem and statement check. That change breaks exactly nine of the 32 comparisons with the workbook. A proof of sufficient information cannot establish that a chosen decision table is correct.

## Which version did the tribunal see?

The [tribunal record](https://www.gov.uk/employment-tribunal-decisions/mr-m-cope-v-ramsay-health-care-uk-operations-ltd-2407426-slash-2024) gives 16 December 2025 as the decision date. The [corrected reasons](https://assets.publishing.service.gov.uk/media/6ab123e6ce3f006bd4346d77/Mr_M_Cope_v_Ramsay_Health_Care_UK_Operations_Limited_-_2407426.2024_Corr.pdf) refer at paragraph 60 to an April 2025 online check. They identify neither the day nor the precise tool edition. They also describe earlier status statements. We do not attribute a completed CEST route to the claimant. Compare paragraphs 3, 44–46, 60–61, 110 and 117–120. The [manual’s approved pool example](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11045) helps explain why the evidence about arranging cover matters independently of the power to reject a substitute.

The [original reasons](https://assets.publishing.service.gov.uk/media/69f488444b0f7395324fbbe3/Mr_M_Cope_v_Ramsay_Health_Care_UK_Operations_Limited_-_2407426_2024_-_Reasons.pdf#page=26) were published on 5 May 2026. The [Rule 67 certificate](https://assets.publishing.service.gov.uk/media/6ab123b93f8e4e96a6a66ac1/Mr_M_Cope_v_Ramsay_Health_Care_UK_Operations_Limited_-_2407426-2024.pdf) was approved on 19 August and sent on 14 September. The certificate and the corrected reasons were published on 22 September. Paragraph 110 moves from page 26 to page 27. The correction changes what the respondent conceded. The decision about employee status stands separately from the procedural position on worker status.

[The observations](evidence/observations.json) record the publication addresses and SHA-256 of each response. No tribunal files or guidance pages are distributed. [The source check](evidence.py) removes the leading page number on each page of the reasons, deletes whitespace and compares case-sensitive UTF-8 text digests. From paragraph 1 to just before 110, including intervening headings, all 61,432 characters match. Paragraph 110 changes from 706 to 882 characters. The 7,336 characters from paragraph 111 to the heading before paragraph 121 match. This comparison is limited to those ranges. It excludes the later qualifying disclosure discussion, where footnote placement complicates a text comparison.

For a fresh comparison, use curl and `pypdf==6.16.1`. The command below makes 15 public requests. It checks the linked files, PDF pages, selected phrases and source digests. Manual checks cover the article and use the overall manual date shown in the header. HTML with different response bytes but unchanged normalised text is reported separately. Add `--candidate PATH` to write a separate observation to a new file.

```sh
python3 research/employment/evidence.py --compare-live
```

The spreadsheet and HMRC guidance are Crown copyright. Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The worked extensions, modelling choices and conclusions are our own.
