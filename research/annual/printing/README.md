# One citation, two sections

The [article](essay.md) follows a reference in the Social Security (Amendment) (Scotland) Act 2025. The [data](results.json) contain a register of the 15 Acts, source addresses and digests, the split reference in two editions and nine deliberately selected comparisons. The as-passed and enacted texts use different numbers. Number a passage by its own edition before following a reference.

## Replay

Run these commands from the repository root. The first two need only Python 3.11 or later and the archived files. No command here accesses the network.

```sh
python3 -B -S research/annual/printing/verify.py
python3 -B -S -m unittest discover -s research/annual/printing -p 'test_*.py'
python3 -B research/annual/printing/verify.py --pdf
```

The last command additionally checks selected marks in all 16 PDFs with pypdf and PDFium. We used pypdf 6.16.1 and pypdfium2 5.7.1 with PDFium 149.0.7802.0. [The PDF checks](paper.py) count covers as pages, check document lengths and compare distinctive words and numbers after Unicode normalisation, case folding and removal of whitespace. The two engines must each find the specified text on the specified page. The reading of the notice and the correspondence between provisions are editorial judgements. No program establishes the legal meaning of an amendment.

The default replay checks the hashes and completeness of the PDFs. It also checks the archived parliamentary listings against the official titles and assent dates, the selected references against the legislation, the December extracts against the whole Act, the HTML destinations and the two recorded effects. It then requires equality with the saved results. The `--record` option writes a replacement after review. A source change needs a separate review of the frozen manifest digests. The tests alter inputs in memory, including moving a branch without changing its identifier.

## Parliament’s records

The cohort is every 2025 Scottish Act in the [annual evidence](../evidence/manifest.json). We linked each to a Scottish Parliament Bill page using its official link back to the Act, matching title and date. We inspected the pages on 13 December 2026. [The extracts](evidence/pages.json) retain the end of Stage 3 and the passage and assent details with the link to the Act. Each has the original page URL, byte count, SHA-256 digest and UTC save time. The [extractor](catalogue.py) takes local files named `01.html` through `15.html` by Act number. With the original responses, this command verifies each cut, URL and original digest.

```sh
python3 -B -S research/annual/printing/catalogue.py /path/to/originals
```

The captures are limited to the relevant panels. A later page may differ even if its links are unchanged. A missing notice means the page offered no such link in that panel when inspected. It does not exclude corrections, other records or later publication. In particular the Land Reform Bill’s as-passed file name includes *corrected*. We do not infer a history from that name. A date labelled *posted* dates the listing. It cannot date the editorial decision.

All twelve linked printing notices describe work between publication of the Bill as passed and Royal Assent. Parliament explains that the clerks judge whether a change is suitable and that printing changes should preserve legal effect. See, for example, [the opening paragraphs of SP Bill 35B–PC](https://www.parliament.scot/-/media/files/legislation/bills/s6-bills/social-security-amendment-scotland-bill/stage-3/printing-changes.pdf). We follow the Parliament page and the enacted title and date for identity. The Social Security notice gives Session 6, 2025 even though the Bill as passed is labelled Session 6, 2024.

We selected the passages after viewing the annual flags and notices. This was an exploratory comparison. We included the two Elections examples that prompted it, controls with matching and missing links and the separate split and neighbouring-section examples. We made no attempt to classify every printing change, locate every correction outside these notices or estimate an error rate.

| Document | Printed page | PDF page | Point checked |
| --- | ---: | ---: | --- |
| SP Bill 35B as passed | 7, 8, 11 | 9, 10, 13 | Clauses 3A and 4 and the reference from 7(3)(b) |
| 2025 asp 2 | 7, 8, 11 | 11, 12, 15 | Sections 4 and 5 and the reference from 8(3)(b) |
| SP Bill 26B as passed | 46, 70 | 54, 78 | The supporter and the reference to 59(1)(a)(i) |
| 2025 asp 12 | 46–47, 70 | 56–57, 80 | The supporter and the reference to 94(2)(a)(i) |

## The cross-checks

- Under the 2018 Act, the published text of section 41(4)(b)(i) lacks the number 40 that section 8(3)(b) of the 2025 Act asks the reader to locate. Section 5(2)(b)(i) supplies that number in an insertion. The two effects appear together in the December XML. The link destinations split after the first two components of the printed address. We check their occurrence in order, unique identifiers, numbered targets, URIs, the absence of the printed path and the anchors returned in HTML. The tests do not determine legal effect, commencement, entitlement or the publisher’s editing process.
- For each of nine selected changes, [the readings](readings.py) give the row’s clause or schedule and printed page and line in the Bill, the page in the notice itself, the enacted address and the changed reference. We count one changed reference per row. If linked, we check the chosen number or letter against the number of the destination. We preserve every link from the containing passage, including unrelated ones. The number check alone cannot establish correct meaning. The two Elections corrections are also traced separately in [the annual study](../elections.py).
- The three Education rows show why a missing link is a separate observation. The added reference in section 7(1)(b) is present in words only. Section 16(11) links the added letter (b) to subsection (8)(b), and schedule 1 paragraph 2(1)(c) links (a) to paragraph 8(1)(a). For the Victims Act, compare the identical words in sections 95(1) and 96(9). The link to subsection (8) inside section 96(9) concerns a different reference.
- Within the amendment in section 61(4) of the Victims Act we locate 22F and 22G by their printed numbers. Inserted 22G lacks its own XML identifier. The links inside 22G(7) lead to numbered elements under 22F. The supporting words are checked at both locations.

## Sources and reuse

The [parliamentary receipts](evidence/manifest.json) cover the eleven new notices and two Bills. The Elections notice is shared from [the annual Bill material](../bills/manifest.json). The [statutory controls](controls/manifest.json) include the two printed Acts, four December representations of the 2025 Social Security Act and the earlier Act’s section 41. The enacted CLML files and both [rendered section 8 pages](../rendered/manifest.json) come from the annual study. Digests for compressed evidence refer to the bytes after decompression.

Contains information licensed under the [Scottish Parliament Copyright Licence](https://www.parliament.scot/about/copyright). Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). This independent, AI-assisted research carries no official endorsement.
