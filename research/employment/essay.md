# Who paid the helper?

A furniture company needs two people to move a heavy item. The worker takes a helper along and does the job with him. If the company pays the helper, one route through HMRC’s published tables leaves the worker’s tax status undecided. If the worker hires and pays him, the tables say **employed**.

That is a surprising direction. [HMRC’s own example of Stephen and Jack](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11055) treats paying for essential, substantial help as a possible sign of self-employment. It also makes a distinction worth keeping. A helper works alongside you. A substitute takes your place.

We took that example and supplied the other facts ourselves. We used the [decision tables published on 30 April 2025](https://www.gov.uk/government/publications/check-employment-status-for-tax-cest-2019-enhancement) for Check Employment Status for Tax (CEST). These are printed results for combinations of answers. We cannot tell from them which software ran on a given day. We made no submission to the service.

## One answer changes

Suppose the company can change the task and decide how, when and where the worker does it. It can reject a substitute. None has been sent. The worker receives a fee per item and tells suppliers he works for the company. He has no corporate benefits or management duties for it.

Paying for help could change a second answer about costs. To keep that answer fixed, assume the worker already pays for [essential travel and accommodation](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11105) at significant financial risk, without reimbursement. His answer on other costs is Yes in both versions.

Open the [April spreadsheet](https://assets.publishing.service.gov.uk/media/68120076eb665b24fe008558/Check_Employment_Status_For_Tax_tool_logic.ods). On the personal service sheet, routes 8 and 7 differ only on the helper question. The first gives High and the second Medium. The other sheets give High for control, Medium for financial risk and Medium for the worker’s contract. That leaves one more rating, the worker’s involvement in the company.

| Who pays the helper? | High involvement | Medium involvement | Low involvement |
| --- | --- | --- | --- |
| Company | Employed (71) | **Undecided (41)** | Undecided (38) |
| Worker | Employed (59) | **Employed (56)** | Undecided (53) |

The numbers identify routes on the final two sheets. Read down the middle column for the example. We use the direct engagement wording for the joint employment entry. [HMRC describes the different outcome labels](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11170) for direct and intermediary arrangements.

The two final sheets agree on all 72 combinations. Hold the other four ratings fixed and compare High with Medium personal service. In 32 of the 36 pairs nothing changes. In two, moving to Medium takes the result from employed to undecided. In one it takes it from undecided to self-employed. **Only routes 41 and 56 change from undecided to employed.** That is a specific pair to ask HMRC to explain or test. It gives no error rate and establishes no mistake in law.

## Two answers disputed in a real case

In [*Cope v Ramsay Health Care*, paragraphs 60–61](https://assets.publishing.service.gov.uk/media/6ab123e6ce3f006bd4346d77/Mr_M_Cope_v_Ramsay_Health_Care_UK_Operations_Limited_-_2407426.2024_Corr.pdf#page=14), a consultant referred the Employment Tribunal to an online status check he had made in **April 2025**. The company disputed what he said about corporate benefits and staff reporting to him. The reasons give neither the day nor a complete set of answers. The spreadsheet appeared on the **last day of that month**. We cannot identify his version or reconstruct his check.

The tribunal in England found he was not an employee. It explained why an online check carried little weight for its question. [Paragraphs 117–120](https://assets.publishing.service.gov.uk/media/6ab123e6ce3f006bd4346d77/Mr_M_Cope_v_Ramsay_Health_Care_UK_Operations_Limited_-_2407426.2024_Corr.pdf#page=29) also describe a detail a Yes to a veto could hide. Cover had to come from an approved group, yet the consultant bore the responsibility for arranging it. Compare [HMRC’s treatment of an approved pool](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11045).

Even the judgment needs a version date. [The May reasons, paragraph 110](https://assets.publishing.service.gov.uk/media/69f488444b0f7395324fbbe3/Mr_M_Cope_v_Ramsay_Health_Care_UK_Operations_Limited_-_2407426_2024_-_Reasons.pdf#page=26) recorded a concession of worker status. The [certificate of correction](https://assets.publishing.service.gov.uk/media/6ab123b93f8e4e96a6a66ac1/Mr_M_Cope_v_Ramsay_Health_Care_UK_Operations_Limited_-_2407426-2024.pdf) identifies that paragraph. The [corrected reasons, paragraph 110](https://assets.publishing.service.gov.uk/media/6ab123e6ce3f006bd4346d77/Mr_M_Cope_v_Ramsay_Health_Care_UK_Operations_Limited_-_2407426.2024_Corr.pdf#page=27) say the company let the detriment claim be heard without conceding worker status. The tribunal was deciding employee status. The [publication record](https://www.gov.uk/employment-tribunal-decisions/mr-m-cope-v-ramsay-health-care-uk-operations-ltd-2407426-slash-2024) dates the correction’s publication to 22 September 2026.

## What would a reviewer need to ask again?

The spreadsheet gives High involvement for [qualifying benefits](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11125) or [management duties](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11130). Someone who manages a budget can qualify without direct reports. If both answers are No, the rating turns on [introductions to customers or suppliers](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11135). Saying you work for the company or for your own business gives Medium. Describing yourself as an independent worker acting for the company gives Low, as does having no such dealings.

Across the 24 combinations of the other ratings, 17 give the same result for every involvement rating. In four, only High gives a different result. In three, Medium and Low give different results. In those three, checking benefits and management alone can leave the reviewer one question short.

Suppose you want a summary that can reproduce the result in **any** of those 24 settings without asking again. Imagine you know all three answers, even when the printed route stops after one. A reviewer can set either answer about benefits or management to No. A No stays No. The introduction stays the same.

| What must the summary handle? | Minimum number of distinct values |
| --- | ---: |
| Original answers only | 3 |
| Original answers and any one such correction | 7 |
| Original answers and either or both corrections | 8 |

With two Yes answers, one correction still leaves High. Only a second correction exposes the introduction. With one Yes, it matters **which** answer it was and what the introduction would have been. So there are two possibilities with no Yes, four with one Yes and one with two Yes answers. That last possibility splits in two when both corrections are allowed. The numbers count summary values. They say nothing about how many questions to ask.

The [proof](downloads/Corrections.lean) shows why a smaller summary cannot work under those assumptions. The [recalculation](downloads/employment.json) gets the same minimum even after removing both example rows. We also deliberately reversed the two middle results. The proof still passed because the three ratings remained distinguishable. Comparing the answers with HMRC’s spreadsheet caught the reversal.

For the [proposed trial](EM-01.html), let reviewers reopen a question when a correction first makes it relevant. Keep a skipped answer visibly open. Compare how often advisers spot a missing fact and how much extra time they need. [The published usage figures](outcomes.html) cannot tell us either. [HMRC’s guidance for hirers](https://www.gov.uk/hmrc-internal-manuals/employment-status-manual/esm11006) already distinguishes what a hirer may know before and after choosing the worker.

The study covers publications available by 1 December 2026. We checked them on 13 December 2026. The workbook exercise concerns UK tax. The tribunal decision concerns employment rights in England.
