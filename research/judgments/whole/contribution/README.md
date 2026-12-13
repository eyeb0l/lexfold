# Two references to paragraph 228

The [chapter](essay.md) and [study plan](plan.md) distinguish the two references in *URS v BDW* [2025] UKSC 21, paragraph 264. This is an investigation of a known example found while [reading every direction in the selected forms](../follow/README.md). The [formal study](model/README.md) isolates the effect of two conditions. It cannot decide which condition the law requires.

## What would count against the proposed reading?

If the first and second references promised the same text, returning 228 both times could work. If paragraph 228 reproduced the earlier limb as well, both could lead to the right place. If the later provision as originally enacted still contained the conditions about admission and discharge, reading “original” to refer to the 1980 print might explain the repeated direction.

Look at the [source list and page numbers](sources.json). Paragraph 264 contrasts the wording now in section 10(4) with wording concerning admission and a sum in discharge. The 1980 print contains the former. Neither the 1980 print nor the 1978 replacement has the latter pair. The 1963 print has both. The judicial discussion of the older law quotes them at [249]. Changing both references from 228 to 249 would break the first one.

| Compared limb | Number of letters and digits | Unique full match in the Court HTML | First page of paragraph in Court PDF | Page containing the limb |
| --- | ---: | ---: | ---: | ---: |
| 1963 s 4(2)(b) | 298 | 249 | 72 | 73 |
| 1978 Sch 1 para 6, new s 4(2)(b) | 367 | None | — | — |
| 1980 s 10(4) | 355 | 228 | 65 | 66 |

The physical pages include the title page. The two references are both on page 77 of **both** PDFs. Across their 89 pages, the extracted texts differ on pages 2, 25, 32 and 34 after normalising spacing and compatibility characters. The [other PDF receipt](other-copy.json) identifies the further copy. The comparison says nothing about the chronology or authority of changes. The two editions and republication by The National Archives share a source.

## Try to reproduce the wrong answer

The 1978 print has two paragraph (b)s on successive pages. Schedule 1 paragraph 3 substitutes a provision for Northern Ireland. Paragraph 6 substitutes the one we want. Both limbs have the same 367-letter-and-digit stream, so success at matching one alone cannot identify its jurisdiction. Retain the *opening of the amendment* as well as its lettered paragraphs.

An independent check joins the 49-character opening of the old limb to the 318-character common part of the revised 1980 provision. The result matches both visible 1978 paragraphs. Taking out spaces, punctuation, letter case and line-end hyphens serves this comparison only. It loses information, including boundaries between words and the grammar of any list.

| Page of the Act PDF | Embedded text matches | Optical matches at 3, 4, 5 pixels per PDF point |
| --- | --- | --- |
| 1963, page 7 | No text | All |
| 1978, page 8, Northern Ireland | No, the schedule number intrudes | 3 and 4 |
| 1978, page 9, England and Wales | Yes | 5 |
| 1980, page 7 | No, one word differs from the image | All |

We inspected the printed pages and isolated four rectangles around the provisions. The comparison with the judgment came after finding the discrepancy. The rectangles and resolutions were selected while examining the scans. This is an extraction audit, with no claim about accuracy on unseen pages. Each observation preserves the rectangle, raster digest, text digest, stream length and discrepancies at each scale. Where the PDF text layer has a different reading, the displayed print remains available to check.

## History and interpretation

The Law Commission’s proposed change to section 4(1) is on physical page 50 of [Law Com No 79](https://assets.publishing.service.gov.uk/media/5a7cddefed915d71e1e4e1db/0181.pdf#page=50), printed page 44. It leaves the agreement limb intact. Compare pages 40–41, draft clause 3 and note 3, with pages 44–45, clause 5 and note 1. A test of liability at the time of damage, a right of action arising at that time and a limitation period running from that time are different propositions. The first is express in the draft. The second is Lord Leggatt’s inference at [258]–[260]. Treating the third as express in the report would overlook paragraphs 24, 32, 59 note 81 and 80(d). The special settlement route in draft clause 3(2) also has its own premise. The draft never governed the examples.

The chronology does not imply that an agreement without admission necessarily failed under the older law. Our account of *Stott* uses [251]–[255] and Law Com No 79 paragraphs 44–45, without a separately verified complete report of *Stott*. Under section 1(4) of the 1978 Act the factual basis of a claim compromised in good faith can be assumed for this purpose. Legal liability on those facts still matters. Paragraphs 262–263 of *URS* distinguish that route from establishing the facts where the payment is not made under such a settlement.

The assumption of a binding agreement prevents us from treating unfinished negotiations as a date. The model allows one amount in compensation capable of valuation. It excludes provisional payments, staged completion, outstanding balances, unresolved quantum, uncertainty about discharge, and cases with a judgment or award. *Spire Healthcare* concerned an agreed interim payment. The Supreme Court in *URS* refers to the valuation point in *Baker & Davies* at [226]. This does not entitle us to transplant that case’s later deed date into the examples. The control showing a first agreement after payment is an arithmetic stress test. First ask what amount was still to be paid.

## Replay

Use Python 3.11 or later. From this folder, with just the standard library, run

```sh
python3 -BS verify_contribution.py
python3 -BS -m unittest test_contribution_sources
python3 -BS model/verify.py
```

The first command checks all seven [original receipts](statutes/manifest.json) against the compressed material, re-extracts both HTML subsections, checks the retained readings and their locations, tests blanket substitutions, and checks the ten example bindings. The [separate proof instructions](model/README.md) cover Lean and the export readers.

For a fresh PDF text comparison use pypdfium2 5.7.1 with PDFium 149.0.7802.0. Optical replay also uses Tesseract 5.5.5, English language data with SHA-256 `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2` and single-block mode. The rectangles are in bitmap pixels measured from the top left at four pixels per point, with exclusive right and bottom bounds. Other engines or language data may give different results. Use the [two private editions](../editions/README.md) and the additional Court PDF only for the last command.

```sh
python3 -B verify_contribution.py --pdf
python3 -B verify_contribution.py --ocr
python3 -B verify_contribution.py --originals /private/court --alternate /private/ursalternate.pdf
```

OCR starts with the 1963 page, with every proposed stream checked against its frozen digest. The private comparison separately takes the words from the Court’s HTML and searches **all** the numbered spans of this judgment, then every physical page of each PDF. A match must be complete within a span or page. The text matching and replay cannot decide what the second direction means or establish an official correction.
