# Do the citations open at the right place?

A response can be perfectly readable and still lack the address after the hash. In the [Civil Procedure Rules, rule 44.2, on 22 October 2025](https://www.legislation.gov.uk/uksi/1998/3132/rule/44.2/2025-10-22), the printed numbers (9) and (10) are present. The corresponding HTML identifiers `rule-44.2-9` and `rule-44.2-10` are absent. There are identifiers for many lettered subparagraphs on that same page. Guessing a link from the apparent pattern is unsafe.

For these entries the report opens the dated provision and displays the number to look for. The original candidate address remains in the link’s `data-pinpoint` attribute. [The table of replacements](fallbacks.json) covers only checked absences on the three templates that generate those addresses. Two links in the Renters’ Rights Act remain intact in both the reading copy and the notes because they are the evidence being discussed. The check fails if the same absent address is used as a citation elsewhere.

## When an address keeps its old number

Follow [rule 19.14(1)(a) on 1 January 2025](https://www.legislation.gov.uk/uksi/1998/3132/rule/19.14/2025-01-01#rule-19.9-1-a). Its identifier still begins with `rule-19.9`. That distinction matters. [Rule 12(10) and (15)–(18) of SI 2023/105](https://www.legislation.gov.uk/uksi/2023/105/rule/12/made) moved 19.7 to 19.9 and the former 19.9, 19.9A, 19.9B and 19.9C to 19.14–19.17. Five Atlas citations retain those earlier numbers in the address. Reading the address as a caption would send a reader looking for the wrong rule.

There is a separate puzzle in [rule 1 as made](https://www.legislation.gov.uk/uksi/2023/105/rule/1/made). Paragraphs (1) and (2) repeat the same commencement wording. Both give 6 April 2023 and refer to exceptions in (2) and (3). Paragraphs (3) and (4) concern rules 24 and 33. The [printed instrument](https://www.legislation.gov.uk/uksi/2023/105/pdfs/uksi_20230105_en.pdf#page=1) repeats this wording too. We compared the first four paragraphs on page 1 and the five renumbering instructions on pages 6–7 with the as-made XML.

The [Joint Committee on Statutory Instruments, Twenty-Ninth Report of 2022–23](https://publications.parliament.uk/pa/jt5803/jtselect/jtstatin/164/report.html), paragraph 2.3 and Appendix 2 paragraph 3, records the Ministry of Justice’s explanation. The duplication appears to have arisen during work on the document template. The committee report is a separate documentary source outside the offline replay.

The check separately reconstructs the visible numbers of **every** Atlas link from the dated XML, walking from the provision to the selected paragraph. It reads the `Pnumber` elements, dropping a terminal full stop. [The 33 special captions](labels.json) also cover these cases.

* [Data Protection Act 2018, Schedule 19, paragraph 311(3)](https://www.legislation.gov.uk/ukpga/2018/12/schedule/19/paragraph/311/enacted) put paragraph (3A) in place of (3) in regulation 2 of the Scottish environmental information regulations. [SI 2013/1126, article 2(2)](https://www.legislation.gov.uk/uksi/2013/1126/article/2/made) inserted table entry 1A in section 343(2) of the Income Tax (Earnings and Pensions) Act 2003. Its identifier ends in 4.
* In Companies Act 2006, Schedule 2, Part 2, the heading reads “(A) UNITED KINGDOM”. Some paths call it chapter 1 and others omit that level. We use the heading consistently in all 23 captions there. [Consumer Rights Act 2015, Schedule 4, paragraph 37](https://www.legislation.gov.uk/ukpga/2015/15/schedule/4/paragraph/37/enacted) identifies section (A) and inserts paragraph 25(l) after (k). The address for (l) ends in `-k`.
* In [Financial Services and Markets Act 2000, section 3B](https://www.legislation.gov.uk/ukpga/2000/8/section/3B/2025-01-01) and [Corporation Tax Act 2009, section 502](https://www.legislation.gov.uk/ukpga/2009/4/section/502/2025-01-01) the XML retains two versions of one letter. We follow the substitution reference from the outgoing letter to the incoming one and identify the substituted wording. In [Companies Act 2006, section 1087B(5)](https://www.legislation.gov.uk/ukpga/2006/46/section/1087B/2025-01-01) the printed number is simply 5 despite the suffix `5n1`.

## Two different paragraphs called (b)

The Atlas contains 1,853 title mentions pointing to 1,704 distinct XML addresses in 58 of the 61 instruments. [The independent XML check](atlas.json) found the expected identifier under the specified provision in every case. Four identifiers recur. We fetched the corresponding three HTML pages first to test those four cases.

* In [Immigration Act 1971, section 25(2A)](https://www.legislation.gov.uk/ukpga/1971/77/section/25/2025-01-01#section-25-2A-b), the two paragraphs labelled (b) share a parent and identifier. The first contains the British Nationality Act 1981 title that produced the Atlas hit. The second concerns a connection with Gibraltar. The same address cannot select between them.
* In [Local Government Act 1972, section 79](https://www.legislation.gov.uk/ukpga/1972/70/section/79/2025-01-01) the England and Wales versions repeat (2B)(a) and (2C). In [Road Traffic Regulation Act 1984, section 55](https://www.legislation.gov.uk/ukpga/1984/27/section/55/2025-01-01) the England and Wales version and the Scotland version repeat (8). In each pair the immediate words agree. A shared label cannot identify which surrounding version someone read.

These are comparisons of the texts displayed for 1 January 2025. The XML check compares normalised text inside the selected element. The HTML check compares the enclosing line or the heading after a separate anchor. A line can be shorter than a provision. Neither comparison decides which law applies.

There is another reason for a repeated identifier. In [Part 9 of the Investigatory Powers Act 2016](https://www.legislation.gov.uk/ukpga/2016/25/part/9/2026-12-01#section-261), the identifier for section 261 occurs at the section heading and again at six subheadings within it. The first points to the requested section. The same pattern occurs at sections 262 and 264 and [Sentencing Act 2020, section 80](https://www.legislation.gov.uk/ukpga/2020/17/2025-01-01#section-80). The captured headings are listed in the results so readers can distinguish this pattern from competing numbered paragraphs.

## An incoming title inside a repeal

In [Road Traffic Regulation Act 1984, section 22(1)(b)(ii)](https://www.legislation.gov.uk/ukpga/1984/27/section/22/2025-01-01#section-22-1-b-ii), two Scottish planning Acts appear in the XML. [Article 3 of SSI 2010/460](https://www.legislation.gov.uk/ssi/2010/460/article/3/made) directs the replacement of wording ending in 1972. Its incoming words identify section 263A of the Town and Country Planning (Scotland) Act 1997.

The 1997 title is inside a `Repeal` element. It is also inside a nested `Addition`. The outer element’s `SubstitutionRef` points to that addition’s `ChangeId`, and both carry the same commentary reference. The replay joins the two pieces of incoming text with that identifier and checks them word for word against article 3. Deleting everything inside `Repeal` would delete the very words article 3 inserted.

The [marked passages](repeals.json) cover 20 title mentions in six Acts. The replay reconstructs all 1,853 measured matches at their original locations and checks each non-space character of the title against the enclosing XML. All 20 marked mentions lie wholly inside a `Repeal` element. Nineteen have `RetainText="true"`. Seven have a nested addition only, five have a nested substitution only, one has both and seven have neither. The Scottish example is the only exact replacement pointer among them. Other nested changes can belong to different events. The surrounding notes include qualifications by place, date and purpose.

### How much does that affect the routes?

The [sensitivity check](sensitivity.json) varies only the treatment of the title hits and keeps independent citation tags. It leaves the published graph unchanged. Each row shows a separate experiment on the original 358 directed links among 61 instruments. A longer route means the shortest route between the same ordered pair of distinct instruments gained at least one step.

| Treatment of the 20 marked titles | Title hits | Direct links | Longer routes |
|---|---:|---:|---:|
| Keep all | 1,853 | 358 | 0 |
| Drop all | 1,833 | 353 | 84 |
| Keep only the explicitly linked replacement | 1,834 | 354 | 29 |
| Keep any title inside a nested addition or substitution | 1,846 | 357 | 5 |

All 2,767 previously reachable ordered pairs stay reachable in those experiments. Dropping all 20 changes the Scottish example from one step to six. Keeping the explicit replacement restores that direct link. If the 22 prospective matches are excluded first, dropping all 20 changes 349 direct links to 344 and lengthens 107 of the 2,713 reachable routes. These are tests of the text search. A legal assessment would have to resolve each change, including its commencement, extent and application.

## Reading the record

[Results](results.json) cover external HTTP and HTTPS links with a fragment in the built HTML, including sources and schedules. The inventory records every occurrence by page and role. It excludes addresses printed as plain text, generated during interaction, and links in downloads. The unit for `distinct` is a full candidate URL. `destinations` excludes candidates replaced by links to whole provisions. The separate `occurrences` breakdown counts repeated links. A reference appearing both as a quotation and as an editorial link counts once in the distinct total.

* **id** and **name** mean one matching HTML identifier or, in its absence, a named anchor. **Nested** means all the repeats are inside the first element, as when the publisher puts an identifier on both spans of one number. **Repeated** flags other multiple positions for review. The observations include line hashes and short openings for those legislation pages.
* **Provision** denotes a verified replacement. **Former** marks the 16 places where the [dated HTML comparison](reading/README.md) also found a row of dots and a repeal note. These open the dated page and offer a second link to the earlier wording. The check binds that warning to the original address. **Missing** is reserved for the two exhibits.
* **Bill copy** means the same publication and document numbers in Parliament’s download service yielded an HTML file containing the identifier once. The reader-facing link remained unverified. **Unchecked HTML** indicates an outstanding check.
* **Counted pages** means both pypdf and PDFium give the same total on the captured bytes. **Reported pages** relies on the length in an earlier study, identified in [the receipts](observations.json.gz). **Unchecked PDF** means the bounds of that PDF have yet to be confirmed here. The PDF numbers are one-based file positions. A number within bounds cannot establish the words on that page or how a browser will open the file.

For outstanding PDF checks, `readings` links the [separate documentary review](../reviews.json) by its source URL. A `link` match means the exact page link appears in the note’s evidence. A `document` match means the note concerns that file but does not list this page. Several notes can refer to one link. Neither match establishes a file length.

The check reads original markup without running scripts. It cannot establish scrolling, focus, visibility, legal effect or live availability. The [separate browser study](../../annual/display/essay.md) investigated internal navigation in the Acts.

## Direct retries on 15 December

The [retry ledger](retries.json) covers all 52 outstanding PDF destinations at this observation. We made one request per document. Of the 38 requests, 27 returned HTTP 403, ten returned HTTP 202 with no body and one failed at name resolution. These are access outcomes in this environment. The recorded digests concern the failure responses. They cannot authenticate the missing PDFs.

In 47 instances at least one earlier review cited the exact link. Of the other five, four now have separate [official report pages](../../judgments/whole/follow/reports/README.md) with two agreeing PDF counts and a check of the numbered passage. The original addresses remain unchecked. The fifth is [page 41 of Commons Bill 205](https://publications.parliament.uk/pa/bills/cbill/59-01/0205/240205.pdf#page=41). A fresh reading of the indexed text found the start of clause 43 on printed page 37. The search for 210A was across the indexed document. We could not run the two PDF counters on that file.

## Replay and extend

Run from the project root after building. The first command reconciles the built edition with the frozen observations and catches changes in routes, links, counts, captions, warnings, roles, replacements and receipts. The second checks the XML against the archived corpus and [amending texts](laws/manifest.json), reruns the [title and shortest path tests](title_marks.py) and verifies the [print digest](print/manifest.json). The third tests parser behaviour and rejects faulty controls. All three run offline with the standard library.

```sh
python3 -B -S tests/pinpoints.py
python3 -B -S research/verification/pinpoints/atlas_marks.py
python3 -B -S -m unittest discover -s research/verification/pinpoints
```

With pypdf and pypdfium2 installed, `python3 -B research/verification/pinpoints/atlas_marks.py --print` also checks the relevant wording of SI 2023/105 in both PDF extracts, ignoring whitespace and preserving punctuation and case.

For a changed edition, `python3 -B -S tests/pinpoints.py --unseen` lists newly encountered addresses including Atlas passages. Inspect these against the source material. [The recorder](record.py) uses the repository’s manifests plus any supplied directories of additional captures. It makes no requests. Each supplementary `manifest.json` is an object whose values record `url`, optional `effective` after redirection, `http`, `observed`, `sha256` of the uncompressed response and `file` relative to the manifest. A file ending in `.gz` is decompressed before checking. For a redirect across hosts, use the separately captured terminal document only with a matching digest in the original request record.

The publication includes the projected counts, timestamps and content digests. Additional raw responses, including court judgments, are outside the publication. Repeating extraction from scratch requires those files and both PDF packages. A digest lets another reader check a candidate copy. It cannot recover missing bytes.

```sh
python3 -B research/verification/pinpoints/record.py --supplement "$captures" --propose
# Inspect any new replacements and rebuild if they changed.
python3 -B research/verification/pinpoints/record.py --supplement "$captures" --write
python3 -B -S tests/pinpoints.py
```

Where only a subset of original captures is available, first validate the previous projection and use this narrower extension.

```sh
python3 -B research/verification/pinpoints/record.py --supplement "$captures" --extend
python3 -BS tests/pinpoints.py
```

This is an incremental update. It checks the previous observation digest and refuses to lose a recorded document or an existing HTML target. A new target on a known page requires the same response bytes and unchanged evidence for the earlier targets. For a PDF previously counted by an earlier study alone, both readers must confirm the reported length on the same digest before the record can be upgraded. Unavailable documents stay marked as such. A new citation to a previously counted physical PDF page range uses that document’s existing count. Neither procedure checks what a judge meant or whether the cited page actually supports the sentence. On 15 December 2026, new copies confirmed 29 previously reported page destinations on 11 PDFs. Six further documents allowed seven previously unverified PDF destinations to be checked.

The 20 December extension for [earlier judgments](../../judgments/whole/earlier/checks/README.md) and [right to manage](../../judgments/management/capacity/README.md) adds 150 distinct fragments and covers 60 additional documents. It brings the total to 8,886 in 2,403 documents. The 6,059 PDF page destinations with agreeing page counts are separate from the 52 still unchecked. This extension leaves those 52 open.

With no mode selected the recorder compares its extraction to the saved files. A new corpus also requires a reviewed refresh of `atlas_marks.py --write`. Rebuild the downloadable materials after changing the record.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Contains Parliamentary information licensed under the [Open Parliament Licence v3.0](https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/).
