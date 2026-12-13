# The citation a tidy dictionary would discard

In [*Potanina v Potanin*, paragraphs 2, 49 and 55][potanina], the same reference to the Appeal Cases, **[2010] 1 AC 628**, appears three times. Twice it follows [2010] UKSC 13. [At paragraph 49][lower] it follows [2009] EWCA Civ 1. A majority vote would throw out the Court of Appeal number.

Open the [first page of *Agbaje*][agbaje]. Both numbers are there. One identifies the Supreme Court’s judgment and the other the decision under appeal. The cover confirms both identities. It leaves the contents and pagination of the printed report open.

This matters if you are building a table to look up one citation from another. A neutral citation identifies a judgment by year, court and number. A law report reference points into a publication. We checked **1,490 places where the two appear side by side** across [130 UK Supreme Court decisions](../README.md) from 2024 to 1 December 2026. Every way of preserving as many of those observations as possible under two simple lookup rules loses the reference at paragraph 49.

## Two ways to read the table

Take a report reference, including its year brackets, volume if present, series and page or report number. Does every occurrence point to the same neutral citation, including the court and division? Then ask the converse within one series. Does a given neutral citation always lead to the same full reference there?

| Starting point | Distinct keys | Seen twice or more | Seen in different judgments | Keys with competing answers |
| --- | ---: | ---: | ---: | ---: |
| Report reference | 1,040 | 232 | 149 | 3 |
| Neutral citation and series | 1,038 | 236 | 152 | 5 |

Only 682 of the 1,490 observations have another occurrence of the same report anywhere in the file. For 485 there is one in a different judgment. Looking the other way, the figures are 688 and 490. An unchallenged answer may simply stand alone.

The eight disagreements involve 21 observations. The [reading notes](readings.json) identify each occurrence by its code in the [register](occurrences.tsv). They also cover fourteen comparisons outside these eight groups. These are AI readings. Independent legal review is outstanding.

### Three report references give competing neutral citations

* **Two courts, one number.** In [*Lifestyle Equities*, paragraphs 82 and 114][lifestyle], the citations to *Fish & Fish* give UKSC and UKHL with the same year, number 10 and report [2015] AC 1229. The [Court’s case record][fish] identifies [2015] UKSC 10. So does [*Brown v Ridley*, paragraph 30][brown]. Checking just the digits would miss this.
* **Two stages.** *Agbaje* is the example above. [Paragraph 49][lower] identifies the lower court expressly. Replacing its citation with the more frequent one would send the reader to a different decision.
* **A known discrepancy.** The [original plan](protocol.md) started from [*Rukhadze*, paragraph 13][ruk]. The liability judgment appears as [2018] EWHC 2018 (Comm). Paragraphs 241, 265 and 314 give 2918, as does the [High Court’s own summary][summary]. All four occurrences give [2019] Bus LR 1166. The plan’s list of passages carrying the report left out [paragraph 265][p265]. The four references fall in three sets of reasons. Checking each set separately would miss the difference.

Removing the four known observations leaves two disagreements in this direction and five in the other. Removing the whole of *Rukhadze* also takes away one side of the *Al Nehayan* comparison below.

### Five judgments have competing references within a series

| Cited judgment | Where to look | What the evidence supports |
| --- | --- | --- |
| *Squire v Shropshire Council* | [*Finch* at 160][f160] and [210][f210] | The [first page of the report deposited with UNECE][squire] prints **36** in its citation and **835** as the opening page. Both answers are useful. |
| *Paul*, Chamberlain J | [*Paul* at 19, 88 and 172][paul] | P19 appears twice and P398 once. [A different report in the same volume][piqr] prints P16 alongside page P343. The same explanation is plausible here. We have yet to verify it against the P19 report. |
| *Bancoult (No 2)* | [*QX* at 73][qx] and [*N3 and ZA* at 27][n3] | [2009] 1 AC 453 and [2009] AC 453 differ only by the volume. |
| *Chartbrook* | [*Tesco* at 5][tesco] and [*Nexus* at 31][nexus] | Both references give the year 2009 and AC page 1101. Only the first supplies volume 1. |
| *Al Nehayan v Kent* | [*Rukhadze* at 320][ruk] and [*Hopcraft* at 97][hop] | The CLC number changes from 21 to 216. [*Times Travel* at 91][times] and [*Tulip Trading* at 71][tulip] also give 216. The printed Commercial Law Cases volume is still to be checked. |

All three report keys disagree within a judgment. Two also disagree within a single set of reasons and one across judgments. *Fish & Fish* counts both within and across. The corresponding figures for the reverse test are two, one and three. These counts refer to keys. A quotation belongs to the enclosing text for locating it. That tells us neither who introduced a discrepancy nor what the judge endorsed.

## Why eight omissions are unavoidable

Join two observations if the rules require one key to return two different answers. There are 13 such links. [Eight of them](Pairs.lean) share no endpoints. Whatever the lookups return, at least one observation at the end of each of those eight links must fail.

To miss just eight, choose one end of each link and nothing else. There are 256 possibilities. Rebuilding both tables shows that **16** choices work. Each preserves **1,482** observations. Every one excludes the Court of Appeal in *Agbaje*, UKHL in *Fish & Fish*, 2018 in *Rukhadze* and P398 in *Paul*. In each case, an additional observation outside those links requires the competing answer. The remaining four groups admit either choice.

Even the unit of counting changes what looks inevitable. [*N3 and ZA*][n3] appears at [a second address][za] with an identical judgment body. Count every URL as a new judgment and the shorter *Bancoult* citation wins two to one. The reference that includes the volume must now be discarded. Across all 161 URLs this exercise retains 1,934 of 1,945 observations in four ways.

**Keep the observations.** A useful index can show both stages of *Agbaje*, distinguish report number from page in *Squire*, and point to the competing forms in *Paul* while the evidence remains incomplete. We made no corrections to the register.

## What a discrepancy check misses

We altered one field at a time in groups that initially agreed. Each trial starts afresh. The value 99999 occurs nowhere in those fields in this file. The figures count trials producing a new disagreement.

| Field replaced | One occurrence | All uses of that key in one judgment | Every use of that key |
| --- | ---: | ---: | ---: |
| Neutral number | 672 / 1,480 | 444 / 1,333 | 0 / 1,037 |
| Report page or number | 677 / 1,479 | 446 / 1,330 | 0 / 1,033 |

That leaves 808 single changes to a neutral number and 802 to a report locator undetected. [Lean checks](Pairs.lean) the exact condition. Starting with one consistent key and changing the answer to one different value, a warning occurs if and only if at least one occurrence changes and at least one stays as it was. These trials describe what the check can see. They supply no estimate of the frequency of real mistakes.

An incomplete citation may escape the test altogether. The citation in [*Shvidler* at 158][shvidler] stops after [2017] UKSC before giving [2017] NI 301. The [cover of *DB*][db] supplies the missing 7. There is no complete pair to compare.

## When another reference arrives

The [chronology study](../chronology/README.md) identified 97 passages in the reasons citing other decisions within the collection. We matched every one by target, occurrence order, HTML block, paragraph and PDF page.

| Date of the cited decision relative to the hearing | Passages with a pair | Citing and cited decisions with at least one pair |
| --- | ---: | ---: |
| Before | 64 / 64 | 62 / 62 |
| Within the hearing interval | 1 / 1 | 1 / 1 |
| After | 25 / 32 | 24 / 29 |

All seven missing pairs are in the last row. Four references to *Tesco* and one to *Nexus* could be filled from later judgments. The earliest paired references here are [*Hayes* at 203][hayes] and [*Mitchell* at 72][mitchell]. Neither was in this collection by the date of the passage it would supplement. For *Stevens* in [*Hopcraft* at 69][hop] and *Akbars Restaurant* in [*Avon Freeholds* at 46][avon], there is no such pair by the cut-off.

This is a small, selected set. Repetition matters, the observation window ends, and the timing of the underlying reports is unknown. A later citation tells us when we saw a pair in these judgments. It cannot date publication or identify what the parties had available.

[Methods, source checks and replay instructions](replay.md) · [All results](results.json) · [Original plan](protocol.md)

[potanina]: https://supremecourt.uk/cases/judgments/uksc-2021-0130
[lower]: https://supremecourt.uk/uploads/uksc_2021_0130_judgment_eaf206470d.pdf#page=16
[agbaje]: https://supremecourt.uk/uploads/uksc_2009_0034_judgment_e5add63909.pdf#page=1
[lifestyle]: https://supremecourt.uk/cases/judgments/uksc-2021-0147
[fish]: https://www.supremecourt.uk/cases/uksc-2013-0133
[brown]: https://supremecourt.uk/cases/judgments/uksc-2024-0044
[ruk]: https://supremecourt.uk/cases/judgments/uksc-2023-0062
[summary]: https://www.judiciary.uk/wp-content/uploads/2019/03/Recovery-Partners-Summary.pdf#page=1
[p265]: https://supremecourt.uk/uploads/uksc_2023_0062_judgment_a35adc34ac.pdf#page=93
[f160]: https://supremecourt.uk/uploads/uksc_2022_0064_judgment_c3d44bb244.pdf#page=46
[f210]: https://supremecourt.uk/uploads/uksc_2022_0064_judgment_c3d44bb244.pdf#page=60
[squire]: https://unece.org/fileadmin/DAM/env/pp/compliance/C2018-156/Correspondence_with_the_Party_concerned/frPartyC156_22.10.2019/6_Squire.pdf#page=1
[paul]: https://supremecourt.uk/cases/judgments/uksc-2022-0038
[piqr]: https://www.devereuxchambers.co.uk/assets/docs/general/Marshall_v_Schembri_2020_PIQR_P16.pdf#page=2
[qx]: https://supremecourt.uk/uploads/uksc_2022_0181_judgment_ad5bc87722.pdf#page=28
[n3]: https://supremecourt.uk/cases/judgments/uksc-2023-0133
[za]: https://supremecourt.uk/cases/judgments/uksc-2023-0165
[tesco]: https://supremecourt.uk/cases/judgments/uksc-2022-0133
[nexus]: https://supremecourt.uk/cases/judgments/uksc-2022-0180
[hop]: https://supremecourt.uk/cases/judgments/uksc-2024-0157
[times]: https://supremecourt.uk/uploads/uksc_2019_0142_judgment_906bbad04b.pdf#page=38
[tulip]: https://www.judiciary.uk/wp-content/uploads/2023/02/Tulip-v-Van-Der-Laan-judgment-030223.pdf#page=16
[shvidler]: https://supremecourt.uk/uploads/uksc_2024_0045_0055_judgment_b490db4480.pdf#page=45
[db]: https://supremecourt.uk/uploads/uksc_2014_0231_judgment_63e5897af4.pdf#page=1
[hayes]: https://supremecourt.uk/cases/judgments/uksc-2024-0087
[mitchell]: https://supremecourt.uk/cases/judgments/uksc-2024-0075
[avon]: https://supremecourt.uk/cases/judgments/uksc-2025-0170
