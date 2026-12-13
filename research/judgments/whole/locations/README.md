# Where the two readings point

The 260 [sealed readings](../seals.json) give 1,593 references to numbered paragraphs in 130 judgments. [The register](results.json) locates all 1,085 distinct citation and paragraph pairs in the archived HTML and PDF. Both readers used 508 of those pairs. Only the paper reader used 268 and only the web reader used 309.

| Period | Judgments | PDF pages | Paper references | Web references | Shared | Distinct |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2024 | 43 | 1,856 | 252 | 316 | 174 | 394 |
| 2025 | 49 | 1,963 | 304 | 260 | 180 | 384 |
| 2026 through 1 December | 38 | 1,573 | 220 | 241 | 154 | 307 |
| Total | 130 | 5,392 | 776 | 817 | 508 | 1,085 |

**All 130 paper focus pages agree** with the physical page where the paragraph starts. The register keeps each original `reported_page` separately. The `errors` list is empty. These checks establish location only. They cannot establish that the reader meant the passage found, correctly assessed its legal force or identified every relevant passage.

**None of the 130 web focus paragraphs has its own HTML anchor.** The same holds for every other pin. All 130 HTML files use `id="judgment-details"` twice, once in metadata and once at the reasons. Each link here uses a unique ID instead. For 84 judgments it is the term heading near the start of the reasons. For 46 it is the neutral citation field. The link opens a starting point. Use the visible paragraph number to find the passage. No live pages or browser behaviour were tested.

## Using a record

Look up `citation`, then `number` in `pins`. The field `by` is `paper`, `web` or `both`. The fields `paper_focus` and `web_focus` identify the readers’ choices without adding another reference. Append `fragment` to `html`. The one-based `block` counts non-empty blocks after the reasons heading using the [original HTML index](../../screen.py).

For a more precise link append `#page=` and the integer `page` to `pdf`. A viewer supporting that fragment can open the physical page, counting the cover as 1. The number printed on the sheet is `printed`. It coincides with the physical number at 113 distinct locations, is one lower at 940 and two lower at 32. Each reader’s 130 focus paragraphs split 14, 112 and 4 respectively. The audit reads the folio on each relevant page. [2024] UKSC 26 uses bare numbers in place of the usual page label.

## Two places with the same number

At 25 locations there was at least one rival start in an HTML block or a PDF line. The register retains rejected block numbers in `other_blocks` and physical pages in `other_pages`, including a second start on the same page. These are the contextual checks on the choices.

* **Appendix and concurrence.** In [2024] UKSC 36 the relevant [476] starts the separate concurrence at HTML block 994, physical PDF page 135, printed page 134. The HTML also numbers the first appendix item 476 at block 894. The PDF calls that item 1 on physical page 124. The concurrence continues with [477] after an intervening heading. The paper reading cites [476] and discusses the separate reasons. The web reading does not cite [476].
* **Quoted numbers.** The rejected starts lie inside the treatment of other material in [2024] UKSC 7 [46], [2025] UKSC 22 [43], 25 [73], 41 [58, 76, 77] and [2026] UKSC 11 [75]. In particular the web focus in [2025] UKSC 41 is [77] on physical page 29. Page 12 contains a quoted [77] within [17].
* **Headings.** The rival is a numbered heading in [2024] UKSC 4 [1], 11 [9], 32 [3], [2025] UKSC 27 [7, 8], 38 [2], 39 [1], 42 [2], [2026] UKSC 13 [5] and 38 [4]. In [2026] UKSC 30 [4], a list within [11] and a later heading both compete with the paragraph on physical page 4.
* **Line breaks.** The PDF wraps an article or section reference onto a new line in [2024] UKSC 7 [80] and 22 [94]. It wraps a paragraph reference or range in [2025] UKSC 8 [92], 48 [103], 49 [47] and [2026] UKSC 2 [127]. Each false start has different surrounding text.

## How the match works

[The verifier](verify.py) checks the protocol, all six sets of files and their seals. It reconciles each manifest with the [HTML](../../readings.json) and [PDF](../../papers.json) receipts and requires the same docket, citation and hand-down date across the paired manifests. A judgment appearing at several case addresses contributes only the address for the docket paired with the PDF. The register checks all 130 distinct files in each medium.

[The source replay](locate.py) hashes each original before parsing. It checks the HTML citation, case identifier and full indexed body digest, both PDF extractions’ cover citations and physical page counts. It inventories element IDs and named anchors. It distinguishes ordinary numbered paragraphs from bold titles, heading tags, lists and continuations. Where two ordinary paragraphs compete, the main sequence must resume with the next number within two eligible starts, allowing one numbered subheading. An unresolved tie stops the replay.

For each selected HTML block, take up to 192 alphanumeric characters after its marker. Use Unicode NFKC, case folding and only alphanumeric characters throughout. Fill the window to 256 characters with the immediately preceding context, excluding the marker. At 123 locations the opening block supplies fewer than 192 characters, down to 22. This boundary avoids treating list numbering generated by HTML as part of the preceding opening. The `opening` field records the length used. The `witness` is SHA-256 of the UTF-8 string formed by joining the preceding context, decimal paragraph number and opening with a vertical bar between fields.

PDFium and pypdf each search all line starts after removal of printed folios. Both must find the same unique numbered witness and agree on its physical page, folio and discarded candidates. The supplied page never enters the search. All 1,085 witnesses are distinct. Two extractors reading one PDF check transcription and layout. They supply no independent legal opinion.

## Reproduction

From the repository root the following need only the Python standard library.

```sh
python3 -B research/judgments/whole/locations/verify.py
python3 -B -m unittest discover -s research/judgments/whole/locations -p 'test*.py'
```

The public replay reconstructs the shared observations from the reduced register, checks the three per-judgment digests and the fixed digest of those observations, and recomputes assignments, discrepancies and totals. A digest detects changes relative to this version. Only the source replay checks the underlying text and anchors again.

For that replay use a private directory containing `observed/` and `editions/` with the HTML and PDF filenames in the manifests. The recorded run used Python 3.14.4, pypdfium2 5.7.1 and pypdf 6.16.1. These commands read locally and never fetch or publish opinions. Set `COURT` to the private directory.

```sh
python3 -B research/judgments/whole/locations/verify.py --originals "$COURT"
python3 -B research/judgments/whole/locations/verify.py --originals "$COURT" --emit > /tmp/whole-locations.json
cmp /tmp/whole-locations.json research/judgments/whole/locations/results.json
```
