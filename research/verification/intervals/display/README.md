# When can the dates predict the page?

[Section 71 of the Online Safety Act 2023](https://www.legislation.gov.uk/ukpga/2023/50/section/71/2025-01-01) shows a duty in full sentences on the page for **1 January 2025**. The legislative text has no *Valid from* block. Look above it. The status line says the version is invalid for the selected time. The timeline lists 29 June 2026. The note under the section concerns Royal Assent.

That distinction matters across these [842 observations](results.json). **Every one of the 320 pages with body wording has a qualification somewhere** in the status line, timeline or text. Copying the legislative text alone can lose the warning. Neither display nor date determines commencement, repeal or application to particular facts.

## What we checked

The [plan](protocol.md) covers all 561 earlier ends and 281 later starts in the [interval study](../README.md). The nearest dated element supplies both endpoints, including a missing one. The two groups have no overlap. They come from 33,682 first-level provisions in 61 archived instruments.

The [title comparison](../../pinpoints/reading/protocol.md) had already used 32 of the pages. We fixed the questions before requesting the other 810. All 842 returned a dated XML alternate for the requested provision and a single legislative snippet. Four timeouts and one HTTP 502 cleared on retry.

## Earlier ends

We predicted dots wherever the nearest end fell on or before the selected day. The second test also required XML `Match="false"`.

| Pages | Dots alone | Number and dots | Number and heading only | Body wording | Date errors | Errors adding Match |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 17 initial | 14 | 2 | 0 | 1 | 1 | 0 |
| 544 additional | 388 | 114 | 4 | 38 | 42 | 6 |
| **561 combined** | **402** | **116** | **4** | **39** | **43** | **6** |

The XML retains body letters in 538 cases. Of those, the page shows dots in 496, only a heading and number in four, and wording in 38. One more page has wording in a different territorial version.

* **Four false positives.** Of the 520 with `Match="false"`, 516 show dots. The others are [Housing Act 1988 section 104](https://www.legislation.gov.uk/ukpga/1988/50/section/104/2025-01-01) and sections 111, 112 and 114. Each retains the number, heading and England and Wales marker. Each inherits an end of 1 October 1996 from a cross-heading. Section 104 still carries notes about insertion and substitution. None shows body wording or dots.
* **Two false negatives.** All 41 cases with no match attribute have *Version Superseded* on the timeline, dated to the XML end. Two show dots anyway. [Local Government Act 1972 Schedule 11 paragraph 2](https://www.legislation.gov.uk/ukpga/1972/70/schedule/11/paragraph/2/2025-01-01) has a repeal note naming the 1985 Act. [Corporation Tax Act 2009 Schedule 1 paragraph 156](https://www.legislation.gov.uk/ukpga/2009/4/schedule/1/paragraph/156/2025-01-01) refers the reader to section 26(3) of the amending Act for timing. Both XML bodies already contain dots.

The 39 pages that retain words fall into three groups.

1. **Immigration, 34.** [Section 13 of the Immigration Act 1971](https://www.legislation.gov.uk/ukpga/1971/77/section/13/2025-01-01) shows dots and a note covering sections 12 to 23, with exceptions, savings and transitions. [Section 15](https://www.legislation.gov.uk/ukpga/1971/77/section/15/2025-01-01) retains 684 runs of letters. Sections 15 to 23 all start and end on 2 October 2000 in the XML. The 25 selected paragraphs of Schedule 4A pose a different difficulty. The timeline says the version was superseded on 31 May 2016. The [paragraph 11 note](https://www.legislation.gov.uk/ukpga/1971/77/schedule/4A/paragraph/11/2025-01-01) and the other 24 identify that day as the date of **insertion**. In the [paired observations](../../pinpoints/reading/dates.json) the earlier paragraph 11 request returned 404.
2. **Tax, three.** [Income Tax (Earnings and Pensions) Act 2003 section 534](https://www.legislation.gov.uk/ukpga/2003/1/section/534/2025-01-01) has matching endpoints on 1 October 2014. The note describes a retrospective insertion of subsection (7). [Income Tax Act 2007 section 11C](https://www.legislation.gov.uk/ukpga/2007/3/section/11C/2025-01-01) and section 11D carry a shared insertion note distinguishing 30 November 2016 from the tax years affected. The superseded date is 12 February 2019.
3. **Two territorial pages.** The Environmental Protection Act 1990 has a shared address for each pair of versions. [Section 36](https://www.legislation.gov.uk/ukpga/1990/43/section/36/2025-01-01) shows a repeal note for England and Wales, dots there, and wording for Scotland. [Section 78X](https://www.legislation.gov.uk/ukpga/1990/43/section/78X/2025-01-01) carries words in both, with separate amendment notes. Follow the printed territory beside the heading. On both pages the second marker ends in `_E_W` beside *S*.

## Later starts

We predicted a *Valid from* block matching the nearest XML start and covering the whole body. Every page retained wording. None had a matching block over only part, or a block with a different date.

| Pages | Whole body under matching date | Prospective instead | No block | Date errors |
| --- | ---: | ---: | ---: | ---: |
| 15 initial | 15 | 0 | 0 | 0 |
| 266 additional | 263 | 2 | 1 | 3 |
| **281 combined** | **278** | **2** | **1** | **3** |

All three misses have the same XML start, 29 June 2026. [Paragraph 101 of Schedule 22 to the Sentencing Act 2020](https://www.legislation.gov.uk/ukpga/2020/17/schedule/22/paragraph/101/2025-01-01) and paragraph 102 inherit it from Part 8. Their own status is *Prospective*. The notes describe amendments to the wording in 2021 and 2022. The third is the Online Safety Act example above.

The XML status field picks out exactly the two *Prospective* headings. Using that status to predict a **dated** block misses all 278 dated pages and flags both undated blocks, making 280 errors.

## Where the qualification appears

We examined the status introduction separately after seeing section 71. This additional check reads the words in `#infoSection p.intro` beyond the common date. The `html.qualification` field records the text after the date. An empty string means that the line stops there, while `null` would mean that a unique dated introduction could not be read. It leaves the planned scores unchanged.

| Selection | What the status introduction adds | Pages |
| --- | --- | ---: |
| Earlier end | No longer has effect | 512 |
| Earlier end | Never came into effect | 4 |
| Earlier end | Superseded, including two with multiple extents | 14 |
| Earlier end | Date alone | 31 |
| Later start | This provision is invalid at that time | 249 |
| Later start | A group includes provisions invalid at that time | 30 |
| Later start | A cross-heading includes prospective provisions | 2 |

The 30 broader warnings refer to 28 parts, one cross-heading and one entry with the noun missing. The 31 date-only introductions cover the 25 Schedule 4A paragraphs, the two dotted false negatives and the four Housing Act headings. Only those four headings lack all three cues checked here. The other 838 pages contain a qualification in the introduction, a timeline warning or stop, or a block around the words. These counts include warnings about a wider group of provisions. They cannot establish which individual rule applied.

## Sensitivity and limits

* Including headings raises the earlier-end wording count from 39 to 43. Requiring at least 20 runs of ASCII letters gives 36 earlier ends and 231 later starts. Counting numbers and headings in warning coverage leaves all 278 matches intact.
* No end equals 1 January 2025. Among 57 equal earlier pairs, 10 retain wording. All nine reversed pairs do too. Removing both groups leaves 24 date errors and six errors with the match condition in 495 cases. All 135 equal later pairs have matching blocks. Removing them leaves three date errors in 146.
* Use only the territory selected in the XML, England and Wales, and section 36 changes classification. That gives 519 dotted bodies, 38 with words and four blank beneath headings. Date errors fall to 42 and errors with the match condition rise to seven. Omitting both shared addresses gives 41 and six errors in 559.
* The cases cluster within Acts. The Procurement Act 2023 supplies 254 later starts, 252 on 24 February 2025. All 254 match. Elsewhere 24 of 27 match. The first 32 pages came from a search for titles, and both formats come from one publisher. Neither group is a random sample of the statute book.

## Offline replay

Use Python 3.11 or newer from this directory. The commands require only the standard library.

```sh
python3 -BS verify_display.py
python3 -BS -m unittest discover -s . -p test_display.py
python3 -BS verify_display.py --inspect ukpga/2023/50/section/71
```

The [verifier](verify_display.py) rebuilds the frame from the archived XML, joins the [earlier receipts](../../pinpoints/reading/evidence/manifest.json) and [additional receipts](evidence/manifest.json) by address and checks the report byte for byte. The [tests](test_display.py) reproduce the tables and the additional status and territorial readings. Individual inspection prints the notes. The main report records block and timeline warnings. The status-line check is separate.

The script reads `viewLegSnippet`. It excludes editorial notes and references, extent labels, change delimiters, explanatory notes and warning headings, retaining text after each excluded element. Printed numbers and headings count separately. Dots require at least three full stops or an ellipsis with only whitespace and dots around them. Wording requires a Unicode letter. The digest uses UTF-8 with inline joins, block separators and collapsed whitespace. HTML retains quoted amendments, lists and tables. The [XML body test](../README.md) is narrower.

For warning coverage, every non-space body character must fall under a matching `LegBlockNotYetInForce` heading. Nested blocks inherit the outer warning. The analysis reads the supplied markup without executing scripts or testing rendered visibility.

For an incoming register, `--partial FOLDER` keeps unattempted pages pending and cannot replace the report. Full replay requires the sealed manifest and all successful numbered bodies. Earlier failed attempts stay in `previous`. Use `--write` only after reviewing any changed inputs.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
