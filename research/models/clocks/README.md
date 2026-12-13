# Two legal calendars

The [chapter](essay.md) studies [CJ-D1](../../work/data.json) and [DR-INF-01](../../information/data.json) at 1 January 2025, with a separate comparison at 1 December 2026. The service examples concern proceedings in England and Wales and service in London. The review examples concern English councils under the Environmental Information Regulations 2004. This is a study of two proposed texts. It cannot calculate a deadline for a live file.

## Reproduce the edition

Run from the repository root with Python 3.11 or later. The checks require no network, installed Python packages or credentials.

```sh
python3 research/models/clocks/verify.py
python3 -m unittest discover -s research/models/clocks -p 'test_clocks.py'
python3 research/models/clocks/verify.py --lean /path/to/lean
```

The first command checks the source extracts and earlier models, recalculates [all dated results](dates.csv), reconstructs the expected Lean replay, and compares bytes against [the recorded run](results.json). The second independently rechecks every CSV value by binary search over ordered government working dates. It also injects bad records and tests non-standard calendars.

Only the third rebuilds the proofs. Use the complete official Lean 4.36.0 distribution pinned in [the first study](../../formal/README.md). [The shared runner](../../formal/verify.py) supplies the compiler and checker configuration in a new temporary directory. The local files replace the first study’s modules there. We check all nine named declarations, their types and reported axioms. Six tools replay the exported terms. Only `propext`, `Classical.choice` and `Quot.sound` are permitted. No network services or external Lean packages are used. After reviewing an intentional revision, adding `--record` to a full run replaces both output files.

## What the proofs mean

[Rules.lean](Rules.lean) uses natural numbers as consecutive civil dates. Seconds since midnight and the service event are inputs. A calendar assigns each date a Boolean. Its roll must return the first qualifying date on or after any starting date. The general results in [Claims.lean](Claims.lean) do not assume a regular week or any bound on a closure. The executable version searches a finite list with an open tail. [Replay.lean](Replay.lean) rejects a result that would need that tail. Days outside the source period are padded as closed, and the dated comparisons check that every result falls inside it.

- **Service.** One calculation tests the second calendar date and defers if closed. The other searches from that date. The timed branches test eligibility for same-day service and the converse conditions for deferral. The two formulations retain a separate fax transmission date for the fallback. The comparison with rule 6.14 assumes the same posting act as the relevant claim-form step. The proofs do not test validity, time zones, deadlines for completing the step, alternative service, disputed facts, transitional provisions or overseas scope.
- **Review.** After selecting the legally relevant trigger, one calculation steps forward 40 times, each time taking the next working date. The other counts working dates strictly between trigger and action. The same two mathematical readings apply to each of regulation 11(2) and (4) and the corresponding proposed rows. Neither text specifies a software algorithm. This is a check on the numerical ceilings alone. The examples require an action on or after the trigger. The proof of the upper bound also holds algebraically on earlier dates and makes no finding about their validity.
- **Counting through a date.** The [old comparison](../../information/test_refactors.py) accepts a pre-counted number up to 40. We supply the count of qualifying dates after the trigger through the action, including the action date if it qualifies. Applying that convention to every calendar date loses information immediately after day 40. An input restricted to working dates would avoid this particular ambiguity by excluding the disputed dates entirely. The original agreement across 6,144 combinations remains reproducible. The defect concerns the representation of the input. Nothing here establishes a defect in the words of regulation 11.
- **Separate factual questions.** The review clock does not resolve the applicant’s belief, the moment of receipt or effective notification, promptness, how to reconsider the evidence, or what a remedy must contain. The two ICO decisions supply reported request and response dates. Using the request date as receipt is our assumption. We test timing against the Commissioner’s conclusions without inferring that any on-time response satisfies regulation 11.

[Locks.lean](Locks.lean) states every proposition independently. Two weaker statements have proofs but fail these type checks. Each of the six [deliberate rule changes](mutations.json) must compile, compute the changed result on a known witness, admit a proof of the **negation** of the original proposition, and break the corresponding proof. [Witnesses.lean](Witnesses.lean) supplies calendars proved admissible independently of the changed theorem. A failed tactic by itself is insufficient.

## Read the data

Each row of [dates.csv](dates.csv) treats the same civil day as a separate hypothetical trigger for each example. There are 365 starts in 2025 and 273 from 1 January to 30 September 2026. Every day is included regardless of whether offices were open. No case frequency or actual activity is inferred. The last forty-first working date is 26 November 2026.

| Columns | Meaning |
| --- | --- |
| `trigger_date` | Posting, sending or review trigger, depending on the column |
| `post_non_claim`, `post_claim` | Deemed dates in London under rules 6.26 and 6.14 |
| `email_162959`, `email_163000` | Ordinary document sent by permitted email one second before and exactly at the cutoff |
| `eir_uk_day_40`, `eir_uk_day_41` | Consecutive qualifying dates under the UK-wide exclusion rule |
| `eir_ew_only_day_40` | Counterfactual using only England and Wales holidays |
| `eir_no_scottish_special_day_40` | Counterfactual removing only the special Scottish holiday on 15 June 2026 |
| `late_calendar_dates_with_40_elapsed` | Dates strictly between day 40 and day 41, all outside the deadline |

[calendars.py](calendars.py) checks 17,870 service rows. Each start has four times and seven method and fax-date combinations, plus six dated illustrations from Practice Direction 6A. For this comparison we give an isolated copy of [the original service code](../../work/verify_rules.py) the observed England and Wales calendar. The method functions are unchanged. All its original assumptions about valid service remain.

The 1,549 review windows cover both calendars for every start and the further special-holiday counterfactual for 2026 starts. The 2025 windows all end before the special day. For each window, Lean and Python compare the trigger, the following date, working day 39, and every date from day 40 to day 41 inclusive. These are 8,510 action dates across windows. Python additionally checks every date from each trigger to day 41 against the earlier numerical tests, in both positions, for 38,994 UK-calendar action dates. The scripts compare 19,419 complete protocol rows and reject 15 malformed ones. The counts include repeated dates in different scenarios.

## Sources and repeat observation

The [paired legislative archive](../../changes/evidence/manifest.json) supplies 11 provisions at both dates. [Additional legislation](evidence/manifest.json) includes the old procedural rules and the 1971 holiday provisions. [sources.py](sources.py) replays the 2009 change to the parenthesis below rule 6.26 and the 2011 insertion into its opening sentence. It checks both sides of commencement, compares the six rows cell by cell ignoring layout whitespace, and checks the Ministry of Justice publication separately. Relevant wording is checked even where a different portion of a paired provision changed.

The [other receipts](evidence/publications.json) cover the complete GOV.UK holiday data, five Gazette proclamations, Ministry of Justice and ICO HTML extracts, and the relevant page streams of two decision notices. Good Friday and Easter Monday use the 2025 and 2026 feast dates. The remaining dates are checked against the fixed and movable exclusions in Schedule 1 and the appointed holidays in those proclamations. The GOV.UK calendar is evidence of published dates. The legislation and proclamations supply the legal distinctions.

Whole-source digests and extract offsets are recorded for partial captures. For the two PDFs the offset and length refer to the compressed stream. We retain the decompressed stream and check specific passages within its literal text arrays. These checks are tailored to the recorded files. The full-source hashes of partial captures can only be rechecked on reacquisition.

These optional commands use `curl` and require fresh destination directories. Compare the new receipts with this edition, allowing for observation timestamps and changes to web page markup.

```sh
python3 research/models/clocks/capture.py /path/to/new/legislation
python3 research/models/clocks/capture.py --publications /path/to/new/publications
```

Contains public sector information from The National Archives, The Gazette, GOV.UK, the Ministry of Justice and the Information Commissioner’s Office under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The interpretations, reconstructed dates and software are the authors’ work.
