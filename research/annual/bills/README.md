# The vote on amendments 34–36

On 17 December 2024 the Scottish Parliament agreed to amendments 34, 35 and 36 to the Scottish Elections (Representation and Reform) Bill without a division. See item 6 on [page 2 of the Minutes of Proceedings, Session 6, Parliamentary Year 4, No. 61](https://www.parliament.scot/-/media/files/chamber-office/minutes-of-proceedings/december-2024/chamber_minutes_20241217.pdf#page=2). For the wording of the amendments see the [marshalled list](https://www.parliament.scot/-/media/files/legislation/bills/s6-bills/scottish-elections-representation-and-reform-bill/stage-3/marshalled-list-of-amendments-for-stage-3.pdf#page=2).

The [one-page extract](minutes-page-2-extract.pdf.gz) contains the complete second page of the seven-page minutes. Its title and page label identify the extract. The first page carries the parliamentary badge and bilingual graphic and is omitted. The [manifest](manifest.json) records the original download under `minutes.pdf.source` and the distributed file under `minutes.pdf.extract`. Each SHA-256 covers the corresponding PDF after decompression. The original receipt retains its historical filename.

To reproduce the extract, save the complete original PDF separately. From this directory run the following command with Python and pypdf 6.16.1. Omit `--output` to compare without saving a copy.

```sh
python3 -B ../elections.py /path/to/minutes.pdf --output /path/to/new-extract.pdf
```

The command checks the original digest and copies page 2 into a fresh document. It compares every byte of the result with the distributed extract. The [annual check](../verify.py) with `--pdf` reads item 6 with pypdf and PDFium and checks the extract’s page count, labels, resources and object table. Both checks use the original page numbering for citations. At preparation, the page content streams and extracted text matched and PDFium rendered identical pixels at 72, 144 and 300 dpi.

Contains information licensed under the [Scottish Parliament Copyright Licence](https://www.parliament.scot/about/copyright).
