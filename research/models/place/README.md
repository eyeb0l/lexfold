# What must survive a shorter rule?

[The chapter](essay.md) compares [HOU-D1 and PLN-D1](../../housing/data.json) with English law at **1 January 2025**. It asks what data survive a change of drafting and how many examples distinguish plausible copying mistakes. [The results](results.json) include the eight reader examples, exact propositions, proof locations, small exhaustive searches, control cases and source digests.

## Reproduce the study

Run in the repository or the full research archive with Python 3.11 or later. The first two commands need only the standard library. Neither makes a network request or executes Lean.

```sh
python3 research/models/place/verify.py
python3 research/models/place/test_place.py
python3 research/models/place/verify.py --lean /path/to/lean-4.36.0/bin/lean
```

The offline check validates both draft texts, 21 archived XML responses and the recorded external receipts. It resolves the three statutory names under both readings, regenerates the Python expectations and compares the complete release record. Fourteen [focused tests](test_place.py) challenge the evidence, examples and classifications.

The third command uses the full [Lean 4.36.0 release](https://github.com/leanprover/lean4/releases/tag/v4.36.0) and the [shared export checks](../../formal/verify.py). It builds in a temporary directory, checks 17 [propositions](Claims.lean) against [separate type declarations](Locks.lean), audits axioms and runs six checkers on the same export. It then compares [Lean](Replay.lean) and [Python](experiments.py) on 59,631 rows and rejects 14 malformed inputs. Two weaker propositions still compile but fail their type checks. For each of [18 edits](mutations.json), the verifier checks the changed answer, proves the negation of the original proposition using a witness and requires the named proof to fail.

The checkers share a formalisation. They cannot establish statutory meaning. To replace the recorded results after reviewing changes, add `--record` to the third command. The result file omits its own digest. The hashes detect drift against a retained edition and are not a signature.

## Where judgement enters

- **Deposits.** [Schedule 1, paragraphs 2–3](https://www.legislation.gov.uk/ukpga/2019/4/schedule/1/2025-01-01) identifies security and a pre-grant holding payment. Schedule 2 paragraphs 1 and 6–7, sections 28 and 30(11), and Housing Act 2004 sections 212(8)–(9) and 213 supply separate gates. Classify each portion by use, ordinary receipt, eligibility under each Act and evidence of the payer’s consent. A disputed conversion remains unresolved. Only established dates enter the arithmetic. The calculation assumes distinct effective receipts and excludes replacement-tenancy questions. Paragraphs 2–4 supply a separate holding-deposit example with no competing trigger or exception.
- **Demolition.** The [model](Place.lean) addresses ordinary listed-building demolition within SI 2001/24. It takes statutory scope, valid permission, compliance, reasonable recording access, duration, officer authority and the content of a reply as inputs. It checks event order using separate positions even within a day. Supply a qualifying subinterval if a longer period began before grant. Only evidence available before works enters this enquiry. An otherwise positive result with notice no later than grant is referred for review. The rule about review is editorial. Neither Wales nor the retention route under section 8(3) is decided.
- **Time and scope.** Supply the effective commencement of each hypothetical draft. The agreement or start of works selects the text. The [later comparison](../../changes/essay.md) explains why the 2025 tenancy population cannot simply be reused in 2026.

## Inspect the evidence

[Source checks](sources.py) read the [housing captures](../../housing/evidence/manifest.json), [later captures](../../changes/evidence/manifest.json) and [four supplementary responses](evidence/manifest.json). The two dated whole Acts are checked against separate provision captures. For section 8(2), the program compares the printed subsection across three versions and then resolves each name using the Order or the draft.

[External receipts](evidence/external.json) retain file and page digests for three PDFs and content digests for the GOV.UK guidance. The [guidance](evidence/guidance.json.gz) can be checked offline against the complete GOV.UK content response. The PDFs are not redistributed. [Lord Hope’s speech](https://publications.parliament.uk/pa/ld199697/ldjudgmt/jd970206/shimiz03.htm) is an editorial reading with a pinpoint and a short passage in [external.py](external.py). No full transcript digest is claimed. Fresh checks are optional and use curl. Choose new output paths.

```sh
python3 research/models/place/collect.py /tmp/place-xml
uv run --with pypdf==6.4.0 python research/models/place/external.py /tmp/place-receipts.json
```

In the result record, D tests individual portions, H the holding-deposit periods, L the ledger and P the recording rule. Q tests one file against one assignment and A checks the fixed and adaptive signatures. A profile gives the notice, access and reply names in that order. One denotes the Commission and zero the old name. In an answer string, one means success on that file. Thus profile `111` yields `11000` on the five fixed files A–E in the chapter. The adaptive run pads the shorter branch by repeating A. The grids include impossible histories and mathematical extremes to expose errors. Their frequencies say nothing about actual cases.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Crown copyright where indicated.
