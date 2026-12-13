# One regulation, two ways to apply it

Read [section 32(3) of the Consumer Rights Act 2015](https://www.legislation.gov.uk/ukpga/2015/15/section/32/2025-01-01). It names Regulation 593/2008, known as Rome I, twice in one sentence. The first reference concerns the regulation as assimilated direct legislation. The second points to cases where it applies under [Article 66(a) of the Withdrawal Agreement](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX%3A02020W%2FTXT-20240517), concerning contracts concluded before the end of the transition period. [Section 74(2)](https://www.legislation.gov.uk/ukpga/2015/15/section/74/2025-01-01) repeats the distinction.

The XML gives the references two addresses, `http://www.legislation.gov.uk/id/eur/2008/593` and `http://www.legislation.gov.uk/id/eur/2008/0593`. An index can usefully group them under one regulation. A reader deciding which text to consult still needs both passages. Nothing in those digits explains the choice.

## From 6,023 tags to 705 pairs

We independently retraced the [first edition’s graph](graph.html) through all 61 English texts dated 1 January 2025. A pair runs from one instrument to another. Ten citations from the same Act to the same destination still count once. We reproduced all **705 pairs**, including their methods and originating provisions.

The original search found 6,023 link tags in numbered provisions with an address, after exclusions such as block amendments and alternative versions. There were 5,335 internal links and 688 citations. The first edition could assign an instrument identifier to 3,914 tags. The remaining **2,109** comprise 1,956 bare references and 153 full URLs.

| What the XML supplies | Tags | What the first graph counted |
|---|---:|---|
| Internal link with a full address | 3,379 | Each names its own source instrument, so no pair |
| Internal link with only a reference code | 1,956 | No instrument identified from the code |
| Citation with a numbered identifier | 535 | 291 distinct destinations and 364 pairs |
| Citation with a European path | 152 | Outside the original URL pattern |
| Citation with a five-digit year | 1 | Outside the original URL pattern |

The 688 citations contain 372 distinct URLs. Only 31 citation tags identify another member of the sample, yielding 17 pairs. A separate search for the sample’s titles found 1,853 mentions and **358 pairs**. These included all 17, leaving 341 found by title alone. The wider graph therefore has 358 + 364 − 17 = 705 pairs. Across the 364 citation pairs, 13 have no text inside any of their citation tags.

## Does an address help?

Of the 1,956 bare references, 493 have exactly one matching XML identifier somewhere in the same file and 1,463 have none. The words can point outside that file. In [Online Safety Act 2023, s 80(6A)](https://www.legislation.gov.uk/ukpga/2023/50/section/80/2025-01-01), the code `p06968` sits on “368AA” in a reference to the Communications Act.

Conversely, 35 internal links with full addresses lack a matching local identifier. [Enterprise Act 2002, s 126(6)(b)](https://www.legislation.gov.uk/ukpga/2002/40/section/126/2025-01-01) directs the reader to subsection (7) to determine an address. The XML points to `http://www.legislation.gov.uk/id/ukpga/2002/40/section/332/7`. The rule follows immediately in section 126(7), as in the [printed amendment, Schedule 13, PDF page 336](https://www.legislation.gov.uk/ukpga/2024/13/pdfs/ukpga_20240013_en.pdf#page=336). These local checks cannot establish whether a live hyperlink works.

## Changing the count

1. **Group European numbers as integers.** This reduces 291 numbered destinations to 278. Seven pairs merge where the same source used both forms, taking 705 to **698**.
2. **Include the other European paths.** For example, `http://www.legislation.gov.uk/european/directive/1975/0442` now shares a key with `http://www.legislation.gov.uk/id/eudr/1975/442`. We compared type, year and number for 102 directive, 45 regulation and five decision tags. Of 80 destinations, 25 already appear among the numbered identifiers. Only eight of 91 pairs overlap. Adding 83 gives **781**.
3. **Read the last citation.** [Corporation Tax Act 2009, s 1119(1)](https://www.legislation.gov.uk/ukpga/2009/4/section/1119/2025-01-01) uses a Commission Recommendation to define small or medium-sized enterprises, subject to statutory qualifications. The XML classifies it as a regulation with year 19361 and number 2003, with the URL `http://www.legislation.gov.uk/id/eur/19361/2003`. The instrument type, number in the prose and subject point to [Commission Recommendation 2003/361/EC on EUR-Lex](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32003H0361). We retain the original tag and count this proposed reading separately, giving **782**.

All three changes leave the **358** within-sample pairs intact. Removing just the words inside inline amendments and extracts loses ten title mentions and no pairs. Discarding whole text units containing them loses nine title pairs.

Tables change that comparison. The separate search of table cells found 106 mentions and 81 pairs. The 24 mentions inside addressable provisions add one pair, in a [table of derivations](https://www.legislation.gov.uk/ukpga/1985/70/schedule/paragraph/9/2025-01-01). The remaining 82 add twelve more. Including all cells gives **371** within the sample, **718** on the original wider count or **795** with all three changes. A table tracing legislative history illustrates why a larger index need not imply more rules to apply.

[Audit results and all 372 citation URLs](downloads/edges.json) · [Code and protocol](downloads/research-materials.zip) · [Source files and comparison data](downloads.html)
