# Which chapter?

[Section 132(4)(b) of the Renters’ Rights Act 2025](https://www.legislation.gov.uk/ukpga/2025/26/section/132/enacted) refers to Chapter 9 of the Investigatory Powers Act 2016. The other Act has a Part 9, divided into Chapters 1 and 2. Its [original contents](https://www.legislation.gov.uk/ukpga/2016/25/contents/enacted) and the [contents dated 27 October 2025](https://www.legislation.gov.uk/ukpga/2016/25/contents/2025-10-27/data.xml) include no Chapter 9.

A literal search across the 73 primary texts finds **13 instances in five Acts** of the English phrase “Parts 1 to 7 or Chapter”. All refer to the Investigatory Powers Act 2016. Twelve specify Chapter 1 of Part 9. The Renters’ Rights Act is the exception. Each row links to the PDF page of the Act as enacted, counting covers. The middle column identifies provisions inside amending quotations, where the words belong to the text being inserted.

| 2025 provision and printed evidence | Within an amendment | Chapter identified |
| --- | --- | --- |
| [Terrorism (Protection of Premises) Act, s.28(4)(b)](https://www.legislation.gov.uk/ukpga/2025/10/pdfs/ukpga_20250010_en.pdf#page=24) | — | 1 of Part 9 |
| [Data (Use and Access) Act, s.45(4)(b)](https://www.legislation.gov.uk/ukpga/2025/18/pdfs/ukpga_20250018_en.pdf#page=54) | — | 1 of Part 9 |
| [Data (Use and Access) Act, s.51(7)(c)](https://www.legislation.gov.uk/ukpga/2025/18/pdfs/ukpga_20250018_en.pdf#page=59) | — | 1 of Part 9 |
| [Renters’ Rights Act, s.132(4)(b)](https://www.legislation.gov.uk/ukpga/2025/26/pdfs/ukpga_20250026_en.pdf#page=174) | — | **9** |
| [Public Authorities (Fraud, Error and Recovery) Act, s.9(3)](https://www.legislation.gov.uk/ukpga/2025/28/pdfs/ukpga_20250028_en.pdf#page=16) | 26G(8) | 1 of Part 9 |
| [Same Act, s.71(2)](https://www.legislation.gov.uk/ukpga/2025/28/pdfs/ukpga_20250028_en.pdf#page=47) | — | 1 of Part 9 |
| [Same Act, s.79](https://www.legislation.gov.uk/ukpga/2025/28/pdfs/ukpga_20250028_en.pdf#page=55) | 121DD(2) | 1 of Part 9 |
| [Same Act, s.86(3)](https://www.legislation.gov.uk/ukpga/2025/28/pdfs/ukpga_20250028_en.pdf#page=60) | 26H(8) | 1 of Part 9 |
| [Same Act, s.90](https://www.legislation.gov.uk/ukpga/2025/28/pdfs/ukpga_20250028_en.pdf#page=62) | 109H(2) | 1 of Part 9 |
| [Same Act, s.100](https://www.legislation.gov.uk/ukpga/2025/28/pdfs/ukpga_20250028_en.pdf#page=72) | 80H(2) | 1 of Part 9 |
| [Same Act, Sch.3 para.1](https://www.legislation.gov.uk/ukpga/2025/28/pdfs/ukpga_20250028_en.pdf#page=93) | 6(1) | 1 of Part 9 |
| [Employment Rights Act, s.136(2)(b)](https://www.legislation.gov.uk/ukpga/2025/36/pdfs/ukpga_20250036_en.pdf#page=161) | — | 1 of Part 9 |
| [Employment Rights Act, Sch.10 para.74(3)](https://www.legislation.gov.uk/ukpga/2025/36/pdfs/ukpga_20250036_en.pdf#page=315) | 26CA(9)(b) | 1 of Part 9 |

Eleven of the twelve parallels use “of” to introduce the name of the Act after Part 9. The other, inserted section 80H(2), uses “to”. Seven of the 13 passages occur inside amendments. Seven come from a single Act. These are clustered examples of drafting, making them poor evidence for any frequency claim beyond the table. The provisions also have different jobs. A restriction on processing information need not have the same scope as a restriction on disclosure.

## Why look beyond the links?

Only two of the 13 lines carry any outward links. The link on “Chapter 1” in the first line has a malformed path. In the Renters’ Rights Act the links attach to other parts of the citation and leave “Chapter 9” plain. Neither the link inventory nor even a perfect check of every marked address would identify this discrepancy in the printed text by itself. The comparison supplies a lead for legal research. It cannot establish an intended substitution or authorise a silent change to the words.

The [plan](chapters.md) records prior knowledge of three comparisons. [The evidence table](chapters.json) gives the complete matching text, parent provision, inserted numbers, linked words, local identifiers, outward destinations and PDF page. Its HTML offset counts non-whitespace characters from zero in the flattened legislative panel. The [check](chapters.py) counts the phrase across each whole XML Primary, matches it to one Text element and to the corresponding position in the HTML, then checks the complete line. Case and whitespace are ignored in the initial phrase search. No line spans two Text elements. This method omits other wording, translated versions of the phrase and material outside these annual texts.

The [ordinary offline verification](methods.md) includes these checks and the digests of the five archived PDFs. For the 13 individual pages, an additional extraction with pypdf 6.16.1 and pypdfium2 5.7.1 found each complete XML line exactly once in both readings, after Unicode normalisation, case folding and removal of whitespace. The optional command below repeats the page comparisons. We did not use the PDFs to establish the absence of further examples elsewhere.

```sh
python3 -B research/annual/display/outward/chapters.py --pdf
```
