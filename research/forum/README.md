# Five judges, two judgments, one direction

The [essay](essay.md) asks what an editor can report about an express direction on a specified point to courts in England and Wales. A negative means that we did not identify such a direction in the reasons. It cannot tell a reader how persuasive a decision was, whether the judges sitting in another jurisdiction would agree, or whether a court should follow it today.

The judgments were selected for close reading, including counterexamples. The [internal plan](scope.md) records what was known before the wider search. These are AI-assisted readings without independent legal sign-off. The search is a check on that selection. It is neither an inventory of all directions nor a measurement of a classifier’s performance on unseen cases.

## Check the publication

Run from the repository root with Python 3.11 or later. These commands need only the standard library, the [published record](results.json) and the repository scripts. They do not contact any publisher.

```sh
python3 research/forum/verify.py
python3 research/forum/test_forum.py
python3 research/forum/verify.py --on 2025-07-23
python3 research/forum/verify.py --on 2025-07-24
```

The date query filters six records on the Shareholder Rule by their own dates, inclusive. It uses decision dates, not the date when a particular file first became available online. It makes no inference about records outside the selection. The stored dates include the project’s historical baseline of 1 January 2025. The record of observation is 13 December 2026 UTC.

The verifier pins a digest of the sources and readings, independently of the calculated findings. It regroups pages, recomputes the counts, applies five simple rules to eight Board judgments and checks the dated views. Tests include a switch of the legal reading followed by a fresh calculation, inconsistent repeated cases and an altered pinpoint. The tests also enumerate all 128 ways of assigning answers to the seven groups with different combinations of date, panel, parties and originating court. They agree with summing the smaller label count within each group.

The source digest fixes an edition. It provides no independent proof of capture date or of the accuracy of our legal readings.

## Read the file

- `sources.index` is the [JCPC sitemap](https://jcpc.uk/sitemap.xml) receipt. The 158 `sources.html` entries preserve each judgment URL in sitemap order. The file includes the suffix in JCPC/2025/0065/A. Each entry gives the response status, UTC observation time, response length and SHA-256 digest, case number, citation, judgment date, normalised body length and digest, and masked word counts. Response digests cover the bytes saved after HTTP decompression.
- The [UKSC article reader](../judgments/screen.py) takes text after the Judgment details heading within the article. It normalises Unicode with NFKC, removes soft hyphens and collapses whitespace. We join the blocks with single spaces, fold case and take word tokens or an ampersand. Adjacent tokens count across punctuation and block boundaries. There is no fuzzy matching.
- `traces` counts the longest initial part of a search term starting at each candidate word. For instance `2016 uksc` means that the following token matched neither 43 nor 44. Only complete terms contribute to a hit. The decoder checks the allowed vocabulary. The private replay compares the counts with separate searches for each complete phrase. The two follow-up checks for the law report reference and UKSC 43 supplement the terms in the internal plan.
- `findings.screen` counts occurrences across pages and after grouping by citation. Ten citations repeat. Every repeat agrees on date and the complete probe counts. The two bodies for [2025] UKPC 3 differ at two list numbers. The study kept both hashes. We examined contexts of the matches for England and Wales, including references to other courts, other legal systems and English procedural rules. That judgement in context cannot be reproduced from counts alone.
- `sources.documents` includes the 16 PDFs and six supporting Court pages. Each PDF pin gives a physical page number counting the cover as 1, a short anchor and the digest of the normalised page. Where a paragraph or practice direction starts on that page, `start` limits the check to the text from that marker to the next number or page break. Other pins refer to the page as a whole, including continuing paragraphs and footnotes. The date on the lecture is its publication date. Only an edition month is assigned to the Practice Directions.
- In eight Board PDFs the search starts on physical page 3, after the cover and appearances. The six inside the HTML series agree with the article counts except for four extra instances of *Jardine Strategic* in UKPC 34. The [first footnote on PDF page 23](https://jcpc.uk/uploads/jcpc_2024_0077_judgment_701b311f53.pdf#page=23) explains those four. It is absent from the extracted HTML body. Both counts are retained. The full *Rubis* PDF and the earlier *Broad Idea* are separate from the HTML counts.
- For the cover comparison the code removes only the sequel number from the second *Jardine* party caption before hashing. Hearing dates and appeal numbers remain distinct. `direction`, `disposition`, identified requests and the earlier binding authority question are editorial inputs. Optional fields appear only where used. Omission says nothing about what the parties may have filed. The calculation tests implications of those inputs and cannot decide the law.

## Recheck the primary material

The original files remain outside the repository. Source replay uses pypdfium2 5.7.1 with PDFium 149.0.7802.0 and beautifulsoup4 4.14.3. With those packages installed, a private directory of the files named in the record can be checked as follows.

```sh
python3 research/forum/replay.py /path/to/private-copies --strict
```

This checks 181 files, including all 72 PDF locators, both permission decisions and the link between each edition page and its PDF. The strict run requires the recorded bytes. Changing the parser or text extraction library can alter the projection even when the document is unchanged.

To recheck against the publishers, review their terms and use an empty directory outside this checkout. The following command makes 181 requests with curl, at least 1.2 seconds apart. It stops on a failed request and saves the copies and new receipts privately.

```sh
python3 research/forum/replay.py /path/to/new-private-copies --fetch
```

Without `--strict`, byte changes to HTML or XML are reported separately when the audited fields still agree. A change in the judgment address list, body digest, selected page fields, permission reasons, any PDF bytes or a checked passage fails the comparison. A future difference calls for review. It does not rewrite the December record.

## Attribution and supplementary reading

The Court of Appeal’s [*Re G* [2022] EWCA Civ 1312, paragraphs 57–61](https://caselaw.nationalarchives.gov.uk/ewca/civ/2022/1312), decided on 11 October 2022 and consulted on 13 December 2026, provides a separate check on the reception of *Broad Idea*. It is linked for reading only, outside the 181-file capture, hashes, calculations and replay. See the [Open Justice Licence v2.0](https://caselaw.nationalarchives.gov.uk/open-justice-licence/version/2). The scripts make no request to Find Case Law.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). See the [JCPC terms](https://jcpc.uk/about/terms-and-conditions), [Supreme Court terms](https://supremecourt.uk/about/terms-and-conditions) and [Courts and Tribunals Judiciary copyright notice](https://www.judiciary.uk/copyright/). Short extracts support criticism and review. Third-party rights remain with their holders. No full judgments are distributed.
