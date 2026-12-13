# How to check the outward links

[Findings and pinpoints](README.md) · [Summary](summary.json) · [Every occurrence](survey.json.gz) · [Outward warnings](notes.json) · [Local range warnings](local.json)

This is a follow-up to the [whole-document comparison](../protocol.md). The initial [plan](protocol.md) records the already known “Part 3” example. The [subsection](follow-up.md), [number](wording.md), [direction](ranges.md) and [endpoint](endpoints.md) plans record successive extensions and what was known at each step. These screens were developed while reading this collection. There was no independent test set.

## Reproduce offline

Use Python 3.11 or newer, from the repository root. The scripts use only the standard library and the study’s local modules and captures. The first command includes the Finance Act comparison. The last command checks that example alone.

```sh
python3 -B -S research/annual/display/outward/check_outward.py
python3 -B -S -m unittest discover -s research/annual/display/outward -p 'test_*.py'
python3 -B -S research/annual/display/outward/film.py
```

Ordinary verification writes nothing. It checks the archived source digests, recomputes the counts and compares the complete decompressed survey byte for byte. The optional `--record` switch to `check_outward.py` rewrites only the summary and compressed survey. It cannot refresh evidence or change a reading. The printed page links in the warning notes are manual pinpoints. A [supplementary comparison of chapter references](chapter-readings.md) checks five archived PDF digests by default and offers optional text extraction on 13 pages. It has its own [plan](chapters.md) and [table](chapters.json). The standard-library verifier does not download or parse PDFs.

The compressed JSON contains a list of documents. Each has a `key`, HTML and XML digests (`page` and `xml`), anchor counts, outward `rows`, range `directions` and `endpoints`. In a row, `uri` comes from XML, `href` from HTML and `source` from the nearest enclosing numbered or otherwise addressable XML unit. The optional `id` is the XML mark’s own identifier. The optional `shown` records differences in clickable punctuation. Other optional fields hold the results of the applicable screens. An absent warning is not a certificate of correctness.

Join a warning by **document key, one-based index and original href**, checking the label and source provision. Outward indices count only outward text links in panel order. Local indices count the separate internal-link sequence. Neither counts images or unlinked markers. The notes keep the original address intact. Each `suggested` route is a separate editorial choice.

## Every anchor in the panel

[The original study](../../protocol.md) and [the extension](../../primary/protocol.md) give 73 texts of 68 enactments, including five parallel Welsh versions. Every whole-document panel appears once. The unit here is the XHTML `a` element under `#viewLegSnippet`. Navigation above or below the panel is out of scope. No base element changed how the relative addresses resolve.

| Anchor type | Count |
| --- | ---: |
| Identifier marker without an href | 3,614 |
| Empty href or bare # | 0 |
| Local fragment | 19,976 |
| Linked crest | 73 |
| Linked formula image | 6 |
| Other text link, called outward here | 6,040 |
| **Total** | **29,709** |

Fifty-three texts have outward links. “Outward” describes the address form. Thirty-four occurrences identify the same enactment by series, year and number, including 16 in each version of the fifth Senedd Act. The 6,040 occurrences include 3,189 in bodies, 2,845 in schedules and six in preliminaries.

There are 2,095 distinct literal hrefs and the same number after resolving them against the source URL without following redirects. Of the literal hrefs, 967 occur once and 1,128 recur. The most frequent occurs 120 times. There are 1,727 distinct XML labels after whitespace normalisation and 4,025 distinct label and href pairs, of which 782 recur.

## Match the words before comparing the addresses

[The panel check](outward.py) pairs all 2,839 CLML `Citation` and 3,201 `ExternalLink` elements in document order with the corresponding HTML kind and label. In addition to the label, it compares the entire surrounding XML text unit (5,803), heading containing other words (102), table cell (12) or whole table row (7) at the same position in the flattened panel. For 116 links occupying a complete heading, it checks the following provision number, any introductory sub-number and up to 40 non-space characters of the first text. Five clickable labels include extra quotation marks or punctuation, recorded individually. The alignment ignores whitespace and preserves case.

In 5,175 pairs the XML and HTML addresses are identical. For 865 citations an initial `http://www.legislation.gov.uk` in XML becomes an origin-relative path in HTML. All the structured citation classes, years and numbers agree with the corresponding path components, as do all 853 supplied `SectionRef` attributes. The link titles also agree for all external links. This checks the consistency of two representations from the same publisher. Any mistake already in both can pass.

| Classification | Counts |
| --- | --- |
| URL form | 5,174 absolute, 865 root-relative, 1 page-relative |
| Address family | 5,173 ordinary document paths, 840 publisher `/id/` identifiers, 25 `/european/` paths, 2 unclassified |
| Scope by path | 2,003 instrument, 214 contents, 3,812 provision, 2 fragment-bearing, 9 unclassified |

The grammar recognises series in this collection, including regnal citations, and is explicit about the forms of provision paths. The seven joined segments still disclose an instrument family. The empty segment and the prose address fail earlier. The two fragment-bearing addresses receive separate inspection. No family, class or path shape guarantees a working link.

## Read a number in context

[The wording checks](contexts.py) identify 1,965 complete labels naming a level and a single number or letter. The final path component of the same level matches 1,677 literally. In 238 the level is absent. Of 50 literal differences, nine use Roman numerals for an equivalent decimal number and 39 are bracketed letters with an earlier citation of the outer paragraph at that address. These cues account for the difference without validating the link. Two section differences remain, both in the Planning and Infrastructure Act. Separately, among the 22 paths continuing below a section, 21 final components match the printed final parenthesis. Three of those matches still returned 404.

We inspected the contexts of all 815 outward labels saying “subsection” or “subsections” with one number in brackets. Two occur in quotations. In 560 outside quotations, a subsection of the same number exists in the host. For 517 of those, the nearest earlier link labelled with a section number already points to exactly the same outward address. In 31 the earlier address differs and in 12 there is no such earlier link. An amendment often contains a local subsection with the same number.

We also read the printed words without using other link targets. In seven cases an immediate following “of section” qualification supplies a candidate. Otherwise we take the last section mention on the same line (190) or in earlier text (618) within the same host or quotation. An initial pass mishandled the space before a comma in a list. Preserving the original boundary changed the number agreeing from 747 to 748. The final pass has 66 different numbers and one address without a section path.

An exploratory variant prefers a section named at the start of an instruction or after a comma. It agrees with the path in 810 cases, disagrees in four film references and has no candidate for one. Agreement measures only the section number. Both the Renters’ Rights Act examples in sections 23 and 105 pass this comparison despite the problems described in the [readings](README.md).

## Read the range before following either end

[The range check](ranges.py) found 181 opening text units with the specified English range wording, one occurrence apiece. Of these, 24 name a section to be amended and a continuous run of later siblings. They cover 109 numbered units with no overlap. Ten directions have outward links within their scope. Of those 74 links, three occur in quotations. Of the other 71, 63 agree with the section named by the direction and eight point elsewhere. Removing the two Finance Act section 27 directions leaves 22 directions and 101 units. All 55 remaining short references agree at section level. The test was designed with the Finance Act example in view.

In 20 of the 24 instructions the endpoint links themselves identify the expected pair of siblings. One pair is plain text, one points outwards and two split between sections. Extending the endpoint comparison to all 181 units gives the following results.

| How the two numbers are marked | Pairs |
| --- | ---: |
| Both target numbered siblings in the host | 132 |
| Neither linked | 33 |
| Both point outwards | 7 |
| Both local, together in a different host | 6 |
| Both local, different hosts from each other | 2 |
| First plain, second local | 1 |

Five of the six pairs going together to another host expressly name it. One pair and the two splits account for the four local warnings. Across all 362 endpoints, 67 are plain, 14 outward and 281 local. Every local one has the expected label, href, a unique HTML marker and the right target number at the right level. No two endpoints share a single span and none has partial coverage. None of the 281 local occurrences overlaps the [54 earlier leads](../../results.json), comparing the document key and local index. All 281 are included in the 19,976 local occurrences already counted across 73 texts. These checks do not cover unmarked prose generally, ranges outside opening lines or the corresponding Welsh constructions.

## What the additional requests establish

[The evidence checks](outward_evidence.py) cover 74 targeted retrieval records made on 13 December 2026, including separate source views, alternative routes, earlier editions and error responses. There are 59 recorded 200s, 13 recorded 404s, one 500 and one 301 recorded without following it. Eight records include followed redirects. The 301 was separately followed to a page returning 200. Fragments were checked in the document, since the server receives the address before the hash.

Of the 13 responses at 404, eleven concern the published addresses flagged in the notes. The other two are the unsuccessful decimal Part 2 alternative and a search for section 37C in an earlier edition. The 500 concerns a published address. Recorded HTTP failures are observations at retrieval time. We made no general availability check of the 2,095 distinct addresses and did not test interactions in a browser.

The [initial example](evidence/manifest.json), [neighbouring provisions](checks/manifest.json), [observed errors](addresses/manifest.json), [alternative routes](alternates/manifest.json), [named sections](numbered/manifest.json), [film and games](film/manifest.json), [range endpoints](endpoints/manifest.json), [subsections](depth/manifest.json), [named path levels](names/manifest.json) and [remaining source views](remaining/manifest.json) each have a manifest. The verifier checks the receipts, redirects where followed, successful response bytes and selected markers and words. Seventeen distinct narrower HTML pages reproduce all 34 warnings in their corresponding numbered passages. For a local reference the separate page uses a provision path in place of the whole page’s fragment.
