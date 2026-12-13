# Which words take the link?

[Findings](README.md) · [Methods and replay](methods.md) · [Nine new warnings](local.json)

The numbers prefixed by # count internal links in one complete enacted text. Read them with the edition key in the warning file. The outward-link sequence is separate. A suggested destination is a reading aid. None of the original addresses has been replaced.

## One sentence, two wrong turns

[Renters’ Rights Act 2025, section 134](https://www.legislation.gov.uk/ukpga/2025/26/section/134/enacted) changes two lists of permitted uses of information in the Housing Act 2004. Compare the [end of PDF page 174](https://www.legislation.gov.uk/ukpga/2025/26/pdfs/ukpga_20250026_en.pdf#page=174) with [page 175](https://www.legislation.gov.uk/ukpga/2025/26/pdfs/ukpga_20250026_en.pdf#page=175).

| Instruction | Where it operates | What it supplies |
| --- | --- | --- |
| (1) assigns (2) and (3) | [Section 212A(5) before the change](https://www.legislation.gov.uk/ukpga/2004/34/section/212A/2025-10-26#section-212A-5) | (2) adds (aa) and (ab). (3) changes (b). |
| (4) assigns (5) and (6) | [Section 237(1) before the change](https://www.legislation.gov.uk/ukpga/2004/34/section/237/2025-10-26#section-237-1) | (5) adds (aa) and (ab). (6) changes (b). |

The old words being replaced occur in **both** provisions. So do the new words once the changes are applied. Matching either string alone cannot choose between these references.

* In (3), **#1335** on “subsection (5)” leads to the amending Act’s own (5). Paragraph (b) under amendment is in [the earlier section 212A(5)](https://www.legislation.gov.uk/ukpga/2004/34/section/212A/2025-10-26#section-212A-5-b). The next reference to (5), in the opening at (4), really does introduce the second set of amendments.
* Inside the replacement in (3), **#1336** on “(ab)” leads to the new paragraph under (5). That paragraph starts with a reference to *any* purpose and *any of* the authority’s functions. The corresponding paragraph in (2) begins with *a* purpose and *the* authority’s functions. The first paragraph lacks its own XML id, so the suggestion opens [the instruction in (2)](https://www.legislation.gov.uk/ukpga/2025/26/enacted#section-134-2).

The [revised section 212A](https://www.legislation.gov.uk/ukpga/2004/34/section/212A/2025-12-27) and [revised section 237](https://www.legislation.gov.uk/ukpga/2004/34/section/237/2025-12-27) assign each insertion and substitution to the corresponding instruction. Their annotations give 27 December 2025. Chapter 3 of Part 4 came into force after two months under [section 145(5)(d)](https://www.legislation.gov.uk/ukpga/2025/26/pdfs/ukpga_20250026_en.pdf#page=182). Section 144(4) gives each amendment the extent of the provision amended. The receiving texts both show England and Wales. Section 212A(1) expressly refers to a local housing authority in England. Territorial extent alone would miss that qualification.

There is also a punctuation difference. The printed Act closes the quotation in (3) and has no closing mark after the corresponding words in (6). In the enacted XML the latter words have no InlineAmendment wrapper. The revised lists end the inserted (ab) with a comma before the existing “or”, where the printed insertions end in a full stop. The replay checks those differences explicitly.

Both link targets in (3) and the missing closing mark in (6) are present in **two earlier Bill XML files**, even as the clause number changes. The [extracts](bills/) preserve the references. Compare [HL Bill 60, clause 134, PDF pages 165–166](https://bills-api.parliament.uk/api/v1/Publications/57759/Documents/5623/Download#page=165), [HL Bill 103, clause 134, page 169](https://bills-api.parliament.uk/api/v1/Publications/61028/Documents/6569/Download#page=169) and [HL Bill 128, clause 133, pages 171–172](https://bills-api.parliament.uk/api/v1/Publications/62274/Documents/6934/Download#page=171) for the punctuation. This establishes earlier appearances. It does not establish the cause.

## Which offence is (6A)?

[Data (Use and Access) Act 2025, section 124(5)–(7)](https://www.legislation.gov.uk/ukpga/2025/18/section/124/enacted) supplies two provisions numbered (6A). One concerns the person given a notice. One concerns a named senior manager. All five links **#1106–1110** go to the former. The first two are supported by their context. Three inline references remain.

| Act of 2025 | Read before substituting | Section supplying (6A) |
| --- | --- | --- |
| (6)(b), **#1108** | [Section 110(7)](https://www.legislation.gov.uk/ukpga/2023/50/section/110/enacted) lists offences in that same section when describing a defence. | **110**, inserted by (6)(a) |
| (7)(a), #1109 | [Section 113(2)](https://www.legislation.gov.uk/ukpga/2023/50/section/113/enacted) puts “(4) or (5)” in its section 109 list. | **109**, inserted by (5)(b) |
| (7)(b), **#1110** | The next list in that very sentence puts “(5) or (6)” after 110(4). | **110**, inserted by (6)(a) |

Compare [the printed changes, PDF page 166](https://www.legislation.gov.uk/ukpga/2025/18/pdfs/ukpga_20250018_en.pdf#page=166) with the revised [defence](https://www.legislation.gov.uk/ukpga/2023/50/section/110/2026-12-01) and [penalties](https://www.legislation.gov.uk/ukpga/2023/50/section/113/2026-12-01). The annotations date these substitutions to 30 September 2025. [SI 2025/982, regulation 2](https://www.legislation.gov.uk/uksi/2025/982/pdfs/uksi_20250982_en.pdf#page=1) commences section 124 so far as still uncommenced. The two warnings open (6)(a) because the second (6A) has no id of its own.

## Two Schedules numbered 2

[Land Reform (Scotland) Act 2025, section 21(4)](https://www.legislation.gov.uk/asp/2025/15/section/21/enacted) adds references in the orders and regulations section of the Agricultural Holdings (Scotland) Act 2003. Section 21(6) gives **that Act** a Schedule 2. Its [paragraph 3(3)(b)](https://www.legislation.gov.uk/asp/2025/15/pdfs/asp_20250015_en.pdf#page=64) allows another period to be prescribed. Its [paragraph 6(5)](https://www.legislation.gov.uk/asp/2025/15/pdfs/asp_20250015_en.pdf#page=66) allows the valuation rules to be amended.

The links **#336 and #337** go to [the 2025 Act’s own paragraph 3](https://www.legislation.gov.uk/asp/2025/15/schedule/2/paragraph/3/enacted). Its sub-paragraph (3) concerns diversification and has no (b). The link on (b), #338, goes to section 14 and was already counted in the original 54. **#339** goes to [the 2025 Act’s paragraph 6](https://www.legislation.gov.uk/asp/2025/15/schedule/2/paragraph/6/enacted) on rent, with no sub-paragraph (5). The whole-page HTML repeats the paragraph ids on nested spans around each number. Each repetition sits at a single reading position. The separate section page links to the same two paragraphs.

## The correct Act still leaves two choices

* [Scottish Elections (Representation and Reform) Act 2025, section 18(1)](https://www.legislation.gov.uk/asp/2025/4/section/18/enacted), **#34** on (2), leads to section 12(2). Both change the Scotland Act 1998. [Section 18(2)](https://www.legislation.gov.uk/asp/2025/4/pdfs/asp_20250004_en.pdf#page=18) changes the exceptions in section 16, which (3) then cites. Section 12(2) adds a ground of disqualification in section 15.
* [Employment Rights Act 2025, section 76(1)](https://www.legislation.gov.uk/ukpga/2025/36/section/76/enacted), **#908** on (2), leads to section 58(2). Both change the same 1992 Act. [Section 58](https://www.legislation.gov.uk/ukpga/2025/36/pdfs/ukpga_20250036_en.pdf#page=97) inserts 136A on a statement of trade union rights. [Section 76(2)](https://www.legislation.gov.uk/ukpga/2025/36/pdfs/ukpga_20250036_en.pdf#page=122) inserts 236A on detriment for industrial action. [Subsection (3)](https://www.legislation.gov.uk/ukpga/2025/36/pdfs/ukpga_20250036_en.pdf#page=125) then refers to 236A(8).

## When leaving the immediate provision is right

A replacement can inherit a section number from the words that precede it. These controls favour retaining the existing links.

* In the [Border Security, Asylum and Immigration Act 2025, Schedule 2](https://www.legislation.gov.uk/ukpga/2025/31/schedule/2/enacted), paragraphs 11(7)(b), 14(3) and 17(3) each add a reference ending in (4A)(b). Look at the Serious Crime Act 2007 on 1 December 2025. In [section 17(8)](https://www.legislation.gov.uk/ukpga/2007/27/section/17/2025-12-01), [section 21(7)](https://www.legislation.gov.uk/ukpga/2007/27/section/21/2025-12-01) and [section 22C(5)](https://www.legislation.gov.uk/ukpga/2007/27/section/22C/2025-12-01), the list already starts with **section 16**. That explains why #675, #683 and #687 on (b) all lead to [section 56(5)](https://www.legislation.gov.uk/ukpga/2025/31/section/56/5/enacted) of the amending Act.
* [Finance Act 2025, Schedule 9 paragraph 5(9) and (10)](https://www.legislation.gov.uk/ukpga/2025/8/schedule/9/paragraph/5/enacted) twice adds “(ba)”. On 19 March 2025, [Income Tax Act 2007, section 809N(7)(c)](https://www.legislation.gov.uk/ukpga/2007/3/section/809N/2025-03-19) already names **809L(4)**. [Section 809O(2)–(5)](https://www.legislation.gov.uk/ukpga/2007/3/section/809O/2025-03-19) instead names **809L(5)**. This supports the different destinations of #826 and #827, in paragraph 5(4)(b) and (5)(b) respectively. Both links occur *after* the express range for amending section 809L has ended.
