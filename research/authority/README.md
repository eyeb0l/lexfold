# Reading a later ruling

[The essay](essay.md) and [the three histories](records.json) ask which part of a decision a later court accepted, which part it rejected and what a later statute changed. This is a purposive study of 19 events. It is suitable for checking the method against awkward cases. It cannot estimate error rates, certify the present status of authorities or determine a live claim.

The project uses **1 January 2025** as its historical baseline. Five entries describe later events. The observation date, **13 December 2026**, records when these materials were checked. It gives no assurance that all intervening developments have been found. These materials were prepared with AI assistance and have no independent legal sign-off.

## Reproduce the findings

Run from the repository root with Python 3.10 or later. The first two commands use only the standard library. They do not download sources, install Lean or write to the evidence directory.

```sh
python3 research/authority/verify.py
python3 research/authority/test_authority.py
```

The audit checks 43 short quotations against 15 archived XML documents and receipts for nine official judgment PDFs. The tests include deliberately misattributed quotations, a switched legal conclusion, a later judge mistaken for the original speaker, the wrong date, missing positive controls and duplicated paragraph numbers.

The optional proofs run with [Lean 4.36.0](lean-toolchain) and its standard library. With that version available on the path, run the following command. An absolute executable path can be supplied with `--lean`.

```sh
python3 research/authority/check_lean.py
```

The script checks eight theorems in [Savings.lean](Savings.lean), eight in [History.lean](History.lean) and their reported axiom dependencies. [Statements.lean](Statements.lean) gives the full proposition each named proof must establish, including its assumptions. Lean also checks 216 settlement and determination examples against a second calculation in Python. The Python calculation was written in the same research exercise and is not a blind replication.

The script tries thirteen changes in temporary copies. Ten changes to rules, dates or attribution must break the specified proof. These include switching either query to the wrong decision and swapping the two decision identifiers in the 2023 Jwanczuk entry while preserving the dates.

Three weaker claims must compile on their own. One gives only an upper bound of eleven for the entries visible at the baseline. Another identifies the judgment supporting the account of O’Donnell without identifying who followed it. The third assumes the two commencement dates coincide when comparing determinations. In each case Lean must reject the proof at the corresponding statement in [Statements.lean](Statements.lean).

## How to read a record

- Each history has a question, short answer, limits, a hypothetical or challenge and a chronological list of events. The `related` codes point to Lexfold proposals concerned with the same subject or research method. They do not claim judicial approval of a proposal.
- An event describes one point. Its `relation` and optional `target` record a specific conclusion about an earlier point. Two entries for the same pair of decisions can legitimately disagree. For example, `agnew-link` approves `bear-link` while `agnew-gap` rejects `bear-gap`.
- `actor` identifies the author of the act or decision described. Each quotation has its own `source`, `pinpoint` and `href`. In two records the source is a later court’s account. Lord Hope in AXA describes the 2007 result. Lord Reed and Lady Simler in Jwanczuk describe the 2023 decision. For the original reasons see [Johnston, paragraphs 2 and 17–23](https://publications.parliament.uk/pa/ld200607/ldjudgmt/jd071017/johns-1.htm) and [the Court of Appeal in Jwanczuk, paragraphs 41–51 and 105](https://caselaw.nationalarchives.gov.uk/ewca/civ/2023/1156). Those two originals are linked for reading and excluded from the extraction scripts.
- `date` records the event in that row. For the two commencement orders it is the appointed day. For SI 2014/3322 it is the date of application to newly presented complaints. For Afshar it is the date the corrected reasons were sent, as recorded on page 68, distinct from the judge’s approval dates. A later citation never silently moves the original decision forward.
- A quotation is a route into the surrounding reasons. It need not state the whole proposition. De Mello at paragraph 70 records a concession by counsel. Compare the judge’s own conclusions at paragraphs 79 and 83–85. No program in this directory determines who is speaking from prose or assigns legal force from a citation.

## What a dated set of authorities can show

[History.lean](History.lean) works on the 16 entries supported by judgment excerpts. The three legislative actions sit outside this query. The model asks two separate questions. Had the event occurred by the requested day? Is the judgment used to support it dated by the cut-off for sources?

The offline audit reconstructs each entry from the records. It assigns the acting decision (`actor`) a short identifier by looking up the complete court and opinion label in [verify.py](verify.py). These labels distinguish the eleven decisions in this sample. The supporting judgment (`witness`) takes its identifier from the judicial citations in the entry. Both identifiers match for fourteen entries. For `rothwell-damage` they are `rothwell` and `axa`. For `jwanczuk-follow` they are `jwanczuk-ewca` and `jwanczuk`. Each role keeps its own date.

For any list, the proof characterises exactly which entries a later source can add to a historical view. Eleven of the judicial events occurred by 1 January 2025. Ten have a supporting judgment in this selection dated by that day. Only the 2023 Court of Appeal step in Jwanczuk relies on a later judgment here. The original decision was already available. The gap belongs to this selection of evidence.

Two queries distinguish the court taking an action (`actions`) from the judgment cited as evidence for it (`supported_actions`). Each takes the same list of entries, a decision identifier and an earlier point. In the complete list the results for Jwanczuk are as follows.

| Query | Decision | Earlier point | Recorded actions |
| --- | --- | --- | --- |
| `supported_actions` | Supreme Court | O’Donnell’s reading | follows |
| `actions` | Court of Appeal of England and Wales | O’Donnell’s reading | follows |
| `actions` | Supreme Court | O’Donnell’s reading | none recorded |
| `actions` | Supreme Court | Court of Appeal’s step in Jwanczuk | rejects, reverses |

The first row uses the Supreme Court’s account at paragraph 47. The last row concerns two separate points in the appeal, the approach to parallel laws and the result on justification. An empty answer describes only the entries searched.

For Agnew on Bear Scotland, one action cannot reproduce both approval of the factual enquiry and rejection of the automatic cut-off. A summary such as “mixed” can still help if the underlying points remain available. The proofs take the legal readings as inputs. They cannot establish those readings from the judgments.

## Where the published words run out

The [1998 regulations on 9 December 2015](https://www.legislation.gov.uk/nisr/1998/386/regulation/30/2015-12-09#regulation-30-2-a) and the [2016 regulations at the baseline](https://www.legislation.gov.uk/nisr/2016/49/regulation/43/2025-01-01#regulation-43-2-a) provide two tests of how legislation alone can mislead. The first date is when the first lead claimant began proceedings, according to Agnew at paragraph 5.

The word *series* occurs in neither selected subparagraph. It appears once in [article 55(3)(a)](https://www.legislation.gov.uk/nisi/1996/1919/article/55/2025-01-01#article-55-3-a). In [Agnew, paragraphs 71–78](https://supremecourt.uk/uploads/uksc_2019_0204_judgment_e6595484e2.pdf#page=25), the Supreme Court held that the officers’ working time claims must benefit from the extension. That conclusion depended on the EU principle of equivalence. This exercise makes no claim about the application of that principle to later facts.

The receipt checks that paragraphs 73 and 78 both name the two regulations. The word *series* occurs twice in the Court of Appeal’s proposed wording as reported at 73 and once in the Supreme Court’s conclusion at 78. The heading following 78 repeats the word and is expressly excluded. This check distinguishes the printed text, the court’s account of the argument and its conclusion.

## Two search terms

The selected passages are Agnew 121–123, De Mello 69–70 and Deksne 5. In that order, the whole word *overruled* appears only in the third. The word *error* appears in the first two. The first and third decisions are 377 days apart. All three passages contain the four control words *Bear*, *Scotland*, *three* and *months*.

The search is an illustration selected for its contrast. It cannot establish the first occasion on which any court used either term. It is not a replication or a validation of [Lexifina’s US project](https://lexifina.com/blog/formalizing-all-us-case-law-in-lean).

For each passage the receipt contains the SHA-256 digest of the normalised text and a sorted set of SHA-256 digests of its unique lower-case ASCII words, extracted with `[a-z]+`. The offline test repeats a presence query on those sets. The sets contain neither word order nor frequency. They can support dictionary lookups and should never be treated as anonymisation.

## What the date proof establishes

[Section 4 of the Scottish Act](https://www.legislation.gov.uk/asp/2009/4/enacted#section-4) and [section 4 of the Northern Ireland Act](https://www.legislation.gov.uk/nia/2011/28/enacted#section-4) give sections 1 and 2 retrospective effect subject to exceptions for earlier settlements and determinations. The audit reads each appointed day from article 2 of the relevant order and checks the Gregorian day numbers in Lean against Python’s `date.toordinal()`. Day 1 is 1 January AD 1.

The model assumes the governing law, that the provision covers the condition, and which settlement or determination qualifies. It distinguishes a known first event, verified absence before the relevant cut-off and missing evidence. One early event establishes an exception even when the other file is missing. Without that event, missing evidence can leave the result unresolved. Before commencement the answer records that the provision was not yet in force. The exercise is retrospective, so the known history may include events later than the date of the enquiry.

For a settled claim with no determination, once both provisions have commenced, the answers differ on exactly the **910 days from 17 June 2009 to 13 December 2011 inclusive**. The proof gives the same interval for a determination without a settlement. The Python comparison considers all pairs of six evidence states at three dates under each law. It enumerates the possible answers when a file is missing. The Lean rule instead gives priority to an established earlier event.

No result determines fault, causation, damages, the effect of a release, the limitation rules in section 3 or whether a settlement can be reopened. A checked consequence of these assumptions cannot establish that the assumptions capture every issue of law.

## Check the sources again

[The receipts](evidence/receipts.json) store exact document hashes and the short excerpts for the judgment PDFs. The PDFs themselves are not redistributed. A standard-library check can detect drift between a quotation and its receipt. Repeating the extraction from the original PDFs is necessary to verify the underlying bytes independently.

The optional replay needs `pypdf==6.16.1`. The network mode also needs `curl`. Use a separate virtual environment if the main project does not already have this version.

```sh
python3 -m pip install pypdf==6.16.1
python3 research/authority/capture.py --fetch
```

This requests the nine PDFs in the source register and the 15 legislation.gov.uk XML documents. It makes no request to Find Case Law. Each XML URL is the source URL with `/data.xml` appended. A changed source fails the comparison. The archived files are gzip-compressed original bytes and their hashes are calculated **after decompression**. A changed publisher response may reflect revised metadata, formatting or substantive corrections. Inspect it before drawing a conclusion.

For an offline replay, supply a directory with `bear.pdf`, `agnew.pdf`, `demello.pdf`, `deksne.pdf`, `afshar.pdf`, `axa.pdf`, `odonnell.pdf`, `jwanczuk.pdf` and `augustine.pdf`. Both modes leave the originals and stored receipts untouched. Use `--candidate` with a new path to inspect a proposed set of receipts separately.

```sh
python3 research/authority/capture.py --pdf-directory /path/to/pdfs
```

PDF pages count from one, including covers. The extractor checks the case identifier and opinion heading, finds the numbered paragraph on its designated start page and stops at the next numbered paragraph, an intervening heading or the end of the judgment. A page break within a paragraph may leave the running header in the hashed text. Only whitespace is collapsed. Each excerpt must occur exactly once in both the stated paragraph and the linked page. Offsets count Unicode code points from zero in the normalised paragraph.

For legislation, `xml` addresses the exact provision in the archived legislation XML. Two publisher pages omit the corresponding first-level HTML anchor. The reader links to the surrounding section or regulation in those two cases. The comparison of part-time worker protections covers only the text of paragraphs 5(2)(a) and (b) in the two regulations at the baseline, with whitespace normalised. It does not compare the whole instruments.

## Attribution

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Legislation and explanatory notes are from legislation.gov.uk. The judgment in Michael O’Donnell v Department for Communities [2020] NICA 36 is © Crown copyright, [Judiciary NI](https://www.judiciaryni.uk/crown-copyright). See also the [Supreme Court terms](https://www.supremecourt.uk/about/terms-and-conditions) and [GOV.UK terms](https://www.gov.uk/help/terms-conditions). The Employment Appeal Tribunal judgments in De Mello and Deksne bear © EAT 2024 notices. The source register preserves titles and publisher URLs. Short excerpts support quotation, criticism and review. Third-party rights remain with their holders.

The original 2023 Court of Appeal decision is linked through The National Archives. Its [Open Justice Licence v2.0](https://caselaw.nationalarchives.gov.uk/open-justice-licence/version/2) treats computational analysis separately. No Find Case Law corpus, index or source text is included in this package.
