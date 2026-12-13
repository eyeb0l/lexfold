# When the words disappear

An employee moves from the Housing Corporation to a new employer. Does the clock on their length of service start again?

Follow the reference in the Housing Act 1988. For someone taking up an offer under paragraph 9, the next paragraph counted the old service towards the new employment and preserved continuity for the purposes of the Employment Rights Act 1996.

That is what you can read on [31 October 1998](https://www.legislation.gov.uk/ukpga/1988/50/schedule/5/paragraph/10/1998-10-31). Advance one day to [1 November](https://www.legislation.gov.uk/ukpga/1988/50/schedule/5/paragraph/10/1998-11-01). All you get of the paragraph is a line of dots. The note records the repeal of the schedule.

Now go to [1 January 2025](https://www.legislation.gov.uk/ukpga/1988/50/schedule/5/paragraph/10/2025-01-01). The dots are still there. Yet a search of the publisher’s structured text for **that same day** finds the old rule, including the name of the 1996 Act.

## The cost of one extra step

Try [the direct route in the atlas](atlas.html?from=ukpga%2F1988%2F50&to=ukpga%2F1996%2F18&mode=core#trace). It is one step because the search sees the words. The [passage behind that result](atlas-ukpga-1988-50.html#to-ukpga-1996-18) now gives you both dates.

Require the [words on the dated page](atlas.html?from=ukpga%2F1988%2F50&to=ukpga%2F1996%2F18&mode=html#trace). The shortest route takes two steps, through the Social Security Contributions and Benefits Act 1992. Look at what the two steps say. [Section 41A](atlas-ukpga-1988-50.html#to-ukpga-1992-4) concerns rent and housing benefit. [Section 6(6)](atlas-ukpga-1992-4.html#to-ukpga-1996-18) concerns National Insurance contributions. The route gives us **no answer** about the employee’s accrued service after repeal. For that we would need the transfer history and the relevant transitional provisions and savings.

The same thing happened to a second reference to the Employment Rights Act, this time about staff moving from the Nature Conservancy Council or the Countryside Commission. Compare [30 September 2006](https://www.legislation.gov.uk/ukpga/1990/43/schedule/10/paragraph/15/2006-09-30) with [1 October](https://www.legislation.gov.uk/ukpga/1990/43/schedule/10/paragraph/15/2006-10-01). The [detour from the Environmental Protection Act 1990](atlas.html?from=ukpga%2F1990%2F43&to=ukpga%2F1996%2F18&mode=html#trace) goes through the Local Government Act 1972.

Those were the only two direct links lost in this check. Both have a replacement of length two. So a route still exists between every pair we could previously connect. The [full calculation](downloads/detours.json) finds **25 journeys that each cost one extra step**. These are shortest paths in a set of 61 instruments. We have no evidence that people follow them.

Why can two missing links cost at most one step here? Both end at the **same Act**. A shortest route cannot visit it twice. If it did, we could cut out the journey between the two visits. So at most one of the missing links needs a replacement. With two different destinations that argument fails.

The [proof in Lean](proof-library.html#detours) checks this argument and the two encoded maps. It cannot check our reading of the Housing Act.

## A missing link can mean two different things

We opened every provision behind the atlas’s **1,853** full-title matches. That meant 1,366 dated pages. We looked for the words either side of the title as well as the title itself. We left out explanatory notes, amendment notes and the site’s navigation.

| Where the excerpt could be found on 1 January 2025 | Mentions |
| --- | ---: |
| At the requested paragraph marker | 1,797 |
| In the provision, but the marker was missing | 40 |
| Nowhere in the body of the provision | 16 |

For example, the computer address for the definition of “the Act” ends in `regulation-2-1`. The [fees regulations](https://www.legislation.gov.uk/uksi/2004/3391/regulation/2/2025-01-01) display the definition. It names the Freedom of Information Act 2000. The page lacks that marker. We keep the reference and open the regulation.

For all 16 in the last row the dated text shows dots and a repeal note. **In every case** we found the excerpt at the marker on the day before the recorded end. On the end date itself the dots were there. Fourteen of the missing mentions supported five links that we could still make on other evidence.

## What the dates predict

Here is a tempting shortcut. If the structured text gives a provision an end date that has passed, drop its titles. This removes every one of the 16. It also removes a seventeenth.

[Paragraph 11(5) of Schedule 4A to the Immigration Act 1971](https://www.legislation.gov.uk/ukpga/1971/77/schedule/4A/paragraph/11/2025-01-01) refers to the Criminal Justice Act 2003. The end date in the XML is **31 May 2016**. The page’s timeline calls that version superseded. Yet that is also the day the amendment note says the paragraph was *inserted*. The [page for that day](https://www.legislation.gov.uk/ukpga/1971/77/schedule/4A/paragraph/11/2016-05-31) and the page for 2025 both carry the words. The previous day’s request returned a missing-page response. That response proves nothing about what the law said then.

A later start raises the opposite problem. You can already read the reference to the Companies Act 2006 in [section 22 of the Procurement Act 2023](https://www.legislation.gov.uk/ukpga/2023/54/section/22/2025-01-01). Look above it. The date on the heading is 24 February 2025. Compare [23 February](https://www.legislation.gov.uk/ukpga/2023/54/section/22/2025-02-23) with [24 February](https://www.legislation.gov.uk/ukpga/2023/54/section/22/2025-02-24). The heading disappears and the reference stays.

We saw that pattern for **18 mentions in 15 provisions**. Fourteen provisions were in the Procurement Act and one was in the [Financial Services and Markets Act 2023](https://www.legislation.gov.uk/ukpga/2023/29/schedule/2/paragraph/50/2025-01-01). That last one has a much later date, 6 July 2026. Searching for the separate XML label *Prospective* would miss all 18. It picks up a different 22.

## Two ways to keep 1,797 mentions

Suppose you want working paragraph links. Keep only the 1,797 excerpts found at the requested marker. Suppose instead that you want to read what the page shows without a *Prospective* or *Valid from* warning. Start with the 1,837 visible excerpts and set aside those 40 warnings.

You get exactly the same count and **40 different choices on each side**. One keeps the fees definition. The other keeps the procurement rule. The consequences extend well beyond the paragraphs in dispute.

| Evidence for a title | Direct links | Pairs connected in one or more steps |
| --- | ---: | ---: |
| Original XML | 358 | 2,767 |
| Words on the page | 356 | 2,767 |
| Words at the marker | 339 | 2,609 |
| Words on the page without either start warning | 341 | 2,713 |

Each row keeps the publisher’s separate citation tags. A pair has a direction, so getting from A to B need not get you back. There are 53 pairs reachable only with the marker rule and 157 only with the warning rule, comparing the last two rows. Neither rule can settle when a provision applies.

## Which address should travel with a quotation?

Keep the instrument, provision, edition date and words together. In all seven pages from Acts of the Northern Ireland Assembly and all four from Northern Ireland Orders in Council in this check, the page’s own suggested permanent address drops the initial `/ni`. That changes the host name. The link to the dated XML preserves the full path.

We found the same omission in the six complete Northern Ireland Acts in the 2025 collection and two separately chosen statutory rules. We did not follow the altered addresses. The atlas keeps the official address we checked. We cannot tell from the files how often software relies on the other one.

The [excerpt register](downloads/dated-excerpts.json) records the matches and competing tests. The [date comparisons](downloads/title-dates.json) give the preceding and following pages, including the failed request. The [Northern Ireland comparison](downloads/canonical-check.json) records the separate checks on address labels. The [earlier study](graph.html) asks what a search for titles misses altogether.
