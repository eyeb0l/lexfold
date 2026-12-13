# Can the figures be read with their headings?

The [text comparison](../README.md) checks the saved words and table structure. Two further questions concern the browser. Can a reader bring the printed words into view against a legible background? When reading a sum in isolation, can they identify its unit, row, column and department?

## What prompted the check

The [recorded layout run](layout.json.gz) used Chrome 159.0.8154.59 and axe-core 4.14.1 on the 73 original reading copies with disclosures opened, at 320, 390, 820 and 1,280 CSS pixels. It reported no automatic failures. It left **3,547 contrast observations** on nine pages and **114 tables** in the two Supply Acts for further inspection. The eight table entries in the report count each Act once per width. The 456 table observations repeat the same 114 structures.

The [follow-up test](../../../../../tests/contrast.cjs) reads that report and checks each recorded contrast selector at its own width. It also checks all 315 tables at every width. At 390 pixels one extra paragraph outside a table in the Budget Act (Northern Ireland) 2025 triggered a review.

### Contrast

On the original copies, all 36,469 samples could be scrolled into view. That covers 9,117 non-blank text nodes in tables at each width and the extra paragraph. In a wide cell, centring the entire paragraph can put its centre behind the open contents panel or beyond the horizontal scroll edge. The follow-up scrolls the first non-whitespace character of each text node into the lower part of the window and checks which element receives a hit at its centre. It then reads the computed foreground and follows transparent backgrounds through the ancestors to the first solid colour.

| Foreground | Background | Contrast | Samples across widths |
| --- | --- | ---: | ---: |
| #222f28 | #fafaf6 | 13.33 to 1 | 28,369 |
| #222f28 | #e8eee6 | 11.83 to 1 | 6,608 |
| #07543f | #fafaf6 | 8.54 to 1 | 1,492 |

The test uses relative luminance in sRGB and checks every size against 4.5 to 1 before rounding. It stops on gradients, translucent backgrounds, opacity, text shadows and other unsupported effects. The calculation assumes ordinary solid paint. Sampling one position per text node leaves other parts of a long line, overlays that ignore pointer events, interaction states, forced colours and actual glyph rendering untested.

### Two tiers of column headings

Each Supply table has four column titles, three unit headings and a department heading spanning all four columns. All 114 tables have complete Total rows. There are 1,030 populated amount cells. Empty cells and zeroes have distinct positions in the grid.

On the original readings, the browser exposed 912 column headings and **no row headings**. The estimate labels were ordinary data cells. In all 456 observations, the final unit heading appeared in the related nodes of the incomplete axe result. This alone could not identify which relationships a screen reader would announce.

In a separate copy of the first table, setting column scope alone still produced an incomplete result. Giving the cells explicit references to their headings removed it. A trial across both Acts retained all spans and assigned the following relationships.

| Cell | Explicit headings |
| --- | --- |
| Row heading with row scope | Estimate and department |
| Amount, including an empty position | Corresponding column title and £ unit, department and row heading |
| Full-width explanation | Department alone |

With these links the browser exposed 572 row headings, 912 column headings and 1,829 data cells. The seven table rules in the follow-up passed at all four widths on the trial copies. We repeated the check on the generated edition with the associations in place. All 292 page and width combinations passed, including the same 3,547 contrast observations. The test resolves each heading ID to the exact expected element and compares the accessibility tree with the grid. It rejects a reference to a different £ heading even though the visible words match.

**One limit survived the change.** In both Acts the computed names of the long explanations in tables 2, 16 and 18 stopped early. The nested static text in the accessibility tree retained every non-whitespace character. A useful speech check would move across the first table of 2025 c. 6, distinguish the negative capital figure from the blank cash cell beside it, then read to the end of the explanation in table 2. Its final words are “other expenditure associated with loans”. Speech, braille and keyboard navigation require separate tests.

## Repeat on a built edition

From the project root with Playwright, Chrome and axe-core available, run the following command. It uses one offline tab.

```sh
node tests/contrast.cjs chrome --linked
```

Use `chromium` in place of `chrome` for Playwright’s Chromium. The linked check requires explicit headings throughout both Acts. Omit `--linked` to allow the original structure, which reports unresolved heading checks separately. Set `LEXFOLD_ACT_SITE` to another directory of built HTML files, `LEXFOLD_OUTPUT` to a JSON output path or `LEXFOLD_REVIEW` to a fresh uncompressed report from `tests/layout.cjs` with `--expanded` and `--axe`. The default replay verifies the digest of the original report. `LEXFOLD_PAGES` and `LEXFOLD_WIDTHS` restrict a run to comma-separated subsets.
