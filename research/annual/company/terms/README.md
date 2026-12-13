# Do the receiving sections say what the amendment instructs?

[Reading](essay.md) · [Study questions](../protocol.md) · [Initial construction](../construction/README.md) · [Results](results.json) · [Certificate dates](../timing/README.md)

The first observation concerned the destination of links. The [range comparison](../ranges/methods.md) addresses that question. This one starts with the words of section 27 of the Finance Act 2025 and ignores all links when applying them.

## A reconstruction, in both directions

* Take the [insertion and three published editions](../evidence/manifest.json) of Part 14A of the Corporation Tax Act 2009. Read the 74 sections inside the amending quotation as provisions in their own right. Index the next 75, 76 and 76 separately, including the low-budget test added after the first insertion. The 301 observations are repeat appearances of sections. Check that each section occurs once in one chapter and that each text run occurs once under those sections.
* Rebuild both sections in full from the 19 March 2025 text. Read section 27(2) and (7) to set the destinations and bounds. Take the new words directly from (3)–(6) and (8)–(11). Keep the old letters and punctuation only where instructed, including the tail after the first “that period” in subsection (6). Check that the earlier conditions agree with the original insertion and the reconstructed result with the two later editions, down to the punctuation of each numbered text. The code includes provision numbers in parentheses, collapses whitespace and joins runs with spaces. Headings, amendment marks, font and links do not enter this comparison.
* Run (1) and (12) separately against the cited subsections, including the awkward wording in the low-budget test. For (13) compare all nine subsections of the other Act, retaining a dotted placeholder as evidence of omission. The [application and transitional rules](../timing/README.md) in (14) and (15) qualify the result. They never become extra permanent subsections of Part 14A.
* Check against [the Bill as brought from the Commons](../parliament/manifest.json). The 15 subsections align after two explicit adjustments. In (1) the Act XML represents the opening quotation for a block by markup. In (13) the Bill spaces the abbreviation for the Finance (No. 2) Act 2024 differently. The Bill also contains reference attributes, including the same eight addresses for the two groups, a reference to section 80 and one for (9) pointing at (1). The last is marked `ignore`. These are attributes in the extract. They do not demonstrate which words a reader could click in a particular display.
* Independently compare the [Act in print](https://www.legislation.gov.uk/ukpga/2025/8/pdfs/ukpga_20250008_en.pdf#page=27) with the XML, including the application provisions. Read printed pages 19–21 with two PDF readers, remove running titles, compare 885 runs of Latin letters or digits and selected punctuation marks. The tokeniser retains brackets, stops, commas, colons, semicolons, apostrophes, percentages and dashes. It leaves out quotation marks. The correction slips dated December 2025 and November 2026 identify other parts of the Act. This comparison cannot rule out later correction, judicial construction, or a separate statutory modification.

## Surrounding language

Count four expressions within each body text run, case-insensitively, including a possessive occurrence. Check for overlooked singular and plural forms. Cross-check against a second scan over the whole Part, separating all inline elements with spaces and accounting for six additional heading occurrences. Changes in the other sections are run comparisons only. Differences of segmentation matter to that diagnostic. It does not identify the amendment responsible.

The next comparison is exploratory. We chose the corresponding sections on certification and the sections on accounting periods after seeing their language. In sections 1179DK–DM and 1179DY replace the section numbers, film or television expressions, and names of companies and activities using the single dictionary in `applications.mapping`. Always take the longest applicable expression. Keep the other words and punctuation. Compare with sections 1179FD–FF and 1179FQ. Of 18 pairs, five are already identical, 12 more agree after substitution and one differs at the end of the sentence. All four editions give these results. Selecting neighbouring provisions on their subject and resemblance makes this a description of this text alone. A common drafting source and an intention to align the legal effects are separate hypotheses.

The two application sentences are checked against the July 2023 draft (file pages 22 and 32), the Lords Bill and the enacted print (94 and 105 in both). The programme wording for a game is present throughout. The draft note identifies a game certificate. The [Commons print at file page 103](https://publications.parliament.uk/pa/bills/cbill/58-04/0014/230014.pdf#page=103) was visible through a search extract only and is outside the replay. See the [history records](../switch/history.json) for publication identity and the [interpretive sources](../construction/sources.md) for the different roles of the Act, manual, explanatory notes and ministerial statements.

## Reproduce

From the repository root

```sh
python3 -B -S research/annual/company/terms/compare.py
python3 -B -S -m unittest discover -s research/annual/company/terms
python3 -B research/annual/company/terms/compare.py --pdf
```

The first pass replays the XML, the Bill extract, the local index and guidance witnesses. It checks PDF digests or retained receipt digests and recorded projections. The third command reads the local PDFs again with pypdf and PDFium. Supply `--originals DIRECTORY` to read the external draft, explanatory note and Lords print again too, using the filenames and hashes in the history records. Only `--originals DIRECTORY --record` writes the results.

The tests alter each of the 15 instructions or qualifications, the general rule, a receiving clause, a later edition, the headings and structural boundaries, including two tempting silent repairs. The [field and procedure study](../procedure/essay.md) addresses transmission and timeliness. No tax return has been submitted for any example.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Parliamentary material under the [Open Parliament Licence](https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/).
