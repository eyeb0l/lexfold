# Can A join twice?

[Read the argument](essay.md) or [inspect the combined record](record.json). This study follows the [five-flat exercise](../holdings/README.md). The illustration is set in England on 15 September 2026. The search and checks were made on 20 December. Cases are read against their own dates. These are AI-assisted research notes. The models test the implications of stated assumptions. They cannot establish title, admission, service or entitlement to relief.

## What changes the count?

Start from [the arrangements](examples.json). Each has a total number of flats, a set of instruments and two sorts of answer.

* `A` asks whether A is a member at the relevant date. Use the same key across every appearance of that person. A company and its representative have different keys.
* `A/L2` asks whether, **if A is a member**, the admission can be relied on for L2. Where the question concerns particular flats in one demise, `A/L2/3` restricts it further to flat 3. Omit a key only to assume that coverage. A favourable answer cannot admit a non-member. An adverse answer need not remove the person from the company.

[The ledger](ledger.py) accepts one chain of interests per flat. Each long lease supplied is taken to qualify apart from priority. A qualifying underlease displaces the superior holder on that flat. A short letting in these examples does not. A blank flat still enters the denominator. The list of intermediate landlords identifies roles to check. It cannot supply the complete list of people to serve. Competing grants, disputed dispositions, excluded tenancies, trusts and changes of title require separate evidence.

Under the main reading the unit is the qualifying tenancy of a flat. Both numerical conditions in section 72 are tested before drawing any conclusion about the building. Section 79(4) requires both when only two qualify. Otherwise section 79(5) uses half the total number of flats, rounded up. The membership result is shown even if the building fails. Every holder and every applicable coverage answer must be favourable for the flat to count.

A separate calculation tests a reading of “only two” based on distinct holders or groups. It is confined to examples with group-wide answers. For the comparison through 60 flats, take more than two qualifying flats, allocated to two non-empty groups, only the first fully participating. Count the sizes of the two groups’ holdings and the number of other flats. There are 20,978 such ordered splits that pass the numerical building test. The answers differ in 8,554. These are combinations of numbers, with no estimate of their practical frequency. [*110 Boulevard*](readings.json) illustrates the language problem. A holder with two flats and another flat held jointly give five flats, five people and four groups. Nobody was missing and the appeal concerned copies.

## Testing the answers

[The trials](trials.py) run all 11,181 patterns of yes, no and missing answers across fifteen arrangements. For each pattern, complete the unknown facts consistently across flats. The 94,836 completions include repetitions across patterns. There are 646 fully specified cases. They are checked against the two earlier counting methods after resolving title. All 81 membership records in the original exercise are recovered on its shared assumption.

In 79 patterns the attainable totals omit at least one integer between their extremes. In 2,407 the membership outcome is undecided. For these, record every **inclusion-minimal** set of favourable answers that guarantees enough flats, and every inclusion-minimal set of adverse answers that rules it out. There are 3,231 and 7,320 sets respectively. A shorter set may exist using other facts. The independent check intersects sets of compatible complete records and asks whether any contrary case survives. [The browser test](../../../../tests/capacity.cjs) takes its own copy of the required answers by flat and drives the controls.

[The Lean proofs](Capacity.lean) concern the counting function on supplied requirements. They include attainable totals, the effect of changing a shared answer, the size of a gap, the two extremal tests and the comparison of two groups. [The statements](Statements.lean) are checked independently of the proofs. [The trace](Trace.lean) recomputes the fully specified cases from separate rows. A weaker claim about a gap and a change allowing any one joint holder must both fail the replay. The [proof record](results.json) identifies sources, toolchain and export checks. No proof selects a legal interpretation.

The date exercise supplies stable title and effective dates. It keeps the invitation list at the first stage and reassesses the objection on the common ground recorded in *Avon* at paragraph 39. In 160 combinations, compare that result with actual membership and with the last required invitation. Eight histories for C include assent before entry and entry without assent. The six separate section 107 examples turn on a prior demand, the passage of **more than** fourteen days, an interested applicant and a continuing default. The power to make an order remains discretionary.

## What was searched?

[The frozen register](attachments.json.gz) contains two GOV.UK search receipts, the publication paths and attachment receipts, the search expressions and the locations of hits. The requests were for residential property tribunal decisions, once by the right-to-manage subcategory and once by the term `LRM`. The 326 and 279 results overlapped on 235 paths. The 370 publications run from 28 January 2019 to 26 November 2026 by posting date. There are 381 attachments with 377 distinct digests. Counts of publications, files and cases are not interchangeable.

[The extraction](screen.py) uses pypdf on 3,590 physical sheets of 379 PDFs. Replace text shorter than 100 stripped characters with English OCR of the whole sheet. This involved 137 sheets, including the 98 sideways schedule pages after the reasons in the Chandos Court file. Rotation is specific to that digest. The keyword and date results were unchanged after correcting the orientation. Visual inspection of the 23 sheets still below the threshold found very little text, including table ends, headings, signatures and blank pages. Each of the two Word attachments is treated as a single text.

The seven overlapping searches returned 195 attachments with at least one hit. Match starts can cross page boundaries. The terms find candidates and can miss wording, especially in scans. We selected cases for their bearing on these questions, including contrary arguments and factual comparisons. The [document register](documents.json) and [readings](readings.json) cover 58 complete PDFs with 781 selected paragraph, article or form locations. Of these, 34 come from the GOV.UK search. Others include appellate decisions, older decisions, explanatory material and forms. Locations are physical sheets, counted from one. The first sheet of the paragraph can precede the words in question. Some decisions reproduce the numbering of another document. In *Sloane Gardens* the costs decision quotes the company’s own numbered account. In *Southview Court* distinguish the judge’s findings from the numbered passages cited later.

Five further decisions are represented by [indexed extracts](extracts.json) only. Six direct PDF requests returned 403. The [extract check](extracts.py) compares nine spans in pairs after joining whitespace, with internal headings, page labels and recognition errors retained. Two renderings of the same text are not independent authorities. One of the paired searches for *Wentworth House* returned two addresses in the same response. Points outside the paired spans are identified separately. Obtain the PDFs before relying on those provisional readings, particularly *Fairfield Drive*.

### Fourteen days apart

The first search required a day, full month and four-digit year beginning with 20. It found 199 candidates across both readings. A wider search added 17 in nine attachments. It accepts abbreviated months, forms like `14.01.24`, `7/09/2022` and `2022-09-07`, and an earlier day sharing a month as in “5 and 19 April 2021”. For figures assume day before month unless the year leads. Read two-digit years 00–29 as 2000–2029. Treat them as leads to check. In `p012-0` the first day of the hearing on 1–2 December was a fortnight before the decision. At *Nonet House* the response to an objection actually bears an earlier date than the counter-notice. Neither pair measures the interval in section 79(2).

Each date must occur on one sheet. The dates can be on different sheets or mentioned in reverse order. Group repeated mentions of the same date within a file. The main extraction, including OCR and Word files, produced 205 pairs in 121 attachments. PDFium read the PDF text layers independently without OCR and found 209. Both methods found 198 of the same pairs and put all mentions on the same sheets for 191. In all, there were 216 candidates in 127 attachments. An `extended` field lists which ends of the pair relied on the wider search in the particular extraction. A pair found by either method using full dates stays in the original 199.

[The review](fortnights.json) gives a reason for every candidate. Use `copy` to find its URL in the frozen register. `start` identifies the earlier date and the other date is fourteen days later. `sheets` points to the relevant occurrence of one or both dates. Either date may rule out the proposed comparison. The full lists of mentions are in `fortnights` and `pdfium` in the register. Repeated copies must have the same reading. The public check enforces coverage and sheet references. It cannot certify a legal judgement or rule out unmentioned events.

Three apparent dates arise from a break between digits. Two pairs are repeated in byte-identical files. Of the 211 distinct candidates left, two were express cut-offs, in *St James’ and Craven Court* and *Vizion*. Neither decision depended on proven delivery on the fourteenth day. In *Sloane Gardens* the date at the end was withdrawal. In *Hampton House* it was an application to join after the claim. We found no exact-boundary ruling on a section 107 application in these pairs. Missing years or months, dates split across pages, inferred intervals and decisions outside the two searches can escape this method.

### If the year is missing

A second search pairs a full date with a nearby day and month or bare ordinal. Read only within the same extraction, on the same sheet or an adjacent one, in either order. Require a four-digit year on the full date. Look fourteen calendar days in each direction and keep a suggestion if the stated parts agree. Discard a pair already observed in either full search. This rule does not join two incomplete mentions. It can match an ordinal in a postcode, a paragraph or an edition number. It does not prove that the writer meant the suggested date.

For each suggestion the search file gives `dated`, `suggested`, the missing part or parts and the two sheet numbers. There were 117 locations when the two extractions were counted separately. Group by attachment and the earlier of the dates. The [50 groups](incomplete.json) come from 32 attachments. Both extractions found 47 groups. The three others were seen only in the main extraction. These figures are separate from the 211 distinct candidates above. Repeated uploads are retained in this additional review.

At *Novel House* the proposed pairing of 20 November with 4 December is a useful error. The former is only one end of an approximate service window at paragraph 36. The latter is the confirmation in paragraph 29(e), on the sheet after the beginning of that paragraph. Compare the operative date of 18 November on the first sheet with the stated service window and the finding of actual receipt on 24 October at paragraph 91. The independent question of authority to subscribe is at paragraphs 82–90. No additional ruling on delivery or a section 107 application exactly at the boundary emerged from the 50 groups.

## Dated law

[The checks](authorities.py) use [147 XML files](evidence/manifest.json), [earlier failures](evidence/attempts.json), [repeat observations](evidence/rechecks.json) and [eight images](forms/manifest.json). An identifier matching the requested date is insufficient. Check the start and exclusive end of the returned edition. The 27 Companies Act responses outside the interval are retained as observations and excluded from dated authority. The text may happen to agree with that on either side.

* Compare 38 passages in the 2002 Act at 33 dates. At four more dates compare section 79 as returned separately with a chapter covering that day. Check the floor-area limit and the transfer of jurisdiction separately on 3 March 2025. For *Nonet House*, check the intervals for the 2002 chapter and both land-registration provisions on the date printed on the claim. For *Southview Court* compare both possible years. The check cannot resolve the conflict between paragraphs 7 and 8.
* Compare the English articles at fourteen dates and check the earlier 2003 model and the transition. Separate the prescribed invitations and claims from applications for membership. Match the statutory image references to the image files. Compare the form pages as well as the XML. The terms identifying the applicant’s flat and ordering the joint names matter to different questions.
* Compare the Companies Act membership text on 28 dates. Reconcile the former election with the 2015 Act, SI 2016/321 and SI 2016/599. The election ended on 26 January 2026 under section 49 and Schedule 1 to the Economic Crime and Corporate Transparency Act 2023 and SI 2026/57. Check the saving and transition in section 128ZA. The retrieved wording of section 112 lagged the commencement here. A reference to the former procedure remains in the articles.
* Test the postal provision, title registration and the consequences of a notice defect separately. The source checks do not infer effective receipt from the day of posting, or assent to membership from a Land Registry entry.

## Replay

Run from the project root. The first command uses the standard library and the included records. The second also needs the [Lean toolchain and checkers](../../../../docs/REPLAY.md).

```sh
python3 -BS tests/research.py judgments/management/capacity
python3 -BS tests/research.py judgments/management/capacity --lean /path/to/lean
```

The full comparison below requires the separately held source files. Under `primary/` put the named copies and extracts, plus `rtm-filter` and `rtm-lrm`. Under `ftt/` put the 370 GOV.UK content responses as `entry-000` onwards in the register order. Under `papers/` use the attachment IDs without extensions. The two searches, content responses and attachments each require a sibling `.json` receipt with `url`, `observed`, `http`, `bytes` and `sha256`. The observed tools were pypdf 6.16.1, pypdfium2 5.7.1, Pillow 12.2, Tesseract 5.5.5 with English and macOS textutil. A different extraction may change the results. Preserve it separately for comparison.

```sh
d=research/judgments/management/capacity
python3 -B "$d/verify.py" --originals /path/to/copies --pages --screen
```

Omit `--screen` to check only selected documents, indexed material and receipts for failed direct requests. Omit `--pages` to skip re-extraction of the selected paragraph starts. Add `--lean /path/to/lean` for the proof replay. `--record` replaces the two derived records and requires Lean.
