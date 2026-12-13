# Does the PDF reader change the result?

This exploratory check changes the extraction engine while keeping the Court files, page cleaning, 61 titles and search rules fixed. It uses the 130 neutral citations in [the original search](../matches.json). The wider [PDF inventory](../../papers.json) also contains documents outside that frame.

From the repository root, the first command checks the published records with the Python standard library. The second regenerates each observation from the original local PDFs and compares it with the record. It needs pypdf 6.16.1 and pypdfium2 5.7.1 with PDFium 149.0.7802.0. We used Python 3.14.4. Neither mode makes network requests.

```sh
python3 research/judgments/statutes/independent/replay.py
python3 research/judgments/statutes/independent/replay.py --pdf /path/to/editions
```

Use the filenames and SHA-256 hashes in the PDF inventory. Adding `--save` to the second command replaces [results.json](results.json). The script pins the published file’s hash so changed results will fail the next check. The public check verifies the recorded observations and recalculates the comparison. Repeating the text extraction itself requires the PDFs.

Each judgment has a file hash, physical page count and one record for each engine. Each record gives the SHA-256 of normalised page texts joined with spaces and an ordered list of `[instrument, first page, last page]` matches. Page numbers start at one, including the cover. Empty lists mean the search ran and found nothing. Only the 2025 records have a second search for the Civil Procedure Rules by name or initials. The summary lists unmatched occurrences by engine, citation, search, target and page range.

The paragraph check looks for a number followed by a full stop on the page recorded in [the projection](../projection.py). It hashes the first 24 letters and digits of the normalised opening after that marker. Each `pins` entry gives the paragraph number, page and SHA-256 shared by both PDF readers and the HTML opening. The check requires exactly one matching opening **on that page**. It cannot establish whether the words are the Court’s own, whether a judge was in the majority or whether a passage supports an interpretation.

## Results

Both engines found the 208 openings on the recorded 117 pages across 31 judgments. Among the 5,392 pages searched, two title occurrences differed. The split inside *Security* in pypdf dropped the sole mention of the 1992 Act in [PGMOL, paragraph 5](https://supremecourt.uk/uploads/uksc_2021_0220_judgment_8b42e07d93.pdf#page=3). A split inside *Companies* in [Zedra, paragraph 130](https://supremecourt.uk/uploads/uksc_2024_0047_judgment_5ab10b6bdc.pdf#page=39) left five other full-title matches for the Companies Act 2006. Both engines found the Working Time Regulations in [PGMOL, paragraph 41](https://supremecourt.uk/uploads/uksc_2021_0220_judgment_8b42e07d93.pdf#page=11), where the HTML search missed them.

| Search | Mentions | Judgment–instrument pairs | Pairs shared with HTML |
| --- | ---: | ---: | ---: |
| HTML across blocks | 179 | 95 | 95 |
| PDFium across pages | 180 | 96 | 95 |
| pypdf across pages | 178 | 95 | 94 |

Keeping matches within one page removes the same pair from both engines in [Spitalfields, paragraph 38](https://supremecourt.uk/uploads/uksc_2023_0121_judgment_1ce2c22ed8.pdf#page=11). Both readers found 76 full-title mentions across 44 pairs in the 2025 judgments when pages were joined. Both found 28 mentions in the shorter search across 12 judgments.
