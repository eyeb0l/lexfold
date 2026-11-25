# What a statutory link count can establish

An independent AI-assisted audit traced the Project Lexfold graph to its archived legislation.gov.uk XML and tested an additional source of links. The January 2025 sample supports a finding about the limits of two retrieval methods. It does not establish how often one Act legally depends on another, the burden on a reader or the quality of legislation.

## Recount from the frozen source

The audit decompressed all 61 instruments, checked each SHA-256 digest and compared each XML root’s document URI with the requested instrument and date. An independent traversal selected addressable first-level provisions (CLML P1 elements with an IdURI) by their ancestors, excluding quoted amendments, extracts, explanatory material, footnotes and alternative-version containers. The resulting addresses matched the extract instrument by instrument. There were 33,682 distinct addresses. A section, regulation or numbered schedule paragraph can each supply one address. Several legal rules can share it. Nineteen of the files contain alternative-version containers, comprising 301 Version elements. Their exclusion is material for any jurisdiction- or date-specific question.

The audit then inspected provision text and tagged links using an XML library separate from the production traversal. Even the restricted independent text pass, which discarded mixed text elements containing nested text or quoted blocks, recovered all 358 published in-sample source–target instrument pairs. The independent tag pass recovered 17, all within that set. There were 1,853 named occurrences and 6,023 tagged occurrences in the production extract. These occurrence totals must not be added to obtain a count of unique legal relationships. Of the tagged occurrences, 2,109 lacked a destination recognised by this instrument-URI parser. This includes local references and does not imply broken links on legislation.gov.uk. The published 705 directed pairs include links out of the 61-instrument sample.

## Five checks at the source

| Source and location | What an independent reading established |
| --- | --- |
| [Data Protection Act 2018, section 21(5)](https://www.legislation.gov.uk/ukpga/2018/12/section/21/2025-01-01) | The provision defines an FOI public authority by reference, among other things, to the Freedom of Information (Scotland) Act 2002. Both methods locate the instrument. The XML citation wraps the year and Act number. A human reader determines what that reference does. |
| [Consumer Rights Act 2015, section 88](https://www.legislation.gov.uk/ukpga/2015/15/section/88/2025-01-01) | Both methods identify the Renting Homes (Wales) Act 2016. The text refers specifically to section 7 when defining a contract-holder and adds an extension for a prospective contract-holder. A line between the two Acts cannot encode that qualification. |
| [Consumer Rights Act 2015, Schedule 6, paragraph 85(c) and (f)](https://www.legislation.gov.uk/ukpga/2015/15/schedule/6/paragraph/85/2025-01-01) | Sub-paragraph (c) names Schedule 25 to the Enterprise Act 2002. In (f) the same sequence of words forms part of the title of the Enterprise Act 2002 (Amendment) Regulations 2006 (SI 2006/3363). Attributing the latter occurrence directly to the Act misidentifies the instrument cited. Deduplicating instrument pairs hides this error because (c) supplies a genuine reference at the very same address. |
| [Data Protection Act 2018, Schedule 2, paragraph 11](https://www.legislation.gov.uk/ukpga/2018/12/schedule/2/paragraph/11/2025-01-01) | The table lists functions of the Scottish Information Commissioner under the Freedom of Information (Scotland) Act 2002 and other instruments. A table cell contains the statutory name. A body-text traversal that stops at XHTML wrappers misses this occurrence although a reference to the Scottish Act appears elsewhere in the instrument. |
| [Legislation (Wales) Act 2019, Schedule 1](https://www.legislation.gov.uk/anaw/2019/4/schedule/1/2025-01-01) | The table entry defining Wales points readers to Parts 1 and 2 of Schedule 4 to the Local Government Act 1972. The cell is outside an addressable P1 element. Labelling the schedule as its location gives the reader a genuine route to the text while making the coarser address explicit. |

## How much difference do tables make?

A separate experiment retained the 61 exact instrument titles used in the baseline and scanned XHTML header and data cells in bodies and schedules. It excluded alternative versions and quoted amending text. It recorded the source instrument, target, nearest usable address and whether that address was a P1. Header cells count, repeated title occurrences count separately, and references back to the source instrument are omitted. The original graph remains the reference for the comparison. The two scopes below distinguish two choices that are easy to conflate when trying to increase coverage.

| Additional source of text | Title occurrences | Distinct instrument pairs in this channel | Pairs absent from baseline | Union with 358 baseline pairs |
| --- | ---: | ---: | ---: | ---: |
| Cells within an addressable P1 | 24 | 19 | 1 | 359 |
| Cells elsewhere in bodies and schedules | 82 | 63 | 12 | 370 |
| All scanned cells | 106 | 81 | 13 | 371 |

There were 92 distinct source-address/target combinations across the 106 matches. Of those, 91 had no corresponding named match at that address in the baseline. The only new instrument pair from inside a P1 is especially instructive. A table of derivations and its abbreviation key are encoded underneath the final numbered schedule paragraph of the Landlord and Tenant Act 1985. The key names the Local Government Act 1972. It supplies legislative provenance. Reporting it as an additional operative duty on landlords would reverse the lesson of the experiment. [Landlord and Tenant Act 1985, Schedule, paragraph 9 and following table](https://www.legislation.gov.uk/ukpga/1985/70/schedule/paragraph/9/2025-01-01)

The 13-pair increment measures sensitivity to the choice of XML nodes and address granularity. It supplies neither a lower bound on operative relationships nor an estimate of recall. Abbreviations, defined terms, judicial glosses, legislation outside the chosen list and substantive interactions without textual references can all escape it. A future validated extractor would distinguish operative cross-references, amending instructions, incorporation by reference and historical tables, using a separately coded legal sample.

## Dates and status

The audited extraction initially inherited start and end attributes separately. This produced 37 inverted intervals. For example, the wrapper for section 71 of the Online Safety Act 2023 has a start of 29 June 2026, while a different ancestor has an end of 6 April 2025. The corrected extractor takes both attributes from the nearest single element with either attribute. Section 71 now shows the start with an absent end. Nine inverted intervals still occur in the source XML itself, including the P1 for paragraph 1 of Schedule 4A to the Immigration Act 1971 and the enclosing section group for section 36 of the Environmental Protection Act 1990. These are unresolved metadata conflicts. They require legal investigation before use. [Online Safety Act, section 71](https://www.legislation.gov.uk/ukpga/2023/50/section/71/2025-01-01) · [Immigration Act, Schedule 4A, paragraph 1](https://www.legislation.gov.uk/ukpga/1971/77/schedule/4A/paragraph/1/2025-01-01) · [Environmental Protection Act, section 36](https://www.legislation.gov.uk/ukpga/1990/43/section/36/2025-01-01)

The corpus retains 1,235 editor-labelled Repealed addresses, 710 labelled Prospective, four labelled Dead and 31,733 without an inherited status. A blank status supplies no legal conclusion. A dated XML document may include future or spent text. This audit did not determine for every case its commencement, local application, accrued rights, savings or editorial changes still awaiting incorporation.

## Reproduce the sensitivity experiment

From the repository root run `python3 tools/corpus_sensitivity.py`. It uses the Python standard library, verifies the frozen XML hashes against the extract and writes one record per matched occurrence. No network access is required. The counts above can also be recomputed from the occurrence records without the XML scanner. The baseline instrument list is purposive. Percentage inferences to all UK legislation, random-sampling confidence intervals and causal conclusions about compliance costs have no evidential basis here.

[Independent table scanner](../tools/corpus_sensitivity.py) · [Machine-readable counts and all occurrences](../data/sensitivity.json) · [Baseline graph](../data/analysis.json) · [Frozen source data](../data/raw/)
