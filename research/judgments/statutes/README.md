# What did the Court do with the citation?

The [article](essay.md) links 130 Supreme Court judgments to a fixed list of 61 instruments. The [protocol](protocol.md) distinguishes the initial design from later comparisons and changes of classification. The [register data](results.json) give a record for each observed judgment–instrument pair, including the controls.

## Replay the published records

Run from the repository root with Python 3.10 or later. These commands need only the Python standard library and local evidence. They do not retrieve judgments or legislation.

```sh
python3 -B research/judgments/statutes/verify.py
python3 -B -m unittest discover -s research/judgments/statutes -p 'test*.py'
python3 -B research/judgments/statutes/independent/replay.py
```

The first command checks the pinned inputs and requires the rebuilt register to equal the published JSON, including the exact serialisation. Its `--write` option is for deliberately replacing the register. The second runs the [matching and reading tests](test_connections.py) and [edition tests](test_editions.py). The third rechecks the [two PDF readers’ records](independent/README.md).

## Two sets of 95

One pair means one neutral citation and one instrument in the [atlas](../../../data/analysis.json). Repeated mentions count separately only in the mentions column. Each search below uses the same 130 citations, comprising 43 from 2024, 49 from 2025 and 38 from 2026 up to 1 December.

| Search | Mentions | Pairs | Pairs shared with HTML |
| --- | ---: | ---: | ---: |
| HTML across blocks | 179 | 95 | 95 |
| PDFium within pages | 179 | 95 | 94 |
| PDFium across pages | 180 | 96 | 95 |

The HTML and single-page searches exchange one pair each. In [*Spitalfields*, paragraph 38](https://supremecourt.uk/cases/judgments/uksc-2023-0121), the title of the Planning Act (Northern Ireland) 2011 crosses [pages 11 and 12](https://supremecourt.uk/uploads/uksc_2023_0121_judgment_1ce2c22ed8.pdf#page=11). In [*Professional Game Match Officials*, paragraph 41](https://supremecourt.uk/cases/judgments/uksc-2021-0220), the HTML lacks two spaces in the reference to the Working Time Regulations 1998. The [PDF on page 11](https://supremecourt.uk/uploads/uksc_2021_0220_judgment_8b42e07d93.pdf#page=11) preserves the title. The tests check both set differences, the page ranges, every repeat and the result of joining the pages.

[locate.py](locate.py) searches full titles including year, dropping an initial *The* from the query. Matching ignores case and requires word boundaries. Punctuation inside the title matters. A complete title can itself be part of a longer title. [projection.py](projection.py) reduces the vocabulary and checks that the ordered list of instruments and starting and ending block or page numbers survives. The retained [search records](matches.json) include the original offsets and digests. The [restricted text](projection.json.xz) covers 263 different normalised versions from 161 HTML pages and 130 PDFs. Alternative HTML pages can share a version. Only the primary HTML page contributes to the pair counts.

The regression search independently reads the atlas titles and uses literal substring searches, explicit boundary checks and counts of earlier line endings. It checks each ordered match against the record and searches each PDF page afresh for the single-page comparison. The search methods share the restricted text and the inventory. Whitespace or extraction problems common to both may survive. A second PDF reader supplies a different check, described [separately](independent/README.md).

## Reading and following a pair

The [annotations](annotations.tsv) cover all 44 full-title pairs from 2025. Seven are direct applications, ten steps in the reasoning, 15 comparisons, nine background mentions, one conditional answer and two borderline readings. Searching also for *Civil Procedure Rules* without the year and *CPR* as a separate word finds 28 mentions in 12 judgments. Two already have the full title, leaving ten additional readings. The register therefore has 95 HTML title pairs, one PDF-only pair and ten additional short-name pairs. The 52 pairs outside 2025 have no role assessment here.

A judgment’s use of an instrument and the reason for [following a particular provision](follow.tsv) answer different questions. For instance, *N3 and ZA* has one direct reading under the British Nationality Act 1981. We follow section 40 for that reading and separately examine the neighbouring section 40A. *Kolicaj* supplies a direct reading of section 40A later in the year. Swapping the judgment dates would preserve both the instrument and its number.

The verifier binds each follow-up to its case, provision, purpose, paragraph references and date. Comparator and structure rows are attached to comparison and reasoning roles respectively. A neighbour accompanies a direct reading. A short-name row must come from the additional procedure search. A pinpoint for the provision can include extra paragraphs beyond the primary note. The tests also try exchanging two roles without changing the role totals.

The 208 numbered paragraph openings cover 117 PDF pages in 31 judgments. A pinpoint records the first page for each cited segment. A title hit can be elsewhere. The check requires paragraph numbers and HTML blocks to advance and permits several paragraphs on one PDF page. Five known duplicate numbers have explicit block and page choices in [projection.py](projection.py). A quoted paragraph can have the same number as a paragraph of the Court’s own reasons.

## Edition checks

[Dated comparison](dated.py) follows 19 selections in 12 judgments, covering 16 distinct provisions. Each comparison uses 1 January 2025, the recorded judgment day and 1 December 2026. The 57 readings require 51 distinct provision–date files. Together with 14 controls, the [manifest](evidence/manifest.json) records 64 successful XML captures and one HTTP 404. The failed request at 2004/339 remains separate from the retained [Environmental Information Regulations 2004, SI 2004/3391](https://www.legislation.gov.uk/uksi/2004/3391/made#regulation-12).

The [shared statutory comparison](../../changes/compare.py) checks the requested locator, provision, date and version metadata. A version’s recorded start may precede the requested day. Separate SHA-256 hashes cover the decompressed XML bytes and the projected wording. The latter uses an ordered sequence of territorial labels and normalised text. It cannot detect every difference in layout or metadata. The tests change dates, target identifiers, alternative-version markers, the start of an assessment period and other fields in memory. They check the day before and day of the changes affecting [section 40A](https://www.legislation.gov.uk/ukpga/1981/61/section/40A/2025-10-27) and [section 10](https://www.legislation.gov.uk/ukpga/2012/5/section/10/2026-04-06).

The dates identify editions of published wording. They cannot establish the law applicable to the underlying facts, every intervening version, the reach of transitional provisions or whether a later change affects a holding.

## What needs the originals

The restricted replay checks the recorded text identities, match signatures, page and block counts, digest formats, index ranges and editorial coverage. Masking changes character positions. Recomputing original offsets, contextual hashes and the paragraph-opening digests from scratch requires the full court files. The choices of role and interpretation also require reading the reasons. The saved observations alone cannot establish either.

Where the matching local HTML and PDF originals are already held, the following read-only comparisons rebuild the searches and restricted projection. Use the filenames and hashes in the [HTML receipts](../readings.json) and [PDF inventory](../papers.json). These optional commands require the PDFium environment specified in the [reader notes](independent/README.md). The public research files omit the complete reasons.

```sh
python3 -B research/judgments/statutes/locate.py /path/to/html /path/to/pdf
python3 -B research/judgments/statutes/projection.py /path/to/html /path/to/pdf
```

The legislative captures contain public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
