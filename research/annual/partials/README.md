# Where the quotation starts

In [section 26(2)(e) of the Land Reform (Scotland) Act 2025](https://www.legislation.gov.uk/asp/2025/15/section/26/enacted#section-26-2-e), the amendment adds words about a landlord’s reasons for objecting to diversification. Look just after *insert*. The opening quotation mark, comma and word *and* occupy a paragraph of their own in the HTML. The [printed Act, page 72](https://www.legislation.gov.uk/asp/2025/15/pdfs/asp_20250015_en.pdf#page=78), puts them beside *insert*. The words survive in both versions.

The [XML](https://www.legislation.gov.uk/asp/2025/15/section/26/enacted/data.xml) gives this fragment a unique identifier, `p10012`. The difference lies in where the fragment sits. A `P2para` element encloses the first `Text`, leaving it one level deeper than in every other marked amendment in the 2025 collection.

## What the mark means

In these examples a block amendment quotes text to insert or substitute. Its opening words may complete the paragraph that introduces it. The [Crown Legislation Markup Language guide](https://legislation.github.io/clml-schema/userguide.html#:~:text=The%20use%20of%20the%20PartialRefs) illustrates this under *Use of computers*. The [schema](https://github.com/legislation/clml-schema/blob/d267926900f40843dd75e165f47e6172c55d0a40/schema/schemaLegislationAmendments.xsd#L64-L71) says `PartialRefs` marks partial paragraphs. When a referenced `Text` is the first child of the amendment, it should continue the preceding paragraph. The guide gives no rule here for a missing or repeated identifier.

The attribute accepts a list of XML names (`NCName`). Its declaration does not specify a lookup scope or require an `IDREF` check. [Text](https://github.com/legislation/clml-schema/blob/d267926900f40843dd75e165f47e6172c55d0a40/schemaModules/schemaBasicInline.xsd#L30-L40) uses [common attributes](https://github.com/legislation/clml-schema/blob/d267926900f40843dd75e165f47e6172c55d0a40/schema/schemaLegislationCommonAttributes.xsd#L32-L47) whose documentation describes an identifier as unique. We counted exact `id` matches both across the XML document and within the marked amendment, including descendants. These counts test two ways of looking up a name. They establish neither schema validity nor the success of a reader following a link. No `PartialRefs` occurrence enters the [InternalLink audit](../protocol.md).

## What a reader gets

We selected all four occurrences with zero or multiple document matches and the one with a nested first `Text`. We then added two ordinary comparisons from the [saved HTML pages](../rendered/manifest.json). **None of the seven opening fragments is a hyperlink.** This selection followed inspection of the XML. It cannot estimate a rate of display problems.

| As enacted | XML observation | Published HTML |
| --- | --- | --- |
| Land Reform, [s 8(2)(a)](https://www.legislation.gov.uk/asp/2025/15/section/8/enacted#section-8-2-a) and [s 9(2)](https://www.legislation.gov.uk/asp/2025/15/section/9/enacted#section-9-2) | Each uses `p10002` for its own comma. Each amendment contains one match. | Both commas follow *insert* within the instruction paragraph. |
| Mental Health Act 2025, [s 50(5)](https://www.legislation.gov.uk/ukpga/2025/33/section/50/enacted#section-50-5), inserted Schedule A2, [para 2(5)](https://www.legislation.gov.uk/ukpga/2025/33/section/50/enacted#p06226) and [para 3(4)(a)](https://www.legislation.gov.uk/ukpga/2025/33/section/50/enacted#p06337) | Neither `p10007` has a match. The two opening elements carry `p10007n1` and `p10007n2`. | Both occurrences of *warranted—* continue the preceding paragraph. |
| Land Reform, [s 26(2)(e)](https://www.legislation.gov.uk/asp/2025/15/section/26/enacted#section-26-2-e) | One match inside `P2para`. | The instruction, the fragment and the continuation occupy three paragraphs. |
| [Social Security (Amendment) (Scotland) Act 2025, s 8(2)(b)](https://www.legislation.gov.uk/asp/2025/2/section/8/enacted#section-8-2-b) and [Finance Act 2025, s 27(1)(c)](https://www.legislation.gov.uk/ukpga/2025/8/section/27/enacted#section-27-1-c) | `p10001` occurs once as an identifier in each Act. | The word *or* and a semicolon respectively continue the instruction. |

A paragraph can wrap. The [Scottish PDF, page 37](https://www.legislation.gov.uk/asp/2025/15/pdfs/asp_20250015_en.pdf#page=43), keeps both commas on the instruction line. The [Mental Health PDF, pages 63–64](https://www.legislation.gov.uk/ukpga/2025/33/pdfs/ukpga_20250033_en.pdf#page=69), puts both openings on a later line. As a separate transcription check, *paragaph* in Schedule A2 paragraph 2(2) appears that way in the XML, HTML and [printed page 62](https://www.legislation.gov.uk/ukpga/2025/33/pdfs/ukpga_20250033_en.pdf#page=68). These comparisons cannot date a correction or establish legal effect.

## How the publisher’s code bears on this

The [published frontend](https://github.com/legislation/website-frontend) describes the site on 22 April 2022. Its [primary legislation template](https://github.com/legislation/website-frontend/blob/3817e812eb8d2e9c308af5ea60a4ab8bc8515fd3/apps/opsi/xsl/legislation/html/legislation-primary.xsl#L404-L412) looks for a non-empty mark and the first child of the immediately following amendment. It takes that child’s content by position. The [consolidation template](https://github.com/legislation/website-frontend/blob/3817e812eb8d2e9c308af5ea60a4ab8bc8515fd3/apps/opsi/xsl/legislation/html/legislation_xhtml_consolidation.xslt#L1732-L1739) also accepts primary legislation independently of the mark and [places the opening in a span](https://github.com/legislation/website-frontend/blob/3817e812eb8d2e9c308af5ea60a4ab8bc8515fd3/apps/opsi/xsl/legislation/html/legislation_xhtml_consolidation.xslt#L2013-L2019). Both paths test for a direct `Text` child. They are consistent with these pages. We cannot identify the deployed code from the output.

## Counting the material

The [original archive](../evidence/manifest.json) contributes 67 as-enacted texts, including both languages of five Senedd Acts. We excluded the 2010 control and included [two UK Local Acts and four Church Measures](../primary/evidence/manifest.json). In the bodies and schedules of 73 texts we found 3,109 `BlockAmendment` elements. **208 carry a mark, across 31 texts.** Each contains one name. There are 116 marks in UK Public General Acts, 52 in Scottish Acts and 20 in each Senedd language. The remaining series have none.

| Matches in document | Matches in amendment | First child is `Text` | Occurrences |
| --- | --- | --- | --- |
| 1 | 1 | Yes | 203 |
| 1 | 1 | No | 1 |
| 2 | 1 | Yes | 2 |
| 0 | 0 | Yes | 2 |

All 208 immediately follow a `Text` sibling. No unmarked amendment in this collection starts with a `Text` child. The [individual readings](results.json) give the block’s position within its text, counting from one, the closest enclosing identifier, the mark, both counts and the first `Text` identifier.

## Replay offline

Run from the repository root with Python 3.11 or later. The first two commands need only the standard library. The [check](check.py) verifies manifest hashes, addresses, dates, HTTP status and decompressed bytes. It compares each of the four separately captured XML sections with its whole Act, folding whitespace and preserving structure, attributes and words. It checks all seven openings against the saved HTML. The default run checks PDF identity and compares the saved readings. Add `--pdf` to measure the print evidence again.

```sh
python3 -B -S research/annual/partials/check.py
python3 -B -S -m unittest discover -s research/annual/partials -p 'test_*.py'
python3 -B research/annual/partials/check.py --pdf
node research/annual/partials/layout.cjs chrome firefox webkit
```

We used pypdf 6.16.1 and pypdfium2 5.7.1. Both must find the words on the given file page, counting covers. PDFium also checks the positions of the last character of the instruction, the opening quotation mark and the end of the fragment. Only `--pdf --write` replaces [the readings](results.json).

The [layout experiment](layout.cjs) uses the [project’s Playwright dependency](../../../tests/package.json), installed Chrome and Playwright’s Firefox and WebKit. It isolates the legislation extract and the [four archived stylesheets](styles/manifest.json) in page order, omitting the Scottish sheet for Westminster. It removes link destinations, disables page JavaScript and blocks network access. It measures the final letter of the instruction and the opening quotation mark at 390, 820 and 1,280 CSS pixels. These extracts omit the surrounding website. Fonts and viewport can affect wrapping.

In [all nine combinations](layout.json) only section 26 placed the quotation mark below its instruction. In a synthetic comparison (`syntheticJoin`) we moved the fragment into the same kind of span as in section 8, preserving all non-space characters. It then sat beside *insert* in all nine. The browsers reported zero page requests.

## Sources and reuse

The [section and print receipts](evidence/manifest.json) and [stylesheet receipts](styles/manifest.json) record the URLs and times of capture on 13 December 2026. The stylesheets retain the publisher’s Crown copyright and licence notices. Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). This independent, AI-assisted research carries no official endorsement.
