# When the same words lead to different answers

The [Universal Credit Act 2025, schedules 1 and 2](https://www.legislation.gov.uk/ukpga/2025/22/pdfs/ukpga_20250022_en.pdf) repeats a definition in two amendments. Compare the second marked reference in paragraph (6) on printed pages 13 and 18. Both say (5). Both links record the same destination, `p00887`. Both [first](../readings/print.tsv) and [second](../readings/second.tsv) AI readings place the reference inside its own quotation.

| Mark | Insertion | Source block | Target block | Agrees with that scope? |
| --- | --- | ---: | ---: | --- |
| `600eaff7` | Sch 1 para 7(d) | 9 | 9 | Yes |
| `329550f8` | Sch 2 para 2(7)(d) | 18 | 9 | No |

The block numbers count XML quotations in document order. Even the full marked paragraph, the recorded target text and the local text at the same numbered path are identical across these two marks. A rule given only those words and the shared fields below must return the same answer twice. One answer will disagree with the classification, or both marks must go for review.

## What the proof establishes

The [register](results.json) covers 140 selected marks in nine Acts. The two readings agree on scope for all of them, 136 inside and four outside. Comparing that scope with the XML gives 81 agreements and 59 disagreements. All four outside readings agree with a link leaving the quotation.

A deterministic rule sees the Act, the numbered path inside the source quotation, the visible mark, the recorded target ID, block, path and words, the words at that path in the source quotation, and the supplied inside or outside reading. The second test also gives it the complete [marked unit](../readings/passages.jsonl), including the position of the mark.

| Inputs | Opposing pairs | Fewest mistakes if all decided | Fewest referrals to avoid mistakes |
| --- | ---: | ---: | ---: |
| Shared fields | 37 | 37 | 74 |
| Plus marked unit | 31 | 31 | 62 |

[Quotation.lean](Quotation.lean) proves that twice the number of mistakes plus referrals is at least twice the pair count. It constructs a lookup rule attaining each exchange of one fewer mistake for two more referrals. The rule is fitted to these observations. This selected panel cannot estimate performance elsewhere.

The theorem `needed` characterises what additional evidence must reveal for exact classification with the supplied scope reading. It must let the rule recover whether the two block numbers match. The source block suffices. The original rule cannot see the outer source address, source block, local node ID, panel code or occurrence index. In all 37 pairs the local counterpart of the crossing link lacks an XML ID, so access to the local ID field alone would distinguish those pairs on this panel.

Scope alone cannot choose a replacement. At [Land Reform (Scotland) Act 2025, s 33(4)](https://www.legislation.gov.uk/asp/2025/15/pdfs/asp_20250015_en.pdf), printed pages 84–85, the two readings give a different path in five cases. For example, `5487fc0e` records 4(3) while both readings give 6(3). The register checks these five paths separately under `read_path`. No proof determines which reading is legally correct.

## Reproduce offline

From this directory, with Python 3.11 or later and the repository evidence available, run

```sh
python3 -B -S verify.py
python3 -B -S -m unittest -v test_model.py
```

[Ledger](ledger.py) joins the survey, panel, reading sheets and 63 HTML observations. A [second implementation](crosscheck.py) parses the XML with a DOM, reconstructs every feature and compares all 9,730 unordered pairs. Paths retain XML levels and numbers. Text joins descendant text and collapses whitespace. The marked unit follows the panel’s spacing and brackets. Distinct values receive sorted integer codes, with one dictionary shared by both target text columns. The tests separately optimise all 141 review budgets.

The single proof file needs only Lean 4.36.0. The second command below also requires that release’s exporter and six bundled checkers.

```sh
lean -DwarningAsError=true Quotation.lean
python3 -B -S verify.py --lean /path/to/lean
```

The full replay checks the seven theorem types, traces all 140 records, inspects the exported axioms and rechecks the proofs. Revealing the source block invalidates the old bound. Adding a premise to the final theorem fails the type check. Only a full replay with `--record` can replace the saved results. A plain Python run compares the evidence, table and file hashes with that record.

The legislative extracts contain public sector information from The National Archives and contributing legislatures under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
