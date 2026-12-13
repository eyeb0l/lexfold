# When a provision address repeats

In the [Immigration Act 1971](../../../data/raw/ukpga-1971-77.xml.gz), the XML of section 25(2A) gives two successive paragraphs the mark **(b)**. One begins with a British subject, the other with a British overseas territories citizen connected to Gibraltar. Both carry `section-25-2A-b`, the same `IdURI` and the same dated `DocumentURI`. Selecting the first match silently loses the second passage.

The [case record](results.json) gives both paths. Starting at `Legislation`, follow `Primary / Body / Part[4] / P1group[4] / P1 / P1para / P2[3] / P2para`. The two paragraphs are `P3[2]` and `P3[3]`. The first child of that kind, `P3[1]`, is (a) and has a unique dated address.

## Inside a single provision

In 61 archived documents dated **1 January 2025**, 18 dated addresses repeat inside one physical `P1`. They cover 37 occurrences in 15 sections, rules or regulations across seven instruments. The body text differs within every group. The cases call for different reading strategies.

| XML relationship | Printed marks | Groups | Places to inspect |
| --- | --- | ---: | --- |
| Same immediate parent | Same | 8 | Immigration Act 1971 s 25(2A)(b), Road Traffic Act 1988 s 6D(2A), Environmental Protection Act 1990 s 153(1)(n), (rr) and (uu), Civil Procedure Rules 1998 rr 45.37(a)(i), 82.23(3) and 85.2(1)(u)(vi) |
| Same immediate parent | Different | 6 | Environmental Protection Act 1990 s 34(1)(b) and (ba) in the Scottish version, Companies Act 2006 s 112(1) and (3), Civil Procedure Rules rr 25.1(1)(o) and (p), 30.3(2)(f) and (h), 55.1(g) and (h), 65.11(2)(b), (c) and (d) |
| Separate wrappers under one numbered ancestor | Same | 2 | Universal Credit Regulations 2013 reg 110. Steps 1 and 3 each contain (a) and (b) |
| Separate wrappers under one numbered ancestor | Different | 2 | Sentencing Act 2020 ss 185(3) and (5), 207(3A) and (4) |

In [rule 85.2](../../../data/raw/uksi-1998-3132.xml.gz) one (vi) reads “money” and the next “premises”. In [regulation 110](../../../data/raw/uksi-2013-376.xml.gz) the step headings distinguish the two calculations. For [section 112](../../../data/raw/ukpga-2006-46.xml.gz), following the printed (3) requires looking past an address ending in `/1/2025-01-01`. The archive alone cannot tell us how that address came about.

A shared parent and printed mark still leave questions of scope open.

- In [section 6D](../../../data/raw/ukpga-1988-52.xml.gz), the second (2A) carries a substitution reference. The linked editorial note marks the substitution “(S.)”. Looking only at the nearest `RestrictExtent` would miss this distinction.
- In [section 153](../../../data/raw/ukpga-1990-43.xml.gz), both occurrences of each shared address carry `Repeal` around the mark with `Extent="E+W"` and `RetainText="true"`. One (rr) has only dots in its body. A third (n) has a different identifier, `section-153-1-nn2`. Its presence matters when searching by the mark.

The check observes XML and its annotations. It leaves legal effect, commencement, the reason for an address and the result of requesting a narrow URL open.

## Reconcile the counts

There are 278,369 physical elements in the legislation namespace at levels `P1` to `P7`. The highest level found is `P5`. Each has one direct `Pnumber`. The 58 empty marks stay in the address census and none contributes to a repeated `id`. Of 29,498 elements inside embedded amendments, 1,418 have an `id` and none contributes to a repeated one.

| Attribute | Elements carrying it | Repeated values | Elements in those groups |
| --- | ---: | ---: | ---: |
| `id` | 250,289 | 1,043 | 2,125 |
| `IdURI` | 248,870 | 1,043 | 2,125 |
| `DocumentURI` | 248,870 | 23 | 48 |
| `shortId` | 1,460 | 227 | 1,302 |

Each key is compared literally within a document. A triple contributes one group. The two sets of groups for `id` and `IdURI` have identical membership. The script checks that equality and that each repeated `DocumentURI` lies inside one of those groups. The auxiliary `shortId` has a separate count throughout.

- **1,021** groups span explicitly linked versions. They come from just 69 locations with 70 alternative versions because a whole section and many of its children can each repeat. In 1,018 groups every occurrence has a different physical `P1`. Two groups have no `P1` in the table in Schedule 5 to the Road Traffic Regulation Act 1984. One mixed group covers the England and Wales (b) and the Scottish (b) and (ba) in section 34(1) of the Environmental Protection Act. Only the last two share a dated address.
- **22** groups occur wholly in the main tree. Of these, 17 are inside one `P1`. Four cross `P1` boundaries. Two arise in Schedule 1 paragraphs 263 and 272 to the Income Tax Act 2007, one in Civil Procedure Rules 73.3 and 73.7, and one in the three table entries numbered 5, 6 and 7 inside rule 2.1(2). Those table entries are themselves distinct `P1` elements. The last group has no `P1`. It spans Grounds 7B and 14 in Schedule 2 to the Housing Act 1988.

Thus the 23 repeated dated addresses comprise the 22 main groups and the Scottish pair. The 18 within one `P1` comprise the 17 main groups and that pair. A separate test for the same non-empty printed mark at the same level under the same immediate parent finds 126 groups. In 115 the identifiers are all different, in seven they are all the same, in one only some coincide, and three sit in embedded amendments without identifiers.

## How to reproduce it

Run from the repository root with the Python standard library. The first command regenerates both records in memory and compares the complete contents. The second uses Expat events to check addresses, sibling marks, physical paths, parent identity and the uniqueness of each selected control. The tests include altered records and synthetic nested tables and versions.

```sh
python3 -B -S research/verification/repeated/census.py
python3 -B -S research/verification/repeated/replay.py
python3 -B -S -m unittest discover -s research/verification/repeated
```

The [full record](observations.json.gz) is gzipped JSON keyed by instrument. Each input is checked against the [corpus digest and dated source](../../../data/analysis.json). Use `census.py --write` to replace the records after review. Neither script makes requests.

- `position` counts the seven element types together in document order from one. `p1` is the closest physical `P1`, including the element itself. `parent` is the closest numbered ancestor, excluding the element. A missing ancestor has no identity. Paths count same-name siblings from one, with `x:` for XHTML and the legislation namespace otherwise.
- Each version is read in place once. Classification as linked requires a unique concurrent source on the main path, a direct reference to a unique version, a matching concurrent wrapper and distinct extent labels corroborated by the version description. An uncertain link remains unresolved. Replay compares the sets of source references and version identifiers against the [territorial study](../../territories/README.md). The two version controls here compare section 79 of the Local Government Act 1972 and section 55 of the Road Traffic Regulation Act 1984.
- `number` is normalised text inside `Pnumber`, without generated punctuation. The body digest covers UTF-8 text blocks joined by a newline, excluding the leading mark, reference markers and embedded amendments. Inline tails survive. Titles, nested numbers, text, appended text and table cells count once. A dots-only body is flagged separately. The opening is an extract. The digest covers the full projection.
- `up` counts ancestor steps to the nearest explicit value of each recorded attribute independently. The case record preserves number markup and references to notes in the provision’s subtree. Notes are indexed by document and reference, outside the projected text. Any extra same-mark siblings or other versions sharing the identifier appear under `other_occurrences`.
- Each within-provision case has a control unique by `DocumentURI`. Selection favours the same `P1`, numbered parent, level and then nearest position. Rule 45.37 uses (b) because (a) has only the two (i) children. Both regulation 110 checks use regulation 109(2)(b) because every numbered child of regulation 110 shares an address. This gives 17 distinct controls for the 18 groups.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
