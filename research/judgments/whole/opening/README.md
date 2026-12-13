# Does the longer reading list earn its place?

In the **49 judgments from 2025**, a search for forms of *overrule* opens six. Both readings found a qualifying point somewhere in each of the six. The wider search opens 21 judgments. In the fifteen extra judgments, the two readings give four shared positive answers, eight shared negative answers and three unresolved pairs.

So widening the list buys **four to seven additional positives** under the [study’s rule](../protocol.md). It still leaves at least eight positives unopened. The rule holds double yes answers in, double “none found” answers out and lets every other pair move either way. Readers can select different points in a judgment and still both say yes. The [comparison of their examples](../agreements/README.md) addresses that question separately.

A positive here means that the reading identified a present majority rejection of an earlier legal proposition. That finding can concern a dictum. The point can also occur far from the words that triggered the search. These figures measure a particular reading task in a fixed collection. They do not give the frequency with which the Court overrules precedent.

## Two questions, two denominators

**Coverage** asks what proportion of positives the search opens. **Yield** asks what proportion of the judgments opened are positive. Count each neutral citation once. A judgment with twelve matching expressions adds one item to the list.

| Period | Judgments | Narrow list | Wider list | Additional positives | Positives still missed | Smallest narrow yield advantage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2025 | 49 | 6 | 21 | 4–7 | 8–10 | 8/21 |
| 2024 | 43 | 8 | 26 | 9–11 | 9 | 5/52 |
| 2026 to 1 December | 38 | 12 | 20 | 1 | 6–8 | 13/60 |
| Combined | 130 | 26 | 67 | 14–19 | 23–27 | 163/871 |

The narrow list has higher yield in every allowed resolution, even though the wider list opens more positives in every resolution. This comparison treats one judgment as one item of work. A long judgment may take far more time than a short one. Neither proposition is a general property of nested searches. For example, in a list of three positives where the first search opens one and the second opens two, both have perfect yield.

| Period | Narrow coverage | Wider coverage | Gain in coverage with the same positives |
| --- | ---: | ---: | ---: |
| 2025 | 6/23 to 6/18 | 10/20 to 13/21 | 4/20 to 7/21 |
| 2024 | 6/26 to 7/25 | 15/24 to 18/27 | 9/25 to 11/26 |
| 2026 to 1 December | 8/17 to 8/15 | 9/17 to 9/15 | 1/17 to 1/15 |
| Combined | 20/66 to 21/58 | 34/61 to 40/63 | 14/62 to 19/62 |

Each endpoint is attainable with the counts shown. Intermediate fractions need not be attainable. The combined row pools the judgments. It counts each once, including those from the incomplete final year.

## Try it with five judgments

Of the five unresolved pairs in 2025, the wider search opens UKSC 15, 30 and 43. Both searches miss UKSC 11 and 49.

- Count only the two unresolved misses as positive. There are 20 positives, six narrow hits and ten wider hits. Widening the search adds **4/20** of the positive set.
- Instead count only the three unresolved wider hits. There are 21 positives, six narrow hits and thirteen wider hits. Widening adds **7/21**. The yield advantage of the shorter list shrinks to **6/6 − 13/21 = 8/21**.

Subtracting 6/18 from 10/20 would suggest a gain of 1/6. The first fraction requires excluding the two unresolved misses. The second requires including them. No single resolution gives that gain.

The two searches’ yields can pose the same problem. In 2024 the smallest narrow hit count is six and the largest wider hit count is eighteen. To get eighteen all three unresolved pairs must count in, including UKSC 40 which both searches open. Then the narrow count rises to seven. The true minimum yield advantage is 6/8 − 17/26 = 5/52.

## What Lean proves

[Opening.lean](Opening.lean) applies the [general results about attainable fractions](../fractions/README.md) to the 130 rows embedded in the file. Each row specifies the year, neutral citation number, web and paper answers, and distinct search families. The answer labels `yes`, `unresolved` and `noneFound` correspond to `yes`, `open` and `none` in the six registers. A pair of open answers stays unresolved.

In the encoded key, the year and two digits for the citation number precede a final digit. Two means both searches open the judgment, one means the wider search alone and zero means neither. For example, [2025] UKSC 43 has key `2025431`. Its readings differ and it has an expression from the *depart from* family.

The four applications of `Report` check the list sizes, the actual numbers of hits at both ends of each range, the bounds and attainability of the three coverage intervals, a lower bound on the wider search’s misses and the smallest yield advantage. All choices use the same positive list for the two searches. The definite positives keep the denominator above zero.

The additional theorem `least_margin` handles the last calculation. Let the lists have sizes **n** and **w**, with **a** positives on the narrow list and **c** extra positives on the wider one. At common denominator **n × w** the narrow yield advantage has numerator

> a × (w − n) − c × n.

The worst choice can minimise **a** and maximise **c** together because they count disjoint groups. Keep the unresolved wider-only hits and drop the other unresolved judgments. The theorem assumes a non-negative margin and proves the lower bound and a witness achieving it. Each application verifies its premises from its own rows. For 2025 the certified numerator is 48 at denominator 126.

## What connects the table to the evidence?

1. [counts.py](counts.py) uses the [location study](../locations/verify.py) to check the [seals](../seals.json), citation sequence and both edition receipts. It also checks digests of the earlier [search results](../../results.json), edition registers and [reduced search texts](../../masks.json.xz). It runs a separate pattern over each selected HTML and PDF projection and checks the ordered family labels at all 320 matches in each medium, including repeated hits. Pages without a match are checked too. It then compares every field in the compact Lean table.
2. [Trace.lean](Trace.lean) reports each citation, both answers, all distinct families, the encoded key, its provisional status and both search decisions. It enumerates the choices in order. [The Python replay](counts.py) independently enumerates inclusion bits, retains the identities of the unresolved judgments included and compares all three counts for every choice. There are 32 choices in 2025, eight in 2024 and four in 2026. Across the full collection there are 1,024 choices giving 60 distinct triples of narrow hits, wider hits and positives. The frequencies of those triples do not assign probabilities.
3. [verify.py](verify.py) checks the [independent statements](Statements.lean) and all five named proofs with Lean 4.36.0 and the six export checkers. [The record](results.json) includes the input and trace digests, the fractions and one set of unresolved inclusions attaining each yield minimum. The checks are conditional on the evidence. They cannot establish which earlier decisions were legally displaced, how often the paired AI readings share an error, or whether the source collection is complete.

The controls illustrate why checking the arithmetic alone would be insufficient. Converting the disagreement on [2025] UKSC 43 to two yes answers breaks the 2025 and combined calculations. **Exchanging the answers on [2025] UKSC 1 and 2 leaves every aggregate and all five proofs intact.** The full row comparison and the trace catch the exchange. Finally, a weaker statement that requires agreement throughout 2025 compiles, but the independent type check rejects the added premise.

## Reproduce

From the project root run the following commands. The first two need only Python 3.11 or later. The third requires the [pinned Lean toolchain and checkers](../../../../docs/REPLAY.md).

```sh
python3 -BS research/judgments/whole/opening/verify.py
python3 -BS -m unittest discover -s research/judgments/whole/opening
python3 -BS research/judgments/whole/opening/verify.py --lean /path/to/bin/lean
```

The first command replays the evidence and checks the recorded proof inventory without running Lean. A new record requires adding `--record` to the last command after reviewing any changes. All new proof compilations and deliberate changes take place in a temporary directory.
