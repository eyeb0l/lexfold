# Running and checking the pilot offline

**TX-01 · Version 2 · For organisers and analysts only**

No allocation for a live study exists here. The archive contains the materials, verification record and synthetic tests. Keep all study data in a restricted local directory **outside the project and its downloads**. Use Python 3.11 or later. The commands below run from the repository root.

## Check the unused materials

```sh
python3 -B -S research/fieldwork/verify.py
```

This command checks the forms, key, schedule, archived sources and [withheld examples](practice.md). It replays the [initial audit](audit/README.md), runs the synthetic tests and compares the files with the [assurance record](assurance.json). It reads no participant data and makes no live draw. The copy in `initial/` preserves the superseded wording as text. The [case key](keys.json) still has version 1 because the facts, amounts and minimum source references are unchanged.

The legal check uses the four official XML files identified in the [capture manifest](../formal/evidence/manifest.json). It checks document identity, the edition and extent of section 59A, the two amending instruments and selected passages. The [source sheet](sources.md) links the relevant provisions. The parenthesis in [SI 2008/838, regulation 2](https://www.legislation.gov.uk/uksi/2008/838/pdfs/uksi_20080838_en.pdf#page=1) calls the minimum the assessed amount. Its operative amendment substitutes a figure in regulation 3. [Section 59A(1)(b)–(d)](https://www.legislation.gov.uk/ukpga/1970/9/section/59A/2025-01-01) applies that minimum to the excess. The files stipulate adjustments and the validity of the claim. Recheck those decisions independently before use.

## Make one private draw

Only the independent organiser should do this, after the [preparation steps](README.md#before-recruiting). Replace the example path with a new directory name under an existing protected location. Do not use the synthetic seed or generate alternative schedules to choose from.

```sh
python3 -B -S research/fieldwork/study.py allocate /private/study/tx01
```

The command creates a fresh directory and refuses to replace one. Store the printed receipt independently with the witness, version, date and material hashes. The receipt is a SHA-256 digest of the exact allocation file. At each review compare it with the independently held copy. A digest kept only beside the file cannot establish which draw came first.

- `draw.bin` holds 32 random bytes from the operating system. Keep them secret. The program can reproduce the whole draw from those bytes.
- `allocation.csv` gives slot, random code, block, order row, form, presentation and the six file numbers. The organiser checks these against the sealed packs with a witness. Keep the list and `draw.sha256` out of readers’ and assessors’ hands.
- The draw shuffles the six rows and then the four assignments in each block. Each shuffle works backwards, exchanging the last available item with an item chosen from the remaining positions, including itself. The [implementation](study.py) uses HMAC-SHA-256 with separate labels for each draw and code. It discards the incomplete final interval before taking a remainder.
- `flow.csv` starts with 24 unused places. The other four tables start with headers only. Give each person a separate blank copy for their role. The custodian alone assembles the records for checking. Never share the whole directory.

## Enter the records

Use plain UTF-8 comma-separated files. Preserve codes as text, including leading zeroes. Keep the generated headers. Use only the permitted values below. Leave unavailable fields empty. Keep the signed [staff sheets](records.md), adjudication reasons and incident log separately.

| File | Who completes it | What to enter |
| --- | --- | --- |
| `flow.csv` | Organiser | Keep all slots in order. Use consecutive slots. Enter complete, limit, stopped, no_data or unused. Only retained readers have an allowance in whole seconds. |
| `session.csv` | Facilitator or custodian | Six rows per retained packet in the order actually presented. Append unseen files in the remaining assigned order. Enter the full file ID, event, cumulative active seconds, optional rating and writing flag. |
| `first.csv` and `second.csv` | Separate assessors | Six rows per retained packet, in file number order. Enter code, file ID, decision, reason, authority and premature flag. Keep both original files. |
| `ruling.csv` | Adjudicator | One full row per disputed file only. Preserve every agreed field. Keep reasons separately. |

**Closure.** Use complete after six submissions or passes. Use limit at the time allowance, including when time expires between files. Use stopped for an earlier end, even before the first file. Use no_data only for allocated places with no permission or no record, including a no-show. Leave unused for unallocated places only. Retain no case or marking rows for either of the last two categories. Reconcile all places against issue records before analysis.

**Events.** Use submit or pass for a handover. Use limit or stop on a file interrupted by the clock or an early stop. If the task ends between files, preserve the last actual handover and use the closure field. Use unseen for each remaining file. Never add zero seconds to represent an unseen file. Enter the agreed limit on an interrupted file at timeout. If timing is unreliable, leave the entire packet’s times blank and keep its decisions.

**Ratings and marks.** Use low, medium, high or blank. A writing flag of 1 means some live answer or working remains, including a dictated response. Use 0 for blank or unseen, even if someone marked confidence alone. Use M, U, O or C and three separate 0 or 1 fields under the [marking guide](assessor.md). Blank and unseen responses take O and three zeroes. Read disputed answers before joining any ratings.

**Departures.** Record actual order faithfully. A changed sequence triggers review and remains visible in the analysis. If a different form was given, the code was lost, a record is irreconcilable or the check fails, stop and preserve the permitted originals. Correct transcription only against those originals. Never relabel a packet or invent a replacement answer to make the command succeed. If the comparison cannot be reconstructed, close the series, report the failure and withhold that comparison.

## Review safety while groups remain masked

```sh
python3 -B -S research/fieldwork/study.py monitor /private/study/tx01
```

After every complete or final short block the custodian checks the agreed marks and the schedule. Give the monitor only the block summary. It shows allocated places, records unavailable, high-confidence errors, premature instructions and departures from assigned order. It repeats earlier blocks so that lost or withdrawn records can be reconciled. A true pause flag requires review. A false flag cannot exclude problems outside the data or clear a previous suspension. Use the [stop rules](README.md#when-to-pause). Retain review decisions separately.

## Analyse after closure

Only after enrolment, adjudication, withdrawals and safety review have closed should the custodian confirm closure and produce the internal report.

```sh
python3 -B -S research/fieldwork/study.py report /private/study/tx01 --closed
```

The report goes to standard output. Keep it private. The confirmation flag records an operator decision for this invocation. It provides no access control. A competent person must check the issue log, permissions and small cells before releasing any aggregates.

Start with `card_minus_sheet_percentage_points`. It gives the observed difference, the missing-work range among retained readers and the separate range over allocated places. A negative difference means fewer readers with an error in the card group at that endpoint. A missing comparison is `null`. Rates and differences use exact fractions, rounded once to two decimal places for display.

Use `by_presentation` for counts and denominators. The first position follows the logged order, including an unseen first file after a stop before opening. `all_six_supported` counts six supported decisions, even on an interrupted final sheet. Timing additionally requires six submissions and a valid clock. Medians and ranges are separated by agreed allowance. `agreement_all` and `agreement_reached` compare the original marks before adjudication. Check the [reporting rules](assessor.md#what-to-report) before interpretation. Add permitted withdrawal counts and any procedural departures from the separate records.

## Inspect the arithmetic

[Five Lean statements](Envelope.lean) cover the reader classification, possible counts, extreme group differences, empty denominators and lost allocations. A reader with any M already contributes one. An O can change the total only for a reader with no M. Each such reader can contribute zero or one. Use the two group sizes as a common product denominator. The least possible signed numerator pairs the smallest card count with the largest sheet count. Reversing those choices gives the greatest. Both choices can occur under these assumptions. The intermediate differences need not fill the interval.

The [synthetic tests](test_study.py) try all 4,096 abstract six-mark sequences, including some that the marking rules reject on file 2. They check all 206,116 pairs of feasible group totals for group sizes from one to twelve. The examples are generated in temporary directories and leave no field records. A test of the calculation cannot validate a human mark or the legal interpretation.

To repeat the proofs, point the verifier at the complete [Lean 4.36.0 toolchain](../formal/README.md). The tools run in a temporary directory. The standard offline check above only verifies the stored receipt.

```sh
python3 -B -S research/fieldwork/verify.py --lean /path/to/lean
```

The proof run checks the [statement types](CheckEnvelope.lean), compares all six-mark sequences with Python and tests two deliberate faults. One counts someone with M and O twice. The other assumes equal group sizes. Six programs check the same exported proofs. These checks do not establish independent legal agreement. To replace the receipt for a reviewed revision, add `--record` to a full proof run. Preserve previous versions and their findings separately.
