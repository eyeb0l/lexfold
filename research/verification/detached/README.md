# Where does subsection (2) end?

Two subsections in the Income Tax (Earnings and Pensions) Act 2003 (ITEPA) begin **“In this section—”**. Both narrow XML requests for 1 January 2025 returned HTTP 200.

- [Section 41(2)](evidence/shelf.xml.gz) stops there. In [the section](evidence/shelf-wide.xml.gz) the next list defines the UK sector of the continental shelf and exploration or exploitation activities. Subsection (1) uses both expressions.
- [Section 60F(2)](evidence/turnover.xml.gz) contains the whole list, including how to calculate turnover. [The section](evidence/turnover-wide.xml.gz) supplies the test that uses it.

Both responses reproduce their numbered element faithfully. The difference is where the list sits. **Keep the dated enclosing text, the requested mark and the order of its neighbours.** Read back to the words introducing a list before assigning its scope.

## How far does it extend?

The [protocol](protocol.md) and [local digest](before.sha256) precede the 2025 count. They have no independent timestamp. Of 242,283 physical `P2`–`P7` entries in 61 [archived documents](../../../data/raw/), we excluded 27,170 embedded entries, one without a dated address, 34 without an alphanumeric mark and 3,257 without an alphanumeric body, in that order. **211,821** remained, including 1,241 in alternative version trees.

| Definition list | Eligible entries | Documents | Short scope introductions |
| --- | ---: | ---: | ---: |
| Next sibling only | 158 | 16 | 111 |
| Inside only, at the nearest numbered level | 1,322 | 55 | 913 |
| Both | 0 | 0 | 0 |
| Neither | 210,341 | | |

All 158 outside lists follow directly, once per anchor, in the main trees. Every flagged address is unique in its document. **ITEPA supplies 113 of 158**. Removing its 12,894 eligible entries leaves 45 flags among 198,927 entries. This purposive sample supports no estimate of errors across UK law or the service.

Within the 111 short introductions, **45 in five Acts** match the historical shape exactly, including a final list after “In this section—”. Three exploratory checks support reading these lists as continuations.

- All 45 close the final paragraph container of their section.
- In each, at least one item combines a definition formula with a marked label used in an earlier subsection. Matching ignores case and requires word boundaries.
- Twenty lists reference editorial notes. In twelve, at least one note expressly names the same subsection, for instance [Environmental Protection Act 1990 s 57(8)](../../../data/raw/ukpga-1990-43.xml.gz).

These checks leave legal effect open. Section 47A of the same Act also matches and concerns a report due in 2004.

## Why appending the next list fails

Another 34 single-text introductions end in a dash outside the registered wording. [ITEPA s 115(2)](evidence/vehicles.xml.gz) reads “For the purposes of subsection (1)—”. Its [following list](evidence/vehicles-wide.xml.gz) points to [Road Traffic Act 1988 s 185(1)](evidence/weight-wide.xml.gz) for “motor cycle”. There, [paragraph (c)](evidence/weight.xml.gz) completes a weight test for a **motor car**. The motor cycle definition resumes the outer glossary.

That paragraph and [Equality Act 2010 Sch 3 para 30D(5)](../../../data/raw/ukpga-2010-15.xml.gz) both end with a comma. The latter reads “In this paragraph,” and introduces definitions. Two additions in its list carry `E+W` within a paragraph marked `E+W+S`. Both linked notes name para 30D(5). The [13 remaining flags](readings.md) include both comma examples.

## What a narrow request can miss

**Territory.** For ITEPA s 668, [s 669(1)](evidence/gb.xml.gz) excludes Northern Ireland and [s 669(2)](evidence/ni.xml.gz) concerns Northern Ireland. Each response gives only the qualification. Their `next` links go to (2) and (3). In [the section](evidence/scope-wide.xml.gz) both lists use `term-applicable-amount`, one referring to s 135 of SSCBA 1992 and the other to s 131 of SSCB(NI)A 1992. The [Lexfold index](../../../data/definitions.json) retains both “couple” formulas at one section address. The introductions and the linked substitution notes distinguish the two.

**Historical example, outside the count.** In the edition of 27 June 2022 [Criminal Justice Act 2003 s 261(6)](evidence/seed.xml.gz) ends at the introduction. In [the wider XML](../sameday/transition/evidence/old.xml.gz) all four notes linked from the following list name s 261(6). Two HTML requests returned 303. The [recorded redirect](evidence/redirect.json) points to (6) on [the section page](evidence/wide.html.gz). Both wider formats use one identifier for “outstanding custodial period” and “requisite custodial period”. The [transition study](../sameday/transition/README.md) explains why the dates matter.

## Replay

The seven selected XML comparisons use six distinct enclosing responses. All returned 200 on 13 December 2026. Check the [observations](evidence/manifest.json) and [results](results.json) offline from the repository root.

```sh
python3 -B -S research/verification/detached/verify.py
python3 -B -S -m unittest discover -s research/verification/detached
```

The first command also checks the [158 locations](locations.tsv) byte for byte. Add `--list` to print them. See the [reading notes](readings.md) for fields and limits, including the two 90-character samples. Use `--write` only to replace both the results and the locations after review.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
