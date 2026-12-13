# Half of what?

There are five flats in a building. Four have qualifying tenants. Two of those tenants have joined the company that wants to take over management. Does it have enough members?

**It needs one more.** Two is half of four. The Act asks for half of five.

You can get either answer from the same Supreme Court judgment. The difference is small enough to miss when reading it and large enough to matter if you turn a sentence into a rule.

## A sentence that changes the count

In [*Avon Freeholds v Cresta Court*, paragraph 9](https://supremecourt.uk/uploads/uksc_2025_0170_judgment_be9272fc1b.pdf#page=5) ([2026] UKSC 31), Lord Briggs gives the rule in full. There is a special case for two qualifying tenants. Otherwise the number of qualifying tenants who are members must reach half the number of flats.

[Paragraph 15](https://supremecourt.uk/uploads/uksc_2025_0170_judgment_be9272fc1b.pdf#page=7) looks back to paragraph 9 and summarises it using half the qualifying tenants. When the Court [applies the test at paragraph 34(i)](https://supremecourt.uk/uploads/uksc_2025_0170_judgment_be9272fc1b.pdf#page=12), it counts flats again. The shorthand did no damage to the decision. It would do damage to a calculator.

Take one self-contained residential building in England. Assume a different qualifying tenant for each flat held by one, no joint or multiple holdings and no other obstacle to eligibility. Use the day the company gives its claim notice. [Sections 72 and 79 of the Commonhold and Leasehold Reform Act 2002 on 21 January 2022](https://www.legislation.gov.uk/ukpga/2002/15/part/2/chapter/1/2022-01-21) ask two questions.

1. Are at least two flats held by qualifying tenants, and do those flats make up at least two thirds of the building?
2. If there are just two qualifying tenants, have both joined? Otherwise, have enough joined to reach half of **all** the flats, rounding up?

The examples below are invented. All pass the first test. We keep the special case for two tenants even in the shorthand, so that only the denominator changes.

| All flats | Qualifying tenants | Members | Minimum under the Act | Minimum using the shorthand |
| --- | --- | --- | --- | --- |
| 2 | 2 | 1 | 2 | 2 |
| 3 | 2 | 2 | 2 | 2 |
| 5 | 4 | 2 | 3 | 2 |
| 5 | 5 | 2 | 3 | 3 |
| 20 | 14 | 7 | 10 | 7 |

Look at the middle two rows. A file turns up proving that the fifth flat also has a qualifying tenant. Nobody joins. On the shorthand, the company suddenly falls below the threshold. On the statutory count it was one short all along.

## A missed invitation

The real building, Cresta Court in London, had 20 flats. The company already had enough members. It had failed to invite the tenant of Flat 17 to participate.

[Paragraphs 30 to 34](https://supremecourt.uk/uploads/uksc_2025_0170_judgment_be9272fc1b.pdf#page=11) give the sequence. Registration of Ms O’Connor’s lease was pending. The parties eventually agreed she had been a qualifying tenant throughout. The company sent out invitations in November 2021 but never sent one to her. It gave the freeholder the claim notice on **21 January 2022**. She agreed to join on **26 January**, five days later.

An agreement to join matters to the invitation rule. Section 78(1) requires an invitation to each qualifying tenant who has neither joined nor agreed to join. Section 79(2) requires at least 14 days between the last required invitation and the claim notice. The membership count asks who actually belongs to the company on the relevant date. An agreement five days later could not put an invitation into the November post.

Could the freeholder use that omission to defeat the claim when Ms O’Connor had raised no objection?

## Two uses of the same earlier judgment

Read [*A1 Properties v Tudor Studios*, paragraphs 67 to 69](https://supremecourt.uk/uploads/uksc_2023_0047_judgment_000f38a34e.pdf#page=28) ([2024] UKSC 27). The appeal concerned a failure to serve a landlord. Paragraph 69 sounds conclusive about the different failure to invite a tenant. But the Court had expressly left open the very objection the freeholder later made in *Avon*.

In [*Avon*, paragraphs 73 to 75](https://supremecourt.uk/uploads/uksc_2025_0170_judgment_be9272fc1b.pdf#page=24), the Court held that the earlier comment formed no part of the decision in *A1* and declined to follow it. The freeholder could not rely on the omission in its counter-notice. Yet just [two paragraphs later](https://supremecourt.uk/uploads/uksc_2025_0170_judgment_be9272fc1b.pdf#page=25) the Court drew support from [*A1*, paragraphs 91 and 92](https://supremecourt.uk/uploads/uksc_2023_0047_judgment_000f38a34e.pdf#page=35). Whose opportunity to oppose the transfer had been lost? The invitation protected the tenant. The omission caused the freeholder no prejudice.

[The company won its appeal](https://supremecourt.uk/uploads/uksc_2025_0170_judgment_be9272fc1b.pdf#page=26). That tells us who could raise this objection on these facts. A tenant seeking a remedy would have a different question. And a single label against *A1* would lose one of the two things the Court did with it. [Compare both readings of *Avon*](readings.html#case-2026-31).

## How far can the shorthand go wrong?

Five flats, four qualifying tenants and two members is the **first** discrepancy. There is no fixed upper limit to the shortfall. Start with six flats, four qualifying tenants and two members. The shorthand passes and the company is one short. Double all three numbers and it is two short. Multiply by any positive whole number and the shortfall grows by the same factor.

For any building of four flats or more in this model, the largest possible shortfall is half the flats rounded up, less one third of the flats rounded up. The one third comes from taking half of the smallest qualifying share allowed by section 72.

There is a useful check in section 81(2). If the claim names a member who is not a qualifying tenant, the provision protects the notice on that ground if enough qualifying tenants were members. It requires more than one and at least half the flats. The wording differs from section 79. The two counts agree every time the building passes the numerical conditions in section 72. Drop that condition and the two counts can differ. In five flats with only two qualifying tenants, both members, section 79’s count passes and section 81’s fails.

We checked the arithmetic in Lean and compared it with a separate Python implementation for every possible set of three counts through 60 flats. Of the 22,278 combinations that passed the building test, 2,099 changed answer under the shorthand. Those are combinations of numbers. They tell us nothing about the frequency of mistakes in real claims.

The proofs start after we have decided which flats, tenants and members to count. They cannot identify a qualifying tenant from a lease, establish service of an invitation or decide the consequence of leaving somebody out.
