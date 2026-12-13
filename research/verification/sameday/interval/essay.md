# Two calculations, one release date

A prison service example gives an original release date of 14 March. The person is arrested on 15 April. The calculation says to add 202 days and gives a new date of 2 November. Put that addition into a spreadsheet and you get **3 November**.

The instruction counts 15 April itself as day one. There is a second, less obvious trap. Two rules can give the right answer for 2 November while disagreeing about when the sentence ends.

## Counting the first day

The figures come from [example 7 of the March 2026 prison instruction](https://assets.publishing.service.gov.uk/media/69c6b3c543217762153609fa/psi_04-2013_Revised_March_2026_Early_Removal_Scheme_clean_version_-_FINAL.pdf#page=25). It gives 24 August 2021 as the day the prisoner left prison. Count from the following morning through 14 March 2022. There are 202 dates. Use them up from 15 April 2022, including that Friday. The last falls on 2 November.

Now try the approach illustrated by [example 6](https://assets.publishing.service.gov.uk/media/69c6b3c543217762153609fa/psi_04-2013_Revised_March_2026_Early_Removal_Scheme_clean_version_-_FINAL.pdf#page=24) for a different group. Count only the whole days strictly between leaving prison and returning to custody. There are 233. Move 14 March forward by that many days. The result is 2 November again.

There is no suggestion that example 6 governs example 7. Holding the inputs fixed lets us ask **what evidence would tell the two calculations apart**.

## Watch the second date

Call the first rule the *balance*. It counts the days still to serve, counting the first day back. If that would take the person past the original sentence expiry, it stops there.

Call the other rule the *delay*. It pushes both the scheduled release date and the expiry date forward by the whole days away. Assume all those days qualify.

Imagine leaving on day 1, with release originally due on day 5 and expiry on day 8. Return on day 4. The four days of balance run from day 4 to day 7. The two days of delay also move release to day 7. **Expiry stays at day 8 under one rule and moves to day 10 under the other.**

## A result that holds beyond the examples

Before the cap, the release dates always agree. The balance measures from departure to the scheduled date, then counts from the day back. The delay measures from departure to the day back, then counts from the scheduled date. The first counts the return day as day one. The second leaves that day out of the delay. Both arrive at the same sum of the two later dates, less the departure date and one day.

The cap separates the release dates only when the delay exceeds the interval from scheduled release to expiry. The excess gives the exact difference. Both endpoints agree only when the person returns the very next day.

We proved those results in [Lean](downloads/Dates.lean) for ordered whole dates with return before expiry and with the scheduled release after departure and no later than expiry. A second program counted one day at a time. It agreed on **8,190 sets of dates**, including stretches across a leap day and New Year. In 3,861 sets the release dates agreed and the expiry dates differed. Those counts describe deliberately chosen tests.

## Which day did the law mean?

Here is the limit of that proof. [Former section 261(6)](https://www.legislation.gov.uk/ukpga/2003/44/section/261/2022-06-27#section-261-6) starts the outstanding period with removal from the **United Kingdom**. The instruction counts from the day after leaving **prison**. Example 7 gives no separate date of UK departure.

Hold the last day at 14 March. If both ends of the statutory period count, departure from the UK on 24, 25 or 26 August gives 203, 202 or 201 days respectively. An overnight transfer makes the two counts coincide. The choice of end date could itself depend on whether any intervening days counted towards the sentence.

An [earlier example](https://webarchive.nationalarchives.gov.uk/ukgwa/20220704032646id_/https://assets.publishing.service.gov.uk/government/uploads/system/uploads/attachment_data/file/1083184/psi-04-2013-early-removal-scheme-release-foreign-national-prisoners.pdf#page=25) actually names UK departure, on 13 March 2009. It gives 222 days to 21 October. There are 223 dates including both ends. The example is consistent with crediting departure day. It gives no separate prison date or explanation of the convention.

On return, the old subsection (2) starts the further period at entry. Arrest might be later. The rules about [time unlawfully at large](https://www.legislation.gov.uk/ukpga/Geo6and1Eliz2/15-16/52/section/49/2022-06-27) can already account for an interval. Adding it again could double count it. A calculation for a real case needs the legal basis of detention, the relevant directions and the original sentence records.

## What we checked against the instructions

We traced [four editions of the guidance](downloads/guidance-editions.json). Two PDF readers agreed on the text of all 21 pages checked after lowercasing and removing white space. A separate transcription of [eight illustrations](downloads/guidance-examples.json) reproduced the return arithmetic in all 18 appearances.

In [example 8](https://assets.publishing.service.gov.uk/media/69c6b3c543217762153609fa/psi_04-2013_Revised_March_2026_Early_Removal_Scheme_clean_version_-_FINAL.pdf#page=27) a period ends in the year “20222”. We kept that field separate and used the independently printed date of 16 April 2022. The calculation first credits the arrest day towards a 260-day balance. It then adds a further 186 whole days after release in error to **both** endpoints.

That is the distinction to preserve in a record. Keep both removal events, entry, custody, any further interruption and both resulting dates. A single release date can pass every check you have written for it.

[Read the legal question about the overnight stay](departure.html) · [Inspect all 14 checked statements and the comparison results](downloads/calendars.json)
