# Do the offline readings preserve the archived text?

This independent static comparison covers 73 as-enacted readings of 68 UK primary enactments from 2025, including both languages of five Senedd Acts. It uses the [capture inventory](../assets.py) and [printed-number locations](../localise/README.md). It does not import the site generator, fetch links or execute scripts.

All 73 [recorded readings](results.json) passed. The comparison found no difference in non-whitespace characters or the positions of whitespace runs. All 19,976 internal links resolved to one identifier each in the corresponding reading. All 6,040 outward links in 53 readings had a source identifier, with warnings on 30 occurrences.

## Reproduce the comparison

Run these commands from the repository root with Python 3.10 or later. Only the standard library is needed.

```sh
python3 -B -m unittest discover -s research/annual/display/fidelity -v
python3 -B research/annual/display/fidelity/fidelity.py
```

The second command compares all 73 pages under `site/`. A missing page, an unexpected `act-*.html` page or a failed comparison stops the audit with a non-zero exit status. Use `--site DIRECTORY` to check another build. Use `--sources-only` to inventory the captures without testing a build. After a successful comparison, `--write` saves `results.json` here with counts and SHA-256 digests of each source and complete reading. Use `--check` to rerun the comparison and check that report too. Changes to surrounding navigation can alter the whole-page digest.

## What is compared

The archive supplies these counts. An identifier is counted separately in each document and language.

| Archived material | Count |
| --- | ---: |
| Non-whitespace Unicode characters | 6,557,667 |
| Tables | 315 |
| Rows | 2,664 |
| Heading cells | 2,045 |
| Data cells | 5,646 |
| Internal links | 19,976 |
| Distinct internal targets | 9,160 |
| Targets recovered on printed numbers | 515 |
| Links to those recovered targets | 2,040 |
| Targets with repeated identifiers | 293 |
| Links to those repeated targets | 751 |
| Outward links | 6,040 |
| Formula images with preview links | 6 |

**Text and layout.** Parse the archived XHTML with ElementTree and read the generated HTML with HTMLParser. Compare the contents of `#viewLegSnippet` after excluding the crest, scripts and navigation with the contents of `#statute`. Match every non-whitespace character in order, including case, accents, quotation marks and punctuation. Compare the positions of spaces across inline markup, treating a run of whitespace as one space. Allow changes at shared block boundaries and additional spaces beside printed labels. Check the reading language, paragraph and heading boundaries, numbered labels, titles, list items, emphasis, subscripts and superscripts. The year and chapter may be a paragraph. Heading ranks, transparent wrappers and column widths may change.

**Tables.** Check the order, nesting and text extents of tables, column groups, columns, row groups, rows, heading cells and data cells. Preserve empty cells, row and column spans and existing header scope. In the two Supply Acts (chapters 6 and 19) the reading copies mark 572 estimate labels as row headings across 114 tables. The audit derives each expected association from the archived grid. An amount refers to its column, currency, department and row label. A full-width note refers to the department alone. The counts above describe the archive before those additions. The [separate browser check](contrast/README.md) tests the associations and records limitations on what a reader might hear.

**Addresses.** Compare the ordered link destinations and the start and end positions of the linked characters. Require each internal source to carry the corresponding `ref-N` and every target to occur once inside the reading. Check identifiers for collisions across the entire generated page. The archived panels have 58,066 distinct non-empty identifiers after excluding the panel itself, with 1,689 additional occurrences. Keep the first occurrence, even when two nested labels enclose the same number. Check the 515 new targets against the archived CSS selectors, printed number strings and pointer counts. This reuses the [localisation study](../localise/results.json) without assuming that a number alone identifies a provision.

**Notices.** Derive the warning on each link from its archived destination count. Of 751 links to repeated identifiers, 717 lead to nested markers around one number and 34 lead to identifiers that recur at separate positions. Check those position counts, the labels of restored numbers and the presence of the explanatory text referenced by `aria-describedby`. Check that any declared origin identifier also exists inside the reading.

**Outward links.** Each reading numbers the non-image links whose addresses do not start with a local fragment, including links back to the same Act. Require `out-N` on the Nth such link. Match the [outward survey](../outward/survey.json.gz) by edition digest, position, linked words, destination and source provision. Use the survey’s displayed wording where the clickable text includes additional punctuation. Check the source label against the provision URL, including the language of Welsh editions.

Resolve addresses against the full archived page URL and require absolute HTTPS links. In the Universal Credit Act 2025, the link printed as “Part 3” uses a title with spaces as its relative address. A literal space and `%20` count as equivalent there. Two links in 2025 c. 26 contain fragments on other pages. The comparison preserves these addresses without establishing whether the external pages work.

**Formulae.** Compare each preview and image to the [capture manifest](../formulae/manifest.json). Require the same local file for both, the original address on the preview, the archived image digest and the description checked against the corresponding GIF. A file substitution, changed alternative text or remote image fails the comparison.

**Outward notes.** Match the [30 warnings](../outward/notes.json) to the survey and require the exact page, position, label, original address, note text, alternative, study and return address. The alternatives are outside the text. Require the archived title and reject warning or study attributes on the other 6,010 links. In the Finance Act, for example, outward links 53 and 63 both say “subsection (2)” and share a destination. Only 53 carries a warning.

## Limits and controls

The synthetic tests include swapped destinations with unchanged counts, moved clickable text, lost spacing, altered amounts, dropped Welsh diacritics, a misplaced recovered number, later copies of repeated identifiers, changed table geometry and substituted image bytes. They also challenge hidden content and collisions with identifiers outside the reading.

The checks cover the saved markup and resources. They do not assess legal effect, currency, intended meaning, computed styles, browser error recovery, actual clicks, keyboard focus or screen-reader output.
