# Where do the fragment links land?

An independent count of the saved whole-document pages, 13 December 2026. This is the [destination check](../protocol.md) for 73 texts of 68 enactments. It uses the requested as-enacted editions, including both languages of five Senedd Acts.

For every text, every internal destination in the body or schedules of the XML occurs **exactly as often** in the HTML links inside the legislation panel. The reverse count also agrees. Yet **2,040 of 19,976 pointers** have no element with the requested identifier on the page. In these cases the link itself is present. The gap is at the other end.

## The denominator matters

An identifier counts once per text, even if the same string occurs in another Act or language. Each pointer to it counts separately. All 9,160 targeted identifiers occur once each as XML `id` values. The HTML counts below search the entire page.

| HTML elements with that `id` | Distinct targets | Pointers | From a quotation in XML | From outside one |
| --- | ---: | ---: | ---: | ---: |
| None | 515 | 2,040 | 1,748 | 292 |
| One | 8,352 | 17,185 | 6,892 | 10,293 |
| Two nested spans around one number | 290 | 717 | 20 | 697 |
| Separate markers at several headings | 3 | 34 | 0 | 34 |
| **Total** | **9,160** | **19,976** | **8,660** | **11,316** |

A quotation here means an XML `BlockAmendment` or `BlockExtract`. There are 3,109 of the former and none of the latter. The last two columns classify the **source** in XML. They do not depend on guessing the boundaries of quotations in HTML. Missing targets affect 26 texts and repeated targets affect 20. Fourteen texts have both, so 32 have either.

The original 67 texts contribute 19,542 pointers to 8,961 identifiers. The six additional texts contribute 434 pointers to 199 identifiers, each with one HTML match. Twenty-three texts have no marks on either side, including all 10 Senedd texts and the six Northern Ireland Assembly Acts. A zero here says nothing about unmarked references. For instance, the five Welsh-language panels contain 284 citation links to other locations. The page interface declares English even there. The Welsh path, introduction link, XML language and HTML `DC.language` identify the text.

## Which identifiers disappear?

The pattern becomes clearer by looking at the **target**. Every missing identifier belongs to a first-level numbered provision (`P1`) nested in an amendment. The nearest amendment's `Context` distinguishes the two outcomes even when we include *every* such provision with an XML `id`, including one to which no pointer leads.

| Where the host places the amendment | XML `Context` | P1s with an id | Of those, targeted | Pointers | HTML matches per id |
| --- | --- | ---: | ---: | ---: | ---: |
| Body | main | 434 | 433 | 1,708 | 0 |
| Schedules | main | 82 | 82 | 332 | 0 |
| Body | schedule | 56 | 56 | 134 | 1 |
| Schedules | schedule | 145 | 145 | 578 | 1 |

All 717 identifiers in this table have the form `p` followed by digits. The 1,111 further quoted P1s without XML identifiers cannot enter this comparison. The single untargeted exception in the first row is `p04136` (41T) in the [Finance Act](../../blocks/limits/evidence/ukpga-2025-8-enacted.html.gz). That same Act supplies a counterexample to a wider claim about quotations. The provision numbered 1 at `p04479` is quoted within the body, has `Context="schedule"` and keeps its identifier on a number span. The pattern describes these captures. It does not identify the transformation responsible.

### Are the headings still there?

A separate, exploratory control checks only the 516 missing identifiers, including the untargeted one. It compares the parent group's title and the provision number with HTML heading spans on that page. It collapses whitespace and removes one opening quotation mark from the displayed number. This gives 510 single matches, five misses and one double match.

* The five numbers with a trailing full stop are 27A, 40A, 28A and 41A in the [Universal Credit Act](../../blocks/whole/ukpga-2025-22-enacted.html.gz) and 76A in the [Care Reform (Scotland) Act](../evidence/asp-2025-9-enacted.html.gz).
* The [Dogs (Protection of Livestock) (Amendment) Act](../evidence/ukpga-2025-32-enacted.html.gz) has two headings numbered 2 and titled “Seizure and detention of dogs”. One belongs to the host section with `#section-2`. The quoted replacement lacks the requested `#p00166`. A search by title and number alone could select the host.

Allowing one terminal full stop on the number and requiring an amendment number span (class containing `Amend`) gives one distinct candidate heading per missing identifier. None has an `id` or `name` on the heading or a descendant, or an immediately preceding anchor element. This narrower rule followed inspection of the misses. It does not certify the full target text or supply a working fragment.

### When an id repeats

[Paragraph 8 of the Schedule to the Commonwealth Parliamentary Association and International Committee of the Red Cross (Status) Act](../evidence/ukpga-2025-2-enacted.html.gz) illustrates the common case. One span wraps another. Both have `id="schedule-paragraph-8"` and enclose the same single 8. All 290 targeted pairs pass this nesting and number check. Two elements need not mean two places in the text.

Only three targeted identifiers recur at separate headings. Each appears before the section heading and again at subsection-group headings. [Football Governance Act](../evidence/ukpga-2025-21-enacted.html.gz) sections 66 and 78 have four and six markers respectively, attracting nine and four pointers. Section 89 has four markers but no pointers. [Animal Welfare (Import of Dogs, Cats and Ferrets) Act](../evidence/ukpga-2025-30-enacted.html.gz) section 1 has five markers and 21 pointers. [The recorded headings](summary.json) preserve their order.

## What was counted

* The script reads the two annual membership lists for text keys only, checks each successful capture's uncompressed SHA-256 against its manifest, and verifies the edition paths. Six pages come from `blocks/whole`, ten from `blocks/limits/evidence` and 56 from `display/evidence`. The [HTTP 502](../evidence/manifest.json) on `ukpga/2025/6/enacted` remains recorded alongside the [successful retry](../retry/manifest.json).
* Two standard-library parsers agree on the ordered stream of identifiers and anchor attributes in all 73 archived XHTML pages. Of 34,178 anchor elements, 20,691 have a non-empty fragment-only `href`. The unique `#viewLegSnippet` panel contains 19,976. The other 715, including navigation and help, each have one matching element and none targets a counted XML identifier. A further 386 links outside the panel have just `#`. There are 3,614 anchors without `href` in the panel. No anchor has an empty-string `href`.
* The remaining 9,487 links have other addresses. Of these, 3,368 are outside the panel. Inside it are 73 crest links, six image previews, 2,839 citations and 3,201 other links. Counts for the last two groups agree per text with XML `Citation` and `ExternalLink` totals. Two addresses include a hash after another Act's URL. Neither is a local fragment. No external address was followed.
* No XML `InternalLink` falls outside the selected body and schedules. There are no CLML footnotes, footnote references, commentaries or commentary references. The 50 XML `Note` elements are metadata. No local fragment in the panel occurs in preliminary material, a note or annotation class, or a table footer.
* No named anchors provide a fallback. No missing identifier has even a candidate HTML `id` differing only by case or punctuation, or containing its complete digit string. No matched target is outside the panel or under an explicit hidden attribute, `aria-hidden="true"`, inline `display:none` or inline `visibility:hidden`. Four empty `id` values in the Data (Use and Access) Act cannot satisfy a non-empty fragment.

**Limit.** Equal counts for each destination would survive a swap of two links between different passages. The tests demonstrate that blind spot. This inventory does not align source words, execute scripts, apply stylesheets, simulate a click or assess what the legislation means.

## Recount offline

From the repository root, with Python 3.10 or later and the retained captures, run

```sh
python3 -B research/annual/display/inventory/inventory.py
python3 -B -m unittest discover -s research/annual/display/inventory -v
```

The first command recomputes all three outputs and checks their contents. Add `--write` to regenerate them. The tests include changed destinations, a balanced swap, altered and hidden identifiers, a named fallback, nested and separated duplicates, the heading control and the two languages.

* [Pages](pages.tsv) gives the 73 text-level counts and source directories. [Summary](summary.json) gives overlapping breakdowns by series and cohort. `asc` here means the five English Senedd texts and `Welsh` the paired five. Unobserved count categories may be absent.
* [Destinations](destinations.tsv.gz) contains 13,480 rows keyed by text and literal identifier. Filter to `xml > 0` for the 9,160 targeted identifiers. The other rows cover 715 surrounding-page fragments and 3,605 further labelled P1s. `xml`, `snippet` and `surround` are pointer counts. `html_ids` counts elements. `from_*` describes the XML source, while `area`, `context`, `parent` and `number` describe the XML target.
* `positions` and `head_positions` use one-based element order in the entire XHTML tree, starting with `html`. `kinds` records tag and class tokens. `near` flags a possible spelling transformation. `strict_heads`, `amend_heads` and `anchored_heads` report the initial heading count, the secondary count and how many secondary candidates have an identifier or adjacent anchor as specified above. Blank heading cells mean the check was inapplicable.
