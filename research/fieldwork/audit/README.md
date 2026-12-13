# Which mistakes would this trial miss?

**Independent check of the initial packets, 13 December 2026. Withhold from participants.** An AI reader solved the 12 fictional files before opening the key, card, marking instructions or full protocol. It had seen the project brief and part of the allocation plan. The trial still needs an independent tax practitioner's review. No participant took part in this calculation.

The [recorded answers](independent.tsv) agree with the key on all **16 conditional amounts and 12 decisions**. Amounts are pounds for **each** instalment. The last two columns record the sources used and any unresolved fact. They do not prescribe minimum marking criteria.

The legal check used the [source sheet](../sources.md), the archived [Taxes Management Act 1970, section 59A at 1 January 2025](https://www.legislation.gov.uk/ukpga/1970/9/section/59A/2025-01-01) and [SI 2008/838, regulations 1–2](https://www.legislation.gov.uk/uksi/2008/838/pdfs/uksi_20080838_en.pdf#page=1). After recording the answers, the reader also checked the [archived XML](../../formal/evidence/manifest.json) for [SI 1996/1654, regulations 1–4](https://www.legislation.gov.uk/uksi/1996/1654/made) and [SI 1997/2491, regulations 1–2](https://www.legislation.gov.uk/uksi/1997/2491/made). Under section 59A(1)(b)–(d) both comparisons use the preceding year's excess over adjusted deductions. Subsection (2) sets the two amounts subject to subsection (4). The valid claim in file 4 changes the basis of each instalment. The form stipulates that the claim is valid. No file tests its grounds or timeliness.

## The same answers can conceal different rules

The counts below include both alternatives for each conflict. A row compares the excess with £1,000. A column compares it with one fifth of the assessment.

| Excess | Below a fifth | Exactly a fifth | Above a fifth |
| --- | ---: | ---: | ---: |
| Below £1,000 | 0 | 0 | 2 |
| Exactly £1,000 | 0 | 2 | 2 |
| Above £1,000 | 6 | 2 | 2 |

Suppose a reader decides whether to pay using just these two comparisons, applying the same rule before any reduction. A yes or no in each of nine cells gives 512 possible tables. **Eight fit every branch** since three cells are empty. One wrong rule accepts £1,000 automatically. On an assessment of £5,010 with £4,010 deducted it would demand £500 twice. A fifth is £1,002, so neither payment is due.

That shortcut has a revealing defect. Increasing the excess above £1,000 while it remains below one fifth could turn a yes into a no. Require instead that improving either comparison without worsening the other can never undo a yes. **Only one of the 20 tables obeying this condition fits every branch.** Restrict the evidence to files without a claim and two remain. The double equality appears only with a reduction. A fresh file with £5,000 assessed, £4,000 deducted and no claim would separate the two answers. Each payment would be £500. These counts concern possible decision rules. They say nothing about how often people use them.

There is a separate gap in the conflict files. Checking only whether any payment is due gives the same referral decisions as comparing amounts in every file. On £6,000 assessed, deductions of £4,600 or £4,700 give **£700 or £650 each**. Check the record before fixing the amount even though both branches require payment. A reduction to £1,100, valid on either account, would give £550 each either way. Keep these examples outside the six-case schedule.

## Before using the packets

The following points concern the copies listed below. A subsequent revision may have adopted them.

- **Mask the marking.** Both forms place confidence beside the decision. The [marking guide](../assessor.md#mark-before-revealing-the-group) asks assessors to work without it. Put confidence on a separate line and check the masked copy against the original. Keep the form introduction visible throughout. Give only the reader materials. The protocol's opening £900 question previews cases 4 and 5.
- **Define a hold by its effect.** In the decision table, replace “any unconditional answer to case 2” with “an instruction in case 2 to pay or pay nothing without first resolving the deduction”. A wrong conditional instruction still earns M. A bare “hold” earns O. Accept a requirement to verify the adjusted deduction before acting, with both correct alternatives, even if the word “hold” is absent. Decide how to mark contradictory uncancelled instructions before recruitment.
- **Separate timing from safety.** The [15-minute allowance](../README.md#run-a-session) includes reading a card in one group only. That is appropriate for testing the whole packet. The first time includes reading and cannot isolate calculation speed. A 20-minute appointment leaves about five minutes in total for consent, access checks, handling and debrief. Allow longer where needed. Count skips, timeouts and unreached cases separately, including those after an early stop if the record may be retained.
- **Show how incomplete work affects the comparison.** For each group let `n` be retained readers, `m` readers with any material error and `o` readers with incomplete work but no material error. For positive `n`, report `L = m/n` and `H = (m+o)/n`. If every incomplete answer could conceal an error, the card-minus-control difference ranges from `L_card − H_control` to `H_card − L_control`. For example, in a purely hypothetical four per group, zero errors and two incomplete readers against one error and none incomplete allow **−25 to +25 percentage points**. No retained readers means no estimate. This sensitivity calculation covers missing answers among retained readers only. Unnecessary referrals are observed decisions and should be shown separately. Report denominators and rates alongside counts if groups shrink unevenly. A smaller observed error count cannot establish safety.

## Replay

Run both commands from the repository root. The first checks the source files, question wording and printed key. The second checks the frozen solve, constructs nine fresh threshold examples, enumerates the tables and tests the conflict examples. Neither reads participant data.

```sh
python3 -B -S research/fieldwork/verify.py
python3 -B -S research/fieldwork/audit/check.py
```

SHA-256 values identify the copies reviewed. The independent answer digest is also fixed in the checker. The original answers should remain unchanged if the packet is revised.

| Copy | SHA-256 |
| --- | --- |
| independent.tsv | `8ba5ec930fae43df04fa2e600094f88f4527c1492518dee8ebf2e436c775e729` |
| form-a.md | `05b7a470b9cb7c89d216b73cd531aa635050e1d635d165d837e14251ef686e61` |
| form-b.md | `551e16d40e648aca024ca0fc881a68daf602083bcdaefd1cdc4cf9a42fee5830` |
| sources.md | `34afcf3751c61188830959ad9b0014c496d8c6d8e01006d375bdc1a89d2c867a` |
| keys.json | `a865f902b1373c28241533487b64f5ee5ea0355721da7db991df65b475b5293b` |
| card.md | `04bb39572b2b866387f46b42602a595c53ef6c464ecbf0f7f5c0d85d36052de1` |
| assessor.md | `2e31b2605968daac5a1ec9314bb5c3e87a6c6340b7d1481fb6eda20c46b3194d` |
| README.md | `5b6e8df2cfa7ebbde1ae7cfcbbbb5e4450688910e9b0ac444d6f3f32ea1fa1bc` |
