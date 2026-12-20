# Checking the work, payment and procedure notes

[The nine notes](../work.json) reconsider the original proposals at 1 December 2026. We inspected the sources on 13 December 2026. The links and pinpoint references in each note are the starting point for checking the interpretation.

## What the records establish

- Ten statutory references use the existing official XML in [the changes study](../../changes/evidence/manifest.json) and [the calculation study](../../formal/evidence/manifest.json). The check compares the decompressed SHA-256 digest and the publisher’s identifier with the cited address. It makes no requests to legislation.gov.uk. The original law and the provisions that keep it applicable to earlier procurements have separate references.
- [The 24 observations](observations.json) record the date, document address, HTTP response, SHA-256 digest of the body and counts of short text fragments. The number after a proposal ID counts sources from one in the order printed in that note. Page zero means HTML. PDF pages count from one, including covers. Counts follow the order of the search terms in `CHECKS` in [check.py](check.py). A fresh read is needed to check the counts against the publications. We do not redistribute these pages or PDF files.
- [Four Find a Tender notices](notices.json) were read as official PDFs through web search. Direct downloads from this research environment returned HTTP 403, so these entries are manual transcriptions without byte hashes. The public links are in PR-01 and PR-02. Page 1 gives the publication time. Sections VI.6 and VII.1.2 identify the original and the field. See also II.1.4 for the NHS review terms and VII.2 for Hull’s explanation. We retained both stops in the printed old value in notice 005237 and did no arithmetic on it. The Hull figures are whole pounds and the dates use year-month-day order. We did not obtain the original East Suffolk award notice or the councils’ internal records. The test concerns the references in the corrections.

## How to repeat the checks

From the repository root, with Python 3.11 or newer, run the offline check.

```sh
python3 research/reassessment/work/check.py
```

This verifies the source coverage, statutory files, recorded positive matches, pairs of correction references, dates and arithmetic of the worked examples. It does not re-create missing source bytes or prove an interpretation. In particular it cannot reconstruct the professions register on 1 December from the later observation. The 21 April price announcement was already public at the cut-off. The Northern Ireland admission handbook’s PDF metadata gives 10 February 2026 as the creation date. That is not proof of the original publication date.

For a live comparison, use curl and `pypdf==6.16.1`. It requests only the 24 pages and PDFs, checking links to HTML headings and the selected PDF pages. HTML text excludes scripts and style elements. Searches are case-sensitive after collapsing whitespace. A missing marker stops the check. Changes to document bytes are reported separately because a page can change its metadata while retaining the passage. To save fresh results, add `--candidate` with a new file path. The script will not overwrite an existing file.

```sh
python3 research/reassessment/work/check.py --fetch
```

## Two decisions that turn on dates

**Court service.** The Money Claim Online example uses the route in [Practice Direction 7C, paragraphs 4 to 6](https://www.justice.gov.uk/courts/procedure-rules/civil/rules/part07/pd_part07e#5.1). Assume a qualifying Part 7 claim, separate particulars signalled in the form, ordinary court opening and no transfer or special order. The court serves the form. [Rule 7.12(3)](https://www.justice.gov.uk/courts/procedure-rules/civil/rules/part07#7.12) permits a practice direction to modify the rules for claims started electronically, and [rule 6.1(a)](https://www.justice.gov.uk/courts/procedure-rules/civil/rules/part06#6.1) recognises different service provisions. Paragraph 5.7 expressly counts the fifth day even if it is a non-business day. Starting on Monday 2 November leaves no intervening weekend before that Saturday. A later document left at a permitted address at noon on a Tuesday in England engages [rule 6.26, row 3](https://www.justice.gov.uk/courts/procedure-rules/civil/rules/part06#6.26). We posit a valid address under rule 6.23. Leaving it there is distinct from personal service, which has restrictions in rule 6.22.

[Rule 2.8, example (iii)](https://www.justice.gov.uk/courts/procedure-rules/civil/rules/part02#2.8) excludes the starting day from a 14-day period. The period for serving particulars runs from service of the claim form, subject to [rule 7.4(2)](https://www.justice.gov.uk/courts/procedure-rules/civil/rules/part07#7.4). The separate 14 days for certifying their service run from 17 November. Filing a copy of the particulars is a different act under paragraphs 6.3–6.4. The [guide](https://www.gov.uk/government/publications/money-claim-online-user-guide/money-claim-online-mcol-user-guide#serving-additional-particulars-of-claim) might be read as recommending an earlier target to reduce the risk of lateness. Its mandatory wording gives no indication of that qualification. This is a comparison of published instructions. We did not issue a claim, test a filing system or establish how court staff would handle a certificate.

**Follow-up on 15 December 2026.** [Which £5 million?](releases/README.md) compares the four earlier readings with the publication XML and official data feed, including the original East Suffolk award and a third correction to it. It leaves the earlier readings intact.

**Procurement.** PR-01 tests a proposed September 2028 end date, safely before the statutory February 2029 limit. That leaves the February 2026 cut-off on changing the duration to do the work. The actual change was announced in January 2026. A review may involve a change of categories or another action with no effect on the period of validity. We make no finding about the legal effectiveness of the original extension, early termination rights or subsequent conduct.
