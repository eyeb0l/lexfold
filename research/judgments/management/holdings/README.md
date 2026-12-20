# Counting a holding once

[Chapter](../essay.md) · [eight readings](readings.json) · [PDF register](documents.json) · [XML receipts](evidence/manifest.json) · [combined record](law.json)

This is a separate extension, made on 15 December 2026. It leaves the earlier [one-tenant model](../model/Membership.lean) and its results unchanged. The legal readings are desk research for England. They have not had independent professional review.

## Which facts are supplied?

* Give one row for every flat in the relevant premises. Assume a qualifying building apart from the two numerical tests in section 72(1)(b) and (c). The rows include flats with no qualifying tenant. An empty row means that absence is **known**. If the facts are uncertain, run the possible completions separately.
* Establish the long lease and the exceptions first. Check the business tenancy exclusion in section 75(3), all three conditions in (4), the inferior lease in (6) and joint status in (7). The arithmetic cannot establish a title, decide a priority contest, apply Schedule 6 or determine the extent of the premises.
* List every person who constitutes the qualifying tenant, once per flat, identifying the same person consistently across flats. Mark membership **in that capacity** at the instant the claim notice is given. A right to join under section 74, an agreement, an application, a vote and admission can have different dates. Check the register, any election, the status of subscribers, joint applications, authority to apply, succession, changes of joint holder and cessation. See articles 26, 27 and 33. The exercise fixes all those facts. It cannot infer one membership from another.
* Read sections 75, 79 and 112 together. On this interpretation a qualifying flat is represented only if the whole qualifying tenant is a member. A qualifying tenant holding several flats contributes for each holding. The strongest evidence is for separate leases and for recorded members whose other joint holders had not joined. Neither First-tier Tribunal decision binds another tribunal. Treat overlapping joint groups and a single lease of several flats as tests of the interpretation. Article 26(4) operates on admission. Compare the discussion in *Oatlands* with the findings on applications in *226 URR*, including the reasons at paragraphs 62–63. The single most useful further check would be an appellate decision on admission in these circumstances.
* Count only the qualifying memberships that survive those checks. Section 80 requires particulars. Section 81(2) concerns a particular misstatement in a notice that has enough qualifying members. Equality of the two numerical tests on an eligible building does not validate a defective notice. The separate invitation exercise fixes the status of each person before invitations until claim. It takes effective giving as an input and leaves prejudice and outcome undecided. An invitation can be owed even to one of two joint holders. The two clocks in the chapter measure different events.

## What was checked?

[The legal check](law.py) matches the 21 January 2022 chapter against a second retrieval, against 4 July and 1 August 2023 and 15 April 2025, and against 1 December 2026. The July and April dates come from notices. They are not findings as to actual service. The 20 selected chapter passages match. Six passages of the English articles and the first three printed subsections of Companies Act 2006 s 112 match across the first four dates. In all four copies the XML identifier for subsection (1) recurs on (3). The check selects by the printed paragraph number within the section and challenges that selection. Other checks cover the company register, the change to section 107 either side of 3 March 2025 and the two waiting periods. These are targeted text checks. They do not establish that every relevant provision or effect has been applied.

The [proofs](Holdings.lean) check bounds, the accounting identity, the direction of the headcount error, the threshold and the consequences of crediting an incomplete group. A partly represented holding has at least one admitted person and at least one missing. Each admitted person after the first on the same flat is an additional name. All names after the first occurrence of the same person across flats are repeats. With each person entered once per row, these conventions give

    complete holdings + additional names + partly represented holdings
        = distinct admitted people + repeat appearances

The Python implementation uses sets and a frequency table. The Lean computation uses lists and recursive counts. We tried all multisets of one to four flat profiles for three labelled people. Each person can be absent, present without membership or present with membership. There are 27 profiles, so the number of blocks is 31 choose 4, less one for the empty block. Different orderings of the same flats are ignored. Renaming a person can yield another trial. The model allows different admissions in different capacities. These are synthetic inputs, including combinations that might never arise in practice.

[Recorded checks](results.json) cover all 31,464 trials. Of the 31,005 satisfying the numerical building conditions, using people instead of complete holdings crossed the threshold wrongly in 18,614 cases in one direction and 270 in the other. Crediting any partly represented flat gave 19,231 false passes. On 3,735 trials, extra names or incomplete groups exactly cancelled repeats. These are different, overlapping tests. None of the figures estimates a population frequency. [The five-flat exercise](../../../../site/management.html#five-flats) goes beyond the bounded grid. The exercise distinguishes 16 complete membership patterns and 65 partial records. Where admission is unclear, agreement is known. Vary each uncertain person independently. Keep A’s two flats together. Compute the exact attainable totals, even if the integers in between are impossible. Credit a flat unconditionally only if it counts under every completion.

When outcomes differ, the display gives the minimal groups whose membership would be sufficient, and separately the minimal groups whose non-membership would be fatal to the count. For example, uncertainty over all four people gives two sufficient groups, A with D, or A with B and C. The three ways to show a shortfall are to rule out A, both B and D, or both C and D. Mixed answers can require further checks. If memberships are linked in another way, the stipulated alternatives are unsuitable.

The Python tests cover all 1,296 combinations including 625 with no evidence missing. For each incomplete record they check every completion and remove each fact from every stated group to test minimality. The formal results concern the underlying count. They do not certify this search, the status shown in the browser or the legal assumptions.

## Reproduce

Run from the repository root. The ordinary run uses the standard library and checks the evidence, the complete Python trace against its recorded digest, the earlier numerical model and the tests. The optional Lean run compiles the earlier module and the extension in isolation, checks the [statements](Statements.lean), compares the complete line-by-line trace, runs the negative controls and rechecks the exported proofs with the six checkers in the pinned distribution.

```sh
python3 -BS tests/research.py judgments/management/holdings
python3 -BS tests/research.py judgments/management/holdings --lean /path/to/lean
```

The PDFs are not included. To check exact copies obtained separately, put each under its key in [documents.json](documents.json) with the suffix `.pdf`. The two Supreme Court records are also checked against the existing paper digests and paragraph index. The optional `--pages` check uses pypdf to test the page count and presence of each recorded number at a line start on the stated physical page. It cannot certify the speaker, the proposition or the reasoning. Markers in the Law Commission paper use the consultation’s paragraph numbers and its date is the start of consultation.

```sh
python3 -B research/judgments/management/holdings/law.py --copies /path/to/copies --pages
```
