# When both readers agree

Two readers found no qualifying rejection of an earlier proposition in [2025] UKSC 5. A later reader chose [paragraph 29](https://supremecourt.uk/uploads/uksc_2021_0184_judgment_adc6f1aa30.pdf#page=10), which neither had cited. On this reading, the bar on a second claim for damages survives but the Court rejects the account of why it exists. The point is incidental to the result. The [protocol](../protocol.md) allows a rejection of a dictum. The [register](results.json) keeps all three judgements visible as separate assessments.

Agreement can also conceal disagreement about the example. In [2025] UKSC 48 both initial readers said yes. A later objection left the web reader’s example about *Qualcomm* open. It accepted the paper reader’s example about the weight of a weak claim in [paragraph 152](https://supremecourt.uk/uploads/uksc_2023_0172_0177_judgment_f5229abd4f.pdf#page=46). The [referee](../referee/README.md) also answered yes on this judgment. One good example could suffice for the question about the judgment. It cannot settle what happened to the other proposition.

## What was checked

Each of the 130 judgments has at least one follow-up assessment. Two have two. The [original plan](../protocol.md) asked for further scrutiny of disagreements and common positives. The challenges to all shared negatives and objections to each of the two positive examples are additional checks after the readings closed. The AI reviewers knew how the cases had been selected. They could share blind spots. These checks do not establish a correct final classification or the present law.

| Collection | Same initial label | Both none found | Both yes | Both open | Different | Follow-up records |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2025, primary | 47 of 49 | 26 | 18 | 3 | 2 | 51 |
| 2024 | 41 of 43 | 16 | 24 | 1 | 2 | 43 |
| 2026 through 1 December | 37 of 38 | 21 | 15 | 1 | 1 | 38 |
| All | 125 of 130 | 63 | 57 | 5 | 5 | 132 |

- **Challenge.** The reviewers of [2025](../challenge/primary/method.md) and the [comparison years](../challenge/comparison/method.md) sought a counterexample in all 63 shared negatives. They drafted challenges before consulting the two explanations. They returned one yes, seven open and 55 none found. The primary period accounts for the yes, five of the seven open and 20 of the 55 negatives.
- **Objections.** The [primary](../objections/primary/method.md) and [comparison](../objections/comparison/method.md) reviewers tested each of the 114 selected examples in the 57 shared positives. An example marked *holds* withstood the objection. Both held in 54 judgments. One held in [2025] UKSC 48, and both stayed open in [2024] UKSC 19 and [2025] UKSC 47. This gives 109 holds and five open examples. An open example leaves room for a different example in the same judgment.
- **Referee.** Five pairs with different answers yielded four yes and one open. Five pairs with both answers open yielded one yes, three open and one none found. Two pairs with both answers yes shared no paragraph, [2025] UKSC 33 and 48. The referee answered yes in both. These two judgments also appear under objections. Seven referee records include a separate link to earlier proceedings. Their paragraph numbers in the prose can refer to those authorities.

Of 51 pairs that selected the [same point](../agreements/README.md), both examples held in 49 and both stayed open in two. Of five selecting distinct points, both held in four and one held in the fifth. Both examples in the one partial overlap held.

## Finding the paragraph

Look up a record by `id`, for example `challenge-2025-5`, or take all records with the same `citation`. The field `group` distinguishes the three reviews. In a matrix, web readings form the rows and paper readings form the columns. `initial` always gives the sealed labels. For objections, `web` and `paper` give the tests of the two examples and `point` carries the agreement study’s comparison. For the referee, `web` and `paper` reproduce the original readings. Challenges and referee records have an `answer`. No single verdict combines these fields.

There are 1,028 references in the 132 reviews. The 24 repeated references in the two overlapping judgments leave 1,004 distinct judgment and paragraph pairs. Of these, 191 in 78 judgments were absent from the original [1,085 locations](../locations/README.md). The challenges contribute 133, the objections 41 and the referee 18. Both the objections and the referee add [2025] UKSC 33 [224], so it counts once. Combining both initial readings and these reviews gives 1,276 locations. The separate [comparison of points](../agreements/README.md) adds one more, [197] in that same judgment.

The challenges and objections each have one `focus` per record. Nine of the 120 focuses are new. The referee gave numbered references without a single focus. In `pins`, `by` indicates which initial reader had cited that paragraph. The `difference` field describes the [comparison of the two editions](../editions/README.md) for the span starting there. In the 191 new locations, 189 have the same letters and digits, [2025] UKSC 12 [24] has different list labels and [2025] UKSC 31 [9] has an extra KC after counsel’s name in the PDF.

Append `fragment` to `html` for a unique starting point, then look for `number`. The archived court pages have no paragraph anchors here. `block` is the one-based HTML block. Append `#page=` and `page` to `pdf` for the sheet where the paragraph starts. `printed` is the number on that sheet. In Gatwick [61], the paragraph starts on [sheet 18](https://supremecourt.uk/uploads/uksc_2025_0067_0068_judgment_e21e2e373c.pdf#page=18) but the referee cites (iii) on [sheet 19](https://supremecourt.uk/uploads/uksc_2025_0067_0068_judgment_e21e2e373c.pdf#page=19). The latter appears in `intended_page` and `intended_printed`. Every other referee link points to the start sheet.

## Reproduce offline

Run these commands from this directory with Python 3.11 or later.

```sh
python3 -BS verify.py
python3 -BS -m unittest discover -s . -p 'test_review.py'
python3 -BS verify.py --emit > /tmp/rebuilt-review.json
cmp results.json /tmp/rebuilt-review.json
```

The [digests](inputs.json) bind the exact additional assignments and methods used for this comparison. They were recorded after the work. The verifier checks the earlier seals, correspondence between judgments, eligibility of each record, paragraph numbers, both original focuses in each objection, the referee’s links and the two prior location studies. It reuses the complete span coordinates and infers printed folios from the constant offset in the previously checked sheets of each judgment. The ordinary run reads the supplied observations. It cannot verify an unobserved passage against the private originals or establish what the judges decided.

With a local copy of the [two sets of originals](../editions/README.md) and the PDF dependencies installed, run `python3 -B verify.py --originals "$COURT"`. The recorded source replay used Python 3.14.4, PDFium through pypdfium2 5.7.1 and pypdf 6.16.1. It repeated the passage comparison in all 130 judgments and read every selected folio, including the continuation, in both PDF extractions. Each agreed with the inferred number. No court texts or images are supplied here.
