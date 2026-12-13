# What changes when the page gets larger?

In [paragraph 21(3) and (4)](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/part/5/2025-03-20#schedule-2-paragraph-21-3), **1179CA(1)** looks like one reference. On 20 March 2025 the XML divides each occurrence into two links. Both target the words being inserted into the Corporation Tax Act 2009 by paragraph 1 of the same Finance Act Schedule. They point into a quotation. They do not identify a version of the consolidated 2009 Act.

| Page for 20 March 2025 | 1179CA | (1) |
| --- | --- | --- |
| [Part 5](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/part/5/2025-03-20) | Empty `href` | Empty `href` |
| [Whole Schedule](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/2025-03-20#schedule-2-paragraph-21-3) | `#p06840` has no matching HTML id | `#p06842` has one matching HTML id in the quotation |
| [Whole Schedule XML](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/2025-03-20/data.xml) | `p06840` identifies the quoted section | `p06842` identifies its first subsection |

## All 81 internal links in the original Part 5

Each row counts source link elements, including repeat references. In the whole Schedule XML each reference resolves to exactly one element. Several refer to the same element. The [full comparison](findings.json) preserves source, displayed label, target identifier and both HTML addresses in source order under `part_5_views.links`.

| XML destination | Links | Part 5 HTML | Whole Schedule HTML |
| --- | ---: | --- | --- |
| Sections in the paragraph 1 quotation | 28 | Empty address | Missing target id in all 28 cases, covering 12 distinct sections |
| Other elements in that quotation | 33 | Empty address | One matching id each |
| Parts 3 and 4 | 2 | Dated addresses for those Parts | One matching id each |
| Within Part 5 | 18 | 15 links with one matching id and three with two | Same multiplicities |

The duplicated ids refer to paragraphs 18, 19 and 24. In each case the same number has nested spans bearing the same id. This does not establish two different legal destinations. Empty addresses, absent ids and duplicated ids are different observations.

The pattern in the Part 5 column also occurs [as enacted](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/part/5/enacted), on [26 November 2025](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/part/5/2025-11-26) and on [17 March 2026](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/part/5/2026-03-17). The [18 March 2026](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/part/5/2026-03-18) and [1 December 2026](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/part/5/2026-12-01) versions have **no ordinary body anchors** in Part 5. The XML also changes from 81 internal links to zero. The Schedule extracts for March 2025 and December 2026 retain all 368 other internal links in the same order by label and target. The two legislative changes within Part 5 concern paragraphs 18 and 24A. The wording of paragraph 21 survives unchanged.

The two later F notes account for twelve separate editorial anchors, including two links from the text to notes and two return links. The return link for paragraph 18 has a matching id. The one for paragraph 24A lacks one in the supplied HTML, although the link out to its note has a target.

## Back to Part 14A

On 1 December 2026 the 43 F notes have **43 links to affected provisions**, by coincidence. Four notes have none, 35 have one and four have two. Of those 43 destinations, 41 occur in the Part XML. That total includes broad addresses and markers left for omissions.

| Comparison with the places marked in the text | Notes | Examples or complete list of exceptions |
| --- | ---: | --- |
| Same set of provisions | 30 | Includes separate links to both (7) and (8) in each certification section, and the pairs 1179CE(5)–(6) and 1179EC(6A)–(6B). |
| No affected-side link | 4 | The original Part, the insertions of 1179DJA and 1179EC, and the change to 1179DJA(9). |
| Parent provision cited | 5 | Four renumberings in 1179DR, 1179AA, 1179DT and 1179FL. The fifth cites 1179EC(2) for a conjunction marked after paragraph (a). |
| Additional punctuation marked | 1 | Section 1179AA(7)(b) and the separator at the end of (a). |
| Wider heading group | 1 | The [1179DT heading link](https://www.legislation.gov.uk/ukpga/2009/4/part/14A/chapter/4/crossheading/qualifying-expenditure-and-rate-of-credit) returns five sections, DR to DV, including DT. The [1179FL link](https://www.legislation.gov.uk/ukpga/2009/4/section/1179FL) returns one. |
| Two siblings encoded as one nested address | 2 | [1179DJ(3)](https://www.legislation.gov.uk/ukpga/2009/4/section/1179DJ#section-1179DJ-3) and [1179FC(3)](https://www.legislation.gov.uk/ukpga/2009/4/section/1179FC#section-1179FC-3). |

The last two notes are F3 on the individual section pages. [Finance Act 2025, s 27(2), (4), (7) and (9)](https://www.legislation.gov.uk/ukpga/2025/8/section/27/enacted) assigns the amendments to different sections. Both insert (a) and (b) at the same level. Both F notes encode the affected address with the suffix `/3/a/b`. Each [saved request](../index/clause/manifest.json) followed one 303 redirect to a 404. Each of the four alternatives ending in `/3/a` or `/3/b` followed two 303 redirects to a 200 section page bearing the requested fragment id. These are undated identifier requests made on 13 December 2026. The [separate check of the links in the amending instructions](../ranges/README.md) concerns the opposite direction.

[The page comparison](display.py) inspects the returned HTML, including named anchors as a check on missing ids. It excludes navigation and counts editorial links separately. It cannot establish the behaviour of client-side scripts, scrolling, subsequent revisions or the effect on any person. The two page sizes are compared at matched dates. No cause is inferred from the change between versions.

[Legal note](README.md) · [Evidence and replay](evidence.md)
