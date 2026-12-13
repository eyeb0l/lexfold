# Two counts of 561 share only two addresses

In the 61 [whole XML files](../../../data/raw/) for **1 January 2025**, 561 first-level provisions have a nearest editorial end date on or before that day. Exactly 561 contain a `Repeal` element somewhere below them. **Only [section 12](https://www.legislation.gov.uk/ukpga/1990/8/section/12/2025-01-01) and [section 23B](https://www.legislation.gov.uk/ukpga/1990/8/section/23B/2025-01-01) of the Town and Country Planning Act 1990 satisfy both tests.** In each, all the body words sit inside `Repeal` markup.

This comparison on 13 December 2026 audits what the [archived XML](../../../data/raw/ukpga-1990-8.xml.gz) contains. It cannot establish what an HTML reader displays, when a provision took effect, whether an amendment operated or how a saving applies. Links identify places to look. The offline check made no new requests.

## What survives the end date?

Start at the physical `P1` and move outwards. Stop at the first element with either `RestrictStartDate` or `RestrictEndDate`. Keep that element’s pair, including a missing endpoint. Among the 561, the pair comes from the `P1` itself in 27 cases, its `P1group` in 530 and a `Pblock` in four. The end dates span 1 November 1991 to 12 February 2019 across 13 Acts. No end falls on the comparison day. A strict “before” test therefore gives the same count. Separately 134 starts fall on the day.

| Nearest pair | All in scope | End by day | Of those, letters | Blank | Dots only |
| --- | ---: | ---: | ---: | ---: | ---: |
| Start before end | 3,149 | 359 | 340 | 16 | 3 |
| End only | 196 | 136 | 135 | 1 | 0 |
| Equal dates | 192 | 57 | 55 | 2 | 0 |
| Start after end | 9 | 9 | 8 | 0 | 1 |
| Start only | 30,136 | 0 | 0 | 0 | 0 |
| **Total** | **33,682** | **561** | **538** | **19** | **4** |

Equal dates give an empty half-open interval. A closed interval would include one day. Neither convention fixes reversed dates. All 33,682 paths contain a dated element. None contains an explicitly empty date attribute. Of the 192 equal pairs, 135 lie wholly after the comparison day.

The [Immigration Act 1971 XML](../../../data/raw/ukpga-1971-77.xml.gz) supplies four controls. Sections 12 and 13 both end on 2 October 2000, with `Match="false"` and no status. Section 12 has dots. Section 13 retains the appeal wording and 687 runs of letters. Section 15 starts and ends on that same date and has 684 runs. Schedule 5 paragraph 4 has a printed 4 and an empty `Text` element.

**How much text?** A heading, printed number or embedded amendment alone cannot pass the body test below. Even a two-word cross-reference can pass, as in [Financial Services and Markets Act 2000, Schedule 19 paragraph 18](https://www.legislation.gov.uk/ukpga/2000/8/schedule/19/paragraph/18/2025-01-01). As exploratory checks, 391 of the 561 have at least 20 runs of ASCII letters, 284 at least 50 and 192 at least 100. In 317 the body contains a lower-case whole word *may*, *must* or *shall*. **91** meet all four stricter conditions together.

- The two dates exist and the start precedes the end.
- The body has at least 100 runs of letters.
- It contains at least one of those three words.
- The entire subtree lacks `BlockAmendment`, `InlineAmendment`, `BlockExtract` and `Repeal`.

These tests show that lengthy wording survives even a restrictive screen. They do not classify duties. Of the 561, 27 contain a block amendment, eight an inline amendment and two both. All four marked `Dead` retain words. For example [Environmental Protection Act 1990, Schedule 5 paragraph 8](https://www.legislation.gov.uk/ukpga/1990/43/schedule/5/paragraph/8/2025-01-01) retains the instruction to insert a section even after the proposed text is excluded. Also suppressing all `Repeal` content leaves 536 with letters, 21 blank and four dotted.

## What can a single flag predict?

Each row below is a separate selection. The last four columns count overlaps with independently observable XML features. There are 4,442 blank or dotted bodies in the full sample, 561 nearest ends by the day and 281 nearest starts after it. No case falls into both date groups.

| Select a P1 by | Selected | End by day | Later start | Blank or dots | Letters |
| --- | ---: | ---: | ---: | ---: | ---: |
| End by day on the P1 itself | 27 | 27 | 0 | 2 | 25 |
| End by day on the nearest dated element | 561 | 561 | 0 | 23 | 538 |
| End by day anywhere from P1 to root | 570 | 561 | 0 | 23 | 547 |
| Any descendant `Repeal` | 561 | 2 | 0 | 9 | 552 |
| Nearest `Status="Repealed"` | 1,235 | 0 | 0 | 1,229 | 6 |
| Nearest `Status="Prospective"` | 710 | 0 | 2 | 67 | 643 |
| Nearest `Match="false"` | 2,448 | 520 | 280 | 1,030 | 1,418 |

- **Look for a blank or dotted body.** The nearest end test flags 538 lettered bodies and misses 4,419 blank or dotted ones. The `Repealed` label flags only six lettered bodies, yet misses 3,213 blank or dotted ones. All six are in [ITEPA 2003, Schedule 2 paragraphs 14 to 18A](../../../data/raw/ukpga-2003-1.xml.gz). Paragraph 14 retains 319 runs with the status on the P1 and no end date. In the other direction, [Freedom of Information (Scotland) Act 2002, Schedule 1 paragraph 32B](../../../data/raw/asp-2002-13.xml.gz) has dots, no status and no end. Simply looking for any letters in the raw P1 would count the B in 32B. Across the sample this broader test finds letters in 1,219 blank or dotted bodies.
- **Look for the nearest end by the day.** Of the 561, 557 have no status. The four others carry `Dead`. A `Match="false"` search misses 41, including [Immigration Act 1971, Schedule 4A paragraph 5](https://www.legislation.gov.uk/ukpga/1971/77/schedule/4A/paragraph/5/2025-01-01), where the P1 itself gives 6 April 2015 to 31 May 2016. It also picks up 1,928 outside this set. A match attribute can concern other editorial distinctions. Its absence supplies no positive finding.
- **Look for a later start.** A `Prospective` search misses 279 and adds 708. The [Procurement Act 2023](../../../data/raw/ukpga-2023-54.xml.gz) alone supplies 254 later starts. Section 1 gives 24 February 2025 with no status. Conversely [Freedom of Information Act 2000, section 11A](../../../data/raw/ukpga-2000-36.xml.gz) has `Prospective` and a start of 1 September 2013 on the same group. In the other 709 prospective cases the date and status come from different elements. Both positive tests coincide in [Sentencing Act 2020, Schedule 22 paragraphs 101 and 102](../../../data/raw/ukpga-2020-17.xml.gz), where the status is on each P1 and the start is on Part 8.

## Which version and which ancestor?

The [previous audit](../../../docs/corpus-review.md) warned against filling a missing end by climbing to a different element. Doing that independently for each endpoint produces 37 reversed pairs and 430 equal pairs. Keeping the nearest pair intact gives nine and 192. Taking the latest start and earliest end over **all** levels instead gives 851 reversed pairs. This last result describes how often the recorded windows fail to intersect. It does not show 851 reversed dates printed together in the source.

- At [Online Safety Act 2023, section 71](../../../data/raw/ukpga-2023-50.xml.gz) the nearest group starts on 29 June 2026 with no end. The chapter ends on 6 April 2025. At [Equality Act 2010, Schedule 11 paragraph 5](../../../data/raw/ukpga-2010-15.xml.gz) the P1 starts on the very day the schedule ends, 30 April 2021. Counting any earlier end adds all eight paragraphs of this schedule and [Town and Country Planning Act 1990, section 21](../../../data/raw/ukpga-1990-8.xml.gz). All nine have letters.
- Read `Status`, `Match` and `RestrictExtent` independently, starting again at the P1. Eleven paths have both `Prospective` and `Repealed`. In [Companies Act 2006, Schedule 9 paragraph 9](../../../data/raw/ukpga-2006-46.xml.gz) the P1 and Part have the former, the Schedule the latter. The Schedule supplies the date. The body has dots. A container’s date may describe an editorial version of that container, while status describes a child. These observations cannot distinguish all reasons why the publisher retained the material.
- The 561 divide by literal nearest extent into 311 `E+W`, 180 `E+W+S+N.I.`, 64 `E+W+S` and six `N.I.`. In [Environmental Protection Act 1990, sections 36 and 78X](../../../data/raw/ukpga-1990-43.xml.gz) the England and Wales groups carry reversed pairs. The linked Scottish alternatives in `Versions` share the respective `IdURI` and number, have distinct dated `DocumentURI` values and give the same starts with no end. Section 36 has dots in one and words in the other. Section 78X has different wording in both. Only the England and Wales versions enter the count. A shared identifier cannot settle which wording to read. See also the [territorial comparison](../../territories/README.md).

## Scope and replay

Count every physical legislation-namespace `P1` in document order, once per whole file. Of 36,086, the original traversal excludes 2,328 inside block amendments without an `IdURI`, 69 in `Versions` and seven below XHTML wrappers in [Civil Procedure Rules 1998, rule 2.1](../../../data/raw/uksi-1998-3132.xml.gz). The seven include three table entries numbered 5, 6 and 7 that all carry `rule-2.1-5-2` and the same two URIs. Across all physical P1s, within each document, 67 non-empty `IdURI` values occur twice and two three times. Each of `id`, `IdURI` and `DocumentURI` is unique within its document in the retained 33,682. There are 28 empty printed marks in that set. The [wider census](../repeated/README.md) includes subordinate levels.

The body projection takes characters in legislation `Text` once, preserving inline tails and collapsing whitespace. It skips titles, printed numbers, reference markers, embedded amendments and extracts, nested P1s, metadata, commentary, footnotes, explanatory notes and version containers. It keeps insertions, substitutions and `Repeal` unless testing the additional exclusion. Blank means no characters after normalisation. Dots allow spaces, full stops or ellipsis characters only. Letters use Python’s Unicode alphabetic test. These measures omit wording carried solely by other elements, graphics and generated punctuation. They cannot determine the effect of inline territorial changes.

From the repository root, using Python 3.11 or later with the standard library, run the following commands.

```sh
python3 -B -S research/verification/intervals/verify.py
python3 -B -S -m unittest discover -s research/verification/intervals
```

The [script](verify.py) reads the [sample list](../../../data/sample.txt), verifies the complete archive inventory and dated roots, reconstructs the XML rows and checks them in order against [the corpus](../../../data/corpus.json.gz). The comparison covers source URL, decompressed SHA-256, provision URI, dates, inversion flag, extent and status. It then compares the full [report](results.json) byte for byte. Use `--write` only to replace that report after review. The report includes all input digests and selected controls. The sample is purposive and supplies no estimate for the whole statute book.

Use `--rows` for one JSON object per physical P1 on standard output after verification. Filter `scope` to `sample` for the tables above. The pair `instrument`, `p1` identifies an occurrence, counting from one. `Pnumber` records normalised text without generated punctuation. The attribute trail `path` lists relevant elements from inside out, with `up` counting every parent step. `body_sha256` covers the normalised body encoded as UTF-8. No stored excerpt is required to compare two projections.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
