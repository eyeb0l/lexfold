# Did the words change?

**The statutory wording matched in all 61 pairs.** Only ten pairs were identical byte for byte. The [repeat requests](../evidence/manifest.json) on 13 December 2026 specified the same **1 January 2025** version as the [original sample](../../../../data/analysis.json). All 61 responses identified the requested instrument and date.

| First distinction between the two copies | Instruments |
| --- | ---: |
| Identical response bytes | 10 |
| Only the order of attributes on unapplied effects differed | 32 |
| Changes confined to the XML metadata section | 14 |
| Metadata changes plus new date or extent labels elsewhere | 4 |
| The same kinds of changes plus a revised editorial note | 1 |

Each instrument appears once. Sorting only the attributes on opening `ukm:UnappliedEffect` tags restored **byte-for-byte equality** in all 32 pairs in the second row.

## What a reader could notice

In the **Environmental Protection Act 1990**, compare the [original XML](../../../../data/raw/ukpga-1990-43.xml.gz) with the [repeat](../evidence/ukpga-1990-43.xml.gz). Find commentary `c18879831` on the Scottish waste management provisions in Part II.

| Original | Repeat |
| --- | --- |
| “Ss. 44ZA-44ZD and **preceding** cross-heading inserted” | “Ss. 44ZA-44ZD and cross-heading inserted” |

The repeat links sections 44ZA–44ZD. In that note, the `Operative="true"` flag moves from article 2(1) of SSI 2003/134 to its Schedule. Both remain cited. The sections and cross-heading read identically.

Across five instruments, 32 elements gained `RestrictEndDate` and 21 of those also gained `RestrictExtent`. Neither attribute lost or replaced an existing value. Counts include wrappers and their children.

| Instrument and locations to inspect | New end dates | Elements with new end dates | New extent labels |
| --- | --- | ---: | ---: |
| Legislation (Wales) Act 2019, Schedule 1 | 1 Dec 2026 | 1 | 0 |
| Road Traffic Regulation Act 1984, preliminaries, Part VIII and material around ss 64, 99 and 122 | 26 Nov and 7 Dec 2026 | 9 | 3 |
| Town and Country Planning Act 1990, s 262 group and s 262(1) | 26 Nov 2026 | 2 | 1 |
| Environmental Protection Act 1990, Scottish waste management block and s 44ZA group | 4 Dec 2026 | 2 | 0 |
| Companies Act 2006, Schedule 7 paras 5–11 and Schedule 11A Part 1 | 27 Nov 2026 | 18 | 17 |

Find `schedule-7-paragraph-6` in the [Companies Act](../../../../data/raw/ukpga-2006-46.xml.gz). The [repeat](../evidence/ukpga-2006-46.xml.gz) retains the start 6 April 2008 and adds the end 27 November 2026 and extent `E+W+S+N.I.`. An ancestor can already carry a label. These differences do not establish changes in legal effect or territorial reach.

## What changed in the metadata?

Checking `dc:modified` alone would detect seven of the 19 changed metadata sections and miss 12. All 61 retained their `dct:valid` value.

Unapplied effects lists changed in 18 instruments. Across the sample, 4,104 records became 4,116. Matching by `EffectId` and occurrence within each document finds 31 additions, 19 removals and 244 edits. Six lists reordered shared records. IDs can repeat, for example in the Universal Credit Regulations 2013.

* 113 edits changed only `Modified`. Another 113 changed `Modified` and `Row`. The remaining 18 also changed child elements.
* Ten [Criminal Justice Act 2003](../evidence/ukpga-2003-44.xml.gz) records gained a second `InForce` entry giving 12 February 2027 and citing SI 2026/1249 reg 2. Compare [the earlier copy](../../../../data/raw/ukpga-2003-44.xml.gz) at `EffectId="key-2dfb71f2cbb4a47365c2678c794ce2df"` for s 260(1). This reports the publisher's entry. No commencement conclusion follows from the comparison.
* Two heading references changed targets, one for s 246 of that Act and one for s 277A of the Sentencing Act 2020. In the other six records a space follows a savings reference where the XML previously had no tail text.

## Reproduce the comparison offline

Run from the repository root with the Python standard library.

```sh
python3 -B -S research/verification/sameday/wording/replay.py
python3 -B -S -m unittest discover -s research/verification/sameday/wording
```

The first command checks the complete [record](results.json). Use `--input DIRECTORY --show` for a different manifest or `--write` to regenerate. Replay checks body digests, lengths and identities, reuses identical originals and lists unmatched requests separately.

* The tree check compares expanded names, child counts and order, attributes by name, text and tails. It ignores XML comments, processing instructions and namespace prefix spelling. Excluding metadata, monitored scope attributes and commentary leaves identical parsed trees, including whitespace, in all 61 pairs.
* Reading order retains all 278,369 `P1`–`P7` elements, repeated identifiers, marks and punctuation attributes. Paths count same-name siblings from one. Identical parsed bodies need one traversal.
* Each text run counts once. Commentary and notes take priority, then marks, headings, embedded amendments and extracts, tables, versions, body and schedules, then other text. Paths retain nested contexts. Inline text joins before whitespace collapses. Text after markers survives.
* See `scope_changes` for paths and direct values, `changed_commentaries` for both readings, `streams_changed` for first divergences and `metadata.effects.changes` for edits. Subfields give attributes, text and tail. Null marks absence. See the [protocol](../protocol.md) for scope.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
