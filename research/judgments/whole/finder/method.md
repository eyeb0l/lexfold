# How we checked the page finder

[Return to the findings and usage notes](README.md).

## Can the PDF alone give the same answer?

We knew the [edition comparison](../editions/README.md) had identified 16,672 spans. Its method matches openings across formats. This follow-up on 13 December 2026 asks whether **order and position in the PDF** give the same pages. It shares the files and one extraction engine, PDFium. It uses no HTML, expected length of a numbered sequence or earlier locator to choose the main starts. The layout criteria were developed on these documents.

1. Keep whole numbers 1 to 999 followed by a full stop, excluding stops immediately followed by a digit. Take candidates whose first digit starts within 100 points of the left edge. There are 17,752.
2. Find the longest sequence starting at 1 and increasing by one at a time. Unrelated marks may intervene. A forward scan chooses the earliest possible position for each number. A backward scan from the final number chooses the latest. Every occurrence of the right number between those limits is possible. Precede it with the earliest prefix and follow it with the latest suffix. An earlier occurrence cannot fit the prefix, and a later one cannot fit the suffix.
3. Repeat with the marker 58–74 points from the left edge, the next non-space character 16–45 points to its right and the baselines within half a point. This leaves 16,989 candidates. Require the same length and a unique start page for every number.
4. Compare every answer with the [edition record](../editions/observations.json.xz) and both page numbers with all 1,085 [previously selected passages](../locations/README.md). All agree. This says where the numbered passage starts. A later sentence, a following heading or material inserted before the next number can be on another page.

**Seven page choices turn on layout.** The [contents of the car finance judgment](https://supremecourt.uk/uploads/uksc_2024_0157_0158_0159_judgment_updated_3rd_Sept_4a120f2cfa.pdf#page=3) have numbers 1–7 on pages 3–5. The [reasons](https://supremecourt.uk/uploads/uksc_2024_0157_0158_0159_judgment_updated_3rd_Sept_4a120f2cfa.pdf#page=6) put those paragraphs on pages 6–8. For all other 16,665 numbers the broad sequence already fixes the page.

The minimum indent can vary from 13.1 to 18 points with every page unchanged. The tests check both endpoints. Each intermediate list contains all the narrower list’s complete runs and lies within the wider list. At 13 points the first paragraph in the car finance judgment can fall on page 3 or 6. At 18.1 points [paragraph 9 in [2024] UKSC 4](https://supremecourt.uk/uploads/uksc_2022_0078_judgment_7768b491e7.pdf#page=4) falls out. Its text starts unusually close to the number. A run requiring consecutive numbers then stops after eight, losing 141 paragraphs.

## What falls outside the finder?

The [separate check](secondary.py) looked for detached numbering in all 130 pairs. An AI reader inspected the 17 HTML blocks and 34 PDF lines beginning with forms of *annex* or *appendix*, including an optional initial *the*. Fourteen sections appear in both. The remaining HTML hits are a contents entry, a heading in quoted legislation and a map caption. The PDF also has the contents entry and the quotation, plus 18 mentions in running text.

The [extra sequences](sequences.json) give two further checks.

- **PDF.** Set aside every possible main start. In each intervening gap, look for at least two adjacent candidate numbers increasing by one. The broad test finds six runs. Five reproduce the Hague Rules in [2024] UKSC 38, directions to the jury in [2025] UKSC 29 or earlier legislation in [2025] UKSC 34. The only run to survive the layout test is 1–33 in the Appendix to [2024] UKSC 36. The visual check covered all 33 starts.
- **HTML.** Set aside the main starts in the edition study. In each gap, take the remaining blocks beginning with a dotted number. Of 1,147 such labels, 316 belong to 96 consecutive runs in 48 judgments. The same reader checked all 96 in context. In 95 runs the numbers belong to material reproduced or listed inside the reasons or attachments. The remaining run is **2–33** in the Appendix. Its first paragraph is the extra 476. The opening words after each of the 33 numbers agree with the PDF at the corresponding page on a test of the first 48 letters and digits, or all 24 in the shortest opening.

A single number, a gap in the series, a bracket, Roman numeral, table cell, diagram or deeply indented quotation can evade these rules. The annex list includes a five-item Roman-numeral list after [2024] UKSC 24 [173], tables and a map. Only the 33 separately numbered Appendix paragraphs have their own paragraph lookup. There is no claim to index every list or every number in a quotation.

## Reproduction

Run the [public checks](README.md#reproduction) from the project root. Set `D=research/judgments/whole/finder` in the shell.

The [verifier](verify.py) checks SHA-256 digests of the frozen inputs and replays the [ordering rule](geometry.py). The [tests](test_finder.py) include comparison with all subsequences of every list of length zero to seven over the numbers 1–3. A control exchanges two page addresses without affecting any total.

- [Geometry](geometry.json.xz) stores each sheet’s footer candidates and markers. After the number come the first digit’s coordinates in tenths of a point from the lower left. An absent count in a year’s summary is zero. A footer has a flag for the word *Page*. A marker has the next character’s coordinates and the font weight. [Visual readings](rivals.json) use year, citation number and paragraph as the key, then physical page, coordinates and role.
- [Other numbering](outside.json.xz) stores extra HTML labels, candidate heading positions and digests of the Appendix openings. In the [sequence table](sequences.json) each pair is a physical page or one-based HTML block followed by the number found.

For a fresh extraction use `python3 -B "$D/verify.py" --originals "$COURT"` with the 130 matching PDFs under `editions/` and the matching HTML under `observed/`. [The reader](originals.py) checks the [PDF receipts](../../papers.json) and uses pypdfium2 5.7.1 with PDFium 149.0.7802.0. It also checks for dark ink in every retained digit box on a greyscale rendering at 144 dpi. This guards against empty boxes. It cannot identify a numeral by its shape. All private files are read locally. No page text or images are distributed here. The public checks cannot authenticate an unseen file or repeat the visual judgements.
