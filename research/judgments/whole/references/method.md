# Checking the directions

The [reading note](README.md) explains the result. The [plan](protocol.md) covers the main grammar and first-phrase readings. There are two dated follow-ups, [extra patterns and readings](supplement.md) and [alternative copies](alternates.md). These are local records of the sequence of work, without independent registration or a second reader.

## Scope of the count

Take one paired HTML and PDF edition for each [judgment in the collection](../../README.md), using neutral citations in 2024, 2025 and 2026 through 1 December. The [earlier checks](../editions/README.md) supply the case identifiers, source digests and paragraph boundaries. The UKSC case identifier in a URL can differ from the identifier in the PDF filename. Follow the recorded pair. For example, [the HTML for [2025] UKSC 17](https://supremecourt.uk/cases/judgments/uksc-2024-0057) ends in 0057 and [the paired PDF](https://supremecourt.uk/uploads/uksc_2024_0058_judgment_e88f8be5b6.pdf) carries 0058.

The [scanner](phrases.py) works within each main numbered span. A span runs from the paragraph marker to just before the next main marker, or to the end of the judgment. It can include a following heading, a quotation with its own numbering, a list or an appendix. The scanner joins non-empty lines with a space, normalises Unicode compatibility forms and white space, and removes soft hyphens. A match may cross a page turn. The words before paragraph 1 are outside the frame.

* The start is a whole word `para`, `paras`, `paragraph` or `paragraphs`, with optional full stop. The end is `above` or `below` as a whole word, with an optional comma before it. Case is immaterial.
* A main number has one to four decimal digits, optionally enclosed in square brackets. It may have parenthetical parts of one to five letters or digits. The code records each part as `(x)`. Only the main number is tested. Subparagraph ranges without a repeated main number fall outside this rule.
* Numbers may be separated by a comma, a hyphen, an en or em dash, `to`, `and`, `&` or `or`. A comma can precede a conjunction. Count every printed main number in sequence, including repeats. Test it first for existence, then for numerical order. A direction pointing within its own main paragraph is always flagged.
* Whole words for the two directions occur 2,814 times in the web spans. For each direction ending a numeric item without a complete match, inspect the item in context. Of 65 such endings, 57 accompany section references or headings, four refer to issues, two to points in a form and one to a year. In [[2026] UKSC 36 at 83](https://supremecourt.uk/cases/judgments/uksc-2025-0034) the label itself is bracketed inside a quotation. The check cannot detect references lacking a direction or those with intervening words.

## Further readings

The [review notes](review.json) record every hit enclosed by paired curly double quotation marks within the same main paragraph. The nearest earlier mark must open and the nearest later mark close. This simple screen can fail with nested or missing marks, quotations across paragraphs or other punctuation. The 24 confirmed outside references are a lower bound. The count of 1,364 includes them.

A second pattern matches a direction followed immediately by a parenthesised label and list, allowing white space and a comma. It found 14 phrases with 22 numbers in nine judgments. All 22 pass the mechanical test. In [[2025] UKSC 15 at 71](https://supremecourt.uk/uploads/uksc_2023_0052_0053_judgment_updated_May_20f91d06e1.pdf#page=25) the patterns overlap. The reader is directed to the quotation at paragraph 68. The following parenthesis gives paragraph 55 of the earlier judgment. Adding the two counts would treat a single instruction as two.

An exploratory reading looked at the 13 web phrases pointing ahead immediately after `set out at`, `set out in` or `set out in full in`, allowing a comma after `out`. The choice of words followed inspection of the misplaced range. Some refer to legal instruments, others to reasons. In 12 the indicated material appears in the specified place. The remaining one is [2024] UKSC 24 at 18, already included in the first-phrase reading. I also examined the other 24 main phrases in that judgment for references to the same provisions.

In paragraphs 52–58 of that judgment, [the extraction](originals.py) checks six short fingerprints of the statutory headings selected by inspection. Each starts at the section number and runs up to the first subsection, retaining case, letters and digits. For section 4 the introductory word before the number is excluded. The public coordinates are section, main paragraph, zero-based alphanumeric offset, web block and physical page. The headings themselves remain in the originals. The fingerprint check records where those headings recur. The assessment of the material around them required reading the passages.

## Editions and copies

The HTML and PDFium give the same phrase counts in every span. Pair the phrases in order. The three changes of target in the main grammar and one in the second grammar are confined to [2026] UKSC 13. Twelve further main codes and one direction-first code differ only in spacing across the editions.

The second PDF extraction, pypdf, yields 1,338 main phrases and 1,720 numbers. At 26 missing phrases in 25 spans it inserts a space inside a numeral 18 times, inside a label seven times and inside a direction once. The last split leaves 2,813 direction words. The other 25 omissions raise the unmatched tail count from 65 to 90. No guessed joins enter the primary count. All 14 direction-first matches survive. In 18 main phrases and two direction-first phrases recognised by both readers the codes differ only in spacing. I inspected the relevant lines on the rendered pages for the omissions, the spacing and target differences, and the eight flagged phrases. The printed directions support the PDFium reading.

The [31 additional HTML pages](copies.json) for 23 judgments repeat 480 main and two direction-first phrases. For each copy the full numbered sequence has the same length. The coded directions, numbers, enclosing marks and character offsets agree with the chosen copy. The normalised article text differs in three judgments. In [one copy of [2025] UKSC 29](https://supremecourt.uk/cases/judgments/uksc-2024-0087) there is a heading immediately before paragraph 212. In the [other copy](https://supremecourt.uk/cases/judgments/uksc-2024-0088) it is absent. Eight HTML block positions move back by one. This does not affect the numbered destinations.

## Replay

Run from the repository root with Python 3.11 or later. The first commands use only the standard library.

```sh
D=research/judgments/whole/references
python3 -BS "$D/verify.py"
python3 -BS -m unittest discover -s "$D" -p 'test*.py'
python3 -BS "$D/verify.py" --emit inventory
```

The [verifier](verify.py) checks the earlier sealed observations and the digests of this study’s plans, editorial notes and [reduced evidence](phrases.json.xz). It recomputes the counts, reading selections, marked coordinates and [results](results.json). It also checks the fingerprints of the other copies against the paired evidence with the eight recorded block shifts. These checks do not re-read the Court documents or independently judge the editorial readings.

* The inventory is CSV with one row per phrase per grammar. In an identifier such as `24.24.18.1` the fields are the two-digit year, UKSC number, source paragraph and match ordinal within that paragraph and grammar. A blank pypdf entry indicates a missed match. Blocks and physical pages start at one, including the PDF cover.
* The reduced evidence contains one record per judgment. Each retained span has its number, HTML, PDFium and pypdf observations, followed by missing match ordinals and break types for each grammar. An observation lists main matches, unmatched numeric endings, total direction words and direction-first matches. Spans without any direction in any reading are omitted.
* A match records its zero-based start within the normalised span, first and last block or page, code and enclosure flag. A numeric ending records its exclusive end offset and final block or page. The codes `p P g G` distinguish the four paragraph labels. The symbols `+ | ~` stand for the two conjunctions and the range word, and `< >` distinguish the directions.

For a complete private replay, set `COURT` to a local directory with `observed/` and `editions/` containing the recorded files. The paired run used Python 3.14.4, pypdfium2 5.7.1 and pypdf 6.16.1. The extra-copy check needs only the additional HTML in `observed/` and runs independently. Neither reads from the network.

```sh
python3 -B "$D/verify.py" --originals "$COURT"
python3 -BS "$D/verify.py" --copies "$COURT"
```

Use `--emit results` or `--emit copies` for the corresponding JSON. With `--originals`, `--emit phrases` writes the compressed evidence to standard output. Compare its decompressed JSON by SHA-256 because compression can vary.
