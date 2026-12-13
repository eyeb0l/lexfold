# Two convictions on the same day

Take two files in England and Wales. Both record a conviction on 1 December 2020. Both come before the court on 2 December. In the first, the offence was committed on 13 April 2020. In the second it was committed the next day.

**The Sentencing Code gives the same starting point in both files. The surcharge table gives two different figures.** If one individual committed both offences and the court deals with them together, there is a third question. Which of the two tables survives?

For this example the person was at least 18 at the time of each offence. Assume the court can make an ordinary [conditional discharge under section 80](https://www.legislation.gov.uk/ukpga/2020/17/2025-01-01#section-80) in each case. Change that to an **absolute** discharge and section 42(5)(a) takes the disposal outside the duty. Even with a conditional discharge the table gives only a starting figure. [Sections 42](https://www.legislation.gov.uk/ukpga/2020/17/section/42/2025-01-01) and [43 of the Sentencing Act 2020](https://www.legislation.gov.uk/ukpga/2020/17/section/43/2025-01-01) separate the duty from the power to prescribe amounts. Under section 42(3), for example, the court must reduce the surcharge, if necessary to nil, where an offender cannot afford both it and the proper amount under a compensation order the court considers appropriate. That priority also applies to unlawful profit orders and slavery and trafficking reparation orders.

## Start with each conviction

Under [section 2](https://www.legislation.gov.uk/ukpga/2020/17/section/2/2025-01-01), a conviction **before** 1 December 2020 excludes the Code. That excludes neither file. The date comes from [section 416](https://www.legislation.gov.uk/ukpga/2020/17/section/416/2025-01-01) and [regulations 2 and 4(1) of the commencement instrument](https://www.legislation.gov.uk/uksi/2020/1236/made).

Now change the first conviction to 30 November. The earlier provisions corresponding to the Code continue to apply when the court deals with the offence. They also continue to apply in later dealings about a sentence for it. Even a direction to treat the person as just convicted cannot dislodge that protection. One answer for the entire hearing would now be wrong.

[The proposed redraft](DR-SENT-01.html#words) states directly what continues. We modelled both readings. They agree for both kinds of dealing, including where the court must treat the person as just convicted. We had to supply one important instruction for handling records ourselves. If the original date is missing, stop and find it. The date on a new court order cannot fill the gap.

## Where the £1 comes from

Return to the two convictions on 1 December. Follow [article 4 of the 2012 Order](https://www.legislation.gov.uk/uksi/2012/1696/2025-01-01) to table 2. The page for 1 January 2025 shows £26. To use the right table, work back through the instruments that replaced it.

| Earliest offence in the group | Adult conditional discharge | Read the schedule with its saving |
| --- | --- | --- |
| 28 June 2019 to 13 April 2020 | £21 | [2019 Order, articles 1–3](https://www.legislation.gov.uk/uksi/2019/985/made) |
| 14 April 2020 to 15 June 2022 | £22 | [2020 Order, articles 1–3](https://www.legislation.gov.uk/uksi/2020/310/made) |
| 16 June 2022 to 1 January 2025 | £26 | [2022 Regulations, regulations 1–3](https://www.legislation.gov.uk/uksi/2022/584/made) |

These are the limits of this comparison. Earlier offences can bring in older tables. The 2019 Order also corrected the [original wording of article 4](https://www.legislation.gov.uk/uksi/2012/1696/made). A person who was exactly 18 is included.

The 2022 change had yet to happen at the example hearing. The April 2020 change had happened. It leaves the old table in place for a single earlier offence or, when several are dealt with together, if **at least one** was earlier.

Taken alone the first file gives £21 and the second £22. Together they select the £21 entry, whichever offence appears first in the file. Article 4(2)(a) deals with multiple disposals that have the same amount in the selected table. There is no addition of £21 and £22. The [Sentencing Council’s table](https://sentencingcouncil.org.uk/about-sentencing/types-of-sentence/other-orders-made-on-sentencing/what-is-the-surcharge/) gives the same sequence of dates and amounts.

## A saving outside the list

There is a serious objection to that answer. The point of the new Code was to sweep away many old transitions. [Section 1(2)–(7) of the pre-consolidation Act](https://www.legislation.gov.uk/ukpga/2020/9/section/1/2025-01-01) can move a transition to before the event that would have triggered the older law. Why does the April saving survive?

[Schedule 1, paragraph 6](https://www.legislation.gov.uk/ukpga/2020/9/schedule/1/2025-01-01) protects the 2019 saving in so far as it concerns the new table. The schedule does not list the 2020 saving. Stopping there misses a second route. Section 1(5)(b) allows exceptions by regulations. [Regulation 2 of the Exception Regulations](https://www.legislation.gov.uk/uksi/2020/1081/made) expressly protects article 3 of the 2020 Order. [Section 5(3)](https://www.legislation.gov.uk/ukpga/2020/9/section/5/2025-01-01) brings the regulations into force immediately before consolidation and limits their effect by conviction date.

There is a final connection to check. The older tables refer to the former conditional discharge power. [Schedule 24, paragraphs 404–407 and 447 of the Sentencing Act](https://www.legislation.gov.uk/ukpga/2020/17/2025-01-01#schedule-24-paragraph-407) carry the 2012 Order across to the Code for convictions from 1 December. Paragraph 407(3)(a) deals specifically with the reference in table 2.

## How much of the date do we need?

Suppose the hearing is now on 1 January 2025. The evidence puts the earliest offence somewhere between 16 and 30 June 2022. Both ends select £26, so the uncertainty cannot change the table. Move the earliest possible day back to 15 June. The choice between £22 and £26 is now unresolved.

We proved that this endpoint test works for every closed range in the model. Adding an offence can keep the current table or revive an earlier one. It can never select a newer one. The [proofs](downloads/Entries.lean) and [comparison record](downloads/convictions.json) cover those claims and the separate section 2 question. Nine deliberate errors each have a concrete counterexample.

For the [reform proposal](LX-CRIM-01.html), that suggests a test worth running before changing a word of the Act. Give readers the two files. First ask which convictions section 2 excludes. Then ask them to find the separate exception protecting article 3. If a clearer subsection helps with the first question alone, the missing aid may be a route to the regulations.
