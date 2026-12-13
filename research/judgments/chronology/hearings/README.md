# When did the Court hear each appeal?

The 130 judgments in the [parent study](../../results.json) give 218 hearing days when counted separately for each judgment. The covers list one day for 54 judgments, two for 65, three for 10 and four for one. Every cover gives a hearing date and a date for the judgment. None describes determination on the papers. All 130 delivery dates agree with the parent record, the Court’s lead case page and every linked HTML judgment header.

The [chronology protocol](../protocol.md) asks what would change if the available material were frozen at the hearing. Use the last date printed on the cover for the main comparison and the first for the sensitivity check. The distinction is especially clear in [*El-Khouri*, paragraph 35](https://supremecourt.uk/cases/judgments/uksc-2023-0127). The Court sat on 9 October 2024 and resumed on 18 November. Counting every intervening date would add 39 fictitious sitting days. The Court also considered supplemental written cases.

## Where the listings need interpretation

| Judgment | What the sources establish | Treatment |
| --- | --- | --- |
| [2024] UKSC 42 | The [cover](https://supremecourt.uk/uploads/uksc_2023_0043_0044_judgment_a6baa5ca62.pdf#page=1) gives 15 and 16 October 2024. The listings and recording headings for [LA Micro](https://supremecourt.uk/cases/uksc-2023-0043) and [Frenkel](https://supremecourt.uk/cases/uksc-2023-0044) give 16 and 17 October. | Retain the cover and test both later endpoints. The public records conflict. |
| [2025] UKSC 30 | [Shvidler](https://supremecourt.uk/cases/uksc-2024-0045) was heard on 15 January 2025 and [Dalston](https://supremecourt.uk/cases/uksc-2024-0055) on 16 January. | Use both days for the [joint judgment](https://supremecourt.uk/uploads/uksc_2024_0045_0055_judgment_b490db4480.pdf#page=1). Keep the components for appeal-specific checks. |
| [2026] UKSC 17 | The [cover](https://supremecourt.uk/uploads/uksc_2024_0122_0123_judgment_218d13ab88.pdf#page=1) and [HFFX](https://supremecourt.uk/cases/uksc-2024-0122) give 17 to 19 June 2025. [Atkins](https://supremecourt.uk/cases/uksc-2024-0123) puts a half day dated 19 May after 17 and 18 June. Its recording heading repeats May. | Preserve the anomalous listing in source order. Its earliest and latest dates are 19 May and 18 June. Treat those bounds as a sensitivity check only. |

The [case page](https://supremecourt.uk/cases/uksc-2024-0111) for [2025] UKSC 1 has no recording headings. Its hearing date agrees with the [cover](https://supremecourt.uk/uploads/uksc_2024_0111_judgment_updated_b9c7054703.pdf#page=1). A recording heading is evidence of what the site lists. The recordings were not watched. Case pages, judgment headers and recordings can draw on the same underlying metadata.

## Earlier outcomes

Three judgments document an earlier announcement. Keep the date of the written reasons for the delivery comparison. Each of the first two has a separate decision sitting that can also be tested as a later endpoint.

| Judgment | Last sitting on cover | Earlier outcome | Written reasons |
| --- | --- | --- | --- |
| [2024] UKSC 30 | 18 April 2024 | [Paragraph 1](https://supremecourt.uk/cases/judgments/uksc-2024-0015) dates the decision to 23 April 2024. The [case page](https://supremecourt.uk/cases/uksc-2024-0015) distinguishes that sitting. | 18 September 2024 |
| [2025] UKSC 38 | 23 October 2024 | [Paragraph 182](https://supremecourt.uk/cases/judgments/uksc-2023-0107) identifies Daly’s earlier outcome. The date of 19 November 2024 comes from [Daly’s decision hearing](https://supremecourt.uk/cases/uksc-2023-0107). [Keir’s listing](https://supremecourt.uk/cases/uksc-2023-0123) covers October only. | 12 November 2025 |
| [2026] UKSC 32 | 2 July 2026 | The Court gave its decision on 8 July 2026, according to [paragraph 14, PDF page 6](https://supremecourt.uk/uploads/uksc_2026_0074_0080_judgment_updated_30_Nov_baa765d35e.pdf#page=6). Neither [case 0074](https://supremecourt.uk/cases/uksc-2026-0074) nor [case 0080](https://supremecourt.uk/cases/uksc-2026-0080) lists another sitting. | 9 September 2026 |

Two other dates illustrate the limits of a calendar search. [*Argentum*, paragraph 119](https://supremecourt.uk/cases/judgments/uksc-2022-0162) records settlement before hand-down. In [*Tindall*, paragraph 89](https://supremecourt.uk/cases/judgments/uksc-2023-0059) the Court refused a later request to lodge a note. Neither event supplies a new hearing day or an earlier judicial outcome.

## How to read the data

[hearings.json](hearings.json) uses the same year and number keys as the parent study. Each row represents one judgment, even when several appeals share it.

- `evidence.hearing` and `evidence.handed` preserve the printed date strings with whitespace collapsed. `dates` lists only the days the cover names. `start`, `end` and `handed` use ISO calendar dates. A new paper case, omitted date or unrecognised format stops the replay for review.
- `pdf_sha256` identifies the judgment in [papers.json](../../papers.json). That file also supplies the lead case page receipt. Each case ID in `listings` refers to a judgment header in [readings.json](../../readings.json). Each entry gives the hearing type, start and end in source order. `unlabelled` means the dates have no accompanying type heading. Permission decisions and dates attached to judgment summaries are outside the hearing and hand-down fields.
- `alternatives` preserves distinct endpoints. A `conflict` follows a different listing, a `component` isolates one appeal and a `decision` includes a later decision hearing. When two listings give the same alternative, the first case identifies it and both remain in `listings`.
- `earlier_outcome` records a documented date, scope and numbered paragraph. A null value means the targeted review found none. `note` gives the reason for an exception.

## Reproduce the checks

Run from the repository root with Python 3.11 or later. Both commands use only the standard library and work offline.

```sh
python3 -B -S research/judgments/chronology/hearings/check.py
python3 -B -S -m unittest discover -s research/judgments/chronology/hearings -p 'test*.py'
```

The checker verifies the SHA-256 digests of the hearing file and both parent receipt files, joins the source URLs and neutral citations, and derives the dates and alternatives again. It checks every linked case and all 130 delivery dates. This can establish consistency of the published records. Checking what the covers actually say requires the original copies.

### Replay with existing private copies

Use a directory with the original `editions/` and `observed/` subdirectories. The first command was tested with pypdfium2 5.7.1 and pypdf 6.16.1. The second requires only the standard library. Neither command fetches documents or writes files.

```sh
python3 -B research/judgments/chronology/hearings/check.py --originals /path/to/court
python3 -B -S research/judgments/chronology/hearings/originals.py /path/to/court/observed
```

The first command checks the bytes of 130 PDFs, 130 lead case pages and 161 linked judgment pages against their receipts. Both PDF readers must agree on the first-page citation and both date strings. The replay compares the lead case and judgment listings, checks the session headings on the lead pages, and verifies the fingerprints of six numbered passages used in the procedural notes. The fingerprints identify the passages. Readers can assess the interpretations using the links above.

The second command repeats the targeted search of one HTML judgment per neutral citation. It flags complete English dates strictly between the last sitting and delivery, and wording about announcements, oral rulings, notice to parties, reasons to follow or the close of argument. It prints dates and one-based positions among HTML paragraph elements following the judgment heading. These positions can differ from the Court’s paragraph numbers. The date search flagged 12 judgments and the wording search 21, with 29 in their union. Reading those passages yielded the three outcomes above. Abbreviated dates, indirect wording, orders published elsewhere and events left unmentioned may escape that search. The hearing dates cannot establish when argument ended in writing or what material the Court considered.
