# Who said “overruled”?

The [study](essay.md) starts with all 49 distinct 2025 judgments in the UK Supreme Court’s public HTML collection. We also checked 2024 and the part of 2026 up to and including 1 December. We observed the Court’s [sitemap](https://supremecourt.uk/sitemap.xml) and publications on 13 December 2026. See the [Court’s terms](https://www.supremecourt.uk/about/terms-and-conditions) and our [original plan](protocol.md).

The [paired readings](whole/README.md) revisit the same 130 judgments, including all those the searches missed. They distinguish a decisive use of a word from a good reason to open a file. The original labels and the later arguments remain separate.

## Replay the study

From the repository root, run these commands with Python 3.11 or later. They use the standard library, work offline and leave the evidence and published tables untouched.

```sh
python3 -B research/judgments/verify.py
python3 -B research/judgments/absence/check.py
python3 -B -m unittest discover -s research/judgments -p 'test*.py'
```

The first command checks the recorded SHA-256 digests of the plan, search records, restricted text and three sets of readings. It repeats the searches, groups copies, joins the readings and compares the complete result with [results.json](results.json). The second reconstructs the 63 judgments without a match and checks their follow-up records. The third runs the tests for this directory. Separate studies cover [patterns of counts](limits/README.md), [statute titles](statutes/README.md) and [citations between argument and hand-down](chronology/README.md).

## Count editions, judgments and occurrences separately

[readings.json](readings.json) records 166 HTML pages and one excluded mock address. Grouping by neutral citation gives 133 judgments. The Court’s case identifier can refer to an earlier year. We use the citation year and check the date of judgment. Five pages for three judgments on 2 December 2026 fall outside the study. The remaining 161 pages cover 130 citations. Three of these citations have different normalised HTML copies. The recorded matching blocks agree within each set.

[papers.json](papers.json) records the Court’s case page, judgment PDF, cover citation and search for each of the 133 citations. Within each citation, the ordered families and expressions agree between the recorded HTML and PDF editions. The in-period totals count one copy per judgment.

| Period | Judgments | Overrule | Depart from | Disapprove | Wrongly decided | Should (no longer / not) be followed | All occurrences |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2024 | 43 | 18 | 83 | 4 | 9 | 3 | 117 |
| 2025 | 49 | 26 | 63 | 3 | 6 | 0 | 98 |
| 2026 to 1 December | 38 | 44 | 44 | 7 | 6 | 4 | 105 |
| All | 130 | 88 | 190 | 14 | 21 | 7 | 320 |

[screen.py](screen.py) reads the HTML article after the judgment details heading. Headings and quotations within the reasons count. It normalises Unicode to NFKC, removes soft hyphens and folds whitespace. [paper.py](paper.py) also removes stand-alone page labels and joins certain hyphenated words split across physical lines. A match crossing a boundary belongs to its starting block or PDF page. Page numbering includes the cover. HTML offsets start at zero. Block, page and occurrence numbers start at one.

[masks.json.xz](masks.json.xz) holds 270 distinct reduced texts across both editions, including the three later judgments. [masks.py](masks.py) keeps the search vocabulary, replaces other words with `x`, maps apostrophes to hyphens and reduces other punctuation runs to a full stop. A search of these strings can recover the families and the order of the masked expressions, including an empty list. The original expression and location come from the separate search records.

[test_language.py](test_language.py) repeats the search on every reduced text using literal alternatives and character boundaries, independently of the production regular expression. For an inflection of *depart* it takes the last eligible *from* with up to three intervening words. The scanner consumes each match before continuing. Synthetic HTML and PDF page strings test boundaries, headings, split expressions and exclusions. Short stand-in strings isolate faults in the receipt tests. The full replay uses all the archived reduced texts.

## Read the classifications

[coding.tsv](coding.tsv) gives one main explanation per matching judgment. It also gives the occurrence numbers for representative passages in the 11 agreed direct cases and two disputed cases. The [second reader](second/method.md) recorded a paragraph for each match, with `h` marking the heading immediately before the numbered paragraph. [readers.py](readers.py) preserves the votes and adds five corrections to speaker or quotation notes. The two original records remain available for comparison.

The last correction arose on review of [*CCC*](https://supremecourt.uk/cases/judgments/uksc-2023-0111). The first reader selected occurrence 17 but did not give its paragraph, 150(i), in the accompanying note. The headings before paragraphs 1 and 152 record Lord Briggs’s agreement with the reasons of both Lord Reed and Lord Stephens. No selection or classification changed.

| Question across all three periods | Judgments |
| --- | ---: |
| Does an overrule form occur anywhere? | 26 |
| Do both readers count a direct rejection in any family in a judgment containing that form? | 8 |
| Does the overrule form itself support an agreed direct rejection? | 4 |
| Does any of the five families occur? | 67 |
| Do both readers count a direct rejection through any of the five families? | 11 |

The four cases separating eight from four are [2024] UKSC 1 and 39 and [2026] UKSC 3 and 6. The selected evidence in each belongs to another family. Counting the two disputed readings in *Cobalt Data Centre* and *Foodrise* would raise the direct totals from four to six and from eleven to thirteen.

The second reader also looked beyond the matched words in the 67 judgments and recorded 26 positive readings, two uncertain and 39 negative. A [separate follow-up](absence/README.md) on the other 63 judgments identified 16 candidates, ten uncertain readings and 37 where the reader found none. These targeted reviews answer a broader question. They cannot establish that every relevant passage has been found.

## What the tests can establish

[test_readings.py](test_readings.py) checks all selected occurrence numbers, families and paragraph references, disputed votes, literal frequencies, annual counts, recorded attributions and follow-up coverage. Its fixtures preserve the published readings. They are regression checks on those readings, with no independent legal assessment.

For example, the recorded matches at [*CCC*, paragraph 136, PDF page 38](https://supremecourt.uk/uploads/uksc_2023_0111_judgment_bcc0527041.pdf#page=38) include occurrence 12, *overrule*, and occurrence 13, *overruled*. Both share a family, page and paragraph. The first reader selected 13. Substituting 12 leaves every aggregate and both votes unchanged. The occurrence check detects the change. Other controls swap two classifications or contextual votes within 2025 while holding the annual totals fixed.

All changes in these tests happen in memory. A changed speaker can break a file digest. A heading selected as evidence, reversed paragraph numbers and a vote changed in just one disputed search can fail structural checks. The software cannot tell who actually said the words, whether other judges joined the reasons or how far a holding extends. The readings were made by AI systems without independent professional sign-off.

The archive contains no complete judgments. A digest identifies the bytes used at observation. The reduced texts alone cannot establish the fidelity of extraction, the correctness of every location or the completeness of the sitemap. The two formats may also share an error. For a substantive check, use the Court links and read the surrounding opinions.

## Optional checks with existing private copies

Where the original local capture folders and receipt logs are already available outside the repository, the following commands compare the extractions and regenerate the restricted texts in memory. The PDF extraction recorded here used `pypdfium2` 5.7.1 with PDFium 149.0.7802.0. These additional checks require the local source files and are separate from the offline replay above.

```sh
python3 -B research/judgments/screen.py /path/to/observed
python3 -B research/judgments/paper.py /path/to/editions
python3 -B research/judgments/masks.py /path/to/observed /path/to/editions
```
