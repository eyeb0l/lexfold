# Which order did each judge support?

The Court’s [*Royal Bank of Canada* summary](https://supremecourt.uk/cases/press-summary/uksc-2023-0101) puts Lord Briggs among the judges agreeing with Lady Rose. The next sentence has him dissenting. Both statements appear on [page 2 of the PDF](https://supremecourt.uk/uploads/uksc_2023_0101_press_summary_updated_8c88335044.pdf#page=2). Taken literally, that gives six positions for five judges.

[Read the heading above paragraph 1 and paragraphs 122–124 and 145](https://supremecourt.uk/cases/judgments/uksc-2023-0101). Lady Rose and three others would dismiss HMRC’s appeal. Lord Briggs alone would allow it. He agreed on the domestic tax charge **if the treaty permitted it**. They divided over the treaty. The [summary’s later explanation](https://supremecourt.uk/uploads/uksc_2023_0101_press_summary_updated_8c88335044.pdf#page=3) makes that distinction.

[See all 28 case numbers](cases.md) or [trace two more qualifications in *AXA*](scope.md).

## Counting the proposed orders

Of [130 judgments](../../README.md), 22 have several sets of reasons. Their 52 opinions give 66 proposals across 28 case numbers. Fourteen appeals failed, 13 succeeded and one succeeded in part. Fifteen case numbers have a unanimous outcome. Eleven judgments are unanimous across all their cases.

Several numbers can share an order. One number can cover several claims. We count each judge once per number, using the reasons and the names above them. We have not inspected sealed orders. In [*SkyKick* 12 and 474](https://supremecourt.uk/cases/judgments/uksc-2021-0181), the Court still invited observations on the final order.

| Evidence counted | Unassigned votes out of 150 | Cases with a majority out of 28 | Unanimous |
| --- | ---: | ---: | ---: |
| Authors, named joiners and two passages of agreement | 0 | 28 | 15 |
| Require an express proposal in the reasons joined | 3 | 28 | 12 |
| Authors alone | 63 | 13 | 0 |
| First heading alone, including named joiners | 41 | 27 | 1 |

A majority requires more than half the full panel. The first heading understates support for the outcome in 18 cases. Leaving all three inferred votes open changes no majority.

All three concern Lord Sales. He reached the same conclusion in [*McCafferty* 80–81 and 122](https://supremecourt.uk/cases/judgments/uksc-2025-0165) and expressed general agreement in [*Abbasi* and *Haastrup* 182–184 and 203](https://supremecourt.uk/cases/judgments/uksc-2023-0052). His concurrence in *McCafferty* gives no separate reason for refusing a fresh trial.

## What the simpler classification misses

The [earlier attribution](../attribution/README.md) puts 22 opinions in a heading majority, 18 alongside it on the result, 11 against and one across both sides.

* [**George** 17, 84, 108, 120 and 235–238](https://supremecourt.uk/cases/judgments/uksc-2022-0147). The defendants won the appeal. All five judges kept judgment in Ms George’s favour. Three granted the alternative request for nominal damages, awarding £5. Two would retain the assessment of compensation for injured feelings.
* [**Shvidler and Dalston Projects** 242–244, 253–254 and 324](https://supremecourt.uk/cases/judgments/uksc-2024-0045). Lord Leggatt would allow the challenge to designation and dismiss the challenge to detention. Both failed, one 4–1 and the other 5–0. Reversing his two proposals preserves the earlier code for mixed results.
* [**CCC** 64–65, 151–152, 163 and 205](https://supremecourt.uk/cases/judgments/uksc-2023-0111). Two judges appear above the first opinion. Four support remittal. Lord Briggs appears twice. Lord Burrows asks whether to award damages and how much, expecting an award. Wording alone cannot establish disagreement on whether a nil award was possible.
* [**URS** 162–164, 171 and 266](https://supremecourt.uk/cases/judgments/uksc-2023-0110). Lord Leggatt’s name stands alone over his discussion of contribution. The joint authors, with four others joining, expressly adopt it. All seven support that answer.

The 18 questions in 15 judgments are selected examples. They cannot measure the frequency of legal disagreement or establish which propositions bind later courts.

## Checks and limits

[Blue](../blue.json) and [Green](../green.json), the two AI readings, agree on all 52 result and basis codes. Their result pinpoints overlap throughout and match exactly in 23 opinions. Wider supporting lists match in nine. **Both lists match in five.** The [reconciliation](readings.json) used both readings openly.

We fixed the counts before comparing [nine selected summaries](checklist.md). Their [ten statements](summaries.json) match all 15 divisions. We then [extended the check](remaining.md) to [the other 13](remaining.json). The summaries support all 28 directions and 27 divisions. The [Royal Bank summary](bank.json) count stays unresolved. These are the Court’s own accounts, so the checks are not independent legal validation.

In [results.json](results.json), match `views[].votes` to `files` by position. Cross-references give the writer’s paragraph in `via` and the other writer’s in `there`. The [protocol](protocol.md) and inputs are pinned by checksum. Replay checks 385 distinct paragraph references across all editions and rejects conflicting votes.

Run here using Python 3.11 or later.

```sh
python3 -B -S verify.py
python3 -B -S test_orders.py
```

With private originals, `--originals DIR` checks 28 HTML editions. For the [bank summary](bank.json) and [four other PDFs](receipts.json), use `python3 -B verify.py --authorities DIR` with pypdf 6.16.1 and pypdfium2 5.7.1. Both recover the conflicting names. Of 28 pages, 25 agree after Unicode compatibility normalisation and removing whitespace and soft hyphens. On three pages PDFium reads one hyphen as U+0002. Replay checks the exact [positions](authorities.json). Neither check downloads text.
