# Where does this paragraph start?

Go to [the first page of the Appendix](https://supremecourt.uk/uploads/uksc_2021_0181_judgment_updated_3_Dec2024_eaf8c576ea.pdf#page=124) in [2024] UKSC 36. The number printed at the foot is **123**. Your PDF reader has counted **124** sheets. The first paragraph is numbered **1**. In [the Court’s web text](https://supremecourt.uk/cases/judgments/uksc-2021-0181) the same passage carries **476**. The web text uses 476 again where Lord Reed begins his own reasons, [eleven pages later](https://supremecourt.uk/uploads/uksc_2021_0181_judgment_updated_3_Dec2024_eaf8c576ea.pdf#page=135).

The [finder table](results.json) gives the start of each main numbered paragraph in 130 judgments from the [Court collection](../../README.md). Use the citation and number together. Add `#page=` and the value of `page` to the PDF address. A viewer which honours that fragment counts the cover as 1. Use `printed` to find the label on the sheet. The [33 Appendix paragraphs](appendix.json) have their own table, keyed by the numbers in the PDF. The [annex list](divisions.json) links 14 sections in 13 judgments.

## The cost of assuming one cover sheet

| Series | Main paragraphs | Same number | PDF one higher | PDF two higher |
| --- | ---: | ---: | ---: | ---: |
| 2024 | 5,616 | 1,173 | 4,294 | 149 |
| 2025 | 6,123 | 503 | 5,454 | 166 |
| 2026 to 1 December | 4,933 | 0 | 4,546 | 387 |
| All | 16,672 | 1,676 | 14,294 | 702 |

Subtracting one would give **2,378 wrong labels**. These are counts of paragraphs. The three columns cover 14, 112 and four judgments respectively. The 16,672 starts fall on 4,914 of 5,392 sheets. Every start has a printed number, which we read in the footer. A missing footer stops the main check. The separate map in [2026] UKSC 38 has none and carries `null` in the annex list.

## Which number do you follow?

The PDF gives a test independent of matching words in the [edition comparison](../editions/README.md). Keep potential labels near the left margin, then look for the longest sequence from 1, allowing intervening numbers. For **16,665 of the 16,672** paragraphs, every possible sequence gives the same physical page.

All seven exceptions occur in the [car finance judgment](https://supremecourt.uk/uploads/uksc_2024_0157_0158_0159_judgment_updated_3rd_Sept_4a120f2cfa.pdf#page=3). Its contents number the sections 1–7 on pages 3–5. Its [first seven paragraphs](https://supremecourt.uk/uploads/uksc_2024_0157_0158_0159_judgment_updated_3rd_Sept_4a120f2cfa.pdf#page=6) begin on pages 6–8. Look at the gap between the first digit and the text. In the contents it is about 13 points. In the reasons it is 36. Allowing for layout gives a unique page for **every** paragraph. All match the earlier comparison.

An AI reader inspected rendered page crops for all 82 numbers with competing positions before the layout test. The 83 alternatives comprise 73 headings, seven contents entries and three exceptions. Fourteen numbers still have two possible positions **on the same page** after the layout test.

- In [2025] UKSC 37 a reference wraps to the next line and ends with another [55 on page 20](https://supremecourt.uk/uploads/uksc_2024_0048_judgment_72442336b6.pdf#page=20).
- In [2026] UKSC 3 the second [19 on page 8](https://supremecourt.uk/uploads/uksc_2024_0131_judgment_1da6c10a83.pdf#page=8) belongs to an identifier.
- In [2026] UKSC 15 the [opening line on page 62](https://supremecourt.uk/uploads/uksc_2025_0013_0013_A_judgment_8710a48910.pdf#page=62) has 190 twice. [The web version](https://supremecourt.uk/cases/judgments/uksc-2025-0013) has both numbers in one paragraph too.

## What falls outside the finder?

The [check for detached numbering](method.md#what-falls-outside-the-finder) covered both formats in all 130 cases. The 33 paragraphs of the trade marks Appendix were the only separate run of consecutive labels to pass the same PDF layout test. Other attachments include a five-item Roman-numeral list after [2024] UKSC 24 [173], quoted trial directions, tables and a map. Use the [list of annexes](divisions.json) to reach their first pages. This study cannot claim to locate every list, number or quotation in a judgment.

## Reproduction

Run from the project root with Python 3.11 or later. The public check uses only the standard library.

```sh
D=research/judgments/whole/finder
python3 -BS "$D/verify.py"
python3 -BS -m unittest discover -s "$D" -p test_finder.py
```

The [method and private replay](method.md) explain the inputs and the checks against the originals. The finder locates the opening of each main paragraph. It does not establish where the paragraph ends or which passage decides a legal point.
