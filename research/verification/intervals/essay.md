# A 2016 end date for words added in 2022

An officer seizes a nationality document on a ship. Who gets it when the ship reaches the United Kingdom?

Open [paragraph 28 of Schedule 4A to the Immigration Act 1971](https://www.legislation.gov.uk/ukpga/1971/77/schedule/4A/paragraph/28/2025-01-01) for **1 January 2025**. Sub-paragraph (6) says it ‘must be passed to an immigration officer’. Look at the words in square brackets at the start of that sentence. They tell you exactly what has to change hands.

> A nationality document that has been seized and retained by a relevant officer

Follow note F3 beside those words. The note dates their substitution to **28 June 2022**. Now look above the timeline. It says *Version Superseded* and gives **31 May 2016**.

The [computer-readable copy of the Act](https://www.legislation.gov.uk/ukpga/1971/77/2025-01-01/data.xml) puts both dates on paragraph 28 itself. June 2022 is the start. May 2016 is the end. Suppose we kept only paragraphs whose start had arrived and whose end was still to come. This one would disappear whatever day we chose.

What happened on that end date? Note F1 gives 31 May 2016 as the day the Schedule was **inserted**.

## Would you expect to see dots?

Could we predict what legislation.gov.uk would put on an individual page from the dates in its file for the whole Act? In the computer-readable files, called XML, we started at each provision and worked outwards to the first place carrying either date. If it gave only one, we left the other missing.

Of [33,682 sections, Schedule paragraphs and equivalent provisions](downloads/xml-dates.json) in 61 pieces of legislation, 561 had an end before 1 January 2025 and 281 a start after it. We checked all [**842 pages**](downloads/display-dates.json). A previous search for Act titles had already taken us to 32 of them. We wrote down our predictions before requesting the other 810. Both formats come from the same publisher. We chose the legislation deliberately, so the figures cannot tell us how often this happens across the statute book.

Did we simply find the repeals? Count provisions containing an XML tag called `Repeal` and you get **561** again. Compare the lists. They share just [section 12](https://www.legislation.gov.uk/ukpga/1990/8/section/12/2025-01-01) and [section 23B](https://www.legislation.gov.uk/ukpga/1990/8/section/23B/2025-01-01) of the Town and Country Planning Act 1990.

For an earlier end we expected a row of dots. We got one on 16 of the first 17 pages and 502 of the next 544. Four more had just a number and heading once we set aside the notes and territorial labels. **39 still had words in the body.** Of the 518 pages with dots, 496 had words in the XML.

Take [section 13 of the Immigration Act](https://www.legislation.gov.uk/ukpga/1971/77/section/13/2025-01-01). The XML describes an appeal against refusal of leave to enter the UK. The page gives dots. Its repeal note covers sections 12 to 23 and points to provisions preserving some of the old law for particular purposes.

[Section 15](https://www.legislation.gov.uk/ukpga/1971/77/section/15/2025-01-01) has the same end date, 2 October 2000. There are nine subsections on appeals against deportation orders. Can the order be made while an appeal is pending? Subsection (2) gives an answer for orders under section 3(5). Above the text the publisher warns that this version has been superseded.

The XML gives section 13 a further mark, `Match="false"`. Section 15 lacks it. Predict dots only where the earlier end comes with that mark and the mistakes fall from **43 to six**. We miss two rows of dots and predict four where the pages have only headings and numbers. [One of the four](https://www.legislation.gov.uk/ukpga/1988/50/section/104/2025-01-01) still has notes about changes to the missing words.

How do you count a page with both words and dots? [Section 36 of the Environmental Protection Act 1990](https://www.legislation.gov.uk/ukpga/1990/43/section/36/2025-01-01) gives dots for England and Wales and instructions for applying for a licence in Scotland. Count only the England and Wales version that brought that page into the study and 39 becomes 38.

## How much of the page would you have to copy?

All 281 pages with a later start carried words. We expected the whole provision to sit under *Valid from* with the start date in the file. This happened on all 15 pages we knew and on 263 of the 266 new ones. The Procurement Act 2023 supplied **254** of those successes, including [its opening definitions](https://www.legislation.gov.uk/ukpga/2023/54/section/1/2025-01-01). Elsewhere the score was 24 out of 27.

In Schedule 22 to the Sentencing Act 2020, [paragraph 101](https://www.legislation.gov.uk/ukpga/2020/17/schedule/22/paragraph/101/2025-01-01) and [paragraph 102](https://www.legislation.gov.uk/ukpga/2020/17/schedule/22/paragraph/102/2025-01-01) say *Prospective*. The third exception has neither label.

Read [section 71 of the Online Safety Act 2023](https://www.legislation.gov.uk/ukpga/2023/50/section/71/2025-01-01). It deals with providers taking down posts and banning users. Copy all eight subsections. Include the commencement note and you learn that the section was not in force at Royal Assent. The sentence about **the day you asked for** is above the legislation, in the status line. It says this version is invalid for that day.

That prompted a further check. Of the **320 pages with words**, keeping the *Valid from* and *Prospective* headings carries a warning on 280. Add the status line and you reach 295. Some warnings cover a whole group of provisions. Keep the timeline warnings too and you reach all 320. We checked the supplied HTML. We cannot tell which warnings people saw.

The last 25 are all in Schedule 4A to the Immigration Act. On every one the status line gives the requested date and stops there.

The status line and the timeline together would have flagged all 320. Is that enough? On [section 1 of the Procurement Act](https://www.legislation.gov.uk/ukpga/2023/54/section/1/2025-01-01), both tell you to hesitate. The heading gives you a day to try instead, **24 February 2025**.

## Two changes, one address

Go back to the ship. The dots at (5) and the new words at (6) have separate notes. F2 cites paragraph 18(a) of Schedule 7 to the Nationality and Borders Act 2022. F3 cites 18(b). Copy the two link addresses. Both end in `/paragraph/11/a`.

We looked for other references to that Schedule 7 in the amendment notes on those 25 pages. Across paragraphs [1](https://www.legislation.gov.uk/ukpga/1971/77/schedule/4A/paragraph/1/2025-01-01), [6](https://www.legislation.gov.uk/ukpga/1971/77/schedule/4A/paragraph/6/2025-01-01), [12](https://www.legislation.gov.uk/ukpga/1971/77/schedule/4A/paragraph/12/2025-01-01), [17](https://www.legislation.gov.uk/ukpga/1971/77/schedule/4A/paragraph/17/2025-01-01), [23](https://www.legislation.gov.uk/ukpga/1971/77/schedule/4A/paragraph/23/2025-01-01) and 28 we found **12 different printed references and one address**. The XML repeats the pattern. A [separate check of the destinations](van.html#what-comes-back-from-the-server) follows the redirects and opens the amending Act.

To establish what an officer could lawfully do on that ship, we would still have to check which powers the officer was using, when the amendments took effect and any exceptions. Keep the printed reference for that enquiry. From the address alone you cannot tell whether you were tracing the words in (6) or the dots in (5).
