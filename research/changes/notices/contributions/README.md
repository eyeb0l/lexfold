# A right number in the wrong Act

In [paragraph 12 of Schedule 1 to the National Insurance Contributions Act 2015](https://www.legislation.gov.uk/ukpga/2015/5/schedule/1/enacted#schedule-1-paragraph-12), find section 11A(2) inside the quotation. It excludes Class 2 contributions under section 11(2) from payments on account. Follow the link on the final **(2)**. In the edition we read, the number at the destination is right. The Act is different.

The source paragraph amends the Northern Ireland Act, as paragraph 10 directs. The link leads back to paragraph 3. Paragraph 1 directs those words into the Great Britain Act. Read [the printed Act, PDF pages 14–20](https://www.legislation.gov.uk/ukpga/2015/5/pdfs/ukpga_20150005_en.pdf#page=14) for the two abbreviations in section 8, the extent rule in section 9(3) and the instructions.

The two versions of section 11(2) say the same thing. Carry on to subsection (11), though. The Great Britain text requires the Secretary of State’s concurrence in regulations under subsection (9)(b). The Northern Ireland text requires the Department’s concurrence. We found no evidence of a decision made on the wrong basis.

## Two notices about section 59A

[Notices 3 and 4](readings.json) travel with the XML for [section 59A of the Taxes Management Act 1970](https://www.legislation.gov.uk/ukpga/1970/9/section/59A/2026-12-01). Both the January 2025 and December 2026 captures carry the same two identifiers. Each gives the Royal Assent date, 12 February 2015, qualified by Schedule 1 paragraph 35. The changes in paragraphs 3 and 12 apply from 2015–16. Neither paragraph is among the exceptions in paragraph 36.

Each old section 11A(1) applied income tax rules including Part 5A on payments. Subsection (2) excluded section 59A for Class 2 contributions under section 11(2). Subsection (3) gave priority to contrary provision in regulations under Schedule 1 of the relevant 1992 Act. The exclusion qualified the application of section 59A to those contributions. Neither paragraph instructed an editor to change section 59A.

[Section 3](https://www.legislation.gov.uk/ukpga/2023/57/section/3/enacted) and [Schedule paragraph 4(1), (2) and (7)](https://www.legislation.gov.uk/ukpga/2023/57/schedule/enacted) of the National Insurance Contributions (Reduction in Rates) Act 2023 removed the underlying section 11(2) liability and both versions of section 11A on 6 April 2024. [SI 2024/377, regulations 1(2), 1(4), 9 and 10](https://www.legislation.gov.uk/uksi/2024/377/made) immediately inserted new sections for 2024–25 onwards. They apply Part 2 on returns to establish whether profits reach the small profits threshold. In [Great Britain, section 11(5A)–(6)](https://www.legislation.gov.uk/ukpga/1992/4/part/I/2026-12-01) still treats qualifying earners as having paid Class 2 contributions for specified purposes and allows voluntary payment below the threshold.

| Where to check section 11A(2) | 5 April 2024 | 1 December 2026 |
| --- | --- | --- |
| Great Britain | [Exclusion](https://www.legislation.gov.uk/ukpga/1992/4/section/11A/2024-04-05) | [Definition of relevant profits](https://www.legislation.gov.uk/ukpga/1992/4/section/11An1/2026-12-01) |
| Northern Ireland | [Exclusion](https://www.legislation.gov.uk/ukpga/1992/7/section/11A/2024-04-05) | [Definition of relevant profits](https://www.legislation.gov.uk/ukpga/1992/7/section/11A/2026-12-01) |

The [Great Britain address](https://www.legislation.gov.uk/ukpga/1992/4/section/11An1/2024-04-06) acquired a suffix, `11An1`. The shorter XML path returned HTTP 404 for both 6 April 2024 and 1 December 2026. The December Part I confirms the longer address. Northern Ireland keeps the same address across the two editions. Both provisions still print as 11A.

Even the title varies. Compare [regulation 10 and footnote (b), PDF page 10](https://www.legislation.gov.uk/uksi/2024/377/pdfs/uksi_20240377_en.pdf#page=10) with [section 173(1), PDF page 140](https://www.legislation.gov.uk/ukpga/1992/7/pdfs/ukpga_19920007_en.pdf#page=140). The position of “Act” relative to “(Northern Ireland)” switches. The regulation’s heading, its footnote pointing to the Northern Ireland repeal in paragraph 4(2) and the revised text support the same identification.

[HMRC’s NIM70450](https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim70450), read on 13 December, illustrates the need to date the citation. Its 2015–16 explanation uses section 11A(2). The page separately describes the 2024 change. For an old file check the contribution year, any contrary regulations and any savings, including [section 16(1)(b)–(c) of the Interpretation Act 1978](https://www.legislation.gov.uk/ukpga/1978/30/section/16/2026-12-01). We have not audited individual liabilities or every regulation made under the two Schedules.

## What the 49 links show

After discovering the example, we counted every `InternalLink` in the enacted Schedule. This is a follow-up to a selected pair of notices, outside the 2025 survey.

| Origin in Schedule 1 | Links | Actual destination |
| --- | ---: | --- |
| Paragraph 3, Great Britain substitution | 10 | Paragraph 3 |
| Paragraphs 4, 5 and 8 | 6 | Paragraph 3 |
| Paragraph 12, Northern Ireland substitution | 9 | Paragraph 3 |
| Paragraphs 13, 14 and 17 | 6 | Paragraph 3 |
| Paragraphs 20–22 | 8 | Paragraph 3 |
| Paragraphs 25 and 29 | 2 | One each to paragraphs 3 and 12 |
| Paragraphs 34–36 | 8 | Other provisions of the Schedule |

All 49 resolve uniquely. The [annual checks](../../../annual/audit.py) compare 43 simple labels and raise no flags. The other six have compound labels such as (9)(a). Every printed number sequence matches the end of its destination’s numbered path.

The **15 links in the Northern Ireland amendments** all have a counterpart in paragraph 12 with the same sequence of numbers inside the quotation and the same wording after folding whitespace. Paragraphs 13, 14 and 17 lie outside the long quotation. Check the context of their shorter references in [section 18(1)(b)](https://www.legislation.gov.uk/ukpga/1992/7/section/18/2023-04-06) and [section 172(11A)](https://www.legislation.gov.uk/ukpga/1992/7/section/172/2023-04-06) of the Northern Ireland Act.

Only four of the 15 have a matching destination with an identifier in paragraph 12. For the exclusion, link 23, replace `p00061` with `p00075` in memory. The number of links crossing to paragraph 3 falls to 14. Every annual count stays the same. Compare link 41 in paragraph 29 which already leads to `p00075`. See [the 1999 Northern Ireland Order, article 2](https://www.legislation.gov.uk/uksi/1999/671/article/2/made) for the name used there.

The [December Schedule](https://www.legislation.gov.uk/ukpga/2015/5/schedule/1/2026-12-01) still contains the relevant words. We found no InternalLinks in its XML and no fragment links in its HTML body. That observation alone cannot establish when or why the two presentations diverged.

## Replay offline

From the repository root, with Python 3.11 or later, run the first two commands to verify [the link register](links.json), [edition receipts](pages/manifest.json), [XML receipts](../evidence/manifest.json) and controls. Link numbers start at one and follow document order. Each path begins with the host Schedule paragraph. The Northern Ireland comparison uses paragraphs 10–18, with paragraph 12 as the comparison text for destinations in paragraph 3. This is a reading of the particular instructions.

```sh
python3 -B -S research/changes/notices/contributions/links.py
python3 -B -S research/changes/notices/contributions/check.py
python3 -B research/changes/notices/contributions/check.py --pdf
node research/changes/notices/contributions/clicks.cjs chrome firefox webkit
```

The PDF option uses pypdf 6.16.1 and pypdfium2 5.7.1. Each found every link’s enclosing XML text on its expected file page, 15–23, disregarding whitespace and soft hyphens. Identical text sometimes occurs twice. None of those pages contained annotation objects.

[The browser replay](clicks.json) used Playwright 1.66.0 and the complete archived Schedule body with live scripts, site styles and network access excluded. Each engine clicked all 49 enacted links and checked the destination ID, containing paragraph and position in the viewport. Seven heading paragraphs repeat an ID on nested spans. None is a destination of these 49 links. The replay establishes native fragment behaviour. It does not test the live site’s scripts or layout.
