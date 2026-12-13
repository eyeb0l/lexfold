# Which instruction did the example come from?

The [GOV.UK publication page](https://www.gov.uk/government/publications/early-removal-of-foreign-national-prisoners-psi-042013) links to an attachment. That link can change. We compared nine captures of the page with six captures of the attachments in the UK Government Web Archive and one direct download. Four different PDF files account for all seven copies.

| Issue printed in the instruction | Physical PDF pages checked | Page numbers on the sheets |
| --- | --- | --- |
| 15 June 2022 | 22, 24–26, 42 | 20, 22–24, 38 |
| 27 February 2024 | 24, 26–28, 44 | 22, 24–26, 38 |
| 23 September 2025 | 21, 23–25, 41 | 19, 21–23, 38 |
| 27 March 2026 | 13, 21, 23–25, 27 | Same as the PDF |

The earliest PDF in this comparison was archived on 4 July 2022. It cannot establish the contents served on 28 June. The September 2023 copy has the same digest. The March 2024 and April 2025 copies also match each other. The May 2026 archived copy matches the direct download on 13 December 2026. The dates requested from the archive, the dates it returned and the dates of our own observations are separate fields in [receipts.json](receipts.json). The February 2024 questions page still says “TBC” in the date field. Its September 2025 counterpart lacks a date in that position. Neither was dated by silently filling in the header.

## Compare the instructions

The earlier versions use both UK departure and prison departure at paragraph 7.1. Their headings and answers at the back of the document favour prison departure. The 2026 text at paragraph 2.88 uses prison departure for both date groups. Read [the legal analysis](../../transition/README.md) before inferring a rule from that administrative practice.

The earlier editions repeat five illustrations. The last edition adds three different examples. Those 18 appearances supply eight sets of facts. The first illustration supplies a delay without enough information to recover the two final dates. Example 8 in March 2026 has the literal year `20222` once. We retain that field, check the separately printed date and treat the further interval outside custody separately. We do not invent a second departure date where only one is given.

## Reproduce the checks

From the project root, these commands use the standard library and the [recorded readings](readings.json).

```sh
python3 -B -S research/verification/sameday/interval/guidance/editions.py
python3 -B -S -m unittest discover -s research/verification/sameday/interval/guidance
```

For a fresh extraction, place the original bytes under each `file` in [receipts.json](receipts.json), using the returned `url` for that observation. Check the digest before treating it as the same document. The publication includes the dates, page fingerprints and links. It does not redistribute those HTML and PDF files.

```sh
python3 -B research/verification/sameday/interval/guidance/editions.py --originals "$DIRECTORY"
```

This run requires pypdf and PDFium. It checks the attachment on each publication page. It then compares text from both readers on 21 physical pages after lowercasing and removing whitespace. It checks the selected passages, extracts dates and units within each example and compares them with a [separate transcription](../independent/examples.json). The first two commands cannot repeat this reading of the original bytes. Agreement on text cannot decide the legal meaning of a day in custody.
