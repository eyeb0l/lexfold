# Two ways to follow the wrong reference

Independent AI review of [the conviction appeal](../../changes/appeal.md) and [the Welsh consent](../../changes/welsh.md), conducted on 13 December 2026. Both textual findings survive. The proposals to alter legislation require counsel’s judgement. The review found no evidence that anyone lost compensation or proceeded without a consent because of these words.

## Can the designation appeal stand for the whole process?

The strongest case for leaving [section 133(5)(h)](https://www.legislation.gov.uk/ukpga/1988/33/section/133/2026-12-01) alone is that every qualifying conviction appeal presupposes success before the Commission. The applicant could also be the convicted person. Naming the first appeal might serve as shorthand for the exceptional procedure.

Hold the identity of the person fixed. The [2026 Act’s own Schedule, paragraphs 6 and 7(a), (f)](https://www.legislation.gov.uk/ukpga/2026/24/schedule/enacted), supplies two independent comparisons.

| What is challenged | Terrorism Act 2000 | National Security Act 2023 |
| --- | --- | --- |
| Refusal to remove | [Section 5](https://www.legislation.gov.uk/ukpga/2000/11/section/5/2026-12-01) | [Section 33D](https://www.legislation.gov.uk/ukpga/2023/32/section/33D/2026-12-01) |
| Commission decision, challenged on a point of law | [Section 6](https://www.legislation.gov.uk/ukpga/2000/11/section/6) | [Section 33E](https://www.legislation.gov.uk/ukpga/2023/32/section/33E/2026-12-01) |
| Criminal conviction | [Section 7](https://www.legislation.gov.uk/ukpga/2000/11/section/7/2026-12-01) | [Section 33F](https://www.legislation.gov.uk/ukpga/2023/32/section/33F/2026-12-01) |

The first two pairings are in the Schedule. The third follows from reading the remedies. In Scotland the second row goes to the Court of Session. Section 33F(4)(b) sends the third to the High Court of Justiciary. Even when the appellant is the same person, the two courts decide different questions.

Another test is to suppose that urgent removal regulations have been made and only one House has approved them. Even after a successful section 33D appeal, section 33F(1)(b) or (2)(b) still requires the second resolution. Under the ordinary procedure both Houses must approve a draft first. See [section 96(5)–(6C) and (9)](https://www.legislation.gov.uk/ukpga/2023/32/section/96/2026-12-01).

This supports referring the cross-reference to counsel. It leaves open the effect of the ordinary-appeal provisions in section 33F(6)–(7), other routes to reversal, the separate entitlement tests and [the limits on corrective interpretation](https://publications.parliament.uk/pa/ld199900/ldjudgmt/jd000309/inco.htm). The [Home Office notes, paragraphs 83–87](https://www.legislation.gov.uk/ukpga/2026/24/pdfs/ukpgaen_20260024_en.pdf#page=17), distinguish the appeals.

## Which edit would survive a second check?

Start with the [Welsh text of section 88](https://www.legislation.gov.uk/asc/2023/3/section/88/2026-12-01/welsh). Recover the actual names for the consents from the authorising provisions in [section 13(3)](https://www.legislation.gov.uk/asc/2023/3/section/13/2026-12-01/welsh), [section 89(3)](https://www.legislation.gov.uk/asc/2023/3/section/89/2026-12-01/welsh) and [section 162(3)](https://www.legislation.gov.uk/asc/2023/3/section/162/2026-12-01/welsh). The first definition is expressly local to its Part. The others cover the Act. Compare each term with the parenthesis in [the corresponding limb of section 20(1)(c)](https://www.legislation.gov.uk/asc/2024/3/section/20/2026-12-01/welsh) and with the description accompanying the cross-reference. Repeat independently in English.

| Trial on the Welsh subsection | Description agrees with destination | Destination covers the right Part |
| --- | --- | --- |
| Published wording | No | Yes |
| Change only (ii) to (i) | Yes | No |
| Retain (ii) and change only the consent name | Yes | Yes |

The middle row defeats a simple text-matching check. The last is a candidate for bilingual review. Any proposed use of [section 144](https://www.legislation.gov.uk/asc/2024/3/section/144/2026-12-01) needs to satisfy its statutory purposes and [section 141(3) and (4)(l)](https://www.legislation.gov.uk/asc/2024/3/section/141/2026-12-01). In a real project, [associated development](https://www.legislation.gov.uk/asc/2024/3/section/61/2026-12-01) and [transitional cases](https://www.legislation.gov.uk/asc/2024/3/section/146/2026-12-01) require separate checks.

## Replication and limits

Run `python3 research/validation/changes/verify.py` from the project root. It checks the digests and identities of the study and supplementary XML, then runs the targeted textual checks and two edits in memory. Four further negative tests change a mandatory remedy, the number of approvals required, the scope of a definition and a Part number. Each must fail for its expected reason. The [18 supplementary responses](evidence/manifest.json) include one repeat of English section 89 with the same digest. None contributes to the 125-location comparison. To collect fresh controls, give [fetch.py](fetch.py) a new directory. The legislative XML contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

The publication records and targeted searches of the legislation, Parliament, Senedd and judicial sources revealed no correction or ruling resolving either point. That search cannot rule out a later, unpublished or unindexed development. The tests establish the quoted relationships in this edition. They cannot decide legislative intention, vires or legal effect.
