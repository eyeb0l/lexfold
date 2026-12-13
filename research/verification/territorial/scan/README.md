# Four insertions in the direction, five in the text

[Finance Act 2004 Sch 14 para 3](evidence/vans.xml.gz) says to insert “or van” after “car” in each place in **ITEPA 2003 s 116(2)**. The [enacted section](evidence/enacted.xml.gz) has four such places. The [edition returned for 22 July 2004](evidence/revised.xml.gz) makes all four insertions. It also makes a fifth in **(3)**, linked to the same editorial note.

[Finance Act 2009 s 54(2)](evidence/2009.xml.gz) adds “124A or” before 138. Applying both directions to the enacted text gives the first line below. The only difference across all three subsections is in the parenthesis.

| Section 116(3) | Text |
| --- | --- |
| From the two directions | This section does not apply to section 124A or 138 (automatic car for a disabled employee). |
| Both 2025 captures and the return for 13 December 2026 | This section does not apply to section 124A or 138 (automatic car **or van** for a disabled employee). |

Compare the [original archive](../../../../data/raw/ukpga-2003-1.xml.gz), [second 2025 capture](../../sameday/evidence/ukpga-2003-1.xml.gz) and [later section](evidence/latest.xml.gz). Both referenced headings in the archive say “automatic car”. [Schedule 14](evidence/schedule.xml.gz) names s 116 only once. Its next paragraph expressly includes the heading of s 119. The [2004 Act correction slip](evidence/slip.pdf.gz) concerns Sch 42. These are comparisons of returned editions and specified directions. They establish no effect on tax treatment, legal commencement or what a reader saw in 2004.

## A separate test of the section 675 finding

The [protocol](protocol.md) and [local digest](before.sha256) precede the count, without an independent timestamp. The [61 original documents](../../../../data/raw/) contain 38,548 textual amendment notes. Hold out five linked to [s 675](../protocol.md). One adds a whole subsection. Two substitutions sit in the expected lists. The omission and insertion notes name (2), yet all four marks sit in the list after (1).

Of the other 38,543 notes, 4,206 pass the opening wording test and 1,033 also pass the citation test. The marker, location, variant and address checks leave **799 notes in 31 documents**. Count one note even when its markers split across words.

| Placement | Notes | Marks |
| --- | ---: | ---: |
| Inside the named subsection only | 784 | 1,116 |
| Only in the definition list immediately after its introduction | 13 | 37 |
| More than one position | 2 | 15 |
| Only at a different position | 0 | 0 |

Twelve of the 13 outside matches are in ITEPA, including the two [s 669 lists](../../detached/README.md). A mixed note in s 688(3) joins the introduction to nine fragments in the following list under one change identifier. Section 116 supplies the other mixed note. An ordinary reference list after s 655(2) lacks the required definition class and stays unresolved. A quoted subsection (2C) in [Corporation Tax Act 2009 s 636(3)](../../../../data/raw/ukpga-2009-4.xml.gz) is excluded as embedded text.

## Three different annotation conflicts

After the first count, a [separately recorded challenge](challenge.md) relaxed only the text following the target and operation. It retrieved 5,413 previously excluded notes. Of 3,979 comparable notes in 35 documents, 3,939 matched inside and 37 in adjacent lists. In each of the three disagreements the marked words fit a direction at their displayed position.

- [Town and Country Planning Act 1990](../../../../data/raw/ukpga-1990-8.xml.gz) **s 286**. [Planning and Compensation Act 1991 Sch 7 para 43](evidence/certificate.xml.gz) substitutes the certificate wording in (1)(c) and adds the breach-of-condition notice in (2). The latter addition has no commentary link. Its note links to the certificate wording, beside the reference for (1)(c).
- **Section 318** of the same Act. [Church of England (Miscellaneous Provisions) Measure 2006 Sch 5 para 26(b)](evidence/measure.xml.gz) replaces “the fee simple” with “it” in (2)(a) and (b). The linked England-qualified note names (5). The “it” in (5) has its own note for para 26(d), replacing “them”.
- [Income Tax Act 2007](../../../../data/raw/ukpga-2007-3.xml.gz) **s 55C(1)(c)**. [Finance Act 2016 s 6(16)](evidence/tax.xml.gz) inserts two rates there. The linked note names s 55B(3), where s 6(15)(b) adds only “or default basic rate”. The note prints Finance Act 2016 but its operative XML pinpoint points into **2015 c 11** and its citation reference differs from the preceding citation ID.

## Replay

The [results](results.json) include first-failure counts, selected rows and a digest of the complete output. Each site records section, subsection, position and physical marker count. See the [capture receipts](evidence/manifest.json). All comparisons are offline.

```sh
python3 -B -S research/verification/territorial/scan/verify.py
python3 -B -S -m unittest discover -s research/verification/territorial/scan
python3 -B research/verification/territorial/scan/verify.py --pdf
```

The last check needs pypdf. Add `--list` to the first command for one JSON line per F note, with any challenge result nested separately. Only `--write` replaces the reviewed summary. These purposively selected documents and restrictive tests support no prevalence estimate. Adjacency cannot establish legal scope, and a missing or misleading link alone says little about the accuracy of the displayed words.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
