# Are the destinations missing from the text?

**All 515 printed destinations were located.** In 26 of the 73 frozen 2025 as-enacted pages, 2,040 same-page links point to fragments with neither an exact HTML ID nor a matching legacy named anchor. Each distinct document and reference pair corresponds to one CLML `P1` in a titled group inside a main-context amendment. Each has a distinct number span, matching title and matching provision wording in the archived HTML. The observed loss is the fragment address. This test establishes no omission of the provision’s words.

The [protocol](protocol.md) preceded case inspection. This is an independent extraction from shared official captures. Its two representations are related publication outputs. Agreement cannot establish legal validity, the intended referent, successful navigation, visibility on screen or what readers experience.

## Matching and limits

Use `Ref` only to join the pointer to XML. Read the printed label and any prescribed punctuation from `Pnumber`. Require an amendment heading with the same label and group title between the same nearest preceding and following public numbered markers (`P1` to `P7` outside amendments). The instruction immediately before the quotation must agree too. For 39 targets at least one neighbouring HTML ID occurs twice, always on a wrapper and its child showing the same number. Separated copies fail the test.

Read the body to the next heading (333) or the outer closing quotation mark (182), retaining subordinate headings and nested quotations. Compare the entire case-sensitive sequence of words and punctuation after rendering subordinate labels, ordered lists and quotation marks from XML. Layout whitespace and spacing around punctuation are disregarded. The 194,269 tokens include three object markers for equations. For [2025 c. 26](https://www.legislation.gov.uk/ukpga/2025/26/enacted) (`p00741`, `p03917`) and [2025 c. 36](https://www.legislation.gov.uk/ukpga/2025/36/enacted) (`p00838`), the HTML image path agrees with the XML graphic alternative. The image bytes and mathematical content were not checked. This is a comparison of text and resource references, without a claim of typographic fidelity.

## Where shortcuts fail

- Of 515 targets, 32 have multiple same-number P1 headings on the page, 27 even among amended headings. [2025 c. 34](https://www.legislation.gov.uk/ukpga/2025/34/enacted) has three quoted 4As. For `p07741`, the one titled “Supplementary provision” sits between `section-57-3` and `section-57-4`.
- Titles repeat for 111 targets. In [2025 c. 32](https://www.legislation.gov.uk/ukpga/2025/32/enacted), both public and quoted section 2 read “Seizure and detention of dogs”. The quoted `p00166` follows the substitution instruction between `section-2-1` and `section-2-2`.
- The printed span contains an opening quotation mark in 146 cases. Five numbers have a prescribed full stop, including [2025 asp 9](https://www.legislation.gov.uk/asp/2025/9/enacted) `p01647` (“76A.”). Three spans use `LegP1NoC3Amend`, the other 512 use `LegP1NoC1Amend`.

## Offline replay

Run from this directory with the archived inputs in their repository locations. The first three checks use the standard library.

```sh
python3 -B recover.py --check
python3 -B test_recover.py
python3 -B challenge.py
python3 -B check_css.py
```

[Results](results.json) include source URLs and hashes. Each row has a unique `(key, ref)`. `number_css` identifies the numbered span in that capture. `class_ordinal` counts all spans of `number_class` across the page from one. `body_sha256` hashes the UTF-8 tokens joined with a single newline between tokens. `high` means a single witness passed every check. It is not a probability. Run `recover.py` without `--check` to regenerate.

All 24 synthetic checks passed. In-memory challenges recovered the same 515 spans after renaming references and stripping HTML title attributes. Separately, all 515 altered bodies and all 515 altered numbers were left open. The optional final check also confirmed all 515 selectors, ordinals, labels and adjacent titles with Beautiful Soup 4.14.3, lxml 6.1.0 and Soup Sieve 2.8.3. No browser or network access was used.
