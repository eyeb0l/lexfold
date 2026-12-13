# Citations between hearing and judgment

Read the [short study](essay.md), [plan](protocol.md), [timing results](results.json), [HTML readings](uses.tsv), [PDF readings](paper/reviews.tsv) and [hearing record](hearings/README.md). The question concerns the public dates of judgments named by number in the published reasons. In the frozen [verification output](results.json), ‘close of argument’ is a slot on the last recorded hearing day. The hearing record cannot establish when the parties finished making written submissions. It does not identify the documents actually available to a judge or establish a rule of precedent.

## The file on 2 July

[The Court, paragraphs 19, 102 and 143](https://supremecourt.uk/cases/judgments/uksc-2023-0075) provides a particularly useful check. The judgment on pay deductions cites *Tesco* twice and *Nexus* once. Neither judgment had been delivered on the last hearing day. Look for [2024] UKSC 41 as source, [2024] UKSC 28 and [2024] UKSC 37 as targets. The other case from the period, [2024] UKSC 2, was delivered in January. A time filter applied to the four occurrences produces one result by 2 July, three by 12 September and four by 13 November. Applied to the pairs it produces one, two and three respectively.

## Reconstruct the register

From the repository root use Python 3.11 or later. No download or compilation occurs in these commands.

```sh
python3 -B -S research/judgments/chronology/verify.py
python3 -B -S -m unittest discover -s research/judgments/chronology
python3 -B -S -m unittest discover -s research/judgments/chronology/hearings
python3 -B -S -m unittest discover -s research/judgments/chronology/paper
```

The parent study fixes the list and identifies the editions. The offline checks replay the [recorded HTML sites](html.json) and [PDF register](paper/README.md), including the ordered citation tokens outside this period. A negative page is represented by an empty list. Verifying that no marker was missed there requires the working copies. The publication deliberately omits full opinions and raw PDFs. With the original files named by the parent receipts one can repeat extraction locally.

```sh
python3 -B -S research/judgments/chronology/html_check.py --originals /path/to/court/observed
python3 -B research/judgments/chronology/hearings/check.py --originals /path/to/court
python3 -B research/judgments/chronology/paper/verify_pdf.py --originals /path/to/court/editions
```

The HTML pass checks every one of the 161 addresses in the study. The entry key in html.json is the hash of the normalised text in [the parent register](../readings.json). There are 133 different texts for 130 citations. Identical texts have identical lists of anchor destinations in the judgment body. Where versions of the same judgment differed we also checked the sequence of citations, the locations by paragraph and the authors. The block numbers in results.json use the first address for each judgment. Offsets are zero-based in the normalised space-joined text. Blocks and PDF pages start at one.

The wider search spans block breaks. After normalisation, all 620 complete HTML forms on one copy per judgment had ordinary spaces. There were no matches split across HTML blocks. A line consisting only of the current citation in one of the first three blocks, ahead of any numbered paragraph, is a title. All 53 such titles were self-references. The other 567 locations, including ten entries in the two orderings of an annex, have the same targets in the same order as the paper copies. This agreement does not exclude an error repeated in both formats.

Apart from these forms, the more permissive spelling search in HTML found six references in Scottish report citations, two docket numbers, one numberless citation and the letters at the start of “UK scope”. The PDFs include further docket numbers in preliminary material. The [paper analysis](paper/README.md) records these, a citation across a page break, and spacing differences between extraction engines. No report number, docket identifier or guess from a neighbouring name was promoted to a neutral citation.

## A separate observation about links

An exploratory check counted actual HTML anchors with destinations in the judgment bodies. Only five of the 130 had any. Of 206 anchors, 194 pointed to legislation.gov.uk and twelve to Find Case Law. The twelve occurred in [*Abbey Healthcare*](https://supremecourt.uk/cases/judgments/uksc-2022-0124). Seven anchors at paragraphs 2, 24, 26, 28, 29 (twice) and 71 labelled other law reports but supplied the path of the containing decision, /uksc/2024/23, with an empty fragment. For example, paragraph 29 has one link to /uksc/2020/25 followed by two report citations pointing to /uksc/2024/23. The only anchor leading to a different UKSC judgment led outside the date range. The text search and identity check, independent of hyperlinks, supplied every one of the 92 pairs.

The observation concerns the HTML the Court served to the study. We did not test a live JavaScript handler, inspect Find Case Law pages, or identify which system assigned the destinations.

## Locations and readings

The PDF and HTML processes used different extractors and shared a case list. The HTML reader knew the PDF counts before writing the HTML search. Notes about the *Nexus*, *Tesco*, *Brown*, *Stevens*, *Jwanczuk* and *El-Khouri* passages were exchanged before both sheets were final. These were separate AI readings with communication, not a blind comparison or professional adjudication. The locations and names of the opinions match throughout. Distinctive name fragments were also checked at both ends in the PDFs. Names in reverse order, abbreviated titles and a spelling variant are recorded in the PDF sheet.

The answer to “what is the passage doing?” is less tidy. We mapped the first reader’s *point*, *example*, *context*, *submission*, *update* and *limit* to the second reader’s *rule*, *example*, *background*, *submission*, *history* and *distinction*. That mapping was made after reading. In 12 places the descriptions differ. In eight a point in the first sheet is an example in the second, in three it is background, and in one the first calls it background and the second an example. The sensitivity analysis can retain only the 69 occurrences labelled as a legal point by both readers. Even there 23 out of 67 pairs fall after argument. These labels do not determine the main count.

The three time comparisons in the study use the dates as printed. See [the six alternative intervals](hearings/README.md). We tested every combination, 2 × 2 × 3 × 2 × 2, including the alternative endpoints for decisions that supply no pairs. The 48 combinations therefore do not represent 48 independent challenges. No cited judgment was among the three where the targeted review found an earlier announcement. The one citing judgment with such an announcement, [2026] UKSC 32, concerned a reference to a case delivered more than a year earlier. We do not substitute a date of decision for the issue of reasons.

## What the machine checked

```sh
python3 -B -S research/judgments/chronology/verify.py --lean /path/to/lean-4.36.0/bin/lean
```

Use the full [toolchain described for the first two proofs](../../formal/README.md). The run regenerates the exact table in [Decisions.lean](Decisions.lean) from the covers, dates and paired readings, translates ISO dates into offsets from 1 January 2023, and compares each of 92 lines of [Lean output](Trace.lean) with Python. Judgment keys in the Lean table are year × 100 plus citation number. This encoding is sufficient for this closed collection. Only the 77 judgments occurring at either end need entries in the table.

[Timeline.lean](Timeline.lean) permits an arbitrary slot within each day. A case was delivered by the hearing’s end in every such ordering precisely when the delivery day was earlier, and in some ordering precisely when it was no later. A pair of shared orderings realises the two extreme counts. A second argument shows that a chain of strictly earlier references stays within a library cut off by delivery. A third proves the threshold for a uniform number of days of lead. [Observed.lean](Observed.lean) applies the results to the stored entries. The statement about seven and nine days concerns a retrospective interval. It supplies no prediction of when a party must update a bundle.

The run checks [the ten statements](Statements.lean), rejects a weaker type, exercises seven altered definitions on counterexamples, exports the proofs and runs all six checking programs. Passing establishes consequences of the entered facts. The dates, legal descriptions, completeness and correspondence to the Court documents remain questions for the source audit. Only a fresh successful proof run may replace the verification record with the optional `--record` flag.
