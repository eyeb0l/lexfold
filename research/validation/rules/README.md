# Checking two statutory calculations

[Who is in at exactly £1,000?](essay.md) is the reader’s account. This is a separate AI-assisted check of the [threshold and repair study](../../formal/README.md). No tax authority, practising adviser or court has endorsed either interpretation. The law under comparison is the text at **1 January 2025**. We inspected later public documents on **13 December 2026**.

## What changed under challenge

The tax arithmetic survives. The editorial problem reaches beyond one HMRC manual. The [Treasury’s policy costing on page 45](https://assets.publishing.service.gov.uk/media/6ae1883fe4367e5c8b0467df/AB26_Policy_Costing.pdf#page=45) uses strict comparisons where the [factsheet’s exceptions](https://www.gov.uk/government/publications/fiscal-events-2026-factsheets/timely-payments-in-income-tax-self-assessment-factsheet--2#who-will-this-impact) preserve equality. The consultation’s [description of the system](https://www.gov.uk/government/consultations/timely-payments-in-income-tax-self-assessment/timely-payments-in-income-tax-self-assessment-itsa#current-arrangements-2) and its [discussion of changing the criteria](https://www.gov.uk/government/consultations/timely-payments-in-income-tax-self-assessment/timely-payments-in-income-tax-self-assessment-itsa#potential-changes-to-poa-criteria) use different formulations too. A forecast of tax liability and the preceding year’s assessed figures may differ. We hold the figures fixed and test only the words. The published material does not expose the taxpayer selection code.

The [official affected-instrument feed](https://www.legislation.gov.uk/changes/affected/uksi/1996/1654/data.feed) returned three entries in one page. Two entries with metadata modification dates in May and July 2019 have the same effect identifier, target and amending provision. They record the same 1997 substitution. The third records the 2008 substitution. All three have `Applied="false"`. Neither that flag nor the metadata dates decide when a provision took effect.

- [The 1996 instrument, regulation 1](https://www.legislation.gov.uk/uksi/1996/1654/made) entered into force on 17 July 1996. The amount and proportion applied from different assessment years, 1996–97 and 1997–98 respectively.
- [The 1997 change, regulations 1–2](https://www.legislation.gov.uk/uksi/1997/2491/made) substituted five for four from 7 November 1997. [The 2008 change](https://www.legislation.gov.uk/uksi/2008/838/made) took effect on 6 April 2009 for 2009–10 onwards. [Section 59A](https://www.legislation.gov.uk/ukpga/1970/9/section/59A/2025-01-01) supplies the preceding-year assessment and adjusted deductions. The amendment feed is a check on the instruments identified, with no guarantee of exhaustive coverage of every modification.
- The [2008 explanatory note, page 2](https://www.legislation.gov.uk/uksi/2008/838/pdfs/uksi_20080838_en.pdf#page=2) repeats the loose term for the assessment before describing tax outstanding. [HMRC’s memorandum, paragraphs 4.2–5](https://www.legislation.gov.uk/uksi/2008/838/pdfs/uksiem_20080838_en.pdf#page=1) uses that term too, states the strict percentage exception and identifies the United Kingdom as the territory. The operative substitution changes the sum prescribed for paragraph (c), which tests the excess.
- [SAM1010](https://www.gov.uk/hmrc-internal-manuals/self-assessment-manual/sam1010) preserves percentage equality and describes adding any odd penny to the second instalment. The test generator truncates half the balance to pence in the calculation used in its January total. An odd balance alone would not establish loss of a penny. The exercise stops before allocating instalments.
- An apparent workbook discrepancy did **not** survive. Both [2025 test generators](https://www.gov.uk/government/publications/self-assessment-technical-specifications-2025-for-individual-returns) add two terms to the calculation of the total at cell I48 which are absent from the standalone Stage 13 specification. In both versions the Stage 9 instructions fix c9.25 and c9.27 at zero, and the corresponding workbook cells M86 and J92 are blank. This difference supplies no example of a changed total on those assumptions. We inspected stored XML without running any workbook or macros.

The repair calculation also survives on its stated facts. [Sections 15](https://www.legislation.gov.uk/ukpga/2015/15/section/15/2025-01-01) and [19(3)–(4)](https://www.legislation.gov.uk/ukpga/2015/15/section/19/2025-01-01) produce the counterexample in the chapter. The only defect in the second case is incorrect installation for which the trader is responsible under the contract. A separate qualifying defect could change the answer. The six-month presumption expressly covers the remedies listed in subsection (14), leaving out the short-term right.

The short-term clock applies across the UK under [section 99](https://www.legislation.gov.uk/ukpga/2015/15/section/99/2025-01-01), with [commencement and savings in articles 3 and 6](https://www.legislation.gov.uk/uksi/2015/1630/made) from 1 October 2015. Territory still matters for other questions. [Section 20(20)–(21)](https://www.legislation.gov.uk/ukpga/2015/15/section/20/2025-01-01) qualifies certain severable contracts in England and Wales and Northern Ireland. [Section 27](https://www.legislation.gov.uk/ukpga/2015/15/section/27/2025-01-01) concerns security for the price in Scotland. The example assumes a single ordinary sale. [Section 22(5)](https://www.legislation.gov.uk/ukpga/2015/15/section/22/2025-01-01) allows exercise before all starting events in appropriate cases. [Section 23(6)–(7)](https://www.legislation.gov.uk/ukpga/2015/15/section/23/2025-01-01) can restrict a switch of remedy during a repair or replacement. The dates cannot determine those questions.

## Reproduce the challenge

Run from the repository root with Python 3.11 or later. The review and the original formal study must remain beside each other in the research archive.

```sh
python3 research/validation/rules/verify.py
python3 research/validation/rules/test_review.py
python3 research/validation/rules/verify.py --lean /path/to/lean-4.36.0/bin/lean
```

The first command checks the archived bodies, passages, links, arithmetic and recorded hashes offline. It explicitly reports that Lean did not run. The second runs 12 controls, including swapped page numbers, an altered threshold, truncated or repeated effects, changed upstream inputs, indistinguishable tax readings and an incorrect leap-year deadline.

The third command checks the [six independent statements](Statements.lean) against [their proofs](Boundaries.lean). It uses the original study’s pinned release, export reader and checker configurations. The six checkers inspect the same exported claims. They provide no independent source interpretation. The proof shows that three binary results distinguish eight specified readings. No pair, even with the second question chosen after seeing the first answer, can distinguish them all. It makes no assertion about arbitrary other defects.

The [result record](results.json) also gives 16 assessment and deduction pairs in pence. An independent Python implementation tests the two exceptions for each of the eight readings. A calendar calculation allocates the unused dates after receipt in 11 cases, including four from DR-CON-01. Lean checks 128 threshold results and both the source calculation and the guarded answer for each calendar, giving 150 concrete checks. Only the six general claims go through the extra proof checkers. Use `--record` with `--lean` to regenerate the record after reviewing any proposed change.

## Source receipts

The [manifest](evidence/manifest.json) distinguishes complete responses from retained fragments. It contains five complete GOV.UK content records, the complete historical Atom feed, the two decoded PDF page streams, two workbook sheets and two extracts from Stage 9. Full-document and fragment hashes are SHA-256. The PDFs were inspected with pypdf 6.16.1. The costings’ physical page 45 is also printed page 45, in Treasury attachment 9577859. The offline check reads the comparison from that page’s text operations. For [the individual tax calculation on page 26](https://assets.publishing.service.gov.uk/media/69c4fc274a06660f0854422a/SA110-Notes-2026.pdf#page=26), the script verifies the retained bytes and the link. Reading boxes A356 to A358 remains a manual check.

```sh
python3 research/validation/rules/verify.py --compare-live
```

This optional command reacquires the 11 GOV.UK and publisher files, compares whole-file hashes and extracts the archived bytes at the recorded positions. It leaves the rolling Atom feed at its recorded edition. A changed byte, including a metadata update, requires investigation. The underlying statutory text and technical evidence are in [the original study](../../formal/evidence/manifest.json) and the separate official corpus archive.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Crown copyright where indicated.
