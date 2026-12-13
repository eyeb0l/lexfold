# Which ten years count?

The [article](essay.md) follows one issue in *Brown v Ridley* [2025] UKSC 7 from the enacted words to two competing readings, then asks which incomplete records could distinguish them. It concerns registered land in England and Wales. It is a study of statutory interpretation and the limits of a research record. It does not evaluate an application for registration.

## Reproduce the study

Run from the repository root with Python 3.11 or later. The first two commands need only the standard library and the checked-in evidence.

```sh
python3 research/boundary/test_boundary.py
python3 research/boundary/verify.py
python3 research/boundary/verify.py --lean /path/to/lean
```

The default verifier checks the XML, the retained judgment search projections, citation identities, source receipts, statement inventory, file digests, every interactive answer and the independent enumerations against [results.json](results.json). It neither fetches a judgment nor rebuilds a proof. The third command also compiles the three Lean files, compares executable results with Python, runs the negative controls and replays the exported proofs. Use the full Lean 4.36.0 distribution specified in the [shared proof instructions](../formal/README.md). The executable must report commit `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`. Intermediate files stay in a temporary directory.

The full verification used four privately saved publisher files. To repeat those additional text checks, supply local paths. PDF extraction uses the same pypdfium2 version as [the judgment study](../judgments/papers.json).

```sh
python3 research/boundary/verify.py --lean /path/to/lean \
  --court-html /path/to/uksc-2024-0044.html \
  --court-pdf /path/to/uksc-2024-0044.pdf \
  --tribunal-pdf /path/to/LC-2023-716.pdf \
  --guide-html /path/to/practice-guide-4.html
```

The two Supreme Court files are checked as a pair. The tribunal and guidance checks can each be run separately. The practice guide comparison uses the text of sections 6 and 7 because other parts of the HTML page can change. The other three checks require the recorded raw digests. A later copy may differ. The optional `--record` flag replaces the result only with all four private files and full Lean replay. To make a fresh, separate observation of the legislation, run `python3 research/boundary/capture_clml.py /path/to/new-directory`. This is the only command here that requests anything over the network.

## Source register

| Authority | What the study takes from it |
| --- | --- |
| [Land Registration Act 2002, Schedule 6](https://www.legislation.gov.uk/ukpga/2002/9/schedule/6/2025-02-26) | Paragraphs 1–5 supply the two distinct timing questions, the alternative conditions and the eviction substitution. Paragraphs 11–13 constrain the assumed possession history. |
| [Section 60](https://www.legislation.gov.uk/ukpga/2002/9/section/60/2025-02-26), [section 96](https://www.legislation.gov.uk/ukpga/2002/9/section/96/2025-02-26) and [section 98](https://www.legislation.gov.uk/ukpga/2002/9/section/98/2025-02-26) | General boundaries, limitation and the separately dated defence to a possession action. |
| [Supreme Court HTML reasons](https://supremecourt.uk/cases/judgments/uksc-2024-0044) and [judgment PDF](https://supremecourt.uk/uploads/uksc_2024_0044_judgment_updated_6_march_2025_237329f8bf.pdf) | Paragraphs 2–3, 6–8, 13–15, 18–20, 24–41 and 45. The treatment of *Zarb v Parry* is attributed to the Supreme Court. This is no independent reconstruction of the ratio of *Zarb*. |
| [*Larman* [2024] UKUT 57 (LC)](https://landschamber.decisions.tribunals.gov.uk/judgmentfiles/j1976/LC-2023-716%20WRs.pdf) | Paragraphs 14–18 and 35–41 give a real example of the difference between the existence of a search result and knowledge of it. This case was selected to test the example. It is outside the Supreme Court sample. |
| [HM Land Registry practice guide 4](https://www.gov.uk/government/publications/adverse-possession-of-registered-land/practice-guide-4-adverse-possession-of-registered-land) | Sections 6 and 7 distinguish an objection and a counter notice. This guidance was updated on 10 August 2026. It is not evidence of which rules applied on the 2019 application date. |

The [manifest](evidence/manifest.json) covers Schedule 6 at 20 December 2019, 1 January 2025, 26 February 2025 and 1 December 2026, plus three sections on the judgment date. [The verifier](case_sources.py) checks each decompressed digest, request identity, extent, title, unique anchors and selected phrases. It compares the text of 23 Schedule 6 passages. Paragraph 1(1) differs because of its opening qualification. Paragraph 5(4)(c) is identical across the four observations. No inference is made about every intervening date, saved cases or the rest of the schedule.

[The Court receipt](court.json) retains the raw edition and normalised passage digests. In the private-source replay, the statutory clause agrees exactly with the quotation in paragraph 2 after excluding its label. The normalised reasons agree in all 40,296 characters from the attributed judgment to paragraph 45, using HTML blocks 2–78 and PDF pages 3–16. The full-document search digests differ because the two publications introduce the judgment differently. Both return zero hits under the [specified searches](../judgments/protocol.md), replayable offline from the [masked texts](../judgments/masks.json.xz). [Additional receipts](references.json) cover the Lands Chamber and HM Land Registry. Full judgment texts, page images and guidance HTML are excluded from this directory.

Source material from legislation.gov.uk, the UK Supreme Court, the Upper Tribunal (Lands Chamber) and HM Land Registry is Crown copyright. Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). See the [Supreme Court’s terms](https://www.supremecourt.uk/about/terms-and-conditions). No Find Case Law source is used.

## The model and its limits

[Boundary.lean](Boundary.lean) uses only Lean’s core library. A span is the set of facts needed to support it. A family contains the final ten years and the other eligible spans within a single established period of adverse possession. A covers the final span. B covers at least one in the family. Longer qualifying periods contain a qualifying decade under the study’s continuous-period reading. A disconnected collection of years is not supplied as a span.

The author must decide what the dates and family mean before applying the proof. An interruption of possession, a successor, an intervening occupier, an eviction, an action or a further application can change the inputs or take the file out of scope. Paragraphs 1(3), 6–8, 12 and 13 illustrate further limits. The study does not decide attribution across people, the status of a trust, foreshore cases, calendar arithmetic, evidential burden or any other limb of a condition. It does not resolve a separate dispute about aggregating interrupted periods of belief.

- In the first model known positive and negative facts are disjoint. All completions are allowed, with **one value per label**. No decision is made about how an assertion becomes known. A known failure and an unproved assertion have different meanings.
- The proof about minimal records concerns deletion of known facts. Positive facts must constitute an eligible span containing no strictly smaller eligible span. Exactly one negative fact must remain in the final span. This is inclusion minimality. Distinct irreducible records need not contain equal numbers of facts.
- Removing candidate spans is a different operation. Keep the same facts and a subset of the original spans. For every span still possible in the original family, combine its requirements with the known positive facts. That set must contain the requirements of a retained span. The theorem proves this is both necessary and sufficient for B to agree on every completion. The special case of keeping only the final decade is safe precisely when B alone is impossible. These are statements about what to evaluate, with no licence to delete documents or collapse distinct findings.
- The second model orders events by natural-number ranks. Belief starts at the beginning and continues through a cut. Every later fact fails. With first qualifying completion at rank `e`, final rank `f` and possible cuts from `lo` to `hi`, B alone is possible exactly when `e < f`, `e ≤ hi` and `lo < f`. It is certain exactly when `e ≤ lo` and `hi < f`. The interval is non-empty and every cut in it is allowed. Assigning ranks and resolving endpoints remain external work.
- The [17 type locks](Statements.lean) preserve the quantifiers and hypotheses. Two altered theorems still prove after excluding unknown files or single-point ranges. Each must fail its own type lock. The [12 evaluator changes](mutants.py) must instead compile and return demonstrably different answers on concrete inputs. The six checkers receive all 17 original theorem roots, including the equivalence between the finite algorithm and the abstract conditions.

## Interactive table and finite checks

Use [interactive.json](interactive.json) directly or the identical `interactive` value in the result. Create one control for each entry of `periods` in chronological order. The key joins their selected codes without a separator. `Y` means qualifying belief throughout the block, `N` means no qualifying belief throughout it, and `?` allows either of those whole-block values. Render every item in `rows[key]` using `outcomes`. The starting record `Y?Y` permits neither or both. `YYN` permits B alone. No output is a registration decision.

[Compare.lean](Compare.lean) enumerates 33,528 labelled rows. [The Python interpreter](enumeration.py) independently supplies all 174,564 completions and evaluates the two original tests. It also checks minimality by deleting facts. There are 21,324 records for consecutive segments on one to seven positions, 12,096 records across every family of non-empty subsets of three labels with each possible final span, 27 interactive rows and 81 stress cases with repeated labels or empty spans. Empty spans test the formal algorithm only. A separate Python check enumerates 3,056 ranges on ordered records of length 10–25 against the single-loss theorem. Finally, 5,103 pairs of original and reduced families on three labels give 137,781 record comparisons. All agree with the exact test for safe deletion. These constructed counts carry no estimate of prevalence.
