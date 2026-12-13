# The missing B in a tax calculation

A studio spends £1 million making a video game, then another £1 million finishing it. Between the two it changes tax schemes. Does it start the calculation again?

In [HMRC’s example of Company B](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec061100), the studio brings the first million with it. To find the authority for that step, follow the name of the relief in [paragraph 21 of Schedule 2 to the Finance Act 2024](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/paragraph/21/enacted#schedule-2-paragraph-21-1-b-iii).

> video games tax relief under Chapter 3 of Part 15 of that Act

Chapter 3 exists. It gives relief for **films**.

## Which part governs games?

The Corporation Tax Act 2009 names the three earlier reliefs in remarkably similar terms. [Section 1195](https://www.legislation.gov.uk/ukpga/2009/4/part/15/2026-12-01#section-1195) is in Part 15, [section 1216C](https://www.legislation.gov.uk/ukpga/2009/4/part/15A/2026-12-01#section-1216C) for television in 15A and [section 1217C](https://www.legislation.gov.uk/ukpga/2009/4/part/15B/2026-12-01#section-1217C) for games in **15B**. All three are in a Chapter 3. Paragraph 21 gets the first two right.

The B was already missing from the [July 2023 draft, page 46](https://assets.publishing.service.gov.uk/media/64b662630ea2cb001315e478/Draft_legislation_-_audiovisual_creative_tax_reliefs_reform.pdf#page=46). It is absent in the [Commons Bill, page 115](https://publications.parliament.uk/pa/bills/cbill/58-04/0014/230014.pdf#page=121), the [Lords Bill, page 118](https://bills-api.parliament.uk/api/v1/Publications/54172/Documents/4413/Download#page=124) and the [printed Act, page 118](https://www.legislation.gov.uk/ukpga/2024/3/pdfs/ukpga_20240003_en.pdf#page=124). The drafts and the Act may share an ancestor. Repetition tells us how early the wording appeared. It supplies little independent evidence that Parliament meant to exclude games.

**We would apply the provision to the studio.** The best objection is that someone claiming a tax credit must meet the conditions Parliament set. The description and the Part number are both in the condition. Here no ordinary games claim can satisfy both. Different rules for overseas spending could give Parliament good reason to let a studio start again.

That reading has to explain three things.

1. [Paragraph 12(4) of the same Schedule](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/enacted#schedule-2-paragraph-12-4) places the named games relief in Part 15B.
2. [Paragraph 21(3)](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/paragraph/21/enacted#schedule-2-paragraph-21-3) directs the reader to the old games formula to find the costs to carry forward.
3. Sub-paragraph (4) goes back to **the very same formula** for a different amount to subtract. Even a court willing to read the third limb as a second reference to films would leave both instructions without an obvious use.

In [*Inco Europe*, page 592](https://publications.parliament.uk/pa/ld199900/ldjudgmt/jd000309/inco.htm) Lord Nicholls required abundant certainty about the purpose, the inadvertence and the substance of the correction. [*Enviroco*, paragraphs 45–50](https://supremecourt.uk/uploads/uksc_2010_0008_judgment_679fc28137.pdf#page=16) shows why identifying an error can fall short. Which provision was wrong? Here reading 15B preserves the three distinct reliefs and gives both calculations work to do. We found no ruling on this wording.

## The first calculation after the switch

Take a single continuing company with an unfinished game already in production in January 2025. Give it one calendar year under the old relief, then a new period of account and accounting period starting 1 January 2026. Assume it qualified for and claimed the old additional deduction and elected into the new regime for this game. Assume all other requirements are met. These are our dates and assumptions.

[Paragraph 21](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/paragraph/21/2026-12-01) calls the last period of old **entitlement and claim** AP1. AP2 is the first period of new **entitlement**. Our periods are consecutive. The wording of paragraph 21 does not require that.

Of Company B’s first million, £900,000 met the [European expenditure test](https://www.legislation.gov.uk/ukpga/2009/4/part/15B/2026-12-01#section-1217AE). In the second period £600,000 met the [UK expenditure test](https://www.legislation.gov.uk/ukpga/2009/4/part/14A/2026-12-01#section-1179AB). Think of the first test as asking where the services came from and the second where they were used or consumed.

**HMRC stops after two steps.** Count £2 million worldwide. Keep £1.5 million after applying those two tests.

**The remaining steps are ours.** Following [section 1179CA](https://www.legislation.gov.uk/ukpga/2009/4/part/14A/2026-12-01#section-1179CA), the 80% ceiling on £2 million leaves £1.5 million untouched. In the first period the same percentage limited the earlier amount, called E in [section 1217CG](https://www.legislation.gov.uk/ukpga/2009/4/part/15B/2026-12-01#section-1217CG), to £800,000. Take that away. The studio has **£700,000** of qualifying expenditure for the second period. [At 34%](https://www.legislation.gov.uk/ukpga/2009/4/part/14A/2026-12-01#section-1179FN) the gross credit is £238,000. How much is payable is a separate question.

Starting again would give £600,000 and a gross credit of £204,000. Why the difference? The first period had £100,000 above its ceiling. The second had £200,000 of room. Pool the costs before applying the ceiling and all £100,000 can be counted.

## When does the difference disappear?

Under the revised rule, compare each period’s geographical amount with its own 80% ceiling. If both are above, both below, or either exactly level, the two calculations agree. When they fall on opposite sides, the extra qualifying expenditure equals the smaller distance to the ceiling. It works in either direction. The [proofs and test cases](downloads/research-materials.zip) are in `research/annual/company/switch/model`.

The crucial qualification is **when the opt-in period begins**. [Section 32 of the Finance Act 2026](https://www.legislation.gov.uk/ukpga/2026/11/section/32/enacted) received Royal Assent on 18 March 2026. It changes Step 2 for qualifying switches from **26 November 2025**. Someone relying only on the [text displayed for that November day](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/part/5/2025-11-26) would miss it. Filing later cannot move an earlier start across the line.

For an earlier start, use the UK test for the first million too. HMRC does not tell us how much passed. Subtract £200,000 from that unknown UK amount to get the signed Step 4 result. If it was £800,000, the answer would look exactly like a fresh start. A single matching result could disguise a different rule.

## Could the first million come in another way?

[Paragraph 20](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/part/5/2026-12-01#schedule-2-paragraph-20) continues the same trade in our example. [Section 1179BB](https://www.legislation.gov.uk/ukpga/2009/4/part/14A/2026-12-01#section-1179BB) uses cumulative costs. That is a respectable argument for including the first million even without paragraph 21.

There are two difficulties. The later trading debit uses the **difference** in costs. The first million was originally brought into account under a different section. More decisively, continuing a trade cannot turn the old deduction into an earlier claim for the new credit. Without paragraph 21(4), where is the instruction to subtract £800,000? Carrying in the costs alone would leave £1.5 million at Step 4. Rejecting our construction would leave a further choice about Step 1.

The [new paragraph 24A](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/part/5/2026-12-01#schedule-2-paragraph-24A) tells us which costs to remove at Step 2. It cannot put anything into Step 1 or subtract E at Step 4. It also uses a wider term for the previous relief. We have assumed an actual additional deduction throughout. A terminal loss or a split period would need its own analysis.

## What happens in a third period?

Let development run on. The studio claims in AP2, which ends in June 2026. From July to October it spends a third million, £950,000 of it in the UK. Again assume distinct accounting periods and periods of account. This extension is ours.

The deduction at Step 4 is now **£1.5 million**. The law looks back to the entire capped amount at the last credit claim. Using the £700,000 left after the earlier subtraction would count £800,000 twice.

* **Keep the first million.** Of £3 million worldwide, £2.45 million passes the location tests. Cap that at £2.4 million. Deduct £1.5 million. The result is **£900,000**.
* **Drop the first million.** Paragraph 21(3) expressly applies its instruction to AP2. If only the two newer periods now count, £1.55 million passes both tests. Deduct £1.5 million. The result is **£50,000**.

We favour retaining the earlier costs. A total already calculated on that basis is the natural starting point for a cumulative figure. The deduction then compares like with like. [The 2025 Bill notes, clause 32, paragraphs 8–14](https://publications.parliament.uk/pa/bills/cbill/59-01/0342/en/240342en.pdf#page=67) give the same example as HMRC under a different company name and explicitly envisage earlier costs surviving the switch. Those notes explain a change to Step 2. They cannot extend the words of paragraph 21.

**Now remove the AP2 claim** but keep the election and entitlement. [Section 1179C(5)](https://www.legislation.gov.uk/ukpga/2009/4/part/14A/2026-12-01#section-1179C-5) distinguishes the two. The ordinary Step 4 finds no earlier credit claim. Preserving the old £800,000 deduction until the first actual claim would give £1.6 million, exactly the sum of £700,000 and £900,000. Yet paragraph 21(4) also specifies AP2. We found no express instruction carrying the deduction across this gap. We would leave this question open in a calculator.

## What a correction should show

Keep the printed wording visible. Beside it, identify Part 15B and show the two amounts that depend on the reading. Ask a reviewer to justify **both**. A correction to the Part number would leave the missed claim to be resolved separately.

There is a useful check on that harder question. If the old deduction survives until the first actual claim and each later claim subtracts the last claimed total, every intermediate figure cancels. The sum is always the final capped amount less the original deduction, however many claims were skipped. Let the original deduction lapse and the sum rises by exactly that deduction. This is a property of the proposed calculation. It cannot choose the law. Compare the [six histories](downloads/switch-cases.json) and the [third-period figures](downloads/switch-later.json).
