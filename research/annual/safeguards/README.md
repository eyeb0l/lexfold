# What if the missing reference has no hyperlink?

[Read the study](essay.md) · [Plan](protocol.md) · [Case for the contrary reading](objection/README.md) · [The comparison that prompted it](../display/outward/chapter-readings.md).

The finding concerns the words in section 132(4)(b) of the Renters’ Rights Act 2025. Two separate electronic addresses fail in the same sentence. They are already counted in the [outward register](../display/outward/notes.json) as 714 and 715 for this Act. The printed chapter number adds nothing to either link tally. The plan was written after seeing the anomaly and the 2025 comparisons. It cannot establish its own rate of discovery.

## What is in the files?

* [results.json](results.json) gives the 13 comparisons, the section list for Part 9, page counts for the 2016 formula, the guide observations, stages, publication dates and page references. Printed pages in the list of seven Bill versions count from the front of the PDF including covers.
* [parliament.json.gz](parliament.json.gz) is UTF-8 JSON. The keys `registers`, `items`, `new_clause`, `papers` and `receipts` hold the selected amendment and motion records, documents, text of the restriction, early amendment paper catalogue entries and acquisition details. There are no sponsor records or full parliamentary PDFs. Contains Parliamentary information licensed under the [Open Parliament Licence v3.0](https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/).
* [guidance.json](guidance.json) records two GOV.UK readings. Dates of public updates come from the page. Observations use the write time of the original response. An HTML digest identifies that response only. GOV.UK can serve different shells around identical wording.
* The folders with manifests contain downloaded legislation, notes and page views. The [section 145 capture](../../changes/notices/evidence/manifest.json) and [enacted Act](../evidence/manifest.json) are reused. Records carry the request path, UTC observation time, result and the SHA-256 digest of successful responses after decompression. The unsuccessful XML request for notes is preserved. [HTML](notes/manifest.json) and the [printed explanatory notes](print-notes/manifest.json) agree about paragraph 864. One chapter HTML request timed out. The successful repeat is in [retry](retry/manifest.json).

## Repeat the checks

From the root after extracting the three numbered archives, or in the checkout, run

```sh
python3 -B -S research/annual/safeguards/bill_trace.py
python3 -B -S research/annual/safeguards/verify.py
python3 -B -S -m unittest discover -s research/annual/safeguards -p 'test_safeguards.py'
```

The default checks use the standard library. They verify the frozen source tables, unit addresses and wording, all 28 Part 9 headings in their electronic views, the amendment screen, and the equality of the whole housing subsection in the two Lords XML extracts, the new clause and three legislative views. They do not extract the seven Bills again. With pypdf and pypdfium2 installed, repeat the printed 2016 count and the explanatory note comparison, then independently repeat the thirteen 2025 comparisons.

```sh
python3 -B research/annual/safeguards/verify.py --pdf
python3 -B research/annual/display/outward/chapters.py --pdf
```

The earlier law comparison, suggested by the guide, was added during follow-up. It compares paragraph 16(3) of Schedule 5 to the Consumer Rights Act 2015 as enacted, on 28 November 2023 and on 1 December 2026. Matching the wording of an order with section 116(3) does not identify who drafted either clause or import one regime into another. The separate observation about guidance referring to information provided under section 116 was also made during follow-up.

On the archived Part 9 page, sections 261, 262 and 264 have additional copies of their section marker before internal headings. We checked the first location against the displayed section number. In Schedule 10, paragraphs are sometimes marked twice around the same printed number, including paragraph 31. The study counts references in the wording, independently of those markers.

## What the Parliament search can miss

Bill IDs 3462 and 3764 distinguish the two Parliaments. The first search covers 579 listings for the first Bill and 654 for the second. Each entry counts once **at that stage**. A proposal tabled twice can contribute twice. Each API page is checked against its count, stage, Bill and within-stage amendment identifiers. The language of a proposal can run well beyond the summary field.

For the six stages after the clause first appeared in each sequence, we searched the clause field and also the words “clause” followed by the relevant number in the summary. The entry numbers used were 104 for the earlier Commons report, then 129, 129, 132, 132 and 131 for the later Bill. This is the number as the House began that stage. The full screen also looks for terms about investigatory powers, Chapter 9, data protection and processing information. All four term matches belong to the earlier Commons committee. Amendment 94 refers to the range of housing powers. New clause 42 contains the provision. New clauses 45 and 46 name investigatory powers in other contexts. Only the text of new clause 42 was retrieved as an individual amendment for this check.

There are also 21, 18 and zero motion summaries respectively on the final three API lists. We searched these for the title, the number 131 as a clause reference and the specified safeguards. We separately read eight amendment papers with two extractors, including the old Lords committee amendments and papers exchanged between Houses on the later Bill. Some are running lists. Do not add them to the listing count. The machine checks include 14 PDFs from the API, comprising those eight, four Bills and two sets of explanatory notes. Eight pages without extracted text were blank on a white-background render. Checking for a term can miss other descriptions, a citation split in an unusual way, a new clause replacing a group, or a discussion without a corresponding motion.

The Commons catalogue led to separate copies on publications.parliament.uk. Direct requests from this environment gave HTTP 403. We inspected the published text through the web index. The three numbered Commons readings remain separately labelled `external`. The [notices of 15 November](https://publications.parliament.uk/pa/bills/cbill/58-04/0004/amend/renters_rm_pbc_1115.pdf#page=70) mark NC42 as new and already contain Chapter 9. The cover includes NC1 to NC52 among new amendments. Indexed searches for the phrase in the short lists of 13 and 14 November had no match. Neither their absence nor the date on the new paper identifies the moment of drafting. The catalogue comparison checks all four dates and links, including 16 November. [Hansard](https://hansard.parliament.uk/Commons/2023-11-28/debates/fa36efc1-277f-4a0a-8daf-536ac5d72a7c/details) and the individual amendment record identify the later decision.

To re-extract the API records with live access, use an empty directory separate from the study. The first command fetches the 41 recorded addresses sequentially. It can resume an interrupted collection. The second recomputes the projection and distinguishes a changed field from changed bytes. Retain the dated copy if sources have moved. The two guide requests are separate. The last command compares the relevant portions of both guides, allowing unrelated page content to change.

```sh
work=$(mktemp -d)
python3 -B research/annual/safeguards/collect.py "$work/parliament"
python3 -B research/annual/safeguards/bill_trace.py --originals "$work/parliament"
python3 -B research/annual/safeguards/guidance.py --fetch "$work/guides"
```

The electronic test establishes what these documents say and where a link begins. Construction remains a legal question. Neither a numeric comparison nor recurrence in earlier Acts can supply legal authority for a disclosure. The hypothetical also leaves aside any independent lawful basis, individual facts, conduct abroad or actual court order.
