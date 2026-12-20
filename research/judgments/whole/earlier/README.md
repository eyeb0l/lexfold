# What did the earlier court decide?

Start with [the comparison](../essay.md#can-the-later-judgment-tell-us-what-the-earlier-court-decided) or open [the results](results.json). Each row pairs one question with the first search report, an account of the later reasons and the physical PDF pages of the later passages. The question, court, paragraph and speaker all matter. Do not promote a label on a single issue to a statement of the status of a whole decision.

The [intersection](../intersection/results.json) contains 57 judgments on which two readings found rejections. We used the 47 where the point and at least one authority coincided and both examples survived a further challenge. This is a selection made after reading the judgments.

## How to read one row

1. Look up `oak-4` in [the questions](oak-questions.json). The issue concerns a proposed presumption about contractual insurance. [The first return](oak.json) treats deciding the effect of a clause as an alternative ground.
2. Read the [Court of Appeal judgment](https://caselaw.nationalarchives.gov.uk/ewca/civ/2015/16), particularly paragraphs 66, 83 and 89. Distinguish whether the court took the issue at all, the suggested starting presumption and the conclusion about clause 12.
3. Use [the case key](key.json) to find `2024-2` in [the later readings](later.json). [The Polar, paragraphs 41–42](https://supremecourt.uk/uploads/uksc_2022_0009_judgment_d71917e30c.pdf#page=13) addresses the presumption. The later court can describe it as an aside even though the earlier court gave a second reason for its result.
4. Keep the original difference. A reviewer should assess the role of the precise proposition in the earlier reasoning separately from the use of the clause. Save that review and its reasons in a new file.

## Earlier texts missing on the first pass

The [earlier instructions](protocol.md) and [later criteria](comparison.md) distinguish a reader’s judgement about the earlier court, the Supreme Court’s account of it and the Supreme Court’s use of its own answer. Fourteen searches recorded possible exposure to later material. The prompts were framed after the later decisions had been read. The readers share a model family.

A first return reporting an original text is a lead for a second reader. The first returns left 16 rows marked `unseen`. The [15 December review](review/README.md) checks the insurance question separately and recovers nine of the 16 sets of reasons. The last column below belongs to that review. The prompts identify the intended targets and the returns describe search limits, variant citations and secondary leads. A librarian can work from this list without guessing which later passage prompted the search.

| Return | Earlier authority as requested | Later UKSC citation | Follow-up |
| --- | --- | --- | --- |
| elm-8 | The Guildford | [2024] UKSC 6 | Printed report |
| elm-4 | R (DR) v Mersey Care NHS Trust | [2024] UKSC 7 | Transcription |
| ash-15 | Zagrean v Romania | [2024] UKSC 9 | Court text |
| ash-1 | R (Mooyer) v Personal Investment Authority Ombudsman Bureau | [2024] UKSC 31 | Open |
| ash-5 | OLL v Secretary of State for Transport | [2024] UKSC 33 | Open |
| ash-14 | Rambler Cycle v P & O Navigation | [2024] UKSC 38 | Printed report |
| oak-8 | In re Kooperman | [2024] UKSC 39 | Order only |
| elm-16 | B J Rice & Associates v Customs and Excise Commissioners | [2025] UKSC 34 | Open |
| ash-13 | Abacha (No 3) | [2025] UKSC 39 | Open |
| ash-16 | Clunis v Camden and Islington Health Authority | [2026] UKSC 2 | Transcription |
| ash-4 | Croke v Wiseman | [2026] UKSC 5 | Open |
| oak-14 | Re Priory Garage (Walthamstow) | [2026] UKSC 6 | Open |
| elm-3 | Tethyan Copper v Pakistan, BVI High Court | [2026] UKSC 9 | Court text |
| ash-11 | McMenemy v Capita Business Services | [2026] UKSC 30 | Court text |
| ash-12 | McLaren Murdoch & Hamilton v The Abercromby Motor Group | [2026] UKSC 33 | Court text |
| oak-15 | Batchelor v Marlow | [2026] UKSC 38 | Transcription |

## Replay

Run `python3 -BS research/judgments/whole/earlier/verify.py` at the repository root. It checks the [input digests](inputs.json), selected citations, pairing, order, missing answers and later paragraph locations and recomputes the table. The hashes record the files used for comparison after collection. They cannot establish that a search was exhaustive, a reader was unaware of the later case or an interpretation was correct. The program does not download any judgment.
