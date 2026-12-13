# A future date inside a historical Act

**The date was right. One link to the amendment was wrong in both copies.** We checked ten records in the [first](../../../../data/raw/ukpga-2003-44.xml.gz) and [repeat](../evidence/ukpga-2003-44.xml.gz) XML responses for the **1 January 2025 version** of the Criminal Justice Act 2003. These examples from the [comparison](../wording/README.md) cannot tell us how often links go wrong.

## Which rule would the reader find?

For England and Wales, let *P* be the requisite custodial period in [section 260](https://www.legislation.gov.uk/ukpga/2003/44/section/260/2025-01-01). The question is when the Secretary of State **may** remove an eligible prisoner from prison to enable removal from the UK. This is a power for a limited purpose under subsections (1) and (4). No one acquires an automatic release date from this table.

| Date | Minimum pre-removal custodial period under section 260(2) |
| --- | --- |
| 1 January 2025 | The longer of half of *P* and *P* less 545 days. Both copies agree. |
| 23 September 2025 | The longer of 30% of *P* and *P* less four years. [SI 2025/1187, arts 1–2](https://www.legislation.gov.uk/uksi/2025/1187/made) changed both terms. The [1 December 2026 text](https://www.legislation.gov.uk/ukpga/2003/44/section/260/2026-12-01) shows them. |
| 12 February 2027, as appointed | [Sentencing Act 2026, s 35(1)](https://www.legislation.gov.uk/ukpga/2026/2/section/35/enacted) removes the waiting words in subsection (1), the formula in (2) and the power to vary it in (6). |

[SI 2026/1249, reg 2](https://www.legislation.gov.uk/uksi/2026/1249/pdfs/uksi_20261249_en.pdf), made on 25 November 2026, appoints that last date for section 35. On **13 December 2026** it was still ahead. Each of ten existing records retained its undated prospective entry and gained a second entry marked `wholly in force` **with that future date**. A reader taking just the first entry would miss the appointment. A reader dropping the date could apply it early. Both files give `dc:modified` as 6 November 2026.

The regulations set no different dates by purpose or area and contain no separate saving. [Section 49(1)–(7)](https://www.legislation.gov.uk/ukpga/2026/2/section/49/enacted) allows separate provision, including savings, and makes limited provision at passage for enabling powers. [Section 48](https://www.legislation.gov.uk/ukpga/2026/2/section/48/enacted) generally follows the extent of the provision amended. For transitional cases, [section 260(8)](https://www.legislation.gov.uk/ukpga/2003/44/section/260/2026-12-01) points to Schedule 20B paragraphs 36–37. Section 35(2)(d) itself changes paragraph 37. Check later instruments and the applicable cohort before drawing a conclusion about a particular case.

## Follow the instruction as well as the date

Both files attribute the omission of [section 257(2)(b)](https://www.legislation.gov.uk/ukpga/2003/44/section/257/2025-01-01) to **[section 35(2)(a)(i)](https://www.legislation.gov.uk/ukpga/2026/2/section/35/enacted)**. That inserts “and” after paragraph (a). **Subparagraph (ii)** omits paragraph (b), which deals with disciplinary days and the wait for removal. The [ten records](findings.json) therefore point to nine distinct instructions. The appointment covers section 35 as a whole, including the separate amendment to another Act in (2)(e).

Two other links moved from cross-headings to section numbers. [Section 26(2)(a)](https://www.legislation.gov.uk/ukpga/2026/2/section/26/enacted) does target the heading of section 246. Its own saving in (7) concerns people already on licence subject to the specified curfew condition immediately before commencement. It does not supply a saving for section 35.

The other target, section 277A of the Sentencing Act 2020, is absent from both January 2025 texts. [Section 1(3)](https://www.legislation.gov.uk/ukpga/2026/2/section/1/enacted) inserted it later. [Schedule 1 paragraph 4](https://www.legislation.gov.uk/ukpga/2026/2/schedule/1/paragraph/4/enacted) put a further instruction to change the heading to refer to “adults” into [Schedule 22 paragraph 54A](https://www.legislation.gov.uk/ukpga/2020/17/schedule/22/paragraph/54A). The timing rule for paragraphs 54–64 in [section 417(3)(e) and (4)](https://www.legislation.gov.uk/ukpga/2020/17/section/417) turns on commencement of section 61 of the Criminal Justice and Court Services Act 2000. The [December 2026 heading](https://www.legislation.gov.uk/ukpga/2020/17/section/277A/2026-12-01) still refers to a person aged 21 or over.

## When did the Scottish duty begin?

In [Environmental Protection Act 1990, s 44ZA](https://www.legislation.gov.uk/ukpga/1990/43/section/44ZA/2025-01-01), note `c18879831` lost “preceding” and gained a link spanning sections 44ZA–44ZD. [Section 34(1) of the Scottish Act](https://www.legislation.gov.uk/asp/2003/1/section/34/enacted) inserted those sections and their cross-heading. The `Operative` flag for the commencement order moved from article 2(1) to its Schedule. Both citations remain necessary.

Under [section 62(2)](https://www.legislation.gov.uk/asp/2003/1/section/62/enacted), [SSI 2003/134, art 2(1) and Schedule](https://www.legislation.gov.uk/ssi/2003/134/pdfs/ssi_20030134_en.pdf) work together. The article appoints **1 April 2003**, subject to column 3. The Schedule lists section 34 with that cell blank. Compare section 8(2)(a)(v), where the cell limits the purpose. A council's deadline for submitting a plan is a different question. Section 44ZA(4) leaves timing to ministerial directions.

## Replay offline

From the repository root, run the following with standard Python.

```sh
python3 -B -S research/verification/sameday/notes/verify.py
python3 -B -S -m unittest discover -s research/verification/sameday/notes
```

The verifier checks identifiers, body hashes, selected text, links and fields against the [original](../../../../data/analysis.json), [repeat](../evidence/manifest.json), [controls](../controls/manifest.json), [additional captures](evidence/manifest.json) and [reused sections](../../../reassessment/institutions/evidence/manifest.json). Use `--write` to regenerate [findings.json](findings.json). The correspondence between instructions and targets is a manual reading, checked against the XML. This is a dated source check, with no exhaustive search for savings or later changes.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
