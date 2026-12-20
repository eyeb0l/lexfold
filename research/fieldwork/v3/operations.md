# Running a private series

**TX-01 · Version 3 · Organiser and custodian only**

Use the three reconstruction archives together. Work from the resulting root with Python 3.14. Keep identifying details, access arrangements and consent away from analysis. Use a separate restricted location off the project and outside any shared or synchronised folder. All examples are instructions for a future authorised series.

## Check the materials

```sh
python3 -BS research/fieldwork/v3/check.py
python3 -BS -m unittest discover -s research/fieldwork/v3 -p test_revision.py
```

Preserve the seal and the two archive digests. The commands check dated sources, cases, orders, printed figures, score examples and dummy sessions. No seed or approval is included. Never refresh a seal to clear a failed check. Compare changes with the stored edition.

Give the independent reviewer only the separate review archive. Obtain the first return and any reservations privately. Have a witness record the receipt time and hash before unmasking. Keep every revision. Compare a copy using the following command.

```sh
python3 -BS research/fieldwork/v3/check.py --return-csv /private/review/return.csv
```

The comparison requires a complete return. It names differing file IDs and fields and exits unsuccessfully for a difference. Check reasons and authorities manually throughout. Resolve all objections before proceeding. Preserve objections outside the table, including reasons to reject its assumptions.

## Make one draw after clearance

```sh
python3 -BS research/fieldwork/v3/score.py allocate /private/study/tx03 --cleared
```

The last flag declares completion of the protocol checks. It cannot supply consent or oversight. Keep the printed receipt independently with a witness, date, version and closing rule. The destination must be new. Preserve any failed draw and explanation. Never reroll for balance.

A secret 32-byte draw generates the order of eight rows, then shuffles four assignments within each block by Fisher–Yates using domain-separated HMAC outputs with rejection of incomplete intervals. Separate outputs give random 16-digit hexadecimal codes. The receipt covers the exact allocation CSV. Restrict the seed, list and allocation flow. Use a fresh blank copy of the relevant table per role. Protect leading zeroes. Import UTF-8 strings with the supplied headers.

## Enter a block

- **flow.csv** keeps all 32 slots in order, using consecutive places. Mark unused or no_data with no allowance for unallocated and unretained places respectively. For retained work enter complete, limit or stopped and the agreed positive allowance in seconds. Complete means eight submissions or passes.
- **session.csv** needs eight rows per retained code in actual order. Use submit or pass for each handover. Use limit or stop on an interrupted file. If work ends between files, leave the last real event unchanged. Append unopened files as unseen in remaining assigned order. Use whole cumulative seconds or leave the entire clock blank on failure. Enter low, medium, high or blank, and 1 for live writing or working, otherwise 0. Confidence alone is no writing. Leave seconds and rating blank for unseen files.
- **first.csv** and **second.csv** each take eight rows per retained code in file number order. Enter code, file including form, decision, reason, authority, premature flag and the two conditional marks. Use 1 or 0 for the three flags. Use Y, N or O for each branch and a single minus sign in both fields on a single-record file.
- **ruling.csv** requires a full row for each dispute only. Preserve agreed fields. Keep reasons separately. Confirm the flags, conditional marks and any possible disclosure against the masked sheets.

Preserve an actual sequence deviation and pause. A wrong form, missing record or impossible combination also suspends the comparison. Keep a separate incident log. Never relabel work to fit a schedule or discard an awkward case. Remove all rows for withdrawn records and leave no_data in the flow. Reconcile withdrawals before every analysis.

## Keep the groups masked

Replace RECEIPT below with the independent draw digest. Run after each block. Supply the monitor only the resulting block totals. Review every pause before continuing.

```sh
python3 -BS research/fieldwork/v3/score.py monitor /private/study/tx03 --receipt RECEIPT
```

The custodian alone runs the next command after enrolment, withdrawals, marking and review have closed.

```sh
python3 -BS research/fieldwork/v3/score.py report /private/study/tx03 --receipt RECEIPT --closed
```

Both commands check the original receipt, allocation bytes and draw. The flags cannot enforce permissions. Protect output, backups and shell history. Never publish the internal report. Check counts, missing records and small cells before sharing any summary. Keep the planned denominator even if a condition was delivered poorly. Report departures. Complete and witness disposal under the agreed schedule.
