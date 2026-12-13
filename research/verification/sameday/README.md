# Two observations of a single edition

The version requested in both sets of files is **1 January 2025**. What varies is when the request was made. The first set is the project's November 2026 archive. The second was obtained on **13 December 2026**, between 10:10:59 and 10:19:37 UTC. A publisher's date on an Act is not the timestamp of our request.

Our [protocol](protocol.md), [collector](capture.py) and the original inventory are fixed in [before.sha256](before.sha256). These are local records, with no independent registration. We had already observed changes in modification dates on four instruments when studying [repeated provision addresses](../retrieval/README.md). The repeat examines the entire fixed collection. It is not a random or prospective test of a publisher's performance.

## Three levels of comparison

1. [Response and wording](wording/README.md). All 61 URLs returned the requested edition. Ten files have the same uncompressed digest. In 32 others a change to the order of attributes on records of unapplied effects accounts for every different byte. Nineteen differ in the parsed metadata. In five of those, additional date or territorial attributes appear outside it. One of the five also has an altered editorial note. We found no alteration to the statutory wording, headings or sequence of the 278,369 numbered entries.
2. [Extraction](results.json). We ran the same five extraction tools against the second group in a disposable directory. Every original instrument and ordered reference matched, including source and destination. All 7,876 references in the corpus, 106 table hits, 1,853 named passages, 6,086 retained definitions and 48 occurrences of repeated dated addresses were preserved. These are overlapping counts from different comparisons. Only the extracted end dates changed in the provision list, affecting 16 of 33,682 records. The list of editorial effects is a separate input. We matched both effect counts for each document to the independent XML reading.
3. [Primary instructions](notes/README.md). A new future date in the Criminal Justice Act 2003 is supported by the commencement instrument. One of the ten records links to the wrong half of a two-part instruction in both files. The [article](essay.md) explains why a digest cannot settle which law applied on a particular day.

## Follow a discrepancy into the statute

The repeats agree on a sentence that contains an extra verb. [Reapply all six instructions](substitution/README.md) to the previous version of section 260, then follow the adjacent section into [a saving that mentions a different event](transition/README.md). Compare [four instructions to prisons](interval/guidance/README.md) and the [arithmetic of the examples](interval/README.md). The studies answer different questions. A stable copy can reproduce an error. Even an accurate copy can leave the legal effect open to argument.

Two other checks use the same editions. [Where the definition sits](../detached/README.md) explains why the last subsection of the older section 261 needs its neighbouring list. [Which list was amended](../territorial/README.md) tests the consequences for Lexfold’s own definitions inventory.

## Reproduce the result

From the repository root, with the original extracts present, run the following in order. Each uses Python's standard library. No website is requested.

```sh
python3 -B -S research/verification/sameday/wording/replay.py
python3 -B -S research/verification/sameday/compare.py
python3 -B -S research/verification/sameday/notes/verify.py
python3 -B -S -m unittest discover -s research/verification/sameday
python3 -B -S -m unittest discover -s research/verification/sameday/wording
python3 -B -S -m unittest discover -s research/verification/sameday/notes
```

The [manifest](evidence/manifest.json) points to the original file in `data/raw` where the digest matched. The other 51 response bodies are present alongside it. Use the code and research archive together with the legislation and Bills archive for this replay. The five commands in the isolated rebuild recreate the outputs under `data`. Regenerate the original extracts first if starting from the downloads. The comparison of data products removes only source digests after matching them to their own observations. The raw corpus is checked separately for changed attributes, including possible differences that cancel in totals. A new pair that differs elsewhere requires inspection.

A separate run of `capture.py` requires a new directory outside the repository. It requests only the same historical XML paths. Keep a new manifest and use the wording comparison's `--input` option. Never treat another re-download as a reconstruction of the December responses.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
