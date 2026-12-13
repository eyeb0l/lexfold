# Checking the paired citations

Read the [findings](README.md) alongside the [original question](protocol.md) and [counting rules](choices.md). The [coverage](coverage.md), [timing](backfill.md), [dictionary](dictionary.md) and [repeated year](repeated-year.md) notes describe later questions and disclose the observations that prompted them. This is an exploratory study of a fixed collection. The hashes in [evidence.py](evidence.py) fix the versions used here. They provide no independent timestamp or registration.

## Reproduce the tables

Run these commands from the repository root with Python 3.11 or later. The first two need only the standard library. They neither download files nor modify the results.

```sh
python3 -B -S research/judgments/reports/verify.py
python3 -B -S -m unittest discover -s research/judgments/reports -p 'test_reports.py'
```

The [32 tests](test_reports.py) include synthetic near misses, changed locations, reordered occurrences, corrupted PDF readings and a case where the lower bound cannot be attained. Two start directly from the published TSV. SQLite regroups the observations and compares each pair of rows. A separate calculation tries all 2,097,152 subsets of the 21 rows in dispute, without assuming a minimum or using the eight selected links. It recovers precisely the same 16 solutions. A row outside every dispute can always be kept.

To check the proofs as well, supply [the pinned Lean 4.36.0 toolchain](../../formal/README.md) including its export checkers. To repeat the extraction, use the privately retained originals with the filenames and digests in the [HTML](../readings.json) and [PDF](../papers.json) receipts. The directory should contain `observed/` and `editions/`. The recorded run used pypdfium2 5.7.1 and pypdf 6.16.1. Either option can be used alone. Replacing the derived files with `--record` requires both.

```sh
python3 -B research/judgments/reports/verify.py --lean /path/to/lean --originals /path/to/court
```

* [editions.tsv](editions.tsv) lists 161 URLs, 133 normalised HTML bodies and one PDF per decision. Order 1 is the first URL in the [parent study](../README.md).
* [occurrences.tsv](occurrences.tsv) lists 1,821 court markers in those first editions. The code combines the citing year, its UKSC number and the one-based marker ordinal, including opening matter. The `pair` category selects all 1,490 primary observations. `raw`, `report_text` and `separator` record what was found in the normalised text. The separator has Python string quotes to expose spaces.
* [decisions.tsv](decisions.tsv) connects the 97 [chronology](../chronology/README.md) passages to the earliest other occurrence of an eligible pair for that target, if any. [peers.tsv](peers.tsv) counts other observations of each key by place and date, in both directions. A period can contain agreement and disagreement.
* [results.json](results.json) gives the counts, sensitivity checks, disagreements, competing omissions, proof inventory and SHA-256 digests. [readings.json](readings.json) links the selected passages and outside sources. The verifier requires coverage of every disputed group. It cannot establish that a reading is sound.

## How much of the text did the rules reach?

The first edition of each of the 43 decisions in 2024, 49 in 2025 and 38 in 2026 contributes at least one pair. They contribute 456, 528 and 506 respectively. The search excludes 53 opening repetitions of the current judgment’s citation. The [byline register](../assent/headings/README.md) locates numbered paragraphs and distinguishes separate reasons from annexes. Two citations are in headings, just before paragraph 131 in [2026] UKSC 5 and 125 in [2026] UKSC 25. The 37 annex entries all occur in [*AXA*](https://supremecourt.uk/cases/judgments/uksc-2025-0005), in two orderings. They represent 20 distinct pairs, 17 repeated. Eighteen also occur in the reasons.

| Printed court marker | Found in body | Complete neutral citation | Also has adjacent report |
| --- | ---: | ---: | ---: |
| UKSC | 576 | 567 | 553 |
| UKHL | 190 | 189 | 189 |
| UKPC | 39 | 39 | 28 |
| EWCA | 527 | 526 | 461 |
| EWHC | 436 | 425 | 259 |
| Total | 1,768 | 1,746 | 1,490 |

The [grammar](grammar.py) first looks for the five abbreviations, permitting case differences, internal spaces and stops. The 22 excluded markers comprise six inside report names, two dockets, nine missing High Court divisions and five other deviations. Those five involve a division before the number, a broken parenthesis, an extra volume, a bracketed number inside a quotation and an absent number. [The classifications](observations.py) preserve the exceptional forms. A new unclassified marker requires review.

For a pair, require a neutral year in square brackets, the court and number. Keep Civ and Crim separate after EWCA, distinguish UKPC D numbers and require a parenthesised division after an EWHC number. A report needs a year in square or round brackets, an optional volume, a recognised series and a page or report number. The 56 series names and their variants were developed on this collection. They match 60 literal spellings and 3,263 report forms in primary HTML. That denominator includes reports standing alone and reports of other courts. It does not measure all reports or their validity.

The gap can contain spaces, commas, semicolons, colons or full stops. An intervening party, conjunction, number or paragraph reference breaks adjacency. We searched both orders. The neutral citation came first throughout. With a report on both sides of one neutral citation, the grammar retains both candidates and the verifier stops for review. Of the 256 complete neutral citations outside the paired count, eight have unbracketed Scottish references and 248 have no recognised adjacent report.

A [second screen](evidence.py) drops the series list. It checks for a preceding report-like date, name and number in the previous 80 characters or a following year within eight intervening non-word characters. The first search found no candidates. The second added the eight Scottish references plus two revealing near misses. [*Waller-Edwards* at 66](https://supremecourt.uk/cases/judgments/uksc-2024-0066) gives a journal after a case note title. [*Providence* at 28](https://supremecourt.uk/cases/judgments/uksc-2024-0130) gives a paragraph reference where the report locator is missing. Neither justifies manufacturing a pair. The searches share a neutral-citation grammar and can miss the same forms.

## Editions and extraction

[screen.py](../screen.py) supplies the HTML blocks, with Unicode NFKC, soft hyphens removed and whitespace folded. Offsets start at zero in the space-joined blocks. Block numbers and physical PDF pages start at one. The first PDF page is the cover. The following pages include 11 more opening docket numbers. After setting those aside, all 1,768 markers match HTML in order and classification, including seven pairs spanning PDF pages. The other HTML editions agree in citation identity, opinion and paragraph. Page or block breaks do not count as words.

Reports without an adjacent neutral citation help test this agreement. [PDFium](../paper.py) finds 3,266 report forms. Three are absent from the HTML scan because letters run together at block 278 of [2024] UKSC 1, block 81 of [2024] UKSC 2 and block 52 of [2024] UKSC 33. A fourth form differs in spacing in [2024] UKSC 29. None affects a paired reference.

The [second PDF reading](secondary.py) with pypdf finds 1,487 of the 1,490 pairs directly. Relative to PDFium, spacing differs at 23 body markers. Three extra spaces inside a year, Lloyd’s or WLR break the grammar. After ignoring whitespace alone, all 1,768 printed forms align around their court markers on the same pages. Both engines read the same files. Agreement between editions cannot rule out a shared error.

The [reduced archive](evidence.json.xz) stores offsets, short citation windows, report forms and comparisons. Windows extend up to 82 characters either side, stopping at words outside a restricted vocabulary. An `x` at a cut can preserve a word boundary obstruction. The paired offsets found on this representation must agree with the direct scan on the originals. The archive supports a replay of the recorded observations. Checking for entirely missing observations, reviewing surrounding prose and repeating the wider date screen require originals. The separately consulted materials are outside the mechanical replay.

## Which choices change the answer?

| Comparison | Observations | Report keys in dispute | Neutral keys in dispute |
| --- | ---: | ---: | ---: |
| Main | 1,490 | 3 | 5 |
| Reasons only | 1,453 | 3 | 5 |
| Standard case, spacing, series spelling and separator | 1,470 | 3 | 5 |
| Reject four HTML words joined to numbers | 1,486 | 3 | 5 |
| Fold series spellings | 1,490 | 3 | 5 |
| Allow omitted EWHC divisions | 1,495 | 4 | 5 |
| Include unbracketed Scottish years | 1,498 | 3 | 6 |
| Compare only final neutral numbers from a report | 1,490 | 2 | 5 |
| Compare neutral citations within each court | 1,490 | 1 | 5 |
| Allow only one report across all series | 1,490 | 3 | 28 |

* In [*CCC* at 2 and 77](https://supremecourt.uk/cases/judgments/uksc-2023-0111), the assessment and direct appeal decisions carry different High Court numbers and the same [2024] 1 WLR 1307 reference. The second lacks a division. Including such observations raises the minimum omissions to nine, with 32 solutions. No two affirmative divisions conflict on the same broad identifier. The verifier checks that before relaxing the requirement.
* For *Christian Institute*, compare [*JR123* at 13](https://supremecourt.uk/cases/judgments/uksc-2023-0088) with the [Attorney General’s reference at 37](https://supremecourt.uk/cases/judgments/uksc-2025-0042). The difference is brackets around 2017. The series and page 29 agree.
* Of 23 further groups created by ignoring series, two differ only in spelling. Others include ordinary parallel reporting. For *Rukhadze* compare [*Hopcraft* at 69](https://supremecourt.uk/cases/judgments/uksc-2024-0157) with [*Saxon Woods* at 55](https://supremecourt.uk/cases/judgments/uksc-2025-0149). One gives WLR, the other AC.
* [dictionary.py](dictionary.py) also drops each judgment in turn. Only removing *Rukhadze* brings the minimum to six. Removing *Brown* keeps eight but doubles the number of solutions to 32. The separate URL check drops a judgment only if it loses its last edition.

## Dates and repeated digits

For 542 observations another use of the report appears within the judgment or in a strictly earlier judgment. For another 136, every other use comes later. Looking up the neutral citation and series gives 544 and 140 respectively. We keep same-day judgments separate. All ten observations in competing report groups have a disagreement within the judgment or strictly earlier. Eight of eleven reverse observations do. The other three can be challenged only later in this file.

For 714 pairs the report year equals the neutral year. It is one year later for 726, two for 44 and three for six. None precedes the neutral year or exceeds the citing year. The six longest intervals concern *UNISON* three times, *Hayes* twice and *Lama* once. See [*Abbasi* at 92](https://supremecourt.uk/cases/judgments/uksc-2023-0052), [*Shvidler* at 288](https://supremecourt.uk/cases/judgments/uksc-2024-0045), [*UniCredit* at 93](https://supremecourt.uk/cases/judgments/uksc-2024-0102), [*Hayes* at 32 and 140](https://supremecourt.uk/cases/judgments/uksc-2024-0087) and [*Spain* at 70](https://supremecourt.uk/cases/judgments/uksc-2024-0155).

Only the known *Rukhadze* example has a number equal to its year among parsed body references, even admitting missing divisions. A targeted search outside the sample found the same digits in [*Bates*, paragraph 39](https://www.bailii.org/ew/cases/EWHC/Admin/2025/184.html). The [indexed PDF on page 9](https://crimeline.co.uk/wp-content/uploads/2025/01/ewhc_admin_2025_184.pdf#page=9) gives [2018] EWHC 2018 (Admin) for *Kay*. The [judgment in *Kay*](https://caselaw.nationalarchives.gov.uk/ewhc/admin/2018/1233) gives 1233 on the title page and deals with the relevant point at 23(1). This is a different division and decision. Access to the *Bates* copies and the UNECE report can vary. We used indexed text where direct access was restricted. This follow-up cannot establish how the discrepancies arose.

## Where the formal check ends

[Pairs.lean](Pairs.lean) proves the consistency, detection and lower-bound results. The last three theorems check the eight printed links, four further comparisons and their consequences for any list containing those observations with their multiplicities. [Statements.lean](Statements.lean) independently fixes eleven theorem types. The [verifier](proof.py) rebuilds the embedded examples from the register. [Trace.lean](Trace.lean) reads the ungrouped 1,490 rows and checks that the required observations are present and uniquely identified. The two implementations agree on all 10,026 outputs.

| Comparison | Outputs |
| --- | ---: |
| Initial groups in both directions | 2,078 |
| One changed observation | 2,959 |
| One judgment changed for one key | 2,663 |
| Entire group changed | 2,070 |
| A choice of eight omissions | 256 |

The Python and Lean trials use an answer absent from the tested group. Python replaces the numeric field. The Lean trace substitutes a distinct string for the answer as a whole. In each direction the key stays fixed and equality within that group is all that matters. The fresh values are synthetic. They need not be printable legal citations.

In temporary copies, replacing UKHL with UKSC in the *Fish & Fish* observations breaks the certificate. Lean then proves that only seven of the original eight links survive. Adding a premise to the final theorem compiles but fails the separate type check. The recorded export passed leanchecker, leanchecker-paranoid, lean4lean, nanoda_bin, con-leche and con-ron with only `propext`, `Classical.choice` and `Quot.sound` permitted. All six inspect the same export. The comparison with the whole register and enumeration are executable checks. The proofs neither parse the judgments nor decide which printed references are correct.
