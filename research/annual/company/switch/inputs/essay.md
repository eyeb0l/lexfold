# Can the same totals give two answers?

Here is a test for anyone building a calculator from a legal rule. Take two files that should give different answers. Cover the answers up. Can you still tell the files apart from the figures you plan to collect?

In [the studio example](switch.html), we can hide £100,000 of expenditure in plain sight. The clue is on an earlier return.

## The figures on the desk

Take one game, one studio and one old claim, followed by a switch to the new credit on 1 January 2026. Keep the treatment of costs fixed. We accept that [paragraph 21](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/paragraph/21/enacted) applies and use the [revised Step 2](https://www.legislation.gov.uk/ukpga/2026/11/section/32/enacted). The question concerns the **qualifying expenditure for the new period**, before applying any tax rate.

[HMRC’s description of the additional information form](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec081400) gives the following box names from an optional template. Assume the studio has answered yes to the question about previous claims.

* **CP3** records £1 million worldwide for this period.
* **QE5** records £2 million worldwide to date.
* **QE4** records £1.2 million used or consumed in the UK to date.
* **QE8** records £800,000 for the earlier deduction.

HMRC describes the next figure, **QE9**, as a calculation the applicant is asked to confirm. Give the reader an extra fact from a different document too. [Column B of row P35 on CT600P](https://www.gov.uk/guidance/completing-the-ct600p-page-for-creative-industries-reliefs#video-games-expenditure-credit) puts UK expenditure **this period** at £600,000 in our single-game example.

## Two ways to spend the first million

In both files the studio spent £600,000 in the UK in the first year. In one it spent another £200,000 in Poland, in the other £300,000. It spent the balance outside the UK and European Economic Area. Picture in-house programmers working where the services were supplied and used. Assume the work qualifies as core expenditure. [HMRC’s programming example](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec054300) and its [earlier guidance on supply](https://www.gov.uk/hmrc-internal-manuals/video-games-development-company-manual/vgdc50050) explain why the two geographical tests need separate findings.

In the first file, European expenditure was £800,000. In the second it was £900,000. The earlier cap cut the second figure to £800,000. **Every figure on our desk is identical.** The uncapped European amount has disappeared.

Now add the second year’s £600,000 of UK spending to the uncapped figure in each file. Both totals fall below the new ceiling of £1.6 million. Deduct the same £800,000 from each. One file gives **£600,000**, the other **£700,000**. A rule using only the listed inputs has to give the same answer twice. It must get at least one wrong.

Here is a harder test. Suppose someone finds the £900,000 figure but loses column B. Move £100,000 of the UK spending into the earlier period, replacing £100,000 of that period’s Polish costs. Replace the later UK work with work abroad. UK spending to date is still £1.2 million. The European amount is unchanged. Yet £900,000 plus £500,000 less £800,000 gives **£600,000** again.

## When the missing fact makes no difference

The first cap can hide the answer. The second can make it certain. Increase current UK spending in the first two files to £800,000. Combined UK spending rises to £1.4 million in both. Even the lower European amount now takes us to the combined ceiling. Both answers are £800,000.

More generally, if the earlier deduction fell short of its cap in this one-period example, it reveals earlier European spending exactly. At the cap it gives a lower bound. Add the possible current UK amounts to the possible earlier European amounts. Apply the combined ceiling to each end of the range and deduct the old amount. If the two ends agree, so does every history in between.

With the original UK-only rule, all three initial histories give £400,000. One cumulative UK total was enough for that step. The legislation changed which historical fact matters.

## What else can the authorities see?

The distinction between a calculation and a supporting record matters here.

**The regulation.** [Table 1, entry (i), as amended in 2025](https://www.legislation.gov.uk/uksi/2025/383/pdfs/uksi_20250383_en.pdf#page=3), asks for current and cumulative worldwide spending, UK spending within the cumulative figure, earlier relief information and the credit claimed. We have withheld the result and anything derived from it. [The 2026 amendments](https://www.legislation.gov.uk/uksi/2026/249/pdfs/uksi_20260249_en.pdf#page=3) leave those items intact. In an earlier claim under the old scheme, entry (j)(iv) can require the **uncapped** UK and EEA amount. A matched earlier file could settle our first comparison.

**The supporting calculation.** [HMRC’s “Calculations upload” instructions require a computation and expenditure breakdown for each production](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec081400). That material could explain both figures. We have not seen the optional workbook, inspected a taxpayer’s records or used the live service. We cannot tell which further questions it asks or how a discrepancy would be handled.

**The company return.** Columns A and B in P35 concern current spending. Column C is the result of a cumulative calculation. It can exceed B. We checked the [published electronic rules](https://www.gov.uk/government/publications/corporation-tax-technical-specifications-ct600-rim-artefacts) for the 2026 and 2027 forms. They compare B with A and D with C. We found no rule there capping C again at B or 80% of A. Passing those comparisons cannot establish a correct claim.

## A test worth publishing

[HMRC added the switch example on 20 March 2026](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/updates). Across five archived versions of the reporting instructions, from [October 2025](https://webarchive.nationalarchives.gov.uk/ukgwa/20251002205520id_/https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec081400) to [October 2026](https://webarchive.nationalarchives.gov.uk/ukgwa/20261005101158id_/https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec081400), the passage describing the expenditure totals stayed the same. Other parts changed.

A worked reconciliation could show where the earlier uncapped figure is recovered, how current UK spending is separated out and what the applicant should see at QE9. Publish the pair that should give different results beside the control that should agree. That would let someone check their understanding without disclosing a single taxpayer’s figures.

The [eight histories](downloads/input-cases.json), [dated instructions](downloads/inputs.json) and [published checks we examined](downloads/return-rules.tsv) are available separately. The [research files](downloads/research-materials.zip) include the proofs under `research/annual/company/switch`. The proofs concern the specified figures and rules. They establish no error in the live service.
