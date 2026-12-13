# Which paragraph 31?

After hearing Natalia Potanina alone, an English judge gave her permission to bring a claim. After hearing both sides he took it away. [The Court of Appeal put his first answer back in force](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=3).

The couple had [divorced in Russia](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=5). Before Ms Potanina could apply to an English court for a financial award, she needed [the court’s permission under section 13 of the Matrimonial and Family Proceedings Act 1984](https://www.legislation.gov.uk/ukpga/1984/42/section/13). Could Mr Potanin challenge the strength of her case for permission? Or did he first have to show that the judge had been materially misled in his absence?

To explain how that extra hurdle came about, Lord Leggatt took readers of *Potanina v Potanin* to **paragraph 31** of *Agbaje*. He did so twice. The two passages say different things.

## Two courts, two answers

Start at [paragraph 49 of *Potanina*](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=16). The reference to *Agbaje* begins with **[2009] EWCA Civ 1**. This is a neutral citation. The year, court and number identify a judgment of the Court of Appeal of England and Wales, Civil Division. What follows, **[2010] 1 AC 628**, sends you to volume 1 of the 2010 *Appeal Cases*, page 628.

In [paragraph 50](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=17) Lord Leggatt quotes paragraph 31 of that judgment. Lord Justice Ward thought that arguing the merits at the permission stage almost always wasted time and money.

Now try [paragraph 55](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=18). Same report, same page. This time the neutral citation is **[2010] UKSC 13**. Follow [the second quotation](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=19) back to [Lord Collins’s paragraph 31](https://supremecourt.uk/uploads/uksc_2009_0034_judgment_e5add63909.pdf#page=11). He recognises the court’s power to set aside an order made after hearing one side alone. Two paragraphs later he [suggests postponing the challenge](https://supremecourt.uk/uploads/uksc_2009_0034_judgment_e5add63909.pdf#page=12) until the full hearing unless the other side can deliver a “knock-out blow”.

The [cover of *Agbaje*](https://supremecourt.uk/uploads/uksc_2009_0034_judgment_e5add63909.pdf#page=1) gives both numbers. The Supreme Court was hearing an appeal from the Court of Appeal. It restored the financial award that the lower court had overturned. Both courts made their comments about permission in passing. The cover settles which judgment is which. It cannot tell us how much of either judgment appeared in the printed report.

In *Potanina* the point mattered directly. [At paragraph 98](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=32) the Supreme Court majority held that the judge had to decide the permission question afresh after hearing both sides. Mr Potanin needed no knock-out blow. Whether the judge should still have granted permission was one of [two issues sent back to the Court of Appeal](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=34).

## What a single answer costs

Imagine building an index. Type in a full report reference and get back one neutral citation. Go the other way, supplying the neutral citation and the name of a report series, and get back one reference in that series. A judgment can appear in several series.

We found [**1,490 places**](downloads/report-entries.tsv) where the two citations sit together in 130 UK Supreme Court judgments from 2024 to 1 December 2026. We counted each appearance, using one web edition per decision. We looked for five court abbreviations and 56 report series. Incomplete citations and those separated by other words fall outside the count.

Three report references lead to competing neutral citations. Five neutral citations lead to competing references within a series. These eight groups account for 21 entries. One discrepancy, between case numbers [2018](https://supremecourt.uk/uploads/uksc_2023_0062_judgment_a35adc34ac.pdf#page=6) and [2918](https://supremecourt.uk/uploads/uksc_2023_0062_judgment_a35adc34ac.pdf#page=85) in *Rukhadze*, prompted the study.

Pick two entries that disagree from each group. We can do that without using any entry twice. Our index must lose at least one entry from each pair, so at least eight in all. To lose exactly eight, we have two choices per pair. That gives 256 possibilities. A Python program tried every choice against the full register. Only [**16**](downloads/report-index.json) leave the remaining **1,482** entries consistent in both directions.

All 16 discard the Court of Appeal in *Agbaje*. Look back at [paragraph 2 of *Potanina*](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=3). Like paragraph 55, it gives the Supreme Court number. Keeping the entry at 49 would cost us both the others. We gave the eight pairs and the additional conflicts to [the proof assistant Lean](proof-library.html#pairs). It checked that any index obeying both rules and keeping 1,482 entries must drop the one at 49. Three more entries are forced out in the same way.

Sometimes the same two-to-one vote gets the right answer. In *Lifestyle Equities*, compare [paragraph 82](https://supremecourt.uk/uploads/uksc_2021_0147_0150_judgment_e07b3b6f6a.pdf#page=29) with [114](https://supremecourt.uk/uploads/uksc_2021_0147_0150_judgment_e07b3b6f6a.pdf#page=39). The second calls *Fish & Fish* a Supreme Court decision in the very sentence that gives it the House of Lords abbreviation, UKHL. [*Brown v Ridley*](https://supremecourt.uk/uploads/uksc_2024_0044_judgment_updated_6_march_2025_237329f8bf.pdf#page=13) gives UKSC a second vote. The [Court’s own record](https://www.supremecourt.uk/cases/uksc-2013-0133) confirms [2015] UKSC 10.

## Is it a page or a report number?

In *Finch*, two judges cite the same planning case about the smell and dust from spreading poultry manure. Both give [2019] EWCA Civ 888 for *Squire v Shropshire Council*. [Paragraph 160](https://supremecourt.uk/uploads/uksc_2022_0064_judgment_c3d44bb244.pdf#page=46) gives [2019] Env LR **36**. [Paragraph 210](https://supremecourt.uk/uploads/uksc_2022_0064_judgment_c3d44bb244.pdf#page=60) gives [2019] Env LR **835**.

Both numbers are on [the first page of the report](https://unece.org/fileadmin/DAM/env/pp/compliance/C2018-156/Correspondence_with_the_Party_concerned/frPartyC156_22.10.2019/6_Squire.pdf#page=1). The report citation gives 36. The opening page is 835. We checked the indexed text of that page because direct access was restricted. An index with separate spaces for report number and page can keep both.

It is tempting to make the same entry for *Paul*. The Supreme Court gives [P19](https://supremecourt.uk/uploads/uksc_2022_0038_0044_0049_judgment_128806ffb7.pdf#page=50) and [P398](https://supremecourt.uk/uploads/uksc_2022_0038_0044_0049_judgment_128806ffb7.pdf#page=28) for the same High Court judgment. [BAILII lists both forms](https://www.bailii.org/ew/cases/EWHC/QB/2020/1415.html) above the same judgment. In the same volume a [different case](https://www.devereuxchambers.co.uk/assets/docs/general/Marshall_v_Schembri_2020_PIQR_P16.pdf#page=2) carries P16 and P343 on one page. We have yet to verify the opening page of the report of *Paul*.

## What can agreement tell us?

Of 1,040 distinct report references, **808 appear just once**. Try changing the judgment number beside one of them. There is nothing to contradict it.

We tried this one entry at a time wherever the report gave a consistent answer, substituting 99999 and starting afresh each time. The check caught 672 of 1,480 changes. Change every occurrence for a given report in the same way and the check catches none.

These experiments cannot tell us how often people make mistakes. The proof checks the consequences of our indexing rules. The [readings of the disputed passages](downloads/report-readings.json) are AI assessments and still await independent legal review.

If your note says only *Agbaje*, [2010] 1 AC 628, paragraph 31, add the court. You can open the wrong judgment, find the right paragraph number and still be reading about exactly the right subject.

There is a [third paragraph 31](https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=11). In *Potanina* itself, that is where Lord Leggatt says it is “patently unfair” to deny someone affected by an order any chance to explain why it should never have been made.
