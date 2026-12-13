# References which travelled with an insertion

[Read the article](essay.md) · [Plan and additions to it](protocol.md) · [Counts and row concordance](results.json) · [Every internal link](links.tsv.gz)

This study separates three questions. Does the code identify anything in the document? What happens to the words after insertion? What can a reader reach on a particular page? A positive answer to one cannot supply an answer to either of the others.

## Files and reproduction

Run from the project root with the archived copies.

```sh
python3 -B -S research/annual/company/identifiers/audit.py
python3 -B -S -m unittest discover -s research/annual/company/identifiers
python3 -B research/annual/company/identifiers/audit.py --pdf
```

The first command replays the XML and HTML work and checks the print files by digest. The last reruns two PDF extractors on selected passages. Only `--record --pdf` replaces outputs. The two archives on the downloads page supply the code, outputs, manifests and original captures. No live retrieval is needed. The order of the tab-separated list follows the catalogue and each primary or secondary text in document order. An ordinal begins at one within each instrument. Hashes in the report refer to the uncompressed table and individual uncompressed responses.

## Denominators

Count occurrences of `InternalLink` in the Primary or Secondary tree of each complete dated English file. The identifier comparison covers the whole XML including notes and any separate versions. One id means only a single candidate. A code can point into a quotation. Empty text is retained. An absent or empty Ref would stop this check. The denominator is a selected corpus with many highly linked Acts. The 33 instruments with no such element can contain many legal cross-references.

| Location, assigned in the order shown | Occurrences | No matching id |
| --- | ---: | ---: |
| Inside a block amendment | 2,914 | 0 |
| Under other markup, including tables | 126 | 90 |
| Outside a P1 with the required legislative identifier | 60 | 19 |
| Within the [graph study](../../../validation/edges/protocol.md) | 5,335 | 1,498 |
| All | 8,435 | 1,607 |

The graph subset contains 1,463 missing bare references and 35 missing codes accompanying an address. The reconstruction checks all four original totals. Excluded rows retain the first applicable exclusion. Anchor and unit contain the nearest available id and the nearest P1 id respectively. The heading `sentence_sha256` refers to the complete containing XML Text run, which may be part of a sentence or several sentences. Whitespace is collapsed. The hash is empty where there is no Text parent. The value column in the JSON counts distinct (document, Ref) pairs.

Of 1,607 missing occurrences, 1,047 find no id in the remaining documents, 195 find one document, and 365 find several. Among the 195, the four with an address already specify an instrument. The sensitivity test looks at the other 191.

* A simple label comparison succeeds on 65. Take the immediate Pnumber of the candidate, comparing it to the link label after removing, at most, one enclosing pair of brackets. This deliberately does not interpret a range, a composite label or words such as “subsection”. No result here is a recall estimate.
* Of the 65, 51 have at least one quoted link with the same label, code and containing text in the candidate document. Both panel examples find two. In 50, one quotation also has the same P1 number as the source, contains the candidate and passes all earlier requirements. An identical number alone does not identify an Act or distinguish a section from a schedule paragraph.
* In `census.unique_tests`, each three-element array reports zero, one or several quotations. “Matched” means the initial label check passed. “Both” requires one and the same quotation to satisfy the two structural tests. Rows counted here are occurrences and may rely on the same event. A number, a cross-reference in a quotation and the effective words at the relevant date require separate assessment.

## Reading the two panels

In [Financial Services and Markets Act 2023, s 46](https://www.legislation.gov.uk/ukpga/2023/29/section/46/enacted), (2) and (7) contain complete, separately numbered insertions. We compared every text run and number of both inserted sections with both revised sections. The quotation and each host use p00168 on “(1)”. The two subsection (1) elements in the 2023 Act have different identifiers. The first list, including 1N, has p00168. The second, including 2M, has p00169. The parallel text and separate boundaries support an internal reading of each reference. Reading both as the first would fail to give the second exception work in relation to its own list. No assumption about the scope of an actual Treasury instrument enters this observation.

The web check locates both lists after their fragment targets in the amending Act, with both links going to the first, as enacted and on 1 January 2025 and 1 December 2026. In each receiving section at the latter two dates, the same exception text is displayed with no operative hyperlink on (1). In the [printed Act, p 66](https://www.legislation.gov.uk/ukpga/2023/29/pdfs/ukpga_20230029_en.pdf#page=74), the two subsections (1) and the two exceptions agree with the words in the original and revised files after removing whitespace.

## The index experiment

Match the 31 linked two-cell rows of CTA 2009 Schedule 4, including their order of labelled links within each cell, against the three linked insertions in Finance Act 2024 Schedule 1 paragraph 12(10) and the 28 in Schedule 2 paragraph 5(4). Ignore the delimiting quotation marks and punctuation in the amending web tables. One other inserted row in Schedule 1 has no corresponding InternalLink and falls outside the question. Check the source and target table texts by row key, since the new entries are interleaved with existing entries in the index.

The printed-label procedure knows the Part, sections and single brackets encountered here. It carries a section only to an immediately following subsection. In a second procedure, the original codes lead to numbered XML nodes in Schedule 1 paragraph 9 or Schedule 2 paragraph 1. Test the kind and number inferred from each original node against the number read from the row, then test for a unique non-quoted counterpart with the expected IdURI in both full receiving Acts. The counterfactual route does not replace publisher markup.

All 84 codes are missing in both whole receiving files, with the same 84 empty hrefs on the four Schedule pages. Of these occurrences 24 refer to Part 14A, 40 to a section, 20 to a subsection. The original two Schedule web pages include target anchors for the 24 and the 20. None of the 40 section fragments has a corresponding id or named anchor. This is an inspection of received markup. Scripts could change it. Matching a number does not show the wording is unchanged or give a definition priority over one in the section. The atlas links take readers to the parent section, retaining the subsection label. Four dated section pages were checked separately for the development and production entries.

## Address comparison

The [Enterprise Act, s 126](https://www.legislation.gov.uk/ukpga/2002/40/section/126/2025-01-01) and the [amending Schedule](https://www.legislation.gov.uk/ukpga/2024/13/schedule/13/paragraph/1/enacted) preserve the same text runs, provision labels and five references to section 332. The HTML constructs different URLs for the two Acts. The experiment follows **one** pair of addresses, for (7), plus the proposed section 126(7) address. It records both redirects, their fragments and the 404. A fourth page shows how the same code is used in the Sentencing Act 2020. It is a counterexample to searching for a bare code after discarding an explicit address.

We visually checked PDF pages 255 and 336 of the 2024 Act (printed 237 and 318). On page 255 the fonts produce garbled text in both extractors. Even on 336, “office” is corrupted. The PDF procedure checks only the legible references on 336, the category of recipient and the list of public bodies at the address fallback. The difference between firms and associations on pages 255 and 336 is checked in XML and by inspection of the rendered pages. No finding about the validity of actual service follows.

## Independent checks after the first comparison

[Regulation 2 as made](https://www.legislation.gov.uk/uksi/2023/1273/made#regulation-2) is an external check on the panel reading. The enabling power took effect before the disqualification. Regulation 2(1) lists cases under 1O, 1Q and 138IA against section 1MA(1). Regulation 2(2) names 138JA against 2LA(1), excepting members appointed under 138JA(8) from the relaxation. Our example uses (9) and the first limb, without purporting to describe all the remuneration that can qualify. There is also a case involving remuneration from the Payment Systems Regulator. No particular office holder is under assessment.

The XML and two PDF projections check the dates, saving and named sections separately. The case uses the original provisions. Requests for dated revised regulation texts returned 404. The first request for the complete Commencement No. 1 XML timed out. The archive includes the relevant regulation and the print instead. The explanatory memorandum bears the suffix _001 in the publisher’s alternative-format listing. The failed addresses remain in the manifest. The two 2026 host provisions and versions of the 2023 Act are further checks on the reference labels. They cannot prove which instrument would apply to an appointment today.

The [fifty-target review](fifty/) made a separate reading of the 50 remaining candidates and replayed the selection. It found two additional clauses in the revised planning provisions and a useful limitation outside an amendment whose words agree. The review concerns this selected set of references only.
