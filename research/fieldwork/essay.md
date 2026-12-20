# Would a check card prevent a wrong payment?

One record says £4,600 of income tax was deducted at source last year. Another says £4,700. Either way, a payment on account falls due in January. Can the person checking the file tell the taxpayer how much to pay, or must that instruction wait?

We designed a short check card to help practitioners make decisions like this. **No one has taken the pilot.** An audit of our proposed test exposed a gap. A shortcut for deciding when to wait works on every file we planned to give readers. It fails on the example above, which we wrote after the audit.

## When £100 matters

Take an ordinary UK income tax assessment of £6,000 for 2023–24. The two records give alternative figures for the adjusted deductions. Exactly one is right. We want the amount of each of the two payments on account for 2024–25, using the law at 1 January 2025.

With £4,600 deducted, £1,400 remains. With £4,700 deducted, £1,300 remains. Both amounts clear the two thresholds explained in [A penny and a day](formal.html). Under [section 59A(1) and (2) of the Taxes Management Act 1970](https://www.legislation.gov.uk/ukpga/1970/9/section/59A/2025-01-01), each ordinary instalment is half the amount left.

With no claim to reduce the payments, that gives **£700 or £650**. The checker needs to establish which deduction is right before giving a figure. Choosing the wrong record would put the instruction out by £50 twice.

Now change just one fact. Suppose the taxpayer claims a reduction, estimating £1,100 of tax after deductions for 2024–25. Assume the claim is valid whichever record is right. Under [section 59A(4)](https://www.legislation.gov.uk/ukpga/1970/9/section/59A/2025-01-01), each payment is half the stated sum. The checker can give the figure **£550** and still flag the discrepancy. The question about last year’s records remains open. The question about these instalments is settled.

## What the original files missed

Suppose a reader waits only when one record calls for a payment and the other rules it out. That misses the difference between £700 and £650. Going to the opposite extreme and waiting whenever two records disagree would needlessly delay the £550 instruction.

An AI reviewer worked through the 12 fictional files before seeing the answers. All 16 calculations agreed with the key, counting both alternatives where records conflict. The audit then asked a more revealing question. **How many different rules could produce the same answers?**

Consider just the decision whether payments are due. Compare the amount left with £1,000 and with one fifth of the assessment. It can fall below, equal or exceed each threshold. That gives nine combinations. The files cover six. A rule that uses only those comparisons can say yes or no in each of the three empty spaces and still agree with every example. That leaves eight possible rules.

One such rule accepts exactly £1,000 automatically. [Try £5,010 assessed and £4,010 deducted](rules.html?assessed=5010&deducted=4010#tax). A fifth is £1,002. The shortcut would call for two £500 payments when neither is due.

There is a limit to this objection. Insist that improving one comparison while leaving the other unchanged can never turn a yes into a no. Only one of the eight rules survives. We have no evidence about which shortcuts people actually use. The second version kept the same files and gave the extra examples only to assessors.

## What would count as an improvement?

**A reader can get the decision to wait right for the wrong reason.** Suppose each instalment should be £800 under one record and £750 under the other. Someone who wrongly calculated £800 and nothing would still wait. A tick against “hold” conceals that mistake.

The [third version](downloads/TX-01-v3-masters.zip) changes the questions. Take **£7,000 assessed** and **£5,400 or £5,500 deducted**. Both remainders clear both thresholds. In one form there is no reduction, so the checker must establish the right deduction before saying £800 or £750. In the other form a valid reduction to £800 makes each instalment **£400** on either record. The same discrepancy has stopped mattering to this instruction.

Each form now has eight files. Five contain a conflict. Two require the checker to wait, once because only one record calls for payment and once because the amounts differ. The other three test when it is safe to go ahead. Both forms cover all nine threshold combinations even if we leave out the reduction.

Try all 512 yes-or-no rules for the nine squares, keeping the arithmetic and the instruction to wait fixed. **Only one rule gets every final instruction right** on either new form. But the final instructions can show just 128 distinct patterns of answers. Recording the amount under each alternative lets us distinguish all 512. [Inspect the enumerated results](downloads/payment-tests.json). Someone who uses different rules from file to file falls outside this test.

## What would a trial measure?

The revised proposal has 32 places for people who routinely calculate or check UK Self Assessment payments on account. Everyone would get a short guide to the law. Half, chosen at random, would also get a card setting out the steps and how to handle conflicting records. The proposed 20 minutes include time spent reading the card. We have yet to test whether that is enough.

Eight orders give each file a turn at coming first for each form and presentation. The number of places follows from that design. It offers no assurance that the study would detect harm.

Two assessors would mark the work independently without being told who had the card. They would record the instruction, the reasoning and the sources separately. The main comparison would be the proportion of readers in each group who gave at least one materially wrong instruction. A reader could avoid giving a wrong figure by putting every file aside. That is why unnecessary referrals and incomplete work get separate counts.

Here is an **invented example** from the earlier marking guide. Imagine four readers in each group. One person working from the guide alone gives a wrong instruction. Nobody with the card does. That looks like a gain of 25 percentage points.

Now suppose two of the four with the card left work unfinished. Everyone else finished. If one of those two had made a mistake on the missing work, the groups would tie. If both had, the card group would be 25 points worse. The [proof of the limits](downloads/Envelope.lean) checks that arithmetic. It cannot tell us which outcome is more likely.

A promising result could justify a larger study. It could tell us little about mistakes on real returns. The [tax proposal](TX-01.html) raises a separate question about rewriting the regulations. Neither group would see the [draft text](TX-D1.html).

Before inviting volunteers, give an independent UK tax practitioner only the [review files and blank return](downloads/TX-01-v3-review.zip). Anyone who has read this page has already seen some answers. Record that exposure. Check reasons and legal objections even if all the figures agree.

The [organiser’s pack](downloads/TX-01-v3-masters.zip) includes answers, separate marking records and a template for local consent arrangements. The [earlier pack](downloads/TX-01-masters.zip) preserves the original files. The [research archive](downloads/research-materials.zip) contains the audit and code. Independent review, access checks and arrangements for protecting volunteers and their records remain outstanding.
