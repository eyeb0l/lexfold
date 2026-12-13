# After the judgment

This is a separate check for the [postscript](../essay.md), made on 13 December 2026. The eight passages, six questions and 1 December closing date of the original study are unchanged.

## Was the code laid?

Section 288(7) concerns laying before the Assembly. Subsection (8) separately deals with publication. See [the retained statutory record](../evidence/manifest.json). We checked the Department of Health’s [background page](https://www.health-ni.gov.uk/articles/mental-capacity-act-background), [public guidance](https://www.health-ni.gov.uk/articles/mca-deprivation-liberty) and [code page](https://www.health-ni.gov.uk/articles/mental-capacity-act-code-practice-and-other-key-documents). The code page still gave a date to be confirmed for laying the revision, referred to a judgment in June 2016 and linked the November 2019 code. The judgment in the study was delivered on 2 June **2026**. These are observations of changeable pages.

The Assembly explains that its [Minutes of Proceedings](https://www.niassembly.gov.uk/assembly-business/minutes-of-proceedings/2025-26/) record papers laid or presented since the last sitting. We read the *Publications Laid* lists in all 23 minutes on the two session indexes from the day of judgment to the last available sitting shown there. The check includes the sitting on 2 June, even though its list could include earlier papers.

| Session index | Sitting dates in 2026 |
| --- | --- |
| [2025–26](https://www.niassembly.gov.uk/assembly-business/minutes-of-proceedings/2025-26/) | 2, 8, 9, 15, 16, 22, 23, 29 and 30 June |
| [2026–27](https://www.niassembly.gov.uk/assembly-business/minutes-of-proceedings/session-2026---2027/) | 7, 8, 14, 15, 21, 22, 28 and 29 September, then 5, 6, 12, 13, 19 and 20 October |

The [11 January 2020 minutes](https://www.niassembly.gov.uk/assembly-business/minutes-of-proceedings/session-2019-20/saturday-11-january-2020/) list the old deprivation of liberty code under item 4 of the papers. The [7 September 2026 minutes](https://www.niassembly.gov.uk/assembly-business/minutes-of-proceedings/session-2026---2027/monday-7-september-2026/) list a different July code under item 8, made under the Mental Health (Northern Ireland) Order 1986. The date of a sitting can differ from the date of laying. No title in the 23 lists identified the revision we sought. The gap after 20 October precludes a complete account up to observation. This was a manual check, with no claim that the official pages will remain unchanged.

## Two amendments and an older omission

The [Assembly’s Bill page](https://www.niassembly.gov.uk/assembly-business/legislation/2022-2027-mandate/primary-legislation-bills-22-27-mandate/adult-protection-bill/) recorded completion of Consideration Stage on 8 December. In the [Official Report for that sitting](https://aims.niassembly.gov.uk/officialreport/report.aspx?docID=512210&eveDate=2026-12-08), read the Minister’s introduction of the clause 17 amendments in group 1 alongside the decisions on amendments 6 and 7. The text refers to Article 5(1). A power elsewhere would require separate analysis.

The [six receipts](observations.json) give the official PDF URLs, UTC observations, byte counts, SHA-256 digests, file page numbers and digests for each compared passage. File pages count from one, including covers. The Assembly’s web labels describe 48 and 16 pages for the amended Bill and memorandum. PDFium counted 47 and 15 respectively. The selected passages are present in both files.

| Document | File pages | Comparison |
| --- | --- | --- |
| Bill introduced on 17 June 2025 | 14–15 | Subsections 17(1)–(6) |
| Memorandum at introduction | 7 | Two sentences summarising clause 17 |
| [Notice of 2 December 2026](https://www.niassembly.gov.uk/globalassets/documents/legislation/bills/executive-bills/mandate-2022-2027/adult-protection-bill/noa3.pdf#page=2) | 2–3 | Proposed 17(4A) and 17(7) |
| Annotated marshalled list | 3 | Amendments 6 and 7, both marked made |
| Bill at Consideration Stage | 17–18 | Original subsections 1–4, new 5, former 5 and 6 as 6 and 7, new 8 |
| Revised memorandum | 7 | Both earlier sentences retained and a third sentence on detention added |

The first two commands check the recorded passage relationships offline and run nine controls, including the links to the six selected PDF pages. To repeat the extraction, save the six official PDFs in a private directory as the keys in the receipts with the suffix `.pdf`. Run the third command with pypdfium2 5.7.1 installed. No part of the check downloads anything.

```sh
python3 -B research/liberty/followup/check.py
python3 -B research/liberty/followup/test_clause.py
python3 -B research/liberty/followup/check.py --originals /path/to/six/files
```

The extractor removes the Bill’s marginal line numbers, running titles, folios and outer subsection numbers. It normalises Unicode to NFC and collapses whitespace. In the two insertions only it drops all whitespace, since PDF extraction joins two pairs of words in the lists. Inside the memoranda the units are the sentences under the clause 17 heading. The comparisons establish continuity and location of words. They cannot settle what follows in an individual case.

In the essay’s example the court has no basis for reasonably believing that the affected adult has consented. No court or authorised person has supplied that consent on the adult’s behalf. There is also no reasonable basis for either combination in subsection (2), incapacity plus best interests, or undue pressure to refuse plus the absence of a reasonably available protective step with consent. The memorandum describes a case of known refusal. It does not say the court may proceed whenever refusal is unknown. A reader who used its example as the entire rule would miss the case. Consent to the making of an order and consent to action to carry it out are separate under subsection (1).
