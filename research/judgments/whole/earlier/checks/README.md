# What was the ground of decision?

[Read the argument](essay.md) or [inspect the combined record](results.json). This is a second follow-up dated 20 December 2026. The [13 December comparison](../results.json), [15 December follow-up](../review/results.json) and [questions](../protocol.md) remain fixed.

## Before reading the answers

To conduct another reading, use only the [instructions](../../../../../docs/EARLIER-READER.md) and the question pack. Assign the IDs in advance. Preserve the response and receipt outside this tree before revealing any of the answers below.

## Two decisions

A separate AI reader was assigned `oak-4` and `ash-12` and given the existing question pack without the prior conversation or results. This was a deliberate test of two difficult classifications. It is neither a human replication nor a blind estimate of reliability. The reader recalled a divided later appeal about joint insurance. No previous knowledge was reported for the other question. The public [decision paths](decisions.json) preserve the fresh reader’s labels, exposure and a summary of each reason separately from the subsequent evaluation. They omit the raw response.

Each step gives a source key, paragraph numbers, the part played by the passage and a reading. Paragraph numbers map to physical PDF sheets in [sources.json](sources.json). Read the judgment itself as well as the step. For example, the first printed 128 in the 2017 appeal is in a quotation on sheet 5. Lord Toulson’s own paragraph 128 starts on sheet 54. There is a second 39 in the charter annex in *The Polar*. In *Forthwell* heading 3 follows paragraph 3. The verifier compares the later addresses to the paragraph finder and the editions to the three annual manifests. The optional extraction checks for the marker on the named sheet. Neither check identifies the legal effect of the words.

## Seven gaps and three transcriptions

[Search records](searches.json) give the target, evidence keys, limits, a reading, separate later references and the next check. The previous search recovered nine of the sixteen missing decisions. Three of those nine used transcriptions. We checked specified parts of those three against other renderings and quotations. None has been compared in full with an authorised report. The other seven searches remain open. An order, index, preview, headnote or later court’s account cannot meet the original standard.

A receipt with `http` records a direct response, including failures. A receipt with `publisher_copy` describes an indexed rendering under that URL. Its digest belongs to the observed extract, not to the bytes served by the publisher. In particular, the two renderings of *Mooyer* are not independent transcripts. Direct requests for the BAILII pages returned 403. The four National Archives XML routes returned 404. Neither result establishes absence from other collections. The five annual indexes were read on the page images and the file checksums compared with the archive catalogue. Printed pages and physical sheets differ. No paid report was opened. The archive searches concern catalogue records only.

The [comparison file](comparisons.json) supplies token counts and SHA-256 digests. The unit is a numbered paragraph, or for *Clunis* a non-empty leaf div within the article after script and style removal. A heading may be its own block. See [the extraction](collate.py) for exact boundaries, speaker changes, indented statutory material, the limits of the dismissal and the order. A word is a run of Python Unicode word characters. Every other non-space character is a separate token. Case, punctuation, negation and word breaks survive. Hash the tokens joined by one ordinary space as UTF-8. This procedure does not correct OCR, spelling or typography.

* For `ash-1` the two fingerprints are in the order `index-mooyer`, `index-mooyer-exa`. No composite transcript was made. The three differences are at 4, 9 and 10.
* For `oak-15` check all 21 numbered paragraphs and the separate order. For `elm-4` check 19–21 and 28–34 plus the dismissal sentence at 35. For `ash-16` check 79, 85, 86, 98 and 105–107. Repeated extracts can check an overlap but do not add another authority.
* Six comparisons examine what the later court actually quoted. They start with the first words inside the quotation and end before its closing mark, removing an intervening PDF page label. Each change is `[operation, i, j, s, t]`. Compare tokens `[i,j)` of the earlier text with `[s,t)` in the quotation, starting at zero. A terminal deletion can be a shorter quotation. Neither that nor a punctuation change is necessarily a substantive disagreement. The recorded alignment uses Python’s SequenceMatcher with autojunk disabled.

## When the later courts quote different words

The six comparisons above start from an available transcription. A [second comparison](witnesses.py) takes two later decisions and asks how much agreement there is about words attributed to a missing report. Its 15 pairs include nested and overlapping quotations. Seven pairs have identical tokens. This is evidence about those stretches alone. Neither a match nor a majority of later courts can supply the missing original.

For each pair, select the numbered paragraph up to the next paragraph in each judgment. Find the same start and end words within it, requiring a unique match at each step. Keep the boundary words. Remove the two observed intervening page labels, join whitespace and retain broken words, ellipses, capitals and punctuation. The offsets follow the convention above. Standardise neither a section number nor a grammatical error to make a comparison pass.

| Earlier decision | Overlaps | What to check in the report |
| --- | --- | --- |
| *Croke* | Three of five agree. The long passage in *JR* agrees with all 302 tokens compared at paragraph 203 of *CCC*. One word differs in 244 at paragraph 113. | Read Griffiths LJ either side of the two doctors. Check how far the other judges agreed with his reasons. |
| *B J Rice* | Two of five agree. PDF extraction splits words in the Upper Tribunal copy. One passage is much shorter because the quotation omits material. | Compare the omitted references and the timing of the supply with the time for accounting. |
| *Priory Garage* | Two of five agree. In one example of a payment the later accounts differ on “is” and “might be”. | Check what was actually conceded, the qualifications on a money claim and the order sought for the leases. |

For the last question the [dated legislation](statutes/manifest.json) allows a separate check of the section numbers. The 21 XML files cover eight passages. Compare sections 8(1)–(2) and 9(1) of the Limitation Act 1980 and sections 238(2)–(3), 239(2)–(3) and 241(1)(a) of the Insolvency Act 1986 at the reported winding up (24 March 1993), issue (15 July 1999) and possible decision date (23 May 2000). The first two dates come from Lord Burrows’s dissent in *THG* at paragraph 218. Neither fixes accrual. The last date is a lead. Compare the Insolvency Act passages again at the Court of Appeal and Supreme Court decisions in *THG*. The application and the court’s power appear in different subsections. The words about a transaction and a preference also differ.

The direct request for section 238 on 15 July 1999 failed. The edition returned for 1 September runs from 1 July up to 27 September 1999. The replay tests both the requested date and the comparison date against that interval, with an exclusive upper bound. It checks the provision identifiers and the wording, including the distinction between applying and making an order. It cannot decide which cause of action accrued or when.

## Which regulation 23?

The [VAT record](vat/manifest.json) supplements the 86 observations. Read sheets 13–14 of SI 1985/886 and sheets 8–9 of the 1983 Act. Compare the [substitution](https://www.legislation.gov.uk/uksi/1989/1132/made) at regulation 5 with section 5(9). The words about separate and successive supplies are in both. The earlier rule spoke of successive parts of the period. Under the new paragraph (2) there must be an agreement for successive payments and a tax invoice at or about the start of a period of at most one year. It must give the particulars specified in regulation 13 plus the due dates, amounts excluding tax, rate and sums of tax. The due date can therefore matter even if no money comes in. The press report says there was no tax invoice in *Rice*. We still need the Court of Appeal report to establish each judge’s reasoning, the dates and the text relied upon.

Start with the archived Atom response to the exact title query in the manifest. All 65 entries were on one page. Of those, 31 instruments followed SI 1985/886. Match by year and number. The title of SI 1985/1650 differs between the index and [Schedule 2](https://www.legislation.gov.uk/uksi/1995/2518/schedules/made). Of the 62 revocations listed, 28 match these amending instruments. Three other titles deserve inspection.

| Absent from the list | What it changes |
| --- | --- |
| 1991/2312 | Forms 1, 4 and 5 and related revocations |
| 1992/1617 | Regulations 46 and 47 on reimportation and export |
| 1992/2868 | Regulation 65(1) on distress |

Read the three early printed instruments by sheet. For the remaining 28, [the check](vat.py) verifies the numbered provisions in 25 XML and three XHTML texts. Searching for the number 23 in the provisions produces one substitution, the ordinal of a provision **about 37B** in SI 1992/3102 and a reference to Articles 23 to 27 of a Community regulation. Check the cross-reference to regulation 13 separately.

* From 1 January 1993 [SI 1992/3102 regulation 9](https://www.legislation.gov.uk/uksi/1992/3102/made) gave regulation 13 four paragraphs. [SI 1993/764](https://www.legislation.gov.uk/uksi/1993/764/made) proposed to add another paragraph (4) after (3) on 1 April.
* [SI 1993/856](https://www.legislation.gov.uk/uksi/1993/856/made/data.xht) revoked that instrument on 31 March and added (5) after (4) on 1 April. The text after the number agrees, allowing for whitespace. The new requirement concerns a customer accounting for tax on a supplier’s behalf. There is no evidence that it affected the bill in *Rice*. Both instruments appear in the 1995 list. Presence there cannot show that an amendment ever took effect.

The 1995 consolidation commenced on 20 October. Regulation 3 includes a saving for anything begun. In the table of derivations the blank middle cell at regulation 90 continues the reference to the General Regulations. The last column gives 23. The table says it is outside the Regulations. Nothing in the search excludes changes under another title or an indirect change. The [failed requests](vat/attempts.json) record the unavailable formats and retries separately.

## Replay

Run from the project root.

```sh
d=research/judgments/whole/earlier/checks
python3 -BS "$d/verify.py"
python3 -BS -m unittest discover -s "$d"
```

The public replay checks the receipt formula using the digest of the saved return and the material in the issued kit. It checks coverage, comparison boundaries, provenance and consistency with the two earlier records. It does not reconstruct the private return. To check a different HTML capture of one transcription, or one paragraph from a report as plain UTF-8 text, use the following commands. Omit the paragraph number, speaker label and running header from the plain text.

```sh
python3 -BS "$d/collate.py" oak-15 /path/to/copy.html
python3 -BS "$d/collate.py" ash-1 /path/to/paragraph-15.txt --block 15
```

A different digest calls for comparison with the text. A match only establishes the same tokens over the recorded range. The optional full replay takes separately held files. Each option below can be used independently except that `--pages` needs `--copies`. Use the 86 observed response bodies and indexed extracts with their source keys as filenames, without extensions. Add the four VAT PDFs using the names in the `copy` fields of the VAT manifest. The public check uses the other 33 VAT files directly. These four PDFs, the 86 observations and the private response are not distributed. The page comparison used pypdf 6.16.1, with 219 selected paragraph starts. The issued archive digest refers to the original zip. The receipt depends on the member contents, assignment and exact response bytes.

```sh
python3 -B "$d/verify.py" --copies /path/to/copies --pages \
  --reading /outside/this/tree/reading.json --pack /path/to/earlier-questions.zip
```

Use `--write` only to assemble the public file from the reviewed inputs. Record future captures separately so that a changed website or edition cannot silently replace this comparison.
