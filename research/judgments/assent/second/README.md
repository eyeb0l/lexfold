# Second reading of Rukhadze [2025] UKSC 10

I fixed the [protocol](protocol.md) before reading the [Supreme Court judgment](https://supremecourt.uk/cases/judgments/uksc-2023-0062). I used the supplied questions and archived HTML, then checked the archived text against the Court’s online version. All 335 paragraphs matched after retaining only ASCII letters and digits and ignoring case. I used no commentary or prior reading.

Each entry in [reading.json](reading.json) assesses one writer’s reasons. The four ranges are Briggs [1–76], Leggatt [77–238], Burrows [239–301] and Rose [302–335]. The entries record positions on the precise propositions, without counting votes or determining the ratio. A proposition can be rejected by a directly inconsistent account of what occurred. For example, the three writers who identify the trial judge’s choice of 25% contradict the attribution of a general rate to the Supreme Court. None decides that 25% would be inappropriate in another case.

## Judgement calls

- **But-for reasoning.** Burrows [270–271, 291] accepts a general causal description while excluding a lawful alternative. I coded that as qualified. Leggatt [200–208] treats resignation as lawful and fixes the comparison accordingly. Rose [307, 329] rejects the proposed comparison with earnings absent breach. Her answer concerns that proposal and does not decide every possible formulation of Leggatt’s test.
- **Rose’s limits.** She expressly sets aside the choice of theory [303–305]. I treated the weaker question of possible remedial effect as unanswered. Her report of Briggs’s language and her discussion of a sufficient connection [305–306] also leave the usefulness of causal reasoning unclear. Her acceptance of the availability of an allowance is the weakest inference, based on her account of the proposed change [304, 324].
- **Hypothetical agreement.** Briggs and Rose exclude the defence in terms broad enough to cover it. Neither discusses the specific bargain. The reference to 50% in Rose [314] concerns a different point.
- **Silence.** Empty pins denote no position on that proposition. For nearby discussion of Murad, see Briggs [19, 28, 61–62] and Burrows [253–256, 299]. On the directors’ duties question, Briggs [10] gives the place of incorporation and Burrows [264] discusses codification generally. Neither draws the statutory conclusion for SCPI.

## Comparing the completed readings

The [first reading](../issues/positions.json) and [second reading](reading.json) agree on 48 of 52 answers. All four differences concern Lady Rose.

| Proposition | First reading | Second reading |
| --- | --- | --- |
| Possible remedial effect | Reserved | Silent |
| Usefulness of causal reasoning | Qualified | Silent |
| Ordinary but-for test | Qualified | No |
| Availability of an allowance | Silent | Inferred |

The [comparison](results.json) gives the paragraph numbers for each difference. The first reader sometimes cited nearby discussion to explain a finding of silence. The second reader left those references empty. The count compares the six answer categories alone. It gives each writer one answer per [question](questions.json), with no extra weight for judges who joined the reasons.

Run these offline checks from the repository root with Python 3.11 or later.

```sh
python3 -BS research/judgments/assent/second/verify.py
python3 -BS -m unittest discover -s research/judgments/assent/second
```

The [verifier](verify.py) checks the question file against the [protocol](protocol.md), matches both readings to the exact statements and checks each paragraph number against the writer’s [byline](../headings/register.json). It compares the answers and input hashes with the recorded results. Use `--print` to inspect the recomputed JSON. The [tests](test_second.py) include switches of writer or answer that leave the total unchanged. These checks cannot establish whether a paragraph supports the interpretation or whether either reading is legally correct.
