# Two statutory calculations in Lean

Read [A penny and a day](essay.md) for the findings. [The result record](results.json) joins each study to its draft, input conditions, worked cases, primary passages, theorem names and deliberate errors. All amounts in the data are integer pence. A repair timeline starts on the first day that counts towards the original period.

The legal baseline is **1 January 2025**. The source observations were made on **13 December 2026**. HMRC manuals and developer publications are evidence of how the rules were presented. The Finance Act 2025 example illustrates a later change in the inputs.

## Reproduce the checks

Run from the repository root, including after extracting the research-materials archive. Python 3.11 or later suffices for the offline audit.

```sh
python3 research/formal/verify.py
python3 research/formal/test_checks.py
python3 research/formal/attachments.py
```

The first command compares the recorded release with the current proof and data hashes, checks the source passages, replays the two amending instructions and regenerates all Python expectations. It explicitly reports that it did not run Lean. The second runs 15 regression and negative controls, including comparisons against the earlier Python models and rejection of wrong source versions, duplicated anchors, altered formulae and incorrect workbook sheet references. The third prints the extracted HMRC material.

For an actual proof run, use the complete [Lean 4.36.0 release](https://github.com/leanprover/lean4/releases/tag/v4.36.0) at commit `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`. No Mathlib, network service or external project dependency is needed. The verifier uses the six bundled checking programs, so a minimal distribution containing only the compiler is insufficient.

```sh
python3 research/formal/verify.py --lean /path/to/lean-4.36.0/bin/lean
```

With that toolchain installed through elan, `--lean lean` also selects the version in [lean-toolchain](lean-toolchain). The binaries are deliberately excluded from the archive. The recorded run used the official macOS arm64 release, whose compressed distribution had SHA-256 `49acada8749ad1343eff1224a3d2510ac61ed53363d37b5e738e8c587e7deabd`.

The verifier builds fresh modules and a proof export in a temporary directory. It checks the following in sequence.

1. [Rules.lean](Rules.lean) defines both readings and the alternatives. [Claims.lean](Claims.lean) proves 19 statements. Each must still inhabit the independently written type in [Locks.lean](Locks.lean). Only the standard axioms `propext`, `Classical.choice` and `Quot.sound` appear across the exported declarations.
2. The verifier asks `leanexport` for those named theorems and their dependencies. It checks that none is missing and inspects the axiom inventory. The same export goes to `leanchecker`, `leanchecker-paranoid`, `lean4lean`, `nanoda_bin`, `con-leche` and `con-ron`. The checkers share an input. Six successful runs do not supply six independent legal readings.
3. [Replay.lean](Replay.lean) receives integer inputs from [comparisons.py](comparisons.py) and returns the model outcomes. Python uses exact fractions and steps through stopped days. Each answer is compared in order. Every worked case is in this grid. Ten additional malformed protocol rows must fail, including negative, incomplete and fractional inputs.
4. Two weaker statements must compile and then be rejected by the original locks. One adds a positive-assessment precondition. The other relaxes the maximum lost period to 24 days.
5. Each of [12 mutations](mutations.json) must apply exactly once to an otherwise unchanged model. The altered rules must compile. Lean checks a concrete witness before and after, and the named proof must fail within its own source range. A failed proof alone could be a tactic problem. Lean must also prove the **negation** of the corresponding statement from [Locks.lean](Locks.lean) under the altered rules, using the witness to specialise the claim. A compiler crash, missing executable or syntactically invalid replacement cannot count as a detection.

Use `--record` only with `--lean` after reviewing changes to the model, data or verification code. It rewrites the deterministic result record after all checks succeed. The checksums identify a release and guard against accidental drift. They are not an external signature. A change to either draft’s actual text also requires an explicit update to its digest in [verify.py](verify.py).

## What the models assume

| Rule | Inputs supplied by the researcher | Outside the proof |
| --- | --- | --- |
| [TX-D1](../work/data.json), regulation 2 | Ordinary UK income tax figures under TMA 1970 s 59A, adjusted as required, non-negative and expressed in pence. Compare the positive excess with £1,000 and with one fifth of the assessment. | Assessment status, PAYE adjustments, directions, claims to reduce or cancel, amended or discovery assessments, other liabilities, fractional-penny instalments, commencement and the power to make the instrument. |
| [DR-CON-01](../information/data.json), clause 1 | A qualifying UK goods contract, one repair or replacement requested or agreed during a running period of 1 to 30 days. Returned goods still fail to conform. The receipt day is the day of receipt by the consumer. | Trigger classification, proof of defect, contractual extensions, multiple attempts, partial rejection, a successful repair, agreement before the clock starts, reasonable time and significant inconvenience. |

A threshold result identifies a comparison only. The model returns false when the assessment is zero or deductions equal or exceed it. Natural-number subtraction saturates at zero and the initial positive-excess test avoids division by zero. The comparison that rounds **up** computes the smallest whole-penny amount meeting an exact fraction. It does not round down the statutory threshold. The two alternative shortcuts keep every other input fixed.

For a valid repair request and no receipt date the result is `pending`. An impossible sequence or a date outside the study’s original period gives `outside`. Neither result implies the person has no remedy. Day 1 in this model corresponds to 2 March in the draft’s example with all starting conditions met on 1 March. The regression checks convert the earlier calendar ordinals to running days before comparing answers.

## What was compared

The tax grid contains 64,251 distinct pairs. It preserves the earlier 63,507 candidate pairs, expands one-penny windows around five selected assessments and includes integers larger than a machine word. Each row checks the source, the restatement, the two alternative shortcuts, the Stage 13 branch and the literal workbook label. The results compare branch conditions under exact arithmetic. We did not run a spreadsheet engine or HMRC’s production software.

The 29,435 repair rows contain 28,365 completed timelines covering original periods from 1 to 30 days, every valid request day and returns zero to 60 days later. There are also 465 open waits, 465 reversed histories, 120 requests just outside the valid days, 18 controls with invalid original lengths and two long waits. The longer examples test arithmetic only. No inference about reasonable time follows. These artificial grids are separate from the general proofs and give no estimate of population frequencies.

## Reconstruct the sources

[The capture manifest](evidence/manifest.json) records the exact source URLs, dates and hashes of 14 uncompressed responses. The corresponding compressed bytes are included. [The source checks](source_checks.py) verify instrument identity and version, find unique local CLML anchors and require the claimed excerpt there. The two tax substitutions each need a single target in the correct regulation. Deciding which instruments to read and how to translate them into predicates remains a legal and editorial judgement.

[The technical manifest](evidence/attachments.json) links six HMRC downloads to their original publication records and distinguishes whole-file digests from the hashes of retained XML members. Only selected, unmodified XML is retained. No workbook, macros or executable document content is needed. The reader resolves sheet names through workbook relationships, checks the named £1,000 limit in the data sheet, and reads both the stored labels and formulae. A cached result is never treated as evidence of a calculation on the model inputs.

| Developer release | Test generator | POAs (c13) sheet | Named limit |
| --- | --- | --- | --- |
| [2025](https://www.gov.uk/government/publications/self-assessment-technical-specifications-2025-for-individual-returns) | 2.4.0 | Hidden | data!E133 |
| 2025 | 2.4.1 | Visible | data!E133 |
| [2026](https://www.gov.uk/government/publications/self-assessment-technical-specifications-2026-for-individual-returns) | 1.5.4 | Hidden | data!E132 |

The two 2025 publications are versions within one release. They cannot be treated as independent measurements. The formulas at I42 and I48 differ across releases. The analysis passes already selected amounts to those cells and checks the comparison at I51 and I71. It holds the separate claim-to-reduce branch off. The later TRF illustration assumes an additive amount removed from both inputs. It is not a derivation of the full tax return.

[Three PDF reading records](evidence/page-checks.json) include the pages consulted and the digest of each complete file. The PDF bytes are not redistributed. The business guide’s watch example was read visually on page 46. It checks one worked result, with the request-day variation supplied by this study. The arithmetic of the model does not depend on reading a PDF.

An optional live comparison fetches the six original HMRC attachments and three PDFs with curl, checks whole-file digests and compares every retained XML member byte for byte. It leaves the frozen data untouched.

```sh
python3 research/formal/attachments.py --compare-live
```

A changed file requires investigation. It does not establish a change in law. The source material includes public sector information from The National Archives and HM Revenue & Customs under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The worked examples and formalisation are independent of those bodies.
