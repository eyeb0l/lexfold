# If you open the judgment, how much does the search buy you?

The [earlier search](../README.md) found forms of *overrule* in six judgments in 2025. Only one of the six supplied a direct example in the matched words. **Opening those six judgments and looking elsewhere in the reasons changes the answer to six.** Both readings found an example in each. Even the wider list of 21 leaves out eight judgments on which both readings found an example.

Start with [the car finance appeal](essay.md). [The results](results.json) keep all 260 original answers with the search decisions, the authority, reasons, support and numbered paragraphs. To follow a particular answer back to the Court, the key is the judgment’s year and UKSC number. Use the same key or full citation in the [page register](locations/README.md) and [review](review/README.md).

## Design

The [plan](protocol.md) was written before these assignments. The editor knew the previous results. The file hashes in [seals.json](seals.json) allow a later comparison with the preserved versions. This was an internal exercise with no external registration or prospective sample. The 49 judgments from 2025 form the main series. We repeated the exercise on 43 from 2024 and 38 from 2026 through 1 December, using the [same collection](../protocol.md). A joined appeal counts once per neutral citation.

Six AI assignments, one for each year and medium, followed one question. Does a majority in these reasons reject an earlier court’s identifiable legal proposition? A dictum can qualify. An adverse order alone cannot. We asked for one example or the closest comparison and withheld the previous decisions and search lists. The HTML route followed issues and authorities. The PDF route worked from conclusions and the allocation of reasons. These were targeted readings across every judgment. They could use searches, skip parts, miss the same point or disagree on the scope of a proposition. Both routes used the same model family. We cannot distinguish the effect of instructions from that of the edition.

| Year | HTML assignment | PDF assignment |
| --- | --- | --- |
| 2025 | [Issues](web2025/answers.json) | [Conclusions](paper2025/answers.json) |
| 2024 | [Issues](web2024/answers.json) | [Conclusions](paper2024/answers.json) |
| 2026 to 1 December | [Issues](web2026/answers.json) | [Conclusions](paper2026/answers.json) |

## Agreement before any challenges

Each row gives the HTML answer and the three possible PDF answers. “None” means none found. “Open” means a candidate raised a real question about identification, force, scope or assent.

| Period | HTML | PDF yes | PDF open | PDF none |
| --- | --- | ---: | ---: | ---: |
| 2025 | Yes | 18 | 0 | 0 |
| 2025 | Open | 0 | 3 | 0 |
| 2025 | None | 2 | 0 | 26 |
| 2024 | Yes | 24 | 0 | 1 |
| 2024 | Open | 0 | 1 | 1 |
| 2024 | None | 0 | 0 | 16 |
| 2026 | Yes | 15 | 0 | 1 |
| 2026 | Open | 0 | 1 | 0 |
| 2026 | None | 0 | 0 | 21 |
| All | Yes | 57 | 0 | 2 |
| All | Open | 0 | 5 | 1 |
| All | None | 2 | 0 | 63 |

The two classifications coincide in 47/49, 41/43 and 37/38 respectively, or **125/130** together. Five agreements leave the question open. [Comparison of the actual reasons](agreements/README.md) finds 51 of the 57 positive pairs chose the same legal point, one partly overlapped and five chose distinct points. Both routes marked 59 judgments yes overall. The sets differ in four places.

## Which judgments each search opens

The narrow search uses forms of *overrule*. The wider search adds four families in the [search rules](../screen.py). A word in counsel’s submission can put the file on the list. An example found elsewhere then counts for that list. In each pair of counts the **first** number is inside the list and the **second** outside. Coverage divides the first yes count by the sum of both yes counts for that reading. The open column shows what that division leaves out. Yield divides the first yes count by the number of files opened.

| Period | List | Opened | HTML yes | HTML open | PDF yes | PDF open | HTML coverage | PDF coverage |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2025 | Narrow | 6 | 6 / 12 | 0 / 3 | 6 / 14 | 0 / 3 | 6/18 | 6/20 |
| 2025 | Wider | 21 | 10 / 8 | 2 / 1 | 11 / 9 | 2 / 1 | 10/18 | 11/20 |
| 2024 | Narrow | 8 | 7 / 18 | 0 / 2 | 6 / 18 | 0 / 1 | 7/25 | 6/24 |
| 2024 | Wider | 26 | 16 / 9 | 2 / 0 | 15 / 9 | 1 / 0 | 16/25 | 15/24 |
| 2026 | Narrow | 12 | 8 / 8 | 0 / 1 | 8 / 7 | 0 / 1 | 8/16 | 8/15 |
| 2026 | Wider | 20 | 9 / 7 | 0 / 1 | 9 / 6 | 0 / 1 | 9/16 | 9/15 |
| All | Narrow | 26 | 21 / 38 | 0 / 6 | 20 / 39 | 0 / 5 | 21/59 | 20/59 |
| All | Wider | 67 | 35 / 24 | 4 / 2 | 35 / 24 | 3 / 2 | 35/59 | 35/59 |

Opening one more judgment counts as one more file, however long the judgment. For a comparison with the words alone, the matched language carried the decision in 1, 1 and 2 judgments for the narrow family and 2, 5 and 4 for the wider one, in the order above.

## What changed since the previous readings?

For files opened by the wider list the earlier label comes from the previous [context reading](../second/). Elsewhere it comes from the [follow-up](../absence/). The paired result below counts only a double yes as yes and a double negative as none. A disagreement or a double open stays open.

| Period | Earlier | Paired yes | Paired open | Paired none |
| --- | --- | ---: | ---: | ---: |
| 2025 | Yes | 12 | 0 | 0 |
| 2025 | Open | 4 | 2 | 1 |
| 2025 | None | 2 | 3 | 25 |
| 2024 | Yes | 16 | 1 | 0 |
| 2024 | Open | 2 | 0 | 0 |
| 2024 | None | 6 | 2 | 16 |
| 2026 | Yes | 13 | 0 | 0 |
| 2026 | Open | 1 | 2 | 0 |
| 2026 | None | 1 | 0 | 21 |
| All | Yes | 41 | 1 | 0 |
| All | Open | 7 | 4 | 1 |
| All | None | 9 | 5 | 62 |

In *Rukhadze* [2025] UKSC 10, the word is far from the discussion of the Singapore authority. In *Cobalt* [2024] UKSC 40 the difficulty runs the other way. The Court expressly overrules a proposition of the court below to prevent it binding others, while dismissing the appeal. A blanket exclusion of lower decisions in the same litigation loses this example. The PDF reading chose none. [The referee](referee/README.md) would count it. We leave the disagreement visible.

## How much turns on the choice of rule?

The planned calculation holds the two agreements with definite answers fixed. It allows every other judgment to move either way. The [attainable endpoints](opening/README.md) come from counting the same cases in both searches. The [general argument](fractions/README.md) explains why separate extremes cannot always be subtracted. These are limits on a set of choices, with no probabilities attached.

We added two more demanding readings **after** the original answers. Both reopen a double negative if a [challenge](review/README.md) finds a plausible example. One retains a double positive if at least one example withstands challenge. The other requires both examples to withstand challenge and address the same point. The 12 [referee recommendations](referee/README.md) are a separate opinion throughout.

| Rule | Fixed yes | Undecided | Fixed none | Narrow coverage | Wider coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Paired | 57 | 10 | 63 | 20/66 to 21/58 | 34/61 to 40/63 |
| At least one defended | 55 | 20 | 55 | 20/74 to 21/56 | 32/66 to 41/64 |
| Both defend the same point | 49 | 26 | 55 | 15/69 to 21/55 | 27/61 to 41/63 |

Only the last rule, in 2024 alone, allows the wider list to find a higher proportion **per file**. Count UKSC 19 and 28 among its seven undecided cases and no others. The searches find 4/8 and 14/26. Count 19 alone and the searches tie. The result for the combined series need not hold in each year.

## What a replay checks

Run from the repository root with Python 3.11 or later. The [location study](locations/README.md) distinguishes a PDF’s printed page from its physical position. The [edition comparison](editions/README.md) checks text, beyond where a paragraph starts. The [review ledger](review/README.md) records the objections to both positives and negatives. The [proof transcript](opening/README.md) binds each provisional answer to a citation. Exchanging two answers can leave every proof of the totals intact.

```sh
python3 -BS research/judgments/whole/compare_readings.py
python3 -BS -m unittest discover -s research/judgments/whole -p 'test_comparison.py'
python3 -BS research/judgments/whole/opening/verify.py
```

The [comparison code](compare_readings.py) uses integer counts and exact fractions and checks the number of named selections behind each triple of counts. The [tests](test_comparison.py) exercise a separate enumeration, including the reversal. The local record permits comparison of the selections. It does not establish completeness of the Court’s online collection, independence of the readings or the law on any point.
