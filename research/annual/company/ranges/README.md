# Does subsection (3) belong?

Twice in the Renters’ Rights Act 2025, a section about houses in multiple occupation starts by identifying changes to the Housing Act 2004. Both openings give the reader the numbers (2) and (4). Does the instruction cover (3)?

| Opening | Printed words | What (3) does |
| --- | --- | --- |
| [Section 62(1)](https://www.legislation.gov.uk/ukpga/2025/26/section/62/enacted) | (2) **and** (4) | Preserves the effect of existing regulations. It sits between the two specified amendments to Schedule 14. |
| [Section 105(1)](https://www.legislation.gov.uk/ukpga/2025/26/section/105/enacted) | (2) **to** (4) | Inserts a defence in section 72. It is one of the three specified amendments. |

All four links on those numbers land in the right place. Reading each pair as an interval would add a provision the first opening leaves out. That is the only such gap among 50 directions using **and** in the [register](directions.tsv). The printed Act puts the first opening and the saving on [PDF pages 112](https://www.legislation.gov.uk/ukpga/2025/26/pdfs/ukpga_20250026_en.pdf#page=112) and [114](https://www.legislation.gov.uk/ukpga/2025/26/pdfs/ukpga_20250026_en.pdf#page=114), the second opening and the defence on [pages 152–153](https://www.legislation.gov.uk/ukpga/2025/26/pdfs/ukpga_20250026_en.pdf#page=152).

## How far the wording takes us

[Question 1](../protocol.md) arose from the two certification conditions in [Finance Act 2025, section 27](https://www.legislation.gov.uk/ukpga/2025/8/section/27/enacted). Read (2) and (7) before following a link below them. Subsections (3) to (6) change **1179DJ**, on films and television. Subsections (8) to (11) change **1179FC**, on video games. In eight pairs, the immediate instruction, link label and destination coincide. Each time, both links lead to 1179FC. Deleting all link attributes leaves those assignments intact. So does blanking the words of every instruction below the openings while retaining the numbering.

Across 73 enacted texts, the [search](methods.md) found 172 standalone directions in the passive form. Thirty assign changes to a single numbered section. Those thirty cover 127 instructions. Sixteen of the thirty have no outward links within their bounds.

| Outward links in the 127 instructions | Count | What comparing the address with the assigned section tells us |
| --- | ---: | --- |
| Short references in the amending words | 87 | 79 agree. The other eight are the film and television links above. |
| References in quoted blocks | 38 | All lead elsewhere. Four say only “(1)”. The new words cite other provisions. |
| All other outward references | 0 | This set gives no test of how to handle a longer incidental reference in the amending words. |

Only 87 of the original 6,040 outward links enter that first comparison. Outside section 27, all 71 agree at section level. This cannot establish the correctness of any finer destination or a general error rate. A link to the same section may still leave the reader looking for the right paragraph.

## What the check establishes

The [Lean proof](Scope.lean) takes the reading of the words and numbering as inputs. It proves when interval expansion works, when a position can have only one governing direction and why start and endpoint numbers alone cannot settle the example above. On the recorded inputs it checks every single-section assignment and the 87 address comparisons. It cannot settle the effect of an amendment, whether an attributed reading is right or who qualifies for a certificate.

The [nine further link findings](checks.md) come from checking the endpoints, local links and substitutions inside sentences. Two links in the same sentence can send a reader into the wrong set of amendments. Conversely, three references to “(6A)” can require two destinations. Each [warning](local.json) preserves the published address and offers a separate reading route.

[Methods and replay](methods.md) · [Searchable table](directions.tsv) · [Recorded checks](results.json) · [Full register, compressed JSON](register.json.gz) · [Earlier outward-link study](../../display/outward/README.md)
