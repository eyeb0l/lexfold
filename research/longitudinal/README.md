# The missing column in the FOI tables

[Read the article](essay.md) · [Inspect the panel](panel.csv) · [Check the figures and proof receipts](results.json) · [Find the original files](evidence/manifest.json)

The question is whether a higher recorded timeliness rate entails a higher share of requests with both a timely classification and a chosen initial outcome. We use the same request population for both columns. We can bound the overlap without guessing that the columns are independent.

The panel runs from July–September 2023 to April–June 2026, twelve consecutive quarters. The first is the starting point of [Lexfold’s original comparison](../chapters/timeliness.md). The last is the latest quarterly return in the [Cabinet Office collection](https://www.gov.uk/government/collections/freedom-of-information-statistics) as observed on 13 December 2026. The [16 September bulletin](https://www.gov.uk/government/statistics/freedom-of-information-statistics-april-to-june-2026/freedom-of-information-statistics-april-to-june-2026-bulletin) gives 16 December 2026 as the next publication date.

## Reproduce from the archive

From the project root, using Python 3.11 or later and the standard library, run

```sh
python3 research/longitudinal/analyse.py
python3 research/longitudinal/verify.py
python3 -m unittest discover -s research/longitudinal -q
```

The first command compares the full recalculation and the spreadsheet export with the saved outputs. The second also checks the proof inputs, source code and receipts and enumerates small tables. Neither invokes Lean. For a fresh proof replay, use the complete pinned release of Lean 4.36.0.

```sh
python3 research/longitudinal/verify.py --lean /path/to/lean
```

Add `--record` to the last command only to write a new edition of both outputs after a successful proof run. The scripts share the release and export checker in [the formal study](../formal/verify.py) and the original 78-row [two-quarter comparison](../information/evidence/foi-timeliness.csv). No network connection is needed for any check.

For an independent observation, run `python3 research/longitudinal/capture.py /path/to/new-directory`. This fetches the fixed set of releases, not future quarters. Compare the original and retained SHA-256 digests with the archive. An upstream change in the HTML or a Cabinet Office revision may require inspection. Never overwrite an older observation when testing a live publication.

## Source checks and normalisation

The [manifest](evidence/manifest.json) provides the release page, publication and update dates, individual attachment URLs, observation times, uncompressed digests of the retained files and SHA-256 digests and byte counts of the original downloads. Each release contributes four captures.

| Capture | What is retained | Check |
| --- | --- | --- |
| GOV.UK Content API | Complete publication record | Match the release slug, dates, attachment URL and advertised size. |
| CSV | Complete April–June 2026 file. For the preceding eleven releases, all rows within the study window up to that quarter and the first 21 fields, including the original count spellings. | Check each of the 17 count fields, including the repeated eligible and pending counts. Recompute percentages. |
| ODS workbook | Unchanged `content.xml` from the ZIP container | Check the 39 body rows and all-bodies total in worksheets 1, 3 and 5 against each release’s own CSV. Read notes 1 and 6 for the monitoring month and archival timing basis. |
| Bulletin | Exact scope table from the Content API’s HTML body | Link each agency listed as included in its parent’s return to that department. Compare adjacent lists. |

[The National Archives’ own tables](https://www.nationalarchives.gov.uk/freedom-of-information/performance-and-steps-for-improvement/) supply the 2025 breakdown by request type. The two unmodified HTML tables are wrapped in a single XML element. These are rounded rates. Their quarterly receipt totals exceed the Cabinet Office’s by 1, 0, 2 and 1 respectively. They are contextual checks and never replace Cabinet Office counts.

There are 40 raw reporting names in the quarterly series. We link the Department for Levelling Up, Housing and Communities to the Ministry of Housing, Communities and Local Government following its [documented renaming](https://www.gov.uk/government/publications/mhclg-annual-report-and-accounts-2023-to-2024) in July 2024. Each of 39 resulting labels is present once with a positive denominator in every quarter. No other entry or exit appears at this level. The 2024 annual data also contain two additional zero-filled rows, excluded from rate calculations.

A stable reporting label need not imply a stable remit. Five parents have at least one change in the list of agencies under their returns. These are the Cabinet Office, the Department for Education, the Department for Work and Pensions, HM Treasury and the Ministry of Defence. The `stable_others` sensitivity excludes them, the renamed ministry and The National Archives. It retains 32 bodies. A list change can simply reflect a different description. An unchanged list can miss a transfer of work. See `audit.scope_changes` for each addition and removal.

## Checking revisions

The 12 CSV files provide 3,042 body-quarter appearances in the study window, including repeated history. All 468 body-quarters match their own workbook on the selected counts. These are different formats from one publisher and share upstream returns.

Comparing all appearances to the [April–June 2026 dataset](https://assets.publishing.service.gov.uk/media/6aa2be9b9f95f408139c6637/foi-statistics-q2-2026-published-data.csv), we find four earlier housing labels in the [October–December 2025 CSV](https://assets.publishing.service.gov.uk/media/6aa2c56292e72b8ac437f124/foi-statistics-q4-2025-published-data.csv) already using the newer name. One body-quarter differs numerically. That file reports 248 permitted extensions and 3,101 late cases at the Archives for the **last quarter of 2024**. The [corresponding 2024 release](https://assets.publishing.service.gov.uk/media/67fe6c50b73354468d1354a6/foi-statistics-q4-2024-published-data.csv) and the final file show 213 and 3,136. Substituting the other count moves 35 requests between timing categories. It leaves the six sign reversals unchanged. The cause is unestablished. These are the copies served on the observation date. An earlier release page can link to a subsequently updated attachment.

For 2024 and 2025, `calendar_years` reports three calculations. The first uses the annual counts in the last CSV. The second keeps the four quarterly rows per body. The third adds each body’s four rows before calculating limits. Only the last two have identical underlying totals. The 2025 loss of 3,225 from the lower limit when quarter labels disappear comprises 3,133 cases at the Archives and 92 at the Health and Safety Executive. These are changes to the minimum feasible count. They are not observed missed releases.

The [revised annual workbook](https://assets.publishing.service.gov.uk/media/6aa2c12462ec7fe7bedf5389/foi_statistics_2025_statistical_tables_V2.ods) records a separate correction. Its `Full_Revisions` sheet changes HM Land Registry’s 2025 deadline-met count from 223 to 239 and its late count from 33 to 17. Both revised figures match the annual rows used here. This does not account for all differences from quarterly reporting. The [Cabinet Office’s revisions note](https://www.gov.uk/government/statistics/freedom-of-information-statistics-april-to-june-2026/freedom-of-information-statistics-april-to-june-2026-bulletin) explains why annual figures can differ.

## Read the counts

Each [spreadsheet row](panel.csv) is a named body in one quarter. There are 468 rows plus the header. The 25 columns contain two labels and 23 non-negative integer counts. No cell contains a formula. The harmonised housing name is used throughout. The underlying data come from the Cabinet Office. The type-specific checks come from The National Archives. The study contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

- `received` includes `held` cases, meaning on hold or lapsed. Excluding them gives `eligible`, which equals both `processed + pending` and `met + extended + late`. `timely` is `met + extended`. `eir` reports environmental information requests, a subset of receipts. The timing measure combines regimes. The Archives’ published reporting basis for archived information allows 30 working days despite the general 20-day label.
- `advice` covers advice and assistance. `absent` means information not held. Add these two counts to `resolvable` to recover the eligible denominator. The resolvable category comprises `full` grants, `partial` withholdings, cases wholly `withheld` and `pending` cases. The workbook includes procedural refusals among full withholdings. It provisionally counts unresolved cases as resolvable. Treatment under the Environmental Information Regulations can differ. See the [bulletin, sections 3 and 4](https://www.gov.uk/government/statistics/freedom-of-information-statistics-april-to-june-2026/freedom-of-information-statistics-april-to-june-2026-bulletin).
- `broad` selects `full + partial`. `full` selects grants in full alone. Suffixes `_lo` and `_hi` are limits on the number both selected and in time. Suffix `_closed_lo` gives the additional lower limit if all cases in the first timing column were processed. `pending_timely_min` is the minimum count that could be both pending and in time. All are counts on the same eligible denominator.

The rates in [the results](results.json) weight bodies by eligible requests in the relevant quarter. For each pair we also hold body shares at the first quarter, the second or the entire panel, or give every body equal weight. A further check removes the extension column from the numerator. A separate sensitivity divides by all receipts while keeping the numerator unchanged. This last convention gives five reversals instead of six. It changes the sign of the first-quarter 2024 to first-quarter 2025 headline. It is not the Cabinet Office definition. The eight comparisons reuse data and are descriptive. No sampling confidence, forecast or causal interpretation is attached to them. Signs and bounds are calculated with integers or exact fractions before display rounding.

## Why the limits are sharp

For one return let `m`, `e` and `l` be the timing counts, `s` the chosen outcomes and `p` pending cases. The nine cells in [the proof](Overlap.lean) distribute each timing category across selected, pending and other processed requests. The number selected and in time has upper limit `min(s, m + e)` and lower limit `max(0, s − l)`. Requiring all of `m` to have finished adds `s + p − e − l` to the list of candidate lower limits. The extra assumption is tested separately and does not require pending cases to be late.

The proof supplies a feasible table for every integer in each interval whenever the totals fit. It verifies that keeping a grouping cannot widen the interval. The table for one body places no constraints on other bodies, so sums of like endpoints are attainable. No cross-quarter constraint, hidden identifier, causal mechanism or legal classification is supplied to the proof. The measured overlap refers to the recorded timing category and the initial outcome at monitoring. It cannot tell whether useful information arrived within a universal number of days.

[Statements.lean](Statements.lean) fixes the types of all eight theorems. The six checkers and their permitted axiom set are recorded alongside the results. [Evaluate.lean](Evaluate.lean) returns three numerical witnesses for each of two outcome choices in every quarterly return. Python re-adds all nine cells and compares the results with its separate calculations. This yields 2,808 constructed tables, including repeated endpoints where the restrictions coincide. Four wrong rules receive concrete counterexamples. An independent enumeration visits all 11,440 non-negative three-by-three tables with at most seven cases, checking 5,322 combinations of count margins and restriction. The enumeration is a finite control. The Lean theorem ranges over all natural counts.
