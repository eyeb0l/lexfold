# Where do the Supreme Court’s paragraph references lead?

In [[2024] UKSC 24](https://supremecourt.uk/cases/judgments/uksc-2021-0098), paragraph 18 tells readers where to find sections 2, 3 and 4 of the European Union (Withdrawal) Act 2018. The [PDF at page 7](https://supremecourt.uk/uploads/uksc_2021_0098_judgment_ded1ff9c77.pdf#page=7) and the web judgment agree on paragraphs 53 to 58. Every paragraph exists and lies ahead. If you open [page 20](https://supremecourt.uk/uploads/uksc_2021_0098_judgment_ded1ff9c77.pdf#page=20), the first extract you find is from section 5.

The three promised extracts are together in **paragraph 52**, on [pages 17 to 19](https://supremecourt.uk/uploads/uksc_2021_0098_judgment_ded1ff9c77.pdf#page=17). I found them by checking the preceding paragraph. The stated range begins with sections 5 and 5A, moves through section 6 and ends with section 16 of the Interpretation Act 1978. There are references to the earlier sections within that range. Those references do not supply the missing extracts.

Two later directions in the judgment help check this reading. [Paragraph 89](https://supremecourt.uk/uploads/uksc_2021_0098_judgment_ded1ff9c77.pdf#page=34) sends the reader to 52 for the heading of section 4. [Paragraph 100](https://supremecourt.uk/uploads/uksc_2021_0098_judgment_ded1ff9c77.pdf#page=37) points to 53 for section 5. Both work. I checked the six statutory headings against the captured HTML and two extractions of the PDF, and inspected their starts on the rendered pages.

## How this example turned up

The [plan](protocol.md) was to test explicit instructions to look above or below by paragraph number, then read the **first matching phrase in each judgment**. One judgment with known differences, [2026] UKSC 13, prompted the study. The result at paragraph 18 of [2024] UKSC 24 came from the first-phrase reading. The subsequent checks on that result followed a [supplement](supplement.md).

The [130 pairs of editions](../editions/README.md) contain 16,672 main numbered spans. The search returned 1,364 web phrases across 116 judgments. Of those phrases, 344 mention more than one number. Counting the printed numbers gives 1,766, or 1,740 distinct combinations of judgment, source paragraph and destination. A range contributes its two endpoints. When reading for meaning I also looked inside the range. For example, in [[2024] UKSC 16 at 83](https://supremecourt.uk/uploads/uksc_2022_0162_judgment_c101fea5e4.pdf#page=35) the words sought are at [48](https://supremecourt.uk/uploads/uksc_2022_0162_judgment_c101fea5e4.pdf#page=21), between the stated endpoints 47 and 49.

| Web judgments | With a match | Phrases | Printed numbers | In stated direction | Same paragraph | Opposite direction | Missing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2024 | 36 of 43 | 455 | 562 | 560 | 1 | 1 | 0 |
| 2025 | 45 of 49 | 493 | 651 | 649 | 0 | 0 | 2 |
| 2026 in the collection | 35 of 38 | 416 | 553 | 548 | 1 | 3 | 1 |
| All | 116 of 130 | 1,364 | 1,766 | 1,757 | 2 | 4 | 3 |
| Excluding [2026] UKSC 13 | 115 of 129 | 1,351 | 1,750 | 1,742 | 1 | 4 | 3 |

The [116 first phrases](readings.json) contain 141 printed numbers. In 108 the destination provides the indicated subject or passage. Seven directions belong to other texts quoted in the judgment. One is the misplaced range above. This is an editorial check of the first occurrence in each judgment. It favours earlier material and gives judgments with many references the same weight as those with one. It cannot estimate the proportion of faulty directions in all 1,364 phrases.

## Reading the eight apparent failures

The nine numbers outside the stated direction occur in eight phrases. Six phrases belong to **other texts**. The three absent numbers and all four numbers pointing the opposite way come from that group.

| Judgment and source | What the reader has reached |
| --- | --- |
| [[2024] UKSC 12 at 75](https://supremecourt.uk/uploads/uksc_2022_0080_judgment_afb6472910.pdf#page=28) | A Strasbourg judgment at 88, looking back to its 84. |
| [[2025] UKSC 17 at 20](https://supremecourt.uk/uploads/uksc_2024_0058_judgment_e88f8be5b6.pdf#page=10) | Paragraph 106 of the judgment below, referring to its 72. |
| [[2025] UKSC 26 at 48](https://supremecourt.uk/uploads/uksc_2024_0089_judgment_8c95f0cffe.pdf#page=15) | A different judgment at 66, looking forward to its 68. |
| [[2026] UKSC 4 at 22](https://supremecourt.uk/uploads/uksc_2025_0004_judgment_572bb19e57.pdf#page=12) | A Court of Appeal judge referring to another judge’s 56. |
| [[2026] UKSC 27 at 192](https://supremecourt.uk/uploads/uksc_2025_0058_A_judgment_a699d61279.pdf#page=51) | Paragraph 213 of the Court of Appeal judgment, returning to 206–212. Both endpoints look wrong if tested against 192. |
| [[2026] UKSC 34 at 64](https://supremecourt.uk/uploads/UKSC_2025_0138_judgment_302742f86f.pdf#page=30) | A Strasbourg judgment at 71, referring back to 69. Both appear in the quotation. |

Of the two remaining phrases, [[2024] UKSC 22 at 50](https://supremecourt.uk/uploads/uksc_2022_0121_judgment_56527e29ff.pdf#page=24) works within a list. Item (13) sends the reader back to item (10) of the same main paragraph. In [[2026] UKSC 13 at 79](https://supremecourt.uk/uploads/uksc_2025_0039_judgment_47d06d9e8a.pdf#page=28) the instruction at the end of 79 gives 79 and 85 as later paragraphs. The discussion of the first authority continues at 80. The intended number is uncertain.

Excluding all quoted material would lose useful directions. The [quotation check](review.json) found 28 enclosed phrases. In 24 the numbers belong to another text. Four are bracketed insertions pointing into the current judgment. Two versions of the same quoted passage neatly illustrate this. In [[2025] UKSC 8 at 35](https://supremecourt.uk/uploads/uksc_2023_0088_judgment_updated_562562ec3b.pdf#page=14) the insertion points forward to 41. In [[2025] UKSC 30 at 145](https://supremecourt.uk/uploads/uksc_2024_0045_0055_judgment_b490db4480.pdf#page=41) it points back to 118. Each leads to the four stages of proportionality.

## What the two editions tell us

The only changed main numbers are in [[2026] UKSC 13](https://supremecourt.uk/cases/judgments/uksc-2025-0039), at 90, 108 and 120. A separate search for a direction preceding a parenthesised label finds the fourth at 25. The [PDF](https://supremecourt.uk/uploads/uksc_2025_0039_judgment_47d06d9e8a.pdf#page=11) gives 117 and the web copy gives 116 in each instance. Both numbers satisfy the direction throughout. Neither edition comparison nor number order would have exposed the misplaced statutory extracts at the start of this note.

The [31 extra web copies](copies.json) repeat 480 main phrases and two direction-first matches. All give the same numbers and directions as the chosen web copies. Counting each case page would give extra weight to judgments with several appeals.

The [method and replay guide](method.md) gives the exclusions, the extra checks and the different results from the two PDF readers. The [results](results.json) include the original pair of Court URLs for each judgment and coordinates for every reviewed case. These are findings about the captured copies. The work does not establish legal effect, an intended correction, or which version of any judgment should prevail.
