# What did the Court do with the citation?

Two searches of the same Supreme Court judgments gave us exactly the same total. Each found **95 links** between a judgment and one of the 61 pieces of legislation in our atlas. We nearly missed the fact that they disagreed.

The first search used the Court’s HTML. The second read the PDF one page at a time. Follow the two links that traded places.

## What went missing on page 12

On [page 11 of *Spitalfields*](https://supremecourt.uk/uploads/uksc_2023_0121_judgment_1ce2c22ed8.pdf#page=11) Lord Sales mentions the Planning Act. Only when you turn the page do you learn which one. The remaining words are “(Northern Ireland) 2011”. A search confined to a page loses the reference. The [HTML at paragraph 38](https://supremecourt.uk/cases/judgments/uksc-2023-0121) keeps it.

Now open [*Professional Game Match Officials*, paragraph 41](https://supremecourt.uk/cases/judgments/uksc-2021-0220). Two spaces have disappeared in the HTML. A reader can make sense of “theWorking TimeRegulations 1998”. A literal search for the title fails. [Page 11 of the PDF](https://supremecourt.uk/uploads/uksc_2021_0220_judgment_8b42e07d93.pdf#page=11) is clear.

| How we searched the judgments | Full titles found, including repeats | Distinct links |
| --- | ---: | ---: |
| Within each HTML block | 179 | 95 |
| Across HTML blocks | 179 | 95 |
| Within each PDF page | 179 | 95 |
| Across PDF pages | 180 | 96 |

Only **94 links** are common to the first and third rows. Joining pages before searching repairs the loss in *Spitalfields*. It would be a mistake to use the identical first and third totals as proof that either format reproduced the other.

### Would another PDF reader agree?

We ran two readers over all 5,392 pages. Both found the starts of the same 208 numbered paragraphs on the 117 pages we used for our readings. Both found the same titles in every case decided in 2025. Outside that year, two words came apart.

On [page 3 of *Professional Game Match Officials*](https://supremecourt.uk/uploads/uksc_2021_0220_judgment_8b42e07d93.pdf#page=3), one reader inserted a space inside *Security*. That cost it the only full match for the Social Security Contributions and Benefits Act 1992. On [page 39 of *Zedra*](https://supremecourt.uk/uploads/uksc_2024_0047_judgment_5ab10b6bdc.pdf#page=39), it split *Companies*. Five other full matches for the Companies Act 2006 saved that link.

The table uses PDFium. Joining pages with pypdf gave 178 mentions and 95 links. Once again, only 94 links agreed with the HTML search. You can [compare the readers page by page](downloads/pdf-readers.json).

## Two powers in Northern Ireland

The page break matters for a reason beyond counting. Could the London Borough of Tower Hamlets regulate which members of a committee voted on a planning application? The appellant relied on a Northern Ireland decision. At first sight it dealt with much the same problem.

In [*Hartlands*, paragraphs 111–112](https://www.judiciaryni.uk/files/judiciaryni/decisions/Hartlands%20%28NI%29%20Limited%27s%20Application.pdf#page=35) Scoffield J asked whether the council could exclude an elected member from voting. He found insufficient authority in [section 30(2) of the Planning Act (Northern Ireland) 2011](https://www.legislation.gov.uk/nia/2011/25/section/30/2025-03-26). Read the words about procedures for and following a hearing alongside [his explanation at 123–125](https://www.judiciaryni.uk/files/judiciaryni/decisions/Hartlands%20%28NI%29%20Limited%27s%20Application.pdf#page=39).

In [*Spitalfields*, paragraphs 81–84](https://supremecourt.uk/uploads/uksc_2023_0121_judgment_1ce2c22ed8.pdf#page=23), Lord Sales identifies another Northern Ireland provision that comes much closer to the English one. [Section 37 of the Local Government Act (Northern Ireland) 2014](https://www.legislation.gov.uk/nia/2014/8/section/37/2025-03-26) requires standing orders regulating the council’s proceedings and business. The council in *Hartlands* had not purported to use that power.

The Supreme Court held that Tower Hamlets had the necessary power under [Schedule 12, paragraph 42 of the Local Government Act 1972](https://www.legislation.gov.uk/ukpga/1972/70/schedule/12/paragraph/42/2025-03-26) and section 106. Lord Sales thought the Northern Ireland judge could well have been right about section 30. He withheld endorsement of a wider proposition about local democracy. The judgment leaves open what would have happened under section 37.

Three titles in one case. One power applied, one distinguished and one that the other council might have used. The [index of precedent](decisions.html#uksc-2025-11) records a further difficulty in classifying the treatment of *Hartlands*.

## How often did a title lead to a ruling?

We started with all [130 judgments](decisions.html) in the study. We searched for the same full titles as in the [legislative atlas](graph.html), including the year. We ignored capitalisation, omitted an initial *The* from the search terms and allowed the surrounding punctuation to vary. We kept the words and punctuation inside the title. One judgment citing one instrument ten times still contributes just one link.

A title can sit inside a longer one. See the [2023 amending regulations at paragraphs 130 and 259 of *For Women Scotland*](https://supremecourt.uk/cases/judgments/uksc-2024-0042) and the [2001 order at paragraph 252 of *Hopcraft*](https://supremecourt.uk/cases/judgments/uksc-2024-0157). Each contains the full title of an Act. Removing these three mentions would leave both links intact, because both Acts also appear in their own right.

| Period | Judgments searched | With a title | Different instruments | Links in HTML |
| --- | ---: | ---: | ---: | ---: |
| 2024 | 43 | 17 | 16 | 24 |
| 2025 | 49 | 24 | 26 | 44 |
| 2026 to 1 December | 38 | 18 | 18 | 27 |
| Together | 130 | 59 | 33 | 95 |

We read all 44 links from 2025. For seven, the Court decided a question about the content or application of the instrument itself. A provision can matter in other ways.

| Main use in the reasoning | Links | Example |
| --- | ---: | --- |
| [Direct application](authorities.html?role=direct#register) | 7 | In *Spitalfields* the standing orders depended on the power given to the council. |
| [Part of the reasoning](authorities.html?year=2025&role=route&method=title#register) | 10 | The structure of universal credit matters to a question under EU law. |
| [Comparison](authorities.html?year=2025&role=comparison&method=title#register) | 15 | The two Northern Ireland Acts in *Spitalfields*. |
| [Background](authorities.html?year=2025&role=mention&method=title#register) | 9 | In the embassy case one claim had already been withdrawn. |
| [Conditional answer](authorities.html?role=conditional#register) | 1 | In *Royal Bank of Canada* the treaty decides the appeal first. |
| [Borderline](authorities.html?role=borderline&method=title#register) | 2 | In *U3*, how should the Commission review a security assessment common to both decisions? |

Two tax cases show the value of keeping the words around a citation. In [*Royal Bank of Canada*, paragraphs 114–124](https://supremecourt.uk/uploads/uksc_2023_0101_judgment_92d3643255.pdf#page=34), Lady Rose explains what the majority’s answer under the Corporation Tax Act 2009 **would** have been if the UK had the treaty right to tax the payments. Lord Briggs dissents on the treaty and expressly agrees about section 1313. In [*Dolphin Drilling*, paragraphs 41–42](https://supremecourt.uk/uploads/uksc_2024_0016_judgment_6f5629052c.pdf#page=15) it examines an analogy from the same Act and declines to rule on the meaning of the phrase in that other context.

The distinctions are contestable. We count the [currency of a costs order](authorities.html#uksc-2025-36-uksi-1998-3132) as a direct application of the discretion even though the existence of jurisdiction was common ground. Exclude that use and seven becomes six. In [*U3*, paragraphs 41–42 and 63](https://supremecourt.uk/cases/judgments/uksc-2023-0145), the Court deals with two discretionary powers. Include both as direct applications and seven links in seven judgments become nine links in eight judgments. The page for each link gives the reasons for the choice.

## The date of a judgment is a checkpoint

For each of the seven we took one provision used in the reasoning. We compared its published wording at 1 January 2025, on the day of judgment and at 1 December 2026. Only one of the seven changed **after** judgment. Two others changed between the baseline and judgment. The case files can concern events much earlier than any of those dates.

- In *C G Fry* the Court considers [what a grant of planning permission does, at 61–70](https://supremecourt.uk/uploads/uksc_2024_0108_judgment_f0d130452c.pdf#page=23). Section 70 changes later. The changes concern a [Welsh cross-reference](https://www.legislation.gov.uk/asc/2024/3/schedule/3/paragraph/4/enacted#schedule-3-paragraph-4-9), [development corporations](https://www.legislation.gov.uk/ukpga/2023/55/schedule/17/paragraph/2/enacted#schedule-17-paragraph-2-6) and [joint committees](https://www.legislation.gov.uk/ukpga/2023/55/schedule/8/paragraph/5/enacted). They leave intact the words about granting permission and the reference to other material considerations.
- In the [costs case at 24–25](https://supremecourt.uk/uploads/uksc_2024_0117_judgment_87dad5b653.pdf#page=8), the issue was which currency to use. Rule 44.2 had acquired [special limits on orders against defendants in specified SLAPP claims](https://www.legislation.gov.uk/uksi/2025/106/rule/9/made). They answer a different question.
- In [*Kolicaj*, paragraph 61](https://supremecourt.uk/uploads/uksc_2025_0043_judgment_9526f1bffd.pdf#page=22), the Court itself tells readers what the change means for an earlier case.

That last example is a good test for a service that alerts lawyers to changes.

## The neighbouring section

In February 2025 the Court decided [*N3 and ZA*](https://supremecourt.uk/cases/judgments/uksc-2023-0133). Read paragraphs 83 and 90–93 separately. One concerns the basis for the Home Secretary’s power in the face of possible statelessness. The other concerns the effect of a later determination of citizenship, including a limited protection for enforcement action.

Watch [section 40](https://www.legislation.gov.uk/ukpga/1981/61/section/40/2025-02-26) of the British Nationality Act 1981 alone and no change appears in our three readings. Watch the next section and compare [26 October](https://www.legislation.gov.uk/ukpga/1981/61/section/40A/2025-10-26) with [27 October](https://www.legislation.gov.uk/ukpga/1981/61/section/40A/2025-10-27). Three new subsections appear.

Under the [2025 Act, sections 1 and 2](https://www.legislation.gov.uk/ukpga/2025/25/enacted), an order continues to have effect during the defined appeal period. The statute specifies an appeal against the decision to make the order under section 40A or section 2B of the Special Immigration Appeals Commission Act 1997. The period starts on the later of the day of the appeal and the day of the order. It includes the day of final determination, withdrawal or abandonment. An appeal can still be open after the first decision on it. Subsection (2D) asks whether a decision may still be overturned on further appeal. Disregard the mere possibility of permission to appeal out of time.

This also reaches an appeal brought before 27 October if it had not finished before that day. A database that selects by the initial date of appeal will misclassify some pending appeals. A database that stores a single date for the entire case cannot reliably reconstruct that test.

In December, *Kolicaj* expressly identifies the postponement of the consequence of allowing an appeal. At [74–75](https://supremecourt.uk/uploads/uksc_2025_0043_judgment_9526f1bffd.pdf#page=26) Lord Sales gives a practical reason for spelling out the position in an order. A flag against the whole of *N3* would leave the reader to guess which proposition has been qualified.

## A different kind of date

In [*Simkova*, paragraph 39](https://supremecourt.uk/uploads/uksc_2024_0093_judgment_737d5d3571.pdf#page=19), section 10(1) helps explain how responsibility for a child enters the calculation of universal credit. Read on to [78–81](https://supremecourt.uk/uploads/uksc_2024_0093_judgment_737d5d3571.pdf#page=29). The point is whether to treat a component as a separate benefit.

Someone trying to calculate a historic award from paragraph 39 alone would miss the restriction then in [section 10(1A)](https://www.legislation.gov.uk/ukpga/2012/5/section/10/2025-11-19) and the need to check exceptions. The reference to each child in subsection (1) is compatible with limits elsewhere in the section.

[The 2026 Act, sections 1 and 3](https://www.legislation.gov.uk/ukpga/2026/13/enacted), removes the two-child limit for Great Britain from assessment periods **starting** on or after 6 April 2026. A period beginning on 5 April still calls for the earlier rules, even if most of it falls after 6 April. A period beginning on 6 April crosses the threshold. Neither the date of payment nor the date of the judgment supplies that answer.

## Words that the search needs

The Civil Procedure Rules have a distinctive abbreviation. We searched the 2025 reasons again for *Civil Procedure Rules* without requiring a year, and for *CPR* as a separate word. We read all twelve judgments this found. Only two had the full title with the year. The [ten additional links](authorities.html?method=short#register) include a particularly important caution about paragraph numbers.

Open [*Iconix*, paragraph 95](https://supremecourt.uk/uploads/uksc_2024_0032_judgment_c96eb195e2.pdf#page=37). Rule 52.21(3) occurs in a passage marked 50. That number belongs to *Lifestyle Equities*, quoted inside paragraph 95. Going to paragraph 50 of *Iconix* takes you into a different dispute about marks.

Even an instrument number can mislead. At [paragraphs 53–54 of the disclosure appeal](https://supremecourt.uk/uploads/uksc_2023_0178_judgment_ef067de0eb.pdf#page=24), both the [HTML](https://supremecourt.uk/cases/judgments/uksc-2023-0178) and PDF give 2004/339 for the Environmental Information Regulations. The [made instrument and its regulation 12](https://www.legislation.gov.uk/uksi/2004/3391/made#regulation-12) identify **2004/3391**. The title, operative provision and statutory metadata let a reader recover the missing digit. There is a second reason to check the source. Paragraph 54 quotes the word “exception” correctly and then calls it “exclusion” in the comparison with the Freedom of Information Act. The reasoning at 58 returns to “exception”.

The same difficulty arises in legislation. When we followed section 3 of the Immigration Act 1971 after *U3*, we found [two references to a Scottish section that give different years](references.html). Even a reader who finds the right definition can land on the wrong paragraph.

## What you can check

The [register](authorities.html) gives every observed link, its source pages and the dated comparisons. It distinguishes the full-title search, the extra PDF match and the shorter names. We checked the titles across every alternative HTML page for the same citation. A second pass over the restricted search vocabulary reproduces the counts without distributing the reasons. The [public data](downloads/authorities.json) include the results. The [research archive](downloads.html) includes the working plan, scripts, paragraph checks and statutory XML.

The seven direct applications are readings of the 2025 full-title results. The additional dates for the adjacent section, comparators and difficult examples are deliberate selections. We made no attempt to recover all abbreviated names, read every authority cited by the Supreme Court or estimate what fraction of UK law this court applies. Cases outside 2025 have search results only in this register. An absent title says very little about the importance of an Act.
