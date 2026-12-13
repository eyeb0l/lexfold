# Reading the Court PDFs

The 130 judgments in the [study](../protocol.md) occupy 5,392 PDF pages. There are **97 numbered references to another judgment in the study**, giving 92 distinct pairs. The pairs involve 51 citing judgments and 46 cited judgments. The names and context support the target identity at every site. No pair connected a judgment with itself or with one delivered on the same or a later day.

Why keep every occurrence? In [Bahrain v Shehabi, PDF p 49](https://supremecourt.uk/uploads/uksc_2024_0152_judgment_a1ae6cd3a5.pdf#page=49) the majority introduce *El-Khouri* in a heading. At paragraphs 125–126 they explain why the comparison carries little weight. In [the same judgment, paragraph 201](https://supremecourt.uk/uploads/uksc_2024_0152_judgment_a1ae6cd3a5.pdf#page=70), Lord Leggatt uses the comparison in dissent. A single entry for that pair would conceal the disagreement.

Conversely, four paragraphs on statutory interpretation account for 12 of the 92 pairs. Each cites *N3*, *Darwall* and *X v Lord Advocate* in that order. See [the readings](reviews.tsv) for [2026] UKSC 4 at paragraph 10, UKSC 7 at 27, UKSC 10 at 69 and UKSC 22 at 63.

## Counting

This reading used the PDF files independently of the HTML text. The [register](mentions.json) preserves every conventional `[year] UKSC number` after the cover, including earlier years. Each array follows the order in the PDF. Empty arrays stay in the register. The page is the **one-based file page**, which can differ from the printed folio. The paragraph or other location in `pin` belongs to the **citing** judgment.

Of 567 references, 556 occur in numbered paragraphs, one in the heading above and ten in an [annex listing cases in two orders](https://supremecourt.uk/uploads/uksc_2025_0005_judgment_1290d984e4.pdf#page=66). Removing the annex leaves 557 references and the same 518 distinct pairs across all years. The annex adds no pair within the study.

Removing standalone page numbers and joining pages recovers [a citation split across PDF pp 8–9](https://supremecourt.uk/uploads/uksc_2023_0047_judgment_000f38a34e.pdf#page=8). Its first page is in `page` and its last in `end_page`. Another 65 numbered references wrap within a page. The [other forms](alternatives.json) comprise 13 case numbers, six Scottish report citations and one [uncompleted neutral citation in paragraph 158](https://supremecourt.uk/uploads/uksc_2024_0045_0055_judgment_b490db4480.pdf#page=45). We did not supply the missing number.

## Reading the cases

Each [review](reviews.tsv) points to an occurrence by source and one-based ordinal among **all** numbered references in that PDF after the cover. The authors are those of the reasons containing the reference. The role describes its immediate use. A rule, an example, background, procedural history, a reported submission and a distinction can each generate a reference. These labels say nothing about binding force.

The marker is a short name fragment checked in the passage and on the target cover. The identity column records the basis for accepting a match, including reversed parties, a linked appeal, appellate history or a different title or a spelling variant. For example, the [Argentum cover](https://supremecourt.uk/uploads/uksc_2022_0162_judgment_c101fea5e4.pdf) names South Africa and [its opening paragraph](https://supremecourt.uk/uploads/uksc_2022_0162_judgment_c101fea5e4.pdf#page=3) identifies the silver used to name the case elsewhere. One [Akbars reference](https://supremecourt.uk/uploads/uksc_2025_0170_judgment_be9272fc1b.pdf#page=16) spells the town differently from the [target cover](https://supremecourt.uk/uploads/uksc_2025_0024_judgment_aad126c9e2.pdf). Locations outside the cohort were assigned by following consecutive paragraph numbers and checking agreement between readers. They did not receive individual reviews.

## Verification

From the repository root, the standard library suffices for the records and tests.

```sh
python3 -B -S research/judgments/chronology/paper/verify_pdf.py
python3 -B -S -m unittest discover -s research/judgments/chronology/paper
```

The [receipts](receipts.json) hold the PDFium token stream as page, location and citation, including each cover. A newline marks a line break and a form feed marks a page break. The second stream is stored as differences by source and one-based token position **including** covers and other forms. The two differences are a space inside UKSC on [PDF p 33 of Shvidler](https://supremecourt.uk/uploads/uksc_2024_0045_0055_judgment_b490db4480.pdf#page=33) and a break inside a bracket on the [Professional Game Match Officials cover](https://supremecourt.uk/uploads/uksc_2021_0220_judgment_8b42e07d93.pdf). Both were checked on the rendered pages.

The offline check can establish consistency with those receipts. Checking what was on the pages requires the original files named in [the edition manifest](../../papers.json). With those files and the versions used here, pypdfium2 5.7.1 and pypdf 6.16.1, run the following command.

```sh
python3 -B research/judgments/chronology/paper/verify_pdf.py --originals /path/to/editions
```

This verifies each file digest and page count, checks cover positions and accounts for every UKSC token in each reader. It also checks the name fragments at both ends. Both readers use the same editions and can share errors. The replay makes no requests and stores no judgment text.
