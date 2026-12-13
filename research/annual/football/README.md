# The link that moved with the wrong paragraph

The [article](essay.md) follows five passages from the Football Governance Bill [HL] to the Football Governance Act 2025. The [initial transcription](transcription.json) records where each fragment actually points in the introduced print. The [comparison](results.json) gives the literal identifiers in each of the four files and a separate table of the stable Bill identifiers.

## Replay offline

Run from the repository root with Python 3.10 or later. No third-party packages or network access are required.

```sh
python3 -B research/annual/football/verify.py
python3 -B -m unittest discover -s research/annual/football -p 'test_*.py'
```

The first command checks the stored output against a new reading of the retained evidence. Use `--record` only to replace the results after review. The tests change links, identifiers, dates, printed numbers, context, repetitions and physical nesting. In one test we redirect every component of a reference to a different existing paragraph. Even an apparent correction must fail to reproduce the observation.

## Selection and dates

This was a follow-up to an inspection of links in the 2025 files. We had seen the Act and the discrepancies before selecting the passages. The transcription was made after viewing the sources. It provides a separate checkable record of our reading, with no claim of advance registration or independent annotation.

Parliament’s [publication list for Bill 3832](https://bills.parliament.uk/bills/3832/publications) and [stage record](https://bills.parliament.uk/bills/3832/stages) identify the prints and the Royal Assent date. We took all three full Lords prints listed for this Bill. For the middle print the catalogue lists HTML and PDF. We used the HTML. The comparison excludes individual amendments, Commons prints and Bills from earlier Parliaments.

| Print and publication record | Format and source | Catalogue date | XML field named published |
| --- | --- | --- | --- |
| [HL Bill 41, introduced](https://bills.parliament.uk/publications/56544/documents/5217#sched_2__para_16__subpara_5) | [Akoma Ntoso XML](https://bills-api.parliament.uk/api/v1/Publications/56544/Documents/5216/Download) | 24 October 2024 | 24 October 2024 at 11.45.04 UTC |
| [HL Bill 59, after Committee](https://bills.parliament.uk/publications/57769/documents/5630#sched_2__para_16__subpara_5) | [HTML](https://bills-api.parliament.uk/api/v1/Publications/57769/Documents/5630/Download) | 16 January 2025 | No XML used |
| [HL Bill 82, after Report](https://bills.parliament.uk/publications/59797/documents/6229#sched_2__para_17__subpara_5) | [Akoma Ntoso XML](https://bills-api.parliament.uk/api/v1/Publications/59797/Documents/6230/Download) | 17 March 2025 | 18 March 2025 at 15.39.41 UTC |

The XML has three publication fields in each Bill. The work, expression and manifestation dates agree within each file. We use the catalogue’s display dates as print labels. The final source is [the Act as enacted](https://www.legislation.gov.uk/ukpga/2025/21/enacted/data.xml) in the [annual archive](../evidence/manifest.json), dated 21 July 2025. The underlying editions predate the 1 December 2026 research cut-off. We observed all four files on 13 December 2026. We cannot establish that the files available on those earlier dates were byte-for-byte identical to the copies we saw.

## What to look for

Each marked fragment counts once and repetitions count again. A single reference such as section 82(10) can occupy two fragments. The passages are fixed across versions.

1. In Schedule 2 compare the Board and Expert Panel provisions as a pair. Read sub-paragraphs (1), (5) and (7) in particular. In the [introduced print](https://bills.parliament.uk/publications/56544/documents/5217#sched_2__para_16) they are paragraphs 16 and 29. In the [Report print](https://bills.parliament.uk/publications/59797/documents/6229#sched_2__para_17) and the Act they are paragraphs 17 and 31. The two texts describe different meetings. Each contains ten fragments. The first seven in either text point to the Expert Panel provision or one of its descendants. The last of these seven points specifically to (7)(b). The other three are shared references to section 82 and its subsections (10) and (11). Identical sequences alone would therefore make a poor test for mistakes.
2. Compare [clause 45(3)](https://bills.parliament.uk/publications/59797/documents/6229#sec_45__subsec_3) with [clause 46(3)](https://bills.parliament.uk/publications/59797/documents/6229#sec_46__subsec_3). Each contains three fragments. Both cite their own (2)(b), then refer to the coming into force of *this section*. Both final links point to clause 45. We make no finding about commencement or the consequences for any club.
3. Read the introduction and all seven items in [Schedule 9 paragraph 7(2)](https://bills.parliament.uk/publications/59797/documents/6229#sched_9__para_7__subpara_2). The first fragment names Schedule 7. Of the remaining 24, the Schedule numbers in item (b) are 9, 9, 7, 7, 7. In (d) they are 9, 7, 7, 7. In the five other items every fragment leads to 7. As a separate check, test the three letters in (b) under both [Schedule 7 paragraph 2(2)](https://www.legislation.gov.uk/ukpga/2025/21/schedule/7/paragraph/2/enacted) and [Schedule 9 paragraph 2(2)](https://www.legislation.gov.uk/ukpga/2025/21/schedule/9/paragraph/2/enacted). Both have (c) and (d). Only the former has (g).

## How the comparison works

The [replay](verify.py) reads the five groups of rows in the order shown in the transcription. For the Report print and the Act, it changes Schedule 2 paragraph 16 to 17 and 29 to 31 on both sides of each row. No other number is adjusted. It then checks the supplied readings against the actual destinations. The comparison is limited to those two specified changes.

The source is the nearest numbered provision. An introduction or closing passage belongs to its parent. A fragment is compared by source, visible label and destination in document order within each group. Whitespace is collapsed. The checks require a unique address, the printed number and the correct enclosing provision for the selected paths. Context words are checked separately. They do not decide what a reference legally means.

- The Bill XML uses `eId` for a position and `GUID` for an identifying code. Every selected `ref` has an `href` to an existing position. Its `ukl:targetGuid` matches the code on that destination. The class is `valid`. We report that literal label without inferring which checks its publisher ran.
- The Committee HTML uses `id` and `data-guid` on provisions, an anchor with `href` and an enclosing `cite` with `data-uk-targetguid` and the class. For this balanced extract the reader supplies a single root and closes the HTML line breaks so that the XML parser can read the tags. It does not render the page.
- For both formats we check that the numbered sources, destinations and five selected groups retain their codes across the three prints after renumbering. The two paragraph codes in the main example are also checked against their literal values.
- The Act uses CLML. Each selected `InternalLink` must have a `Ref` leading to a unique `id` in this file. Both its `IdURI` and `DocumentURI` must equal those of the destination. We make no assertion of GUID continuity into the Act.

A constant numerical destination cannot account for the Schedule 2 link changing from 29 to 31. These observations do not identify a drafting action, a conversion process or a cause. The 51 fragments recur in four versions. Counting each appearance as a separate error would treat related observations as independent and include the controls as mistakes.

## Retained evidence and reuse

The [manifest](evidence/manifest.json) gives the original download URLs, sizes, local UTC save times, and SHA-256 digests for the originals and the uncompressed extracts. The three relevant [catalogue entries](evidence/catalogue.json) come from the [Bill publications API](https://bills-api.parliament.uk/api/v1/Bills/3832/Publications). It is a changing list. The extracts preserve both XML bodies, including schedules, and the HTML from its first opening section to the last closing section. The XML keeps the document identity metadata with personal entries removed. The covers, preface, preamble and conclusions are excluded. The extracts are research copies and should not be used as complete Bill documents.

If the matching originals are available locally as `bill.json`, `5901041.xml`, `5901059.html` and `5901082.xml`, compare the cuts and full original hashes with the archive. The ordinary replay does not require those files.

```sh
python3 -B research/annual/football/extract.py /path/to/originals
```

The extraction command has a separate `--record` option for intentionally replacing the archive. It uses local file modification times for the save times. A later download of the same publication may differ.

Contains Parliamentary information licensed under the [Open Parliament Licence v3.0](https://www.parliament.uk/site-information/copyright/open-parliament-licence/). The Act contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
