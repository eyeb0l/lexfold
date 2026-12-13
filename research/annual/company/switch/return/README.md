# Does CT600P cap the games figure again?

**We found no published return rule limiting P35C to the lower of P35B and 80% of P35A.** The [short guide](https://www.gov.uk/guidance/claiming-video-games-expenditure-credits-for-corporation-tax#what-you-can-claim) gives the lower of UK costs and 80% of total core costs. It does not say to repeat that comparison for the current period alone.

## What the boxes measure

[HMRC’s instructions for Video Games Expenditure Credit](https://www.gov.uk/guidance/completing-the-ct600p-page-for-creative-industries-reliefs#video-games-expenditure-credit) distinguish two kinds of figure. P35A records this period’s relevant global expenditure and P35B its UK part. P35C records the result of the **cumulative calculation** at section 1179CA Step 4. P35D records the credit at Step 5. The [reallocation instructions](https://www.gov.uk/guidance/completing-the-ct600p-page-for-creative-industries-reliefs#reallocated-uk-expenditure-for-audio-visual-expenditure-credit-and-video-games-expenditure-credit) allow earlier costs reclassified as UK to enter C while excluding them from B. That example concerns reallocation, a different event from switching reliefs.

[CT600P (2026), pp 2–3](https://assets.publishing.service.gov.uk/media/69cd2618b5210036050bc66a/CT600P.pdf#page=2) copies P35 to P45, then C to P85 and D to P90. **Step 1 on page 3 concerns redemption** under section 1179CC. [CREC084000, AW Games](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec084000) traces the later amounts used against liabilities (P245) and payable (P190). Where P35 combines several games, the row alone cannot isolate one game’s calculation.

## What the examples can show

In [HMRC’s two-period game, CREC063200, AP2](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec063200), Step 4 gives £236,000 less £140,000. That £96,000 also equals 80% of the period’s £120,000 relevant global spend, below its £100,000 UK part. The answer alone cannot distinguish the calculations. The example has no switch.

The [hypothetical histories](../model/cases.json) separate the tests. With both earlier amounts and the revised Step 2, the reversal gives C of £240,000 against B of £180,000. The common-input case gives C of £540,000 against 80% of A of £480,000. Both meet the two comparisons below.

## Published electronic checks

The [electronic directions, paragraphs 7–8](https://www.gov.uk/government/publications/directions-under-regulations-3-and-10-of-the-income-and-corporation-taxes-electronic-communications-regulations-2003-si-2003282/income-and-corporation-taxes-electronic-communications-direction#accuracy-and-completeness--regulation-103) require the relevant XML Schema and Schematron for mandatory electronic returns. On 13 December 2026 [HMRC listed](https://www.gov.uk/government/publications/corporation-tax-technical-specifications-ct600-rim-artefacts) version 1.994 as live and 1.995 as awaiting implementation. Both specify the following.

* P35B ≤ P35A (8055) and P35D < P35C (8056). The [copy checks](rules.tsv) preserve C and D through P45, P85 and P90.
* A–C take non-negative whole pounds and D permits non-negative pounds and pence. A negative Step 4 result cannot be transcribed directly. Zero in both C and D fails the strict comparison in a populated row. Neither observation determines the legal treatment. The [separate validation notice](https://www.gov.uk/guidance/changes-and-issues-affecting-the-corporation-tax-online-service#creative-industries) concerns P260–P305 and expressly excludes VGEC.

For the separate supporting form, [SI 2025/383, regulation 6(3)(g), entry (i)](https://www.legislation.gov.uk/uksi/2025/383/pdfs/uksi_20250383_en.pdf#page=3) distinguishes current and cumulative expenditure and asks about earlier deductions. [SI 2026/249, regulations 1 and 4](https://www.legislation.gov.uk/uksi/2026/249/pdfs/uksi_20260249_en.pdf#page=3) leaves that entry intact. [CREC081400, expenditure totals](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec081400) counts earlier Video Games Tax Relief deductions at QE8. It does not explain how QE4, described as UK spending to date, accommodates the [modified Step 2](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec061100) for earlier European spending. These documents cannot establish how software handles a claim. No submission or service test was made.

## Check the comparison

In each archive see `CT-2014-v1-994.xsd` or its 995 counterpart, element `VideoGamesExpenditureCredit/VideoGames` (lines 3500–3509 or 3502–3511), and the matching `.sch` assertions `a_SP159.0` and `a_SP030.0` (lines 4312 and 4317 or 4478 and 4483). [The reader](compare.py) checks the archive hashes, compares the field definitions and selects assertions naming P35, P45, P85 or P90 or their VGEC elements. It only reads published text. With local copies of the [2026 ZIP](https://assets.publishing.service.gov.uk/media/68e8a35c1c8b2a3b5069080c/HMRC-CT-2014-v1-994.zip) and [2027 ZIP](https://assets.publishing.service.gov.uk/media/6ab4f5d1fe72ed1e2b02efed/HMRC-CT-2014-v1-995.zip), run from this directory.

```sh
python3 -B -S compare.py HMRC-CT-2014-v1-994.zip HMRC-CT-2014-v1-995.zip | diff -u rules.tsv -
```

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

## Repeat the two box comparisons

We obtained the 2026 and 2027 software releases again on 13 December 2026 at 09:47 UTC. The SHA-256 digests matched the original readings. The [field record](fields.json) preserves the chain of monetary types for each entry. When the optional group is present, its four P35 amounts are mandatory. The input to the [comparison](p35.py) is in **pence**. A to C must each be a whole number of pounds. For each of the eight study histories we take C from the revised calculation, then use 34% of C for D. All eight satisfy the two comparisons. In the first pair A and B coincide across histories while C and D differ.

From this directory use the first two commands with the included materials. The final command also re-reads the original archives, under their published file names. They are not redistributed here.

```sh
python3 -B -S p35.py
python3 -B -S -m unittest test_p35
python3 -B -S p35.py --originals /path/to/returns
```

This identifies two local comparisons and the related copy rules in the published specifications. The script does not execute a Schematron validator, exercise other parts of a return, speak to HMRC or test a claim.
