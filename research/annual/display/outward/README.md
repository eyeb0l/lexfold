# The link on “Part 3”

[Schedule 2, paragraph 4 of the Universal Credit Act 2025](https://www.legislation.gov.uk/ukpga/2025/22/schedule/2/paragraph/4/enacted) uses the same Northern Ireland table twice. In paragraph 4(2)(a) it names two premiums. In paragraph 4(4)(a)(ii) it defines what to leave out of the personal allowance. To find the boundaries of that exclusion, follow the link on **Part 3** in the second passage.

Its address is this entire string.

```text
The Employment and Support Allowance Regulations (Northern Ireland) 2008 schedule 4 part 3
```

As a relative address it points into the directory of the *2025 Act*. The directory depends on whether you start from the whole Act or the separate paragraph. Neither route identifies the 2008 Northern Ireland regulations. We did not send that string to a server.

The [printed Act, PDF pages 19–20](https://www.legislation.gov.uk/ukpga/2025/22/pdfs/ukpga_20250022_en.pdf#page=19) supplies the missing identity, S.R. (N.I.) 2008 No. 280. In the [published XML](https://www.legislation.gov.uk/ukpga/2025/22/enacted/data.xml), the external link `i00266` has the same prose in both its title and its address. It survives into both HTML views. The very next link, `i00267` on “Schedule 4”, carries a usable instrument number and schedule. The next one identifies the instrument itself.

## What the table settles

[Turn to PDF page 122 of the Regulations as made](https://www.legislation.gov.uk/nisr/2008/280/pdfs/nisr_20080280_en.pdf#page=122). Part 3 of Schedule 4, paragraph 11, lists four types of premium. The [Part on its own](https://www.legislation.gov.uk/nisr/2008/280/schedule/4/part/3/made/data.xml) and the [same Part in the complete Schedule](https://www.legislation.gov.uk/nisr/2008/280/schedule/4/made/data.xml) agree word for word after normalising whitespace.

| In the 2008 table as made | Named in 2025 paragraph 4(2)(a) | Within the table referred to in 4(4)(a)(ii) |
| --- | --- | --- |
| Pensioner premium | No | Yes |
| Severe disability premium | Yes | Yes |
| Carer premium | No | Yes |
| Enhanced disability premium | Yes | Yes |

The two references do different jobs. Sub-paragraphs (2) and (3) specify how to protect a combination of amounts for the relevant tax years. Sub-paragraph (4)(a) defines one component, the amount of the income-related employment and support allowance personal allowance. It requires the prescribing power specified in (i) and excludes premiums by reference to the table in (ii). Housing costs are excluded separately. Carrying just the two earlier names down to the definition would lose that distinction.

This is an identification of the reference in the 2025 enactment. The 2008 table is evidence of its original structure. Its historical rates and categories cannot establish what anyone receives in 2026–27 or a later year.

## How often does an outward link need a warning?

We examined every outward address in the archived whole-document panels for the [2025 primary legislation study](../../essay.md). We found **30 occurrences worth flagging, across eight texts and 20 distinct addresses**. These are specific, checked examples. The screens could miss other faults. The follow-up HTTP requests were targeted, so a general failure rate cannot be estimated from them.

| Main reason for a warning | Occurrences | Evidence |
| --- | ---: | --- |
| Published address returned an error | 12 | Eleven 404 responses and one 500 |
| Prose in place of an instrument path | 1 | The premium table above |
| Missing fragment on a retrieved page | 1 | The contents page for the Investigatory Powers Act |
| Destination conflicts with the instruction | 16 | Eight film links, four planning links and four links in the Renters’ Rights Act |

A second missing fragment occurs in the last row. Each occurrence is counted once. We reproduced **all 30** in the numbered passage of the separate section or paragraph view. Four additional *local* links found while reading ranges also reproduce there. The [outward notes](notes.json) and [local notes](local.json) give the source, an ordinal, the exact original address, our reason, a separate suggested route and a printed pinpoint for each. The [methods and full counts](methods.md) explain the screens and the archived evidence.

## An address that works in the next paragraph

The [Finance Act 2025, section 27](https://www.legislation.gov.uk/ukpga/2025/8/section/27/enacted) amends two parts of the Corporation Tax Act 2009. The [printed instructions on PDF pages 27–28](https://www.legislation.gov.uk/ukpga/2025/8/pdfs/ukpga_20250008_en.pdf#page=27) assign each group of amendments to its own section.

| Instruction | Amendments | Subject and named destination | Where all eight short links go |
| --- | --- | --- | --- |
| Section 27(2) | (3) to (6) | Film and television, [1179DJ](https://www.legislation.gov.uk/ukpga/2009/4/section/1179DJ) | 1179FC |
| Section 27(7) | (8) to (11) | Video games, [1179FC](https://www.legislation.gov.uk/ukpga/2009/4/section/1179FC) | 1179FC |

Pair (3) with (8), (4) with (9), and so on. The opening instructions, linked words, link titles and addresses match in every pair. Even the complete text after the subsection number matches for (3) and (8), and again for (5) and (10). Those two pairs account for four links on each side. A rule seeing only those words and link attributes would have to give the same answer to each side of each pair. The preceding instruction supplies the missing distinction.

The [earlier film section](https://www.legislation.gov.uk/ukpga/2009/4/section/1179DJ/2025-03-19/data.xml) and [earlier games section](https://www.legislation.gov.uk/ukpga/2009/4/section/1179FC/2025-03-19/data.xml) each had the numbered units to which the instructions refer. On the later displays, the four amendment notes for each section point back to the corresponding group in the 2025 Act. The [paired record](film.json) includes the timing provisions in section 27(14) and (15). This comparison concerns **which section is being amended**. It does not determine how every expression in the substituted words operates.

There are 17 uses of the exact 1179FC address in the panels. Only eight carry the film warning. There are ten uses of the address for section 95 of the Housing Act 2004 and only two carry the range warning below. Blocking the 20 flagged addresses everywhere would catch **17 additional occurrences**.

## The last number can be right

[Section 23(a) of the Renters’ Rights Act 2025](https://www.legislation.gov.uk/ukpga/2025/26/section/23/enacted) directs the reader to omit subsection (1) of section 25 of the Housing Act 1988. Its link opens [subsection (2)](https://www.legislation.gov.uk/ukpga/1988/50/section/25/2). Paragraph (b) deals with that second subsection. The [pre-assent version of section 25](https://www.legislation.gov.uk/ukpga/1988/50/section/25/2025-10-26/data.xml) shows both. A check stopping at the section number would pass.

[Section 105(5)](https://www.legislation.gov.uk/ukpga/2025/26/section/105/enacted) introduces amendments to section 95 of the Housing Act 2004 and tells the reader where to find them. The two linked numbers go to [that older section](https://www.legislation.gov.uk/ukpga/2004/34/section/95), where [subsections (6) and (8) already existed](https://www.legislation.gov.uk/ukpga/2004/34/section/95/2025-10-26/data.xml). The relevant instructions start immediately below in **section 105(6) to (8)** of the new Act. Even finding the right numbers in the named section fails to answer the question.

Four links in three further directions stay inside their own Act and match the printed subsection numbers. Each leads to an existing marker in a different section.

| Direction in the 2025 Act | Where the linked ends go | Where to read the amendments |
| --- | --- | --- |
| [Data (Use and Access) Act, s.127(2)](https://www.legislation.gov.uk/ukpga/2025/18/section/127/enacted) | 126(3) and 127(5) | 127(3) to (5), concerning section 18A |
| [Public Authorities (Fraud, Error and Recovery) Act, s.102(1)](https://www.legislation.gov.uk/ukpga/2025/28/section/102/enacted) | 99(2) and 102(6) | 102(2) to (6), concerning section 115A |
| [The same Act, s.78(1)](https://www.legislation.gov.uk/ukpga/2025/28/section/78/enacted) | 75(2) and 75(4) | 78(2) to (4), concerning the Social Security Administration Act 1992 |

The third pair passes even a test that asks whether both links land in the same section. Conversely, [section 31(2) of the same Act](https://www.legislation.gov.uk/ukpga/2025/28/section/31/enacted) expressly names section 19. Following its links away from section 31 makes sense.

## Two more destinations with plausible numbers

In the [Planning and Infrastructure Act 2025, section 103(11)](https://www.legislation.gov.uk/ukpga/2025/34/section/103/enacted), the words name section 205(4)(a) of the Localism Act 2011. Three links, including the one on “section 205”, lead to **206**. Both sections had a (4)(a) on 17 December 2025. Compare [infrastructure in 205](https://www.legislation.gov.uk/ukpga/2011/20/section/205/2025-12-17/data.xml) with [land in 206](https://www.legislation.gov.uk/ukpga/2011/20/section/206/2025-12-17/data.xml). The later [section 205](https://www.legislation.gov.uk/ukpga/2011/20/section/205#section-205-4-a) shows the inserted words about heat networks.

[Schedule 1, paragraph 4](https://www.legislation.gov.uk/ukpga/2025/34/schedule/1/paragraph/4/enacted) tells the reader to change the heading of section 36C of the Electricity Act 1989. The link goes to [37C](https://www.legislation.gov.uk/ukpga/1989/29/section/37C), a real section about correcting errors inserted by [section 20 of the same 2025 Act](https://www.legislation.gov.uk/ukpga/2025/34/section/20/enacted). The [earlier contents](https://www.legislation.gov.uk/ukpga/1989/29/contents/2025-12-17/data.xml) include 36C and omit 37C. The heading about variation belongs to [36C](https://www.legislation.gov.uk/ukpga/1989/29/section/36C).

## Where the printed question remains open

[Section 132(4)(b) and (5) of the Renters’ Rights Act](https://www.legislation.gov.uk/ukpga/2025/26/section/132/enacted) presents three separate navigation problems. The link on “Parts 1” asks for `pt_1` on a contents page that has no such marker. The link on “7” goes through `contents/part/7`, which returned 404. The direct pages for [Part 1](https://www.legislation.gov.uk/ukpga/2016/25/part/1) and [Part 7](https://www.legislation.gov.uk/ukpga/2016/25/part/7) each opened at the named Part.

The link on “subsection (4)” in (5) points out to the Data Protection Act 2018. Its landing page lacks the requested marker `sec_3__subsec_4`. The term being explained occurs in **section 132(4)(a)** just above. [Section 3 of the Data Protection Act as enacted](https://www.legislation.gov.uk/ukpga/2018/12/section/3/enacted) explains the term in (9). Its own (4) deals with processing.

There is a separate difficulty in the words on [PDF page 174](https://www.legislation.gov.uk/ukpga/2025/26/pdfs/ukpga_20250026_en.pdf#page=174). They say **“Chapter 9”**. The Investigatory Powers Act 2016 contents [as enacted](https://www.legislation.gov.uk/ukpga/2016/25/contents/enacted) and [on 27 October 2025](https://www.legislation.gov.uk/ukpga/2016/25/contents/2025-10-27/data.xml) list no chapter with that number. Part 9 has two chapters. We found [13 instances of the same introductory phrase in five Acts](chapter-readings.md). Twelve specify Chapter 1 of Part 9. All 13 readings appear in the print as well as in the XML and HTML. That is a reason to investigate the wording. It cannot supply a binding correction. The unlinked words “Chapter 9” contribute no additional link to the count.

## When inserting a slash is insufficient

The [address log](addresses/manifest.json), [alternative routes](alternates/manifest.json) and [checks of numbered paths](names/manifest.json) record the twelve observed failures. The observation date was 13 December 2026. A response at that time says nothing certain about permanent availability.

| Published instruction | Observation and route checked |
| --- | --- |
| [Terrorism (Protection of Premises) Act, s.28(4)(b)](https://www.legislation.gov.uk/ukpga/2025/10/section/28/enacted) | `part9/chapter/1` returned 404. [Separate the segments](https://www.legislation.gov.uk/ukpga/2016/25/part/9/chapter/1). |
| [National Insurance Contributions (Secondary Class 1 Contributions) Act, s.1(2)](https://www.legislation.gov.uk/ukpga/2025/11/section/1/enacted) | The link on (2) omits the 7 in `1992/7` and returned 500. The adjoining citation identifies the [Northern Ireland contributions Act, s.9](https://www.legislation.gov.uk/ukpga/1992/7/section/9#section-9-2). |
| Non-Domestic Rating (Multipliers and Private Schools) Act, [s.1](https://www.legislation.gov.uk/ukpga/2025/12/section/1/enacted) and [s.2](https://www.legislation.gov.uk/ukpga/2025/12/section/2/enacted) | Six paths containing `7part` returned 404. Separating the segments worked for Part A1 and four chapters. Both `7part/2` and `7/part/2` failed. The [dated Schedule](https://www.legislation.gov.uk/ukpga/1988/41/schedule/7/2025-04-03/data.xml) uses [Part II](https://www.legislation.gov.uk/ukpga/1988/41/schedule/7/part/II). |
| [The same Act, s.4(2)](https://www.legislation.gov.uk/ukpga/2025/12/section/4/enacted) | `138/paragraph/j` returned 404. The text supplies an intermediate (2). [Section 138(2)(j)](https://www.legislation.gov.uk/ukpga/1988/41/section/138/2/j) reached that provision. |
| [Renters’ Rights Act, s.132(4)(b)](https://www.legislation.gov.uk/ukpga/2025/26/section/132/enacted) | The Part 7 path described above returned 404. |
| Abuse Redress Measure, [s.21(4)](https://www.legislation.gov.uk/ukcm/2025/4/section/21/enacted) and [s.29(6)](https://www.legislation.gov.uk/ukcm/2025/4/section/29/enacted) | Both paths spelling out `subsection` returned 404. The shorter paths for [12(12)](https://www.legislation.gov.uk/ukcm/2021/2/section/12/12) and [83(9)](https://www.legislation.gov.uk/ukcm/2018/3/section/83/9) redirected to matching markers. |

All references to the 2025 sources above concern the wording as enacted. Dated and later displays of other laws are identified where they help distinguish destinations. A suggested route is a reading aid. It does not consolidate the law, settle commencement or determine an individual case.

Contains information licensed under the [Scottish Parliament Copyright Licence](https://www.parliament.scot/about/copyright). The legislative texts are public sector information available under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
