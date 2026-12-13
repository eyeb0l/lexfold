# What an overruling leaves open

[Read the essay](essay.md) and [inspect the results](results.json). This is a case study in maintaining a rule after the authority it draws on changes. It concerns a devolution reference decided on 2 June 2026. Lexfold’s historical baseline is 1 January 2025. This study follows the later judgment through selected documents dated no later than **1 December 2026**, observed on 13 December 2026.

The analysis was prepared with AI assistance. It has no independent professional legal sign-off. It offers no assessment of anyone’s care, consent or entitlement to safeguards. The [Minister’s answer of 23 June 2026](https://aims.niassembly.gov.uk/questions/printquestionsummary.aspx?docid=488153) records a pre-hearing estimate for a narrower proposal. We have neither estimated actual effects nor surveyed all subsequent judgments.

The essay has a [separate follow-up](followup/README.md) dated 13 December. It checks what the published records disclose about a revised code and traces two amendments to the Adult Protection Bill. Its sources and comparison sit outside the passage experiment and leave its answer sheets unchanged.

## Reproduce the study

Run from the project root. The following checks use only the Python standard library, the local evidence and shared research code.

```sh
python3 research/liberty/verify.py
python3 research/liberty/test_liberty.py
```

The verifier rebuilds the selection experiment from the eight editorial records. It checks twelve archived legislative documents, the cross-court HTML and PDF screens, source receipts, proposition names, file digests and the published run. The 25 regression tests include a switched article number, an omitted commencement exception, a changed list order, a lost direct statement, an incorrect page, a missing theorem lock and two selections with the same count but different omissions.

To check the proofs afresh with [Lean 4.36.0](lean-toolchain) and its bundled checkers, supply an executable name or absolute path.

```sh
python3 research/liberty/verify.py --lean lean
```

[Liberty.lean](Liberty.lean) stands alone and imports only Init. [Locks.lean](Locks.lean) fixes the types of all twelve claims. [Compare.lean](Compare.lean) prints a matrix of admitted answers and the two express marks. The Python [verifier](verify.py) borrows the pinned compiler and export checks from [the first proof study](../formal/verify.py). It compiles with warnings treated as errors in a temporary directory, checks seven changes that must break specific proofs and two weaker propositions which must still prove but fail the original locks. It exports the twelve proofs and runs the six checkers named in the results. Their common input is the exported proof data. They do not check the interpretation of a judgment. The separate Python evaluation belongs to the same research exercise.

The command with `--lean` compares its findings against the published run. Adding `--record` deliberately replaces [results.json](results.json) after a successful full run. Review any changes to the editorial readings and underlying documents first.

## What is measured

The unit is a selected passage within [the reference](https://supremecourt.uk/cases/judgments/uksc-2025-0042). The passages and questions were chosen after reading the judgment. They test a particular failure of a compressed account. They provide no estimate of how often it occurs. They cover neither the whole argument nor everything a reader could infer from an actual search result.

[The original judgment](https://supremecourt.uk/uploads/uksc_2012_0068_judgment_33d6bbe6cb.pdf#page=24) resolved two joined appeals. The later court’s discussion of MIG, MEG and P is introduced as guidance at paragraph 202. Its discussion supplies the three questions here about how the 2026 approach would apply on the circumstances described. An answer cannot change the disposition of a 2014 appeal. The other three questions ask whether the earlier interpretation stays intact, whether the Minister has power in respect of the Article 5 question and whether the draft needs no further revision in light of the judgment. The last question is deliberately narrow.

| Record | Effect on a candidate answer sheet |
| --- | --- |
| [40–41](https://supremecourt.uk/uploads/uksc_2025_0042_judgment_4f54653cf4.pdf#page=16) | Exclude a sheet keeping the old interpretation intact and finding competence together. |
| [53(vii)–(viii)](https://supremecourt.uk/uploads/uksc_2025_0042_judgment_4f54653cf4.pdf#page=21) | Require a change and a finding of competence. Mark express overruling. |
| [203 and 204](https://supremecourt.uk/uploads/uksc_2025_0042_judgment_4f54653cf4.pdf#page=70) | Two records, each excluding a deprivation for the example under discussion. |
| [205](https://supremecourt.uk/uploads/uksc_2025_0042_judgment_4f54653cf4.pdf#page=71) | Mark express reservation. Leave both candidate answers for P available. |
| [207](https://supremecourt.uk/uploads/uksc_2025_0042_judgment_4f54653cf4.pdf#page=71) | Require a change. Mark express overruling. |
| [208](https://supremecourt.uk/uploads/uksc_2025_0042_judgment_4f54653cf4.pdf#page=71) | Require a finding of competence on the referred question. |
| [209](https://supremecourt.uk/uploads/uksc_2025_0042_judgment_4f54653cf4.pdf#page=71) | Exclude readiness without further revision. |

The conditional at 40–41 represents a necessary implication in the court’s reasoning, with the particular draft and scope held fixed. The model has no rule that a change automatically establishes competence, or that competence establishes readiness. In particular, counting both 53 and 207 as express statements does not turn the summary into a second independent authority.

[readings.py](readings.py) generates all 64 answer sheets, removes those inconsistent with each selection and asks which answers are fixed across the survivors. In the JSON a fixed answer is true or false. A null means both answers remain available. An express reservation needs its own mark. The two marks distinguish an express reservation from a gap in the file, and an express overruling from an inference that the old interpretation has changed. They do not encode the full reasons, determine the scope of the binding decision or choose between the remaining answers.

The primary comparison covers 256 selections against 64 sheets each. In the cross-check transcript, bit zero denotes the first field of each Lean structure. Each row gives a decimal selection number, the reservation and overruling marks in that order and a 64-character string of zeroes and ones for the sheets numbered 0 to 63. One means admitted. UTF-8 rows end with LF, with no header. The transcript digest in the results covers these rows. The Python calculation filters sets of candidate rows and Lean decides a logical predicate on each input pair.

The first comparison asks for exactly the same set of sheets as the complete file. Twenty-two selections pass. Eleven of those preserve the reservation. Of those eleven, one lacks both express overruling passages but retains the conditional and competence. Ten preserve both marks. Counting 53(vii) and (viii) separately gives 42 and 18 out of 512 respectively. This second calculation reuses the verified answer sets. The `splitSummary` theorem checks that both points together place precisely the constraints and marks of the corresponding conclusions on any file.

The window comparison starts with five whole-word hits, independently located in the court PDF and matched against [the cross-court study](../judgments/protocol.md). It includes a selected record only when all of its numbered paragraphs fall within the union of the windows. The PDF alternative uses just the four physical pages containing matches. The selected parts of 53 appear together on page 21. Page references throughout are one-based file pages, including the cover. The reader still needs surrounding text to see the role of a passage. Paragraph 202, for example, supplies the context for paragraphs 203 to 205.

## What the sources establish

The [statutory manifest](evidence/manifest.json) preserves complete compressed CLML responses obtained with [the common collector](../changes/collect.py). [source_audit.py](source_audit.py) checks each uncompressed digest and the returned document identifier before selecting provisions. It compares the definition of deprivation of liberty alone at section 306(1), including the printed quotation marks, qualification and final punctuation. It joins the XML text runs, normalises Unicode to NFC and collapses runs of whitespace before comparison. The result does not say every part of section 306 remained unchanged.

Section 307(1) and both versions’ Royal Assent metadata supply the date for the definition. For sections 288 and 289 the verifier matches the two specific rows of the revised 2019 commencement order to the replacement schedule in the amending order as made. Article 2(4) limits operation to the specified purpose. Article 3 excludes circumstances in which a deprivation may instead be authorised under Part 2 or 3 of the Mental Health (Northern Ireland) Order 1986. The two rows cover section 288(1)(a)–(c), (e), (i) and (2)–(8), and section 289(1), (2)(a)–(b), (3)–(4). The presence of other provisions in a published Act is no assurance they apply.

The [document receipts](evidence/documents.json) and [extraction record](evidence/passages.json) cover six PDFs and two Assembly HTML pages. Full copies of those documents are excluded. The offline check can test the recorded page numbers, quoted word forms, signatures and hash relationships. Reading the underlying pages or checking the extraction afresh requires the official documents.

To repeat that extraction with local files named as in the receipts, use the first command. The second optionally fetches the eight documents to a **new private directory** outside the checkout with HTTPS and a pause between requests. Both commands use [pypdfium2 5.7.1](https://pypi.org/project/pypdfium2/5.7.1/). A new installation via uv can require network access.

```sh
uv run --no-project --with pypdfium2==5.7.1 python research/liberty/documents.py /path/to/local-documents
uv run --no-project --with pypdfium2==5.7.1 python research/liberty/documents.py /path/to/new-directory --fetch
```

The script reports any change to the downloaded file digest and compares 50 selected PDF page digests and three bounded HTML extracts. Page digests cover PDFium text after removing standalone page labels of the form `Page 12`, normalising to NFC, removing the presentation control U+0002 and collapsing whitespace. The HTML parser excludes scripts, style elements and title elements. A second live extraction on 13 December 2026 matched all six PDF digests. For both Assembly pages, the returned HTML differed only in hidden form data. All extracted visible text matched. The oral evidence check anchors on each speaker’s evidence. The meeting date is taken from the [Assembly’s displayed report](https://aims.niassembly.gov.uk/officialreport/minutesofevidencereport.aspx?AgendaId=15479&eveID=8755). The written answer check keeps the estimate with the qualification that follows it.

The court word scan walks physical lines and takes the closest preceding numbered start in this document. Quoted numbered text can mislead that method. We checked all five paragraph assignments in context. To compare the codes, the program counts question marks at 2.6 and extracts the introductory sentence and four subparagraphs at 2.13 and 2.16 up to the next heading. The normalised digests differ before case folding. Once capitalisation is ignored, they match over the whole passage and separately over each of the four items. That result says nothing about legal effect on its own.

For a new set of official XML observations run `python3 research/liberty/statutes.py /path/to/new-directory`. This uses an identifying request header and a pause of at least five seconds between statutory requests. It leaves the published evidence alone. Publisher corrections may change a historical response.

## Rights and attribution

Legislation and judgments contain public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) where applicable. UK Supreme Court judgments are Crown copyright. See [the Court’s terms](https://supremecourt.uk/about/terms-and-conditions). The [Northern Ireland Assembly](https://www.niassembly.gov.uk/), [Department of Health](https://www.health-ni.gov.uk/), [Law Commission](https://lawcom.gov.uk/project/3536-2/) and Law Centre (NI) materials are individually attributed in the records. Third-party rights, including the Law Centre’s submission, remain with their owners. No endorsement or permission to reproduce underlying third-party material is implied.
