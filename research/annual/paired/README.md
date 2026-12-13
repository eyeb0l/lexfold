# Which subsection (3)?

The [article](essay.md) tests how much can be recovered when a legislative text has no internal links. The [protocol](protocol.md) records the exploratory design and what was known in advance. The [reading decisions](decisions.json) are separate from the [replay](verify.py) so that a reader can challenge the interpretation of a particular clause.

## Reproduce the comparison

Run from the repository root using Python 3.10 or later. Only the standard library is required. No command below contacts the publisher.

```sh
python3 -B research/annual/paired/verify.py
python3 -B -m unittest discover -s research/annual/paired -p 'test_*.py'
```

The first command checks the recorded result against a fresh reading of the local files. Use `--record` only to replace [results.json](results.json) after reviewing changes. The tests include mutations to a language, an address, a number, the term to which a number belongs, a repeated occurrence, the formula and the context decisions. They also check the known cases of misleading matches. The tests cannot establish that the editorial readings are correct.

The [annual register parser](../register.py) checks the publisher’s two single-page lists for year, type, totals, sequence and titles. Each of the five Senedd entries must have two titles in the prescribed order. Each Northern Ireland entry has one. The replay checks the two [register records](../registers/manifest.json), the 16 [XML records](../evidence/manifest.json), their URLs and the SHA-256 digests of the decompressed bodies. It checks the identity, title and language field of each document. The Northern Ireland texts have no Dublin Core language field. All source records used, with UTC observation times on **13 December 2026**, are reproduced under `sources`. The files are the publisher’s as-enacted editions as observed. They are not a reconstruction of the files on their first publication day.

## What was counted

1. Count CLML InternalLink elements anywhere in each file. The count is zero throughout. This makes no assertion about links rendered by a website or the publisher’s intentions.
2. Take the main Body only. Omit BlockAmendment, BlockExtract, Tabular, Table and Footnote elements and their contents. Only Text elements inside a numbered provision supply candidates. This leaves inline quotation and InlineAmendment wording, amendment instructions, definitions and formula text in scope. Reading the instructions as well as inserted passages would answer a different question. Titles, prefatory material and schedules are outside this comparison.
3. Build each address from the ancestor sequence of printed Pnumber labels on P1 to P7 elements. Verify it against the XML id and check uniqueness. For example, `10-5` means section 10(5). A P3 can occur without an intervening P2. The two language versions must have identical sets of addresses and element kinds at those addresses. There are 218, 652, 29, 899 and 759 paired addresses respectively. A list in an unnumbered definition or formula stays at the nearest numbered address.
4. Join inline text within each Text element, remove U+200D and collapse whitespace. Search case-insensitively for `section(s)` or `adran(nau)` followed by a space and a decimal number, and `subsection(s)`, `sub-section(s)` or `is-adran(nau)` followed by a parenthesised decimal number. Reject a unit preceded by a word character or hyphen so that *is-adran* cannot also supply *adran*. Retain adjacent parenthesised letters and digits. Thus a reference starting with (1)(c) keeps both parts. A section numbered 19A and a subsection numbered (5A) are outside the search. A reference to sections 1 and 2 contributes only 1. No list or range is expanded.
5. Compare the ordered lists, then the counts of each expression at the same address and within the same kind. An occurrence repeated twice must be present twice. The order of the definitions need not be the same. For the three order differences, match the first two quoted terms per relevant entry after reversing the Welsh pair. Check the attached numbers again. The unlabelled introductory words of section 51(3) are compared separately. The English text closes one Welsh gloss with a left double quotation mark, which the small quotation check accepts. It is specific to these lists.
6. Separate section expressions from subsection expressions. The 453 Welsh section observations include references to other enactments. We give only five positive examples, selected after inspection. We assign a reading to every subsection observation, counting each Welsh pair once. The Northern Ireland file with no matching subsection expression stays in the denominator of six Acts. Absence of a match is silent about other forms of reference.

## Reading the contexts

These are AI-assisted readings of the captured wording without independent bilingual or judicial review. The initial comparison used singular forms only. We then inspected the mismatches, added the plural and hyphenated forms and read the English contexts for the subsection expressions, including parent clauses where the subject changed. We inspected both languages for the main examples and apparent disagreements. The readings are assigned once to the paired expressions. They are not independent legal annotations of the two languages.

For each subsection expression the provisional reading is the enclosing section. The two groups of overrides in [decisions.json](decisions.json) are keyed by Act and source address. An override applies to its descendants too. A match at `10` would cover `10-3` but could never cover `100`. Each override must be used, with no overlapping instructions. The amended section recorded there explains why a host match fails. We did not retrieve or validate each earlier enactment, reconstruct the amendments or identify every member of a range.

The first three examples illustrate why the context is necessary.

- [Health and Social Care (Wales) Act 2025, section 10(1)–(6)](https://www.legislation.gov.uk/asc/2025/1/section/10/enacted) and [the Welsh edition](https://www.legislation.gov.uk/asc/2025/1/section/10/enacted/welsh) give the two readings of (3). The [Senedd Bill, clause 10](https://senedd.wales/media/c2cpcwp4/pri-ld16500-e.pdf#page=16), has the same contrast. The [Welsh Government’s account](https://www.gov.wales/health-and-social-care-wales-act-2025) identifies the 2014 and 2016 Acts. The enacted texts govern the comparison.
- [Legislation (Procedure, Publication and Repeals) (Wales) Act 2025, section 9(2)(a)](https://www.legislation.gov.uk/asc/2025/3/section/9/enacted) mentions the text inserted by subsections (1) and (2). It is [section 2](https://www.legislation.gov.uk/asc/2025/3/section/2/enacted) that inserts that text. Likewise [section 43(9) of the tips Act](https://www.legislation.gov.uk/asc/2025/4/section/43/enacted) explicitly imports [section 40(3)–(5)](https://www.legislation.gov.uk/asc/2025/4/section/40/enacted). Both are intra-Act references beyond the enclosing section.
- Compare the [Northern Ireland 2025 Act, section 2(1)(a)](https://www.legislation.gov.uk/nia/2025/5/section/2/enacted) with [section 8(1)](https://www.legislation.gov.uk/nia/2025/5/section/8/enacted). Only the second points into its own section. [The Assembly Bill, clause 2](https://www.niassembly.gov.uk/globalassets/documents/legislation/bills/non-executive-bills/mandate-2022-2027/assembly-members-remuneration-board-bill/assembly-members-independent-remuneration-board-bill---as-amended-at-con-stage---fpv.pdf#page=5) also makes the earlier Act explicit.

Five further local section examples, separate from the subsection counts, are pinned in the replay.

| Act number | Source | First expression | Welsh source |
| --- | --- | --- | --- |
| 1 | [29(1)(b)](https://www.legislation.gov.uk/asc/2025/1/section/29/enacted) | 23 | [29](https://www.legislation.gov.uk/asc/2025/1/section/29/enacted/welsh) |
| 2 | [2(1)(e)](https://www.legislation.gov.uk/asc/2025/2/section/2/enacted) | 1(1)(a) | [2](https://www.legislation.gov.uk/asc/2025/2/section/2/enacted/welsh) |
| 3 | [9(2)(b)](https://www.legislation.gov.uk/asc/2025/3/section/9/enacted) | 4 | [9](https://www.legislation.gov.uk/asc/2025/3/section/9/enacted/welsh) |
| 4 | [9](https://www.legislation.gov.uk/asc/2025/4/section/9/enacted) | 8(2)(f) | [9](https://www.legislation.gov.uk/asc/2025/4/section/9/enacted/welsh) |
| 5 | [6(5)](https://www.legislation.gov.uk/asc/2025/5/section/6/enacted) | 7 | [6](https://www.legislation.gov.uk/asc/2025/5/section/6/enacted/welsh) |

## Discrepancies checked

The singular-only version misses three expressions on one side of the comparison. All are in the Welsh Language and Education (Wales) Act 2025.

- [Section 1(2)](https://www.legislation.gov.uk/asc/2025/2/section/1/enacted) uses *sub-section* alongside [*is-adran*](https://www.legislation.gov.uk/asc/2025/2/section/1/enacted/welsh).
- [Section 3(3)(a)](https://www.legislation.gov.uk/asc/2025/2/section/3/enacted) uses *section* before two numbers, alongside [*adrannau*](https://www.legislation.gov.uk/asc/2025/2/section/3/enacted/welsh).
- [Section 27(4)(b)](https://www.legislation.gov.uk/asc/2025/2/section/27/enacted) uses *subsections* alongside [*is-adran*](https://www.legislation.gov.uk/asc/2025/2/section/27/enacted/welsh).

The remaining order differences are in [section 51(3)](https://www.legislation.gov.uk/asc/2025/2/section/51/enacted) of that Act and [section 47(10)](https://www.legislation.gov.uk/asc/2025/5/section/47/enacted) and [section 66(1)](https://www.legislation.gov.uk/asc/2025/5/section/66/enacted) of the visitor accommodation Act. The respective numbers of matched bilingual terms are five, two and five. The term check would catch a switch between definitions even if the same numbers were present overall. It cannot check translations or the choice of enactment.

## How to read the results

The first lookup asks whether the initial subsection number exists as a P2 in the enclosing section. The next asks whether the entire attached label has an identifier there. A wrong match means the assigned reading identifies a different section or Act. A missing match means there is no such address under the enclosing section. The categories below are mutually exclusive within a row.

| Texts | Lookup | Right place | Wrong place | Missing |
| --- | --- | ---: | ---: | ---: |
| Five Welsh pairs | First number | 290 | 59 | 25 |
| Five Welsh pairs | Full attached label | 288 | 55 | 31 |
| Six Northern Ireland Acts | First number | 23 | 6 | 2 |
| Six Northern Ireland Acts | Full attached label | 23 | 4 | 4 |

For local readings the program also looks up the entire label in the *intended* section. Only two need a further step. [Section 7(4) and (5) of the visitor accommodation Act](https://www.legislation.gov.uk/asc/2025/5/section/7/enacted) and its [Welsh equivalent](https://www.legislation.gov.uk/asc/2025/5/section/7/enacted/welsh) print directions into an alphabetic list and a Roman list inside Formula/Where. We check the list structure, variable, amounts and references back to (4)(a) and (b) in both languages. The [guidance of 1 October 2026, penalties for failing to register](https://www.gov.wales/registering-visitor-accommodation-technical-guidance-penalties-failing-register-or-notify-wra-changes-and-inaccuracies-html) supplies an independent illustration. The comparison does not decide liability or commencement.

In the result file, `acts` holds source addresses with `section_heads` and `subsection_readings` in English document order within each address. The Welsh subsections are identical on this measure. The three reordered section lists appear under `differences`, with their term checks. A reading of `amendments` gives the earlier section as context and leaves the printed subsection in `head`. Other readings give the full intended label in `destination`. Unobserved categories are omitted from the individual counts. No rates are extrapolated to other years or legislatures.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). All statutory observations use the shared captures. The corroborating Bill and guidance links were consulted on 13 December 2026. They are external reading aids and are not inputs to the replay.
