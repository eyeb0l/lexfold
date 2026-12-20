# Which £5 million?

At 4.19 pm on 14 February 2025 East Suffolk Council published two corrections to the same award notice. Both gave a new value of £5 million. Could a clerk file one and ignore the other?

**No.** One concerned the procurement. The other concerned a contract. To find a repeated instruction, the clerk would have to look back six minutes.

## Three notices, two fields

The [original award](https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages/005205-2025?limit=100&updatedTo=2026-12-01T23:59:59) for a recruitment partner put £777,245.37 against the procurement and the same figure against the contract. The contract already had a third figure, an **estimate** of £5 million. Search for that number alone and it looks as if nothing changed.

| Notice on 14 February | Time in the data feed | Field named in the correction | Old entry as printed | New entry |
| --- | --- | --- | --- | --- |
| [005234](https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages/005234-2025?limit=100&updatedTo=2026-12-01T23:59:59) | 16:13:02 | V.2.4 · contract total | 777245.37 | 5000000.00 |
| [005237](https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages/005237-2025?limit=100&updatedTo=2026-12-01T23:59:59) | 16:19:03 | II.1.7 · procurement total | 777.245.37 | 5000000.00 |
| [005238](https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages/005238-2025?limit=100&updatedTo=2026-12-01T23:59:59) | 16:19:29 | V.2.4 · contract total | 777245.37 | 5000000.00 |

Group by the minute and you get two piles. **Both are wrong.** The first and third notices have identical instructions, down to the bytes between the change tags in the published XML. The middle notice belongs on its own. It also has two stops in the old figure. The original supplies a plausible reading. Preserve both entries and flag the difference for a person to resolve.

Suppose a report refers to the contract value. Keep the award number, contract 2233-PPT-O, field V.2.4, both corrections to it and a record of the version used. Keep the procurement figure separately. None of those entries tells the reader how much the council paid or why it chose that supplier.

## A deadline that reappeared seven times

The [same procurement](https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages/ocds-h6vhtk-0446dd?limit=100&updatedTo=2026-12-01T23:59:59) contains ten corrections in all. The other seven point back to the [invitation](https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages/007526-2024?limit=100&updatedTo=2026-12-01T23:59:59) of **8 March 2024**. Each moves the tender deadline from noon on 12 April to noon on 26 April 2024. The same change appears twice on 3 April 2024, three times on 14 February 2025 and twice on 20 February 2025.

There are seven publications to retain and one distinct instruction in the fields checked. The evidence does not explain the repetition. Applying a fortnight’s extension seven times would invent a date.

There is another trap. The invitation’s release date in the data feed is 20 February 2025 at 12:10:21 GMT, the exact time on [the last correction](https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages/006150-2025?limit=100&updatedTo=2026-12-01T23:59:59). Sorting on that date would put the invitation **after the award**. Its own publication number, date and place in the daily archive establish the earlier publication. For a rule that turns on [submission for publication](unpaired.html#which-notice-went-out), the council would still need evidence of when it sent the notice.

## Which lot?

Hull City Council’s [correction](https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages/080117-2025?limit=100&updatedTo=2026-12-01T23:59:59) says lot 42. Here is what a reader finds in the [award](https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages/057690-2025?limit=100&updatedTo=2026-12-01T23:59:59).

| Work described in the title | Lot number in the description | Lot number in the award | Contract number | Original total |
| --- | --- | --- | --- | --- |
| Construction plant | 1 | 42 | 1 | £88,000 |
| Logistics and warehousing | 4 | 43 | 5 | £76,500 |

Searching the descriptions for lot number 42 finds neither. The printed award number and the full title identify the construction course. On the other course even the contract number and the description number differ. The data feed supplies no direct link from either award to its lot.

The correction changes **two lines** for lot 42, the estimate and the total. Each moves from £88,000 to £132,000. The council describes **one uplift of £44,000** for a variation. It gives no replacement for the £164,500 procurement total in the award. Leave that field alone. An explanation of an uplift also leaves open what authorised the variation.

## Which end date?

A [January 2026 correction](https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages/000595-2026?limit=100&updatedTo=2026-12-01T23:59:59) to an NHS purchasing system for simulation and related technologies changes 26 March 2026 to 27 March 2028. Can the reader confirm the old date from the [original notice](https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages/024186-2023?limit=100&updatedTo=2026-12-01T23:59:59)?

The duration field gives 48 months. Its counterpart in the data feed gives 1,440 days. Neither supplies the old calendar date. The original deadline of **3 September 2027** is for receiving tenders. Copying that into a box for expiry would answer the wrong question.

For a system within [regulation 5(4)(b)](https://www.legislation.gov.uk/uksi/2024/716/2026-12-01#regulation-5-4-b), the period of validity cannot be changed after 23 February 2026 and ends by the end of 23 February 2029. The correction was published on 6 January 2026. That tells us what was announced. Establishing when and how the period was validly changed needs the underlying records. [Test a later review of the system](PR-01.html).

## What can go in the report?

Where the old rules still require a report, [regulation 84(3)](https://www.legislation.gov.uk/uksi/2015/102/regulation/84/2025-02-23) permits a reference to information in the award notice. [The duty to document decisions](unpaired.html#which-record-must-it-keep) remains. The field checks here are a proposed way of keeping that reference useful. A change notice alone cannot settle what the decision file ought to say.

On 15 December 2026 we compared the [daily XML archives](https://www.gov.uk/government/publications/open-contracting) with the [Find a Tender data feed](https://www.find-tender.service.gov.uk/Developer/Documentation). We took all 12 releases returned for East Suffolk’s procurement and the two named pairs for Hull and the NHS. The [query limit on updates](https://www.find-tender.service.gov.uk/apidocumentation/1.0/GET-ocdsReleasePackages) was 1 December at 23:59:59. These are two exports of the same service. They agree with the particulars transcribed from four earlier PDF readings. We could not check the page numbers against the PDF files.

[Inspect the 16 pairs, source addresses and comparisons](downloads/corrections.json).
