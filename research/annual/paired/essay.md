# Which subsection (3)?

Read [section 10 of the Health and Social Care (Wales) Act 2025](https://www.legislation.gov.uk/asc/2025/1/section/10/enacted). Twice you come to a reference beginning with subsection (3). Each time a computer can find a real subsection (3) in front of it. **Only once is that the right place.**

| Where you are | What the words do | Where to look |
| --- | --- | --- |
| Section 10(2) | Introduce the changes set out in subsections (3) to (6) | Start at section 10(3) of this Act |
| Section 10(5) | Replace words in subsection (3) of the section being amended | Section 75(3) of the Social Services and Well-being (Wales) Act 2014 |

The [Welsh text](https://www.legislation.gov.uk/asc/2025/1/section/10/enacted/welsh) preserves the distinction. Follow *is-adrannau (3) i (6)* in the first instruction and *is-adran (3)* in the second. Subsections (1) and (2) tell us which Act and section the later instructions are changing. Cut them away and the number alone cannot decide.

## The test with no links

In the [2025 collection](annual.html), the publisher’s XML for all five Senedd Acts in both languages and all six Northern Ireland Acts contains no InternalLink elements. How many references can we nevertheless show a reader?

We paired **2,557 numbered addresses** in the bodies of the five Welsh Acts as enacted. At each address we looked for an explicit word such as *subsection* or *is-adran* followed by a number. We counted the first expression after that word, including any attached letters. A range such as (3) to (6) gives one observation. We left out schedules, tables and blocks of inserted wording. The instructions introducing an amendment stayed in.

| Senedd Act of 2025 | Subsection references counted once per pair | Within this Act on our reading | Plausible matches in the wrong place |
| --- | ---: | ---: | ---: |
| Health and Social Care | 76 | 10 | 45 |
| Welsh Language and Education | 73 | 66 | 5 |
| Legislation (Procedure, Publication and Repeals) | 5 | 3 | 3 |
| Disused Mine and Quarry Tips | 106 | 102 | 5 |
| Visitor Accommodation | 114 | 111 | 1 |
| **Total** | **374** | **292** | **59** |

The last column tests a shortcut. Look for the first number in the section you are reading. Of the **349** times the number exists there, **57** concern another Act and **two** point elsewhere in the same Act. For instance, [section 43(9) of the tips Act](https://www.legislation.gov.uk/asc/2025/4/section/43/enacted) expressly takes subsections (3) to (5) from section 40.

Northern Ireland provides a separate check. We found 31 subsection references and read 23 as internal. The shortcut found 29 possible destinations, six in the wrong place. In [section 2(1)(a) of the Assembly Members (Independent Remuneration Board) Act (Northern Ireland) 2025](https://www.legislation.gov.uk/nia/2025/5/section/2/enacted), even the letter matches. Following (1)(a) within that section takes you back to the instruction itself. The opening words direct you to section 2 of the 2011 Act.

## When the order changes

We also compared 453 expressions beginning with the word for section, including references to other Acts. Three apparent differences survived the spelling checks. In each case a list of definitions changes order. Match the bilingual terms within each list and **all twelve pairs of terms keep their numbers**.

Look at [section 66(1) in English](https://www.legislation.gov.uk/asc/2025/5/section/66/enacted) and [in Welsh](https://www.legislation.gov.uk/asc/2025/5/section/66/enacted/welsh). The sequence 29, 3, 36, 2, 3 becomes 29, 3, 3, 36, 2. *Return* and *ffurflen* both lead to section 36. Two different expressions lead to section 3 in each language.

## When the address is missing

A stricter search might require an identifier for every part of the printed address. It still gives 55 wrong matches and now loses two good ones.

[Section 7(4) of the visitor accommodation Act](https://www.legislation.gov.uk/asc/2025/5/section/7/enacted) points to (5)(a)(i) and (5)(a)(ii). The XML has an identifier for (5). The rest of the path runs through two lists beneath a formula. Their entries distinguish **£10** from **£1,000** as the multiplier per premises. The [official worked examples](https://www.gov.wales/registering-visitor-accommodation-technical-guidance-penalties-failing-register-or-notify-wra-changes-and-inaccuracies-html) illustrate the calculation. The guidance dated 1 October 2026 says registration penalties start from 1 April 2027.

Keep the instruction with its parent clauses. If a labelled paragraph cannot be found, show the surrounding provision and flag the missing step. Agreement between languages is a useful check on the numbers. It cannot establish that a suggested destination is right or that the texts have the same legal effect.

[Inspect the paired readings, exceptions and source records](downloads/paired.json)
