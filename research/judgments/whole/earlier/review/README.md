# What the earlier reports add

Read the [chapter](../../essay.md#did-the-insurance-clause-decide-the-case) or open the [paired records and sources](results.json). The [original comparison](../results.json) of 47 questions has not been amended. This is a follow-up on 15 December 2026 by an AI reader who had the earlier answers, the later judgments and the selection criteria in view. It cannot measure accuracy or agreement between independent readers.

## Which question did the judge answer?

Take the two issues in `oak-4` separately. Ask first what loss this charter left to insurance if there was a breach. Then ask whether a bare promise to insure usually has that effect even without joint cover. The Court of Appeal could decide the former without having to choose a rule for the latter. Read [paragraphs 81–89](https://caselaw.nationalarchives.gov.uk/ewca/civ/2015/16/data.pdf#page=45) in order. Paragraphs 84–85 are the best case against separating them. Check what the subject of Lord Toulson’s agreement was [on appeal](https://supremecourt.uk/uploads/uksc_2015_0036_judgment_32586c32d5.pdf#page=54) before reading [the later characterisation](https://supremecourt.uk/uploads/uksc_2022_0009_judgment_d71917e30c.pdf#page=13).

The operational test in the [original instructions](../protocol.md) asks whether the court used its answer on a live issue, including an expressly applied alternative. This is why `ash-12` can describe an alternative ground in the Outer House while recording Lord Doherty’s express view in *Forthwell* that it was obiter. It is also why `elm-8` records a rule the earlier judge actually used although the evidence might have produced the same outcome under the opposite rule. Classify the role of the proposition for each decision separately. Give the later court’s assessment its own legal weight.

## Evidence and limits

Of 16 gaps, nine now have earlier reasons available for inspection. One has a reported order only. The remaining six have bibliographical leads. No additional case was selected in light of its answer.

* In [the readings](readings.json), check the parties, court, speaker, question, material facts, order and contrary reading. Look under `later_reading` for what mattered to the later decision. The comparison preserves the original `later.attributed` and `later.response` even where a label is debatable. The name attached to a set of linked appeals need not identify the person affected by the relevant ruling. See `ash-15`.
* Four of the nine texts came from court publishers. The BVI court gives priority to the underlying hearing transcript in the event of a substantive discrepancy. The published reasons and the subsequent decision on a stay are separate records. The transcript remains unchecked.
* Two are page images of printed law reports. For *The Guildford*, use the report at pp 364–373 of the 1956 Probate Division volume. For *Rambler Cycle*, use pp 443–451 of the 1964 Malayan Law Journal. The heading of the latter gives 17 August. The date and party order in the follow-up follow that report. Check the alternative bibliographical details before relying on them. For these two scans and the *Solicitors’ Journal* order the source list includes the archive catalogue, filename and the catalogue’s SHA-1 as well as our SHA-256. The page maps refer to the images inspected, independently of OCR.
* Three are third-party transcriptions. Check *DR* and *Batchelor* on CaseNode by numbered paragraph. For *Clunis*, LawCare Nigeria has unnumbered text. The block numbers in the source record apply only to that capture. Search within the court’s reasoning about criminal responsibility and the order at the end. The QB pagination comes from the later judgment. These transcriptions still need collation with court copies or printed reports.
* [Open searches](outstanding.json) distinguish the contemporary record of *Re Kooperman* from leads to reports of the six other cases. A report of an order does not establish a reason for jurisdiction. The lead for a missing text may be a catalogue, a secondary account or a reference in another case. Do not substitute it for the reasons. Record newly obtained texts in a separate dated review.

## Replay

From the project root, run the following without network access.

```sh
python3 -BS research/judgments/whole/earlier/verify.py
python3 -BS research/judgments/whole/earlier/review/verify.py
python3 -BS -m unittest discover -s research/judgments/whole/earlier/review
```

The check requires the first file’s digest, one follow-up per selected question, separate types of evidence, dates in order and complete matching of the later editions to the [paper manifests](../../paper2024/manifest.json) for [both years](../../paper2026/manifest.json) and the [paragraph finder](../../finder/results.json). Page numbers in [sources.json](sources.json) count from the first physical sheet, including any cover. A quoted paragraph may appear earlier in the file than its actual start.

The 24 response bodies are outside this publication. To check candidate copies, pass `--copies DIRECTORY` to the second command. Use each source key plus `.pdf` or, for a transcription, `.html`. Supply the decoded response bytes without converting line endings or saving the browser’s rendered page. The optional check compares sizes, hashes, PDF signatures and specified HTML identifiers. A publisher can change its HTML without changing the judgment. Neither a matching digest nor a paragraph address tests the legal reading.
