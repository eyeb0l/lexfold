# Do the two editions say the same thing?

Both readers chose **[2024] UKSC 3 [98]** as their focal paragraph. Both editions say there that the court must decide the application afresh. The HTML reader also cited [110]. In that paragraph the [Court’s HTML](https://supremecourt.uk/cases/judgments/uksc-2021-0130) refers to the 1984 Act and [PDF page 35](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=35) to the 1994 Act. The first 305 letters and digits of [110] match, counting the paragraph number. The [earlier check](../locations/README.md) stopped after 192 characters of the opening plus preceding context.

This was a known discrepancy from the [comparison reading](../objections/comparison/method.md). It prompted this exploratory check on 13 December 2026. The [original plan](../protocol.md) concerned the treatment of precedent. It made no prediction about edition differences. The two sets of readings made 1,593 paragraph references across 130 judgments. I kept their 1,085 distinct selections fixed and separately checked the other 15,587 numbered passages. The PDFs run to 5,392 physical pages. I compared each span from its paragraph number to the next main number, including any intervening heading or appendix.

## What follows for the readings?

Paragraph 2 names the Matrimonial and Family Proceedings Act 1984 in both editions. Paragraph 109 separates two questions. At [110] Lord Briggs agrees on the threshold for granting leave. At [111] he opposes the change in the procedure for setting aside leave. The 1984/1994 difference recurs at [120], a paragraph neither reader selected. The year matters for finding the provision. I find no reason here to alter either reader’s assessment of the majority’s procedural conclusion. Compare PDF pages [3](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=3), [32](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=32), [35](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=35) and [39](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=39).

**All 170 distinct focal paragraphs** have the same letters and digits across editions on the test below. Among the 1,085 selected passages, only [110] has a changed letter or digit in the body after identifying list labels, two instructions on mobile viewing and a following heading. Word breaks require a separate check. Agreement on the text leaves the two readers free to disagree about the point or its force.

| Which reader selected the passage? | Distinct passages | Same letters and digits | List labels alone | Other differences | Of these, body wording or reference |
| --- | ---: | ---: | ---: | ---: | ---: |
| Both | 508 | 504 | 2 | 2 | 0 |
| Paper alone | 268 | 266 | 2 | 0 | 0 |
| Web alone | 309 | 305 | 2 | 2 | 1 |
| Either or both | 1,085 | 1,075 | 6 | 4 | 1 |
| Neither | 15,587 | 15,473 | 81 | 33 | 22 |

The [earlier search across five families of expressions](../../README.md) yielded 320 occurrences. Their HTML starts fall in 271 of the spans used here. The corresponding PDF pages all fall within those spans. Of the 320 starts, 319 are in matching spans. One falls in a list in [2025] UKSC 32 [49] on [PDF page 13](https://supremecourt.uk/uploads/uksc_2024_0081_judgment_e0926fe53f.pdf#page=13). None falls in a span with a change to the body wording or a reference. Of the 271 spans, 49 were selected by at least one reader. They contain 58 starts. This counts where a match begins, including in intervening headings. It gives no measure of how many matches the readers actually consulted.

## What the wider check found

| Period | Decisions | Numbered spans | Same letters and digits | List labels alone | Other differences | Of these, body wording or reference |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2024 | 43 | 5,616 | 5,595 | 5 | 16 | 11 |
| 2025 | 49 | 6,123 | 6,044 | 71 | 8 | 5 |
| 2026 to 1 December | 38 | 4,933 | 4,909 | 11 | 13 | 7 |
| All | 130 | 16,672 | 16,548 | 87 | 37 | 23 |

The [case notes and page links](differences.md) account for all 37 differences remaining after the list check. In 13 judgments, 15 spans have different wording or spelling in the reasons or a quotation and eight have a different reference. The rest concern two headings, three table sequences, three mobile instructions, two annexes, three spans affected by two footnotes and one explanation of marked deletions. Including the deletion explanation would give 24 spans in 14 judgments. Including the footnote spans too would give 27 in 15. The main count includes small slips and professional titles. It measures neither gravity nor the number of incorrect statements.

Three examples show what the selected passages alone would miss.

* In [2025] UKSC 8 [23] the HTML repeats a **32-word condition** in a quotation of article 5(3) of the Rehabilitation of Offenders (Northern Ireland) Order 1978. The [PDF on page 11](https://supremecourt.uk/uploads/uksc_2023_0088_judgment_updated_562562ec3b.pdf#page=11) gives the condition in article 5(2) alone.
* In [2025] UKSC 33 [71] the name of the cited decision is stable. The HTML says the Privy Council applied the law of **Hong Kong** and the PDF says **New Zealand**. See [PDF page 25](https://supremecourt.uk/uploads/uksc_2024_0157_0158_0159_judgment_updated_3rd_Sept_4a120f2cfa.pdf#page=25).
* In [2026] UKSC 13 four references to the legitimation exception differ by one. The HTML sends a reader to [116] on the 1950 Act. The PDF sends a reader to [117] where the judgment explains the exception introduced in 1958. Compare pages [37](https://supremecourt.uk/uploads/uksc_2025_0039_judgment_47d06d9e8a.pdf#page=37) and [38](https://supremecourt.uk/uploads/uksc_2025_0039_judgment_47d06d9e8a.pdf#page=38). A qualification at [35] also differs.

I used the two local captures alone. This cannot establish which version the Court intended, which changed first or whether either is accurate about an earlier authority. For a legal conclusion the reader would still need to check the legislation or earlier judgment itself.

### Could a search just for years have found the problem?

After seeing the Act-year discrepancy I compared the ordered runs of exactly four digits from 1000 to 2099 with no adjacent digit, before removing punctuation or joining words. HTML and PDFium each give **18,900 runs in 7,424 spans**. Only [2024] UKSC 3 [110] and [120] differ in value or order. The second PDF reader, pypdf, gives 18,889 runs. At 11 further positions it splits the digits. I checked the printed numbers on the rendered pages. All 11 support the intact reading. These strings can include clock times, report pages, sums and other numbers. The test catches the year discrepancy and misses the different jurisdictions, the changed article reference and all four paragraph cross-references.

## How a passage was compared

1. Recheck the six sets of sealed readings, the matching docket and both original file digests for each judgment. Rebuild the earlier [three-way location check](../locations/README.md). Keep one HTML file per citation, the one paired with that PDF. The same judgment can have other web copies.
2. In the [HTML blocks](../../screen.py), find the longest consecutive sequence of ordinary paragraphs starting at 1. Allow a missing space after the marker. Compare the earliest and latest sequences of that length. There are four different choices. The later starts give the main paragraphs in each case. The alternatives are the appendix item in [2024] UKSC 36 [476], a heading in [2025] UKSC 15 [1] and quoted provisions in [2026] UKSC 16 [4–5].
3. In each PDF extraction, remove standalone folios and look for each number at the start of a line. The longest consecutive sequence from 1 independently reaches the same last number as the HTML in all 130 judgments. Match up to the first 40 alphanumeric characters of the HTML block, including the number. At [2024] UKSC 3 [120], 10 [21] and 36 [378] the opening changes. There the number must occur at just one candidate start and at least 32 final characters must agree. All starts must advance. Before [1] the opinion heading and any introduction must agree ignoring case. Only [2025] UKSC 43 has a case difference there. Front matter and contents lists fall outside this test.
4. Compare from each marker up to the next, or to the end of the extract. This includes continuation blocks, quotations, page turns, intervening headings and annex material. A difference after a paragraph need not belong to it. Use Unicode NFKC and retain letters and numbers, preserving case. PDFium and pypdf must agree on the resulting string and on the first and last physical pages of every span. The main comparison retains all digits. For spans that differ, try inserting short labels immediately before HTML list items. All 385 such insertions restore their complete spans exactly, including the text of every item.
5. Inspect the remaining differences against the HTML and the rendered PDF. A difference of one digit, an omitted clause and a column continuation each produce one flagged span. A footnote marker and its text can affect different spans.

### Where words run together

The more strictly we compare word breaks, the more sensitive the result becomes to the PDF extractor. Each column adds a condition to the previous one. The first two rows overlap.

| Passages | Total | Same letters and digits | Also pass every break on which PDF readers agree | Same complete word sequence in all three extracts |
| --- | ---: | ---: | ---: | ---: |
| Distinct focal choices | 170 | 170 | 169 | 152 |
| All selections | 1,085 | 1,075 | 1,065 | 953 |
| Full set | 16,672 | 16,548 | 16,421 | 14,735 |

Here a word is a maximal run of letters or digits after NFKC. The strict test uses the original spans with no adjustment for list labels. It compares all three ordered word sequences directly in the source replay. A failed comparison can arise from a single extra space introduced during extraction.

A separate check asks whether adjacent letters or digits have a separator between them. It tests the common prefix and suffix of differing spans and the whole of matching spans. In lists it restores the observed labels and omits their artificial edges. In 133 spans, both PDF readers agree on a boundary absent in HTML or the converse, at 173 positions altogether. In 12 selected spans there are 16 such positions, including three in table headings and three in following section headings. Only one concerns a focal span. At [2024] UKSC 16 [113] the HTML joins a report page number to the word *per*. See [PDF page 43](https://supremecourt.uk/uploads/uksc_2022_0162_judgment_c101fea5e4.pdf#page=43).

At another 2,167 positions the two PDF extractions disagree. Of the 167 such positions in selected spans, 166 are breaks found only by pypdf and one is a join found only by PDFium. I inspected rendered strips for all 183 selected positions. The [notes](differences.md) give examples. A visual gap can reflect spacing, superscript type or columns. Neither extractor supplies a universal definition of a word.

A narrower check compares punctuation in gaps bounded by digits where both PDF extractions agree, ignoring whitespace around punctuation and unifying dash styles. Of 18,646 such gaps, two differ. One belongs to the changed article reference at [2024] UKSC 3 [101]. The other is a full stop between table entries in the annex to [2026] UKSC 16. Punctuation elsewhere, formatting, images, omitted text common to both extracts and differences confined to other copies can escape these checks.

## Reproduction

From the repository root, Python 3.11 or later and the standard library suffice for the published check.

```sh
python3 -B research/judgments/whole/editions/verify_editions.py
python3 -B -m unittest discover -s research/judgments/whole/editions -p 'test*.py'
```

The [verifier](verify_editions.py) checks the earlier receipts, selections, locations and the fixed SHA-256 of the uncompressed [observations](observations.json.xz). It rebuilds the [results](results.json) including the joins, counts and exception list. In each record, `passages` is indexed by paragraph number starting at 1. A row holds HTML block, first and last physical PDF page, character count and SHA-256 of the UTF-8 alphanumeric span. If the PDF differs its count and digest follow. The common prefix and suffix lengths are `edges`. In the results, `lengths` measures what remains between them in HTML then PDF. These lengths include any matching material inside a run of changes. `boundaries` records paragraph, block, page, alphanumeric offset and the edition with a separator. `engine_splits` records the odd extractor and its action relative to HTML and the other extractor. Offsets count characters before the break, including restored labels. In `figures`, a number and count record a span with identical four-digit sequences. For a disagreement the number precedes three counts in HTML, PDFium and pypdf order and the name of the differing stream. The projection contains no full reasons.

Only the [source replay](source.py) checks the actual characters, positions and list restorations again. The recorded run used Python 3.14.4, pypdfium2 5.7.1 and pypdf 6.16.1. Set `COURT` to a private local directory containing `observed/` and `editions/` with the files named by the six manifests. The commands below use a new temporary directory for the outputs.

```sh
D=research/judgments/whole/editions
OUT=$(mktemp -d)
python3 -B "$D/verify_editions.py" --originals "$COURT"
python3 -B "$D/verify_editions.py" --originals "$COURT" --emit observations > "$OUT/observations.json.xz"
python3 -B "$D/verify_editions.py" --emit results > "$OUT/results.json"
cmp "$D/observations.json.xz" "$OUT/observations.json.xz"
cmp "$D/results.json" "$OUT/results.json"
```

The verifier checks the uncompressed data even where a different compression library changes the container bytes. The source replay also tests the descriptions of the year, the 32 repeated words, the jurisdiction and the four cross-references against the complete changed spans. The visual checks and the interpretation of discrepancies are AI editorial work. They cannot be reconstructed from hashes alone. Source credit and scope follow the [original study](../../README.md).
