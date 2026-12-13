# Whose names appear above the reasons?

The [register](register.json) records the displayed panel and every judicial byline in **130 UK Supreme Court judgments** handed down from 1 January 2024 to 1 December 2026 inclusive. It covers all 161 in-period HTML pages in the [Court receipts](../../readings.json) observed on 13 December 2026. The unit is a neutral citation, even when the Court publishes several copies under different case identifiers.

The [plan](protocol.md) preceded this extraction. The [counts](results.json) come from the headings alone. A [separate reading](later.tsv) gives paragraph and block references, source links and short observations for all 30 later bylines. Those observations do not change the heading counts.

| Period | Judgments | With several bylines | With a dissent label | Bylines | Joint bylines | With named agreement | Numbered paragraphs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2024 | 43 | 10 | 4 | 56 | 20 | 47 | 5,616 |
| 2025 | 49 | 7 | 4 | 58 | 27 | 48 | 6,123 |
| 2026 to 1 December | 38 | 5 | 3 | 46 | 23 | 37 | 4,933 |
| All | 130 | 22 | 11 | 160 | 70 | 132 | 16,672 |

Of the 130 judgments, 108 have one byline. Another 16 have two, four have three and two have four. Of the 30 later bylines, 15 say concurring, 12 say dissenting and three give neither label. Five of the later bylines name at least one judge who agrees. The one dissent label limited to a single appeal occurs in [\[2025\] UKSC 30, before paragraph 245](https://supremecourt.uk/cases/judgments/uksc-2024-0045). Paragraphs 253–254 distinguish the appeals.

## How a count of names can mislead

There are 123 panels of five judges and seven panels of seven, giving **664 panel places** in total. Every name on the displayed panel appears on at least one byline. The bylines contain 241 author appearances and 430 appearances in agreement clauses. The excess of seven over 664 comes from just three judgments.

- In [\[2024\] UKSC 1](https://supremecourt.uk/cases/judgments/uksc-2022-0038), Lord Sales appears as agreeing in the headings before paragraphs 1 and 252. In paragraph 252 Lord Carloway describes the scope of his own agreement with the joint authors.
- In [\[2024\] UKSC 36](https://supremecourt.uk/cases/judgments/uksc-2021-0181), both headings, before paragraphs 1 and 476, account for all five judges. Lord Kitchin writes the first opinion and joins Lord Reed’s. Lord Reed writes the second and joins Lord Kitchin’s.
- In [\[2026\] UKSC 5](https://supremecourt.uk/cases/judgments/uksc-2023-0111), Lord Briggs appears as agreeing in the headings before paragraphs 1 and 152. Lord Stephens himself expresses agreement with Lord Reed at paragraph 152. The latter link comes from the reasons.

The headings in [\[2025\] UKSC 33](https://supremecourt.uk/cases/judgments/uksc-2024-0157) and [\[2026\] UKSC 15](https://supremecourt.uk/cases/judgments/uksc-2025-0013) name all five judges as joint authors. Neither contains an agreement clause. No observed heading uses an unnamed Court attribution. The software would record such a heading separately and leave individual roles unassigned.

None of the agreement clauses carries an express qualification. That tells us little about qualifications elsewhere. In [\[2024\] UKSC 6, paragraphs 75–76](https://supremecourt.uk/cases/judgments/uksc-2022-0100), Lord Briggs concurs but reserves a point. In [\[2025\] UKSC 10, paragraphs 77, 242 and 302](https://supremecourt.uk/cases/judgments/uksc-2023-0062), each of three concurring judges identifies a difference in analysis or reasons. In [\[2026\] UKSC 25, paragraph 324](https://supremecourt.uk/cases/judgments/uksc-2024-0152), Lord Burrows agrees with Lord Leggatt’s essential reasoning. Both headings mark dissent and neither records that link.

A byline is evidence of how the opinion is attributed. It cannot settle which proposition a judge adopted, what commanded a majority on an issue, the ratio or the weight of a quotation. The readings are targeted AI observations without independent professional sign-off.

## How to read the files

Each citation has a reference `url` (the first in lexical order), all `editions`, the `panel` in displayed order, and ordered `bylines`. A name in `authors` is printed as a writer. A name in `agree` is printed as agreeing in that heading. `qualified` is reserved for express limits. `dissent` and `concurring` reflect explicit labels only. `repeated` and `unassigned` are lists of panel members. `notes` record exceptions.

Block numbers start at one after the HTML article’s “Judgment details” heading, following [the original reader](../../screen.py). `heading` is the byline block. `end` is the last block before the next byline or the end of the document. Use `text_end` to stop before an annex or appendix. `first` and `last` are the numbered paragraph bounds. `first_block` and `last_block` locate those labels. Further blocks can continue the last paragraph. The `omitted` list gives the front matter and 13 annex or appendix intervals. The `gaps` lists are empty. The replay stops on an unresolved sequence.

One trap is [\[2024\] UKSC 36](https://supremecourt.uk/cases/judgments/uksc-2021-0181). The contents entries at blocks 4 and 83 refer to the two later bylines. An appendix at blocks 892–992 contains another number 476 at block 894. Lord Reed’s byline is at block 993 and his paragraph 476 starts at block 994. In [\[2024\] UKSC 24](https://supremecourt.uk/cases/judgments/uksc-2021-0098), an annex lies between the first and second opinions. The two later authors write without labels. Compare paragraphs 174–175 and 193.

The [structural markers](markers.json.xz) retain only receipt identifiers, block counts, the displayed judicial names and selected structural data. A byline marker contains the block, leading style, SHA-256 of its normalised text, a pattern using `j` for each judge, and one-based panel positions in appearance order. An appeal-specific label retains the scope without the name. Numeric candidates, possible annex starts and other inspected headings are stored as indices or numbers. No full opinions are included.

## Source checks and limitations

The panel comes from the visible Justices field, including members without profile links. The [reader](read_html.py) checks panel text against a second pass over the markup. It normalises the spelling of Lord Lloyd-Jones in one panel and removes the prefix “Rt Hon” from Sir Declan Morgan’s name in two. The original forms remain in the markers and the register explains each change. Of the 160 reference bylines, 81 begin in bold, 76 in HTML level-three headings and three in level-four headings. A second scan of paragraph and heading elements recognises judicial titles irrespective of that styling, then compares the ordered heading digests, names, roles and labels. The two scans share sources, normalisation and an analyst.

The [numbering check](bylines.py) looks for a number and full stop at the start of a plain block, allowing a missing space. It compares the earliest and latest complete consecutive runs. Five competing labels needed inspection. Blocks 33–34 in [\[2024\] UKSC 9](https://supremecourt.uk/cases/judgments/uksc-2022-0103) and 12–13 in [\[2026\] UKSC 16](https://supremecourt.uk/cases/judgments/uksc-2025-0042) belong to quotations. Block 3 in [\[2025\] UKSC 15](https://supremecourt.uk/cases/judgments/uksc-2023-0052) is a section heading. Material inside an interval can still be a quotation, a heading or a list.

Counting every HTML edition gives 199 bylines. Of 23 citations with multiple addresses, three have different normalised bodies. **All copies agree on the panel, bylines and numbered paragraph sequence.** Only [the first](https://supremecourt.uk/cases/judgments/uksc-2024-0087) and [second](https://supremecourt.uk/cases/judgments/uksc-2024-0088) copies of [2025] UKSC 29 have different paragraph locations. The second omits a section heading at block 388, moving paragraph 212 and later labels back one block. The register gives the alternative bounds in `variants`. Identical copies cannot rule out an error shared at source.

## Reproduce the counts

Use Python 3.11 or later from the repository root. These commands use the standard library without network access or changes to the evidence.

```sh
python3 -B -S research/judgments/assent/headings/verify.py
python3 -B -S research/judgments/assent/headings/verify.py --pins
python3 -B -S -m unittest discover -s research/judgments/assent/headings
```

The first command checks input digests, rebuilds the register and totals byte for byte and validates the locations in the separate readings. The optional `--pins` compares the [earlier search readings](../../second/decisions.tsv) with the numbered intervals, including six preceding headings among the 320 reference occurrences. There are 391 occurrences across all editions. A matching interval alone cannot verify a subdivision, speaker or meaning. The tests include a role swap preserving the totals, a lost paragraph, a duplicate edition, an unstyled byline, a qualified agreement and a competing sequence of numbers.

With the existing private HTML files the following command also checks all 161 original digests, repeats both markup scans, compares the reduced markers and checks the 31 subdivision labels across editions. No downloads are made.

```sh
python3 -B -S research/judgments/assent/headings/verify.py --pins --originals /path/to/court/observed
```

For individual lookups, import `bylines` from this directory. `register, locations = bylines.load()` returns the register and an index by edition URL and then integer paragraph number. Each value is the block where that paragraph number appears.
