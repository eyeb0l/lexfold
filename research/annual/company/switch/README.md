# A studio changing tax schemes

The [article](essay.md) asks why [Schedule 2, paragraph 21(1)(b)(iii) of the Finance Act 2024](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/paragraph/21/enacted) places video games tax relief in Part 15 of the Corporation Tax Act 2009. That part deals with films. The provision also gives two instructions referring to the games calculation in Part 15B. Which historical figures should a studio use?

## Four different questions

| Question | Record | What the reader can challenge |
| --- | --- | --- |
| What did the texts say? | [Printed versions](history.json) and [dated legislation](results.json) | Which Part is named, where the relief is defined, and which Step changed in 2026 |
| What legal effect follows? | [Opinion](construction/README.md) and [competing authorities](construction/authorities.md) | Whether the number can be corrected by interpretation and what the continuing trade itself carries over |
| What does that choice do to the figures? | [Two periods](model/README.md), [three periods](later/README.md) and [missed claims](later/model/README.md) | The separate effects of the opening costs, earlier deduction and geographical rule |
| Can a reader recover the answer? | [Information in the selected fields](inputs/README.md) and [company return](return/README.md) | What the documented totals can distinguish, and how earlier records could help |

The [first plan](protocol.md) discloses the wording and arithmetic already known when the questions were fixed. The tests of [available inputs](inputs/protocol.md) and [later claims](later/test-plan.md) arose during investigation. These are follow-ups to an observed inconsistency. None is a random sample, a field trial, a ruling or an audit of any company. No external expert reviewed the construction.

### Where the printed wording starts

The [18 July 2023 publication](https://www.gov.uk/government/publications/reform-of-audio-visual-creative-tax-reliefs-to-expenditure-credits) supplies a draft and an explanatory note. Paragraph 21 moves from Schedule 1 in that draft to Schedule 2 by the time of the Bill. The note describes two different amounts entering different steps. The draft, Lords print and Act all give the same three Part numbers, 15, 15A and 15. The programmes read page 46 of the draft, **file page 124** in both the Lords print and enacted PDF, and the draft note’s ODT text. The [Commons page](https://publications.parliament.uk/pa/bills/cbill/58-04/0014/230014.pdf#page=121) was available only as an indexed extract in this investigation. We have excluded it from the number of independently read PDFs.

For the later amendment we also compared the 12 March 2026 Lords version in the Bills service against all four subsections of [Finance Act 2026, section 32](https://www.legislation.gov.uk/ukpga/2026/11/section/32/enacted). The Lords PDF contains the provision on page 55. In the Act it ends on page 56. Searching page 55 for the November date alone can pick up the preceding section. The tests require the actual application rule in subsection (4).

Seven observations of [Part 5](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/part/5/2026-12-01) run from the original Act through 1 December 2026. We check the paragraph, each subsection, the earlier formula references and the cross-references in paragraph 18. The words of paragraph 21 are stable. The new paragraph 24A appears at Royal Assent but applies by reference to an earlier start date. A dated web view and the rule governing that date after a retrospective change can differ. Neither the associated-document listings on the two Acts nor the text comparisons showed us a correction of the Part number.

### Published and inferred amounts

[HMRC, CREC061100](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec061100), supplies Company B’s costs and the results through Step 2. The [Bill notes, paragraphs 8–10](https://publications.parliament.uk/pa/bills/cbill/59-01/0342/en/240342en.pdf#page=67) call the same example Company A. We treat these as one illustration. We calculate Steps 3 to 5. HMRC gives no earlier UK figure. The reader therefore shows the earlier calculation as unknown. The other five [histories](model/cases.json) deliberately separate or disguise the competing rules. A signed intermediate difference has no assumed tax treatment.

The proof checks use integer fifths of a penny to keep the 80% ceiling exact. They do not choose which rule applies. Our strongest reason for retaining the old costs is the paired deduction of the old amount. In a later period without a previous credit claim the paired instructions may cease to fit. The [unresolved question](later/propositions.md) is recorded even where a particular answer would make the arithmetic consistent.

## Repeat

Run from this directory with Python 3.10 or later. These commands are offline. The first group works without additional packages. Use the original sibling paths when extracting the two research archives.

```sh
python3 -B -S ../guidance.py
python3 -B -S history.py
python3 -B -S verify.py
python3 -B -S -m unittest test_switch
python3 -B -S construction/compare.py
python3 -B -S later/compare.py
python3 -B -S inputs/fields.py
python3 -B -S return/p35.py
python3 -B -S model/verify.py --offline
python3 -B -S inputs/model/verify.py --offline
python3 -B -S later/model/verify.py --offline
```

Use `python3 -B verify.py --pdf` with both PDF readers in [requirements.txt](../../../../requirements.txt) for the two archived Acts. The eight other original publisher files used by [history.py](history.py) are identified by file name, URL, timestamp, byte count and digest in the [register](history.json). To replay from preserved originals, place them alongside an `observations.json` containing the register’s `receipts` object and pass the directory to `python3 -B history.py --originals DIRECTORY`. A fresh download can differ. The default verifies the recorded results and re-reads the local legislative sources, without representing the recorded projections as fresh downloads.

See each model’s instructions for the full replay using the [pinned Lean release](../../../formal/README.md). The two-period proof checks 11 statements, the information test 15 and the later calculation 12. The switch study is separate from the seven pairs of actual and proposed wording in the reform study.

Contains Parliamentary information licensed under the [Open Parliament Licence v3.0](https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/). Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
