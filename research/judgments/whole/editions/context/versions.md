# What can be dated?

The judgment date, a case listing’s *Last updated* label, the dates embedded in a PDF and the day a file was retrieved identify different events. In **10 of 13** cases the visible label on the linked case page predates hand-down. It cannot date the last edit to the HTML reasons. In **eight** the PDF’s modification date is later than hand-down. A file can be re-created without changing its visible text.

The table records the docket used in the [original comparison](../README.md). The citation opens its case page. The last column links to the matching PDF. Dates are calendar dates as displayed or encoded, with the year first. The [observations](observations.json) preserve PDF timestamps and offsets. The [web receipts](../../../readings.json) and [PDF receipts](../../../papers.json) record capture on 13 December 2026.

| Case page | Handed down | Case page label | PDF created | PDF modified |
| --- | --- | --- | --- | --- |
| [[2024] UKSC 3](https://supremecourt.uk/cases/uksc-2021-0130) | 2024-01-31 | 2024-04-16 | 2024-01-30 | [2024-02-02](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf) |
| [[2024] UKSC 9](https://supremecourt.uk/cases/uksc-2022-0103) | 2024-03-06 | 2024-04-16 | 2024-03-05 | [2024-03-05](https://supremecourt.uk/uploads/uksc_2022_0103_judgment_63692e0200.pdf) |
| [[2024] UKSC 10](https://supremecourt.uk/cases/uksc-2022-0127) | 2024-03-06 | 2024-04-16 | 2024-03-05 | [2024-03-06](https://supremecourt.uk/uploads/uksc_2022_0127_judgment_862d7a6031.pdf) |
| [[2024] UKSC 36](https://supremecourt.uk/cases/uksc-2021-0181) | 2024-11-13 | 2024-04-16 | 2024-11-15 | [2024-12-03](https://supremecourt.uk/uploads/uksc_2021_0181_judgment_updated_3_Dec2024_eaf8c576ea.pdf) |
| [[2024] UKSC 38](https://supremecourt.uk/cases/uksc-2023-0085) | 2024-11-13 | 2024-08-15 | 2024-11-12 | [2024-12-03](https://supremecourt.uk/uploads/uksc_2023_0085_judgment_updated_3_Dec2024_a5c1ebfaef.pdf) |
| [[2025] UKSC 8](https://supremecourt.uk/cases/uksc-2023-0088) | 2025-03-06 | 2024-10-23 | 2025-03-17 | [2025-03-17](https://supremecourt.uk/uploads/uksc_2023_0088_judgment_updated_562562ec3b.pdf) |
| [[2025] UKSC 28](https://supremecourt.uk/cases/uksc-2023-0142) | 2025-07-23 | 2024-12-20 | 2026-06-19 | [2026-06-19](https://supremecourt.uk/uploads/uksc_2023_0142_judgment_u_128b421352.pdf) |
| [[2025] UKSC 31](https://supremecourt.uk/cases/uksc-2024-0119) | 2025-07-29 | 2025-07-02 | 2025-07-29 | [2025-07-29](https://supremecourt.uk/uploads/uksc_2024_0119_judgment_7b081941dd.pdf) |
| [[2025] UKSC 33](https://supremecourt.uk/cases/uksc-2024-0157) | 2025-08-01 | 2024-12-19 | 2025-09-03 | [2025-09-03](https://supremecourt.uk/uploads/uksc_2024_0157_0158_0159_judgment_updated_3rd_Sept_4a120f2cfa.pdf) |
| [[2025] UKSC 34](https://supremecourt.uk/cases/uksc-2024-0065) | 2025-09-11 | 2024-12-20 | 2025-09-10 | [2025-09-10](https://supremecourt.uk/uploads/uksc_2024_0065_judgment_3adb73afbc.pdf) |
| [[2026] UKSC 13](https://supremecourt.uk/cases/uksc-2025-0039) | 2026-04-22 | 2025-07-30 | 2026-04-22 | [2026-04-22](https://supremecourt.uk/uploads/uksc_2025_0039_judgment_47d06d9e8a.pdf) |
| [[2026] UKSC 27](https://supremecourt.uk/cases/uksc-2025-0058) | 2026-07-27 | 2025-07-28 | 2026-08-06 | [2026-08-06](https://supremecourt.uk/uploads/uksc_2025_0058_A_judgment_a699d61279.pdf) |
| [[2026] UKSC 32](https://supremecourt.uk/cases/uksc-2026-0074) | 2026-09-09 | 2026-06-12 | 2026-11-27 | [2026-11-27](https://supremecourt.uk/uploads/uksc_2026_0074_0080_judgment_updated_30_Nov_baa765d35e.pdf) |

In [2025] UKSC 33 a reference to 3 September in the PDF filename agrees with the file’s calendar date. In [2026] UKSC 32 the filename mentions 30 November and the embedded dates give 27 November. Neither is a dated record of changes to individual words.

The Court describes its [publication formats](https://supremecourt.uk/news/latest-judgments) and the process for checking judgments before release in [Practice Directions 6.24 and 6.27](https://supremecourt.uk/how-to-appeal/practice-directions). Neither explains which disputed reading came first or supplies a ruling on precedence between these copies. A version history, correction notice identifying a passage or confirmation from the Court could change that assessment.

## Does the choice of case page matter?

The 130 judgments have 161 HTML readings under separate appeal numbers. For 23 judgments there is more than one reading. The earlier study fixed one case page per judgment. I compared every other reading’s *parsed body* digest with the chosen one. In three judgments the digests differ. I checked the numbered spans in each of those pairs against the already selected PDF. Agreement in this exercise says nothing about differences in the rest of the webpage.

| Judgment | Chosen and other HTML | Check against PDF |
| --- | --- | --- |
| [2025] UKSC 17 | [0057](https://supremecourt.uk/cases/judgments/uksc-2024-0057) and [0058](https://supremecourt.uk/cases/judgments/uksc-2024-0058) | At [14] the other HTML and [PDF p 6](https://supremecourt.uk/uploads/uksc_2024_0058_judgment_e88f8be5b6.pdf#page=6) have a question mark missing in the chosen HTML. The alphanumeric sequences agree. |
| [2025] UKSC 29 | [0087](https://supremecourt.uk/cases/judgments/uksc-2024-0087) and [0088](https://supremecourt.uk/cases/judgments/uksc-2024-0088) | The other HTML lacks a numbered heading after [211] present in the chosen HTML and [PDF p 67](https://supremecourt.uk/uploads/uksc_2024_0087_0088_judgment_f9b6ff1bb1.pdf#page=67). |
| [2026] UKSC 32 | [0074](https://supremecourt.uk/cases/judgments/uksc-2026-0074) and [0080](https://supremecourt.uk/cases/judgments/uksc-2026-0080) | The other HTML matches [PDF p 30](https://supremecourt.uk/uploads/uksc_2026_0074_0080_judgment_updated_30_Nov_baa765d35e.pdf#page=30) at [104], where the chosen HTML repeats a connective. At [107] the chosen HTML matches [PDF p 31](https://supremecourt.uk/uploads/uksc_2026_0074_0080_judgment_updated_30_Nov_baa765d35e.pdf#page=31) and the other HTML rephrases the description of the Greek courts’ consideration of hearing children in the absence of an express request. |

Changing from 0074 to 0080 would still leave **23** disagreements in the body on the same test. The count conceals a change of paragraph and of subject. The two web pages also differ in how explicitly they identify who would have made the request at [107]. We cannot settle the meaning of the Strasbourg authority by counting these copies.

## Replay

From the repository root, use Python 3.11 or later. Both commands work offline with the standard library.

```sh
D=research/judgments/whole/editions/context
python3 -B -S "$D/verify_context.py"
python3 -B -S -m unittest discover -s "$D"
```

The [verifier](verify_context.py) replays the [prior comparison](../verify_editions.py), checks that the 23 body differences each have one assessment and joins the coordinates and fingerprints to those records. It verifies all nine legislative responses against the [manifest](statutes/manifest.json) after gzip decompression. The [statutory checks](statutes.py) read the dated condition and selected HTML provisions. The public replay checks the archived PDF bytes. I read the scanned print by eye.

The [source list](sources.json) distinguishes archived responses (`receipt`), texts opened through the web service (`web`) and passages available in search results (`indexed`). No check can validate the legal conclusions from digests alone. The [claims](claims.json) and [assessments of the numbered directions](targets.json) are editorial inputs. Running with `--emit results` prints a fresh copy of [the totals](results.json).

With an authorised local copy of the exact Court files in `observed/` and `editions/`, use the PDF dependencies from the [parent replay](../README.md). Set `COURT` to that local root.

```sh
python3 -B "$D/verify_context.py" --originals "$COURT"
```

This additionally reads the case labels and PDF dates for the 13 judgments. It re-extracts the quotation at issue in JR123, the directions in *X and Y* and the alternate HTML comparisons, with PDFium and pypdf for the PDFs. For *X and Y*, the [rule](extract.py) accepts para, paras, paragraph or paragraphs, followed by a number, a pair joined by *and* or a simple range. It looks for *above* or *below* immediately afterwards or before the expression with an opening parenthesis or *at*. The 19 other uses were reviewed separately. The [observations](observations.json) retain their counts by paragraph. To print those observations, add `--emit observations`. No mode fetches new sources.

[Back to the evidence notes](README.md) · [Follow the fifth reference](adoption.md)
