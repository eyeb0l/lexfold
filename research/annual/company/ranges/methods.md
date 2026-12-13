# How the instructions were checked

[Findings](README.md) · [Worked examples](checks.md) · [Counts](results.json) · [Reader’s table](directions.tsv)

This is an exploratory extension of [the outward-link study](../../display/outward/methods.md) by an AI reader. The [plan](protocol.md) records the known Finance Act example and earlier tests. A [second note](inline.md) records the later decision to check substitutions inside sentences, after seeing the two links in section 134(3) of the Renters’ Rights Act. Results describe this frame. The readings were neither blinded to the earlier work nor independently adjudicated.

## Starting with the 181 openings

The earlier study found 181 introductory lines in numbered units with the English formula “subsections (a) to (b)” or its sub-paragraph counterpart. The [reading sheet](readings.tsv) records a judgement by edition and address for all 181. We treated an express assignment of later changes to an identified enactment or provision as a direction. Among 97 such assignments, 25 identify one section. Other lines may state when amendments take effect, repeal numbered units of another Act, limit a rule, refer to powers or describe consequences without identifying a single object of amendment.

| Accept the line if… | Assignments accepted | Other lines accepted | Assignments missed | Other lines rejected |
| --- | ---: | ---: | ---: | ---: |
| both endpoint links lead to the enclosing section or paragraph | 85 | 47 | 12 | 37 |
| all numbers occur together in order in the host | 97 | 73 | 0 | 11 |
| the complete run also follows the opening | 97 | 28 | 0 | 56 |

For the first row, unlinked numbers fail the test. In the other rows the numbers need no links. All three tests leave false positives. For instance a series may control the application of a rule without introducing amendments.

## The wider search

[Scan](scan.py) reads 67,898 CLML Text elements in the Primary elements of 73 texts of 68 enactments, including five parallel Welsh versions. It looks for a whole sentence assigning a change to named units with “is/are amended/modified” and “by”, “in accordance with” or “as set out in”. It tests a single number, “and” or “to” at different levels. The broad pattern admits letters for review. The accepted examples here use decimal bounds. A numbered part, paragraph or subsection must occur uniquely, in order, in the correct container. A missing number, an unexpected intervening label or a competing assignment causes review. For “and”, even when intermediate units exist, only the named positions count.

The screen finds 172 openings outside blocks in 21 texts. Of these, 104 say “to”, 50 say “and” and 18 name one unit. The subjects are 118 instruments, 12 Parts, ten Schedules, one paragraph, one regulation and 30 sections. There are 622 memberships and 604 distinct numbered units. The four overlaps are strictly nested. A wider direction encompasses a more specific opening and its changes in [Data (Use and Access) Act sections 126](https://www.legislation.gov.uk/ukpga/2025/18/section/126/enacted) and [127](https://www.legislation.gov.uk/ukpga/2025/18/section/127/enacted), [Planning and Infrastructure Act section 7](https://www.legislation.gov.uk/ukpga/2025/34/section/7/enacted) and [Employment Rights Act section 9](https://www.legislation.gov.uk/ukpga/2025/36/section/9/enacted).

Of 326 printed endpoints, 288 have the expected local link, six point to another section, 30 are plain and two link out to the receiving section. All endpoints agree for 149 of the 172 directions. Four of the six wrong local links had already been reported. The two additions use “and”.

The 30 section directions cover 127 numbered instructions in nine texts. The earlier test covered 109 instructions in 24 directions. Three drafting choices explain the difference.

* [Employment Rights Act, section 31(1)](https://www.legislation.gov.uk/ukpga/2025/36/pdfs/ukpga_20250036_en.pdf#page=73) leads with the Act’s name. It was among the 181 openings, but the narrow rule expected the word “Section” first.
* [Bus Services Act, section 27(1)](https://www.legislation.gov.uk/ukpga/2025/24/section/27/enacted), [Renters’ Rights Act, section 134(1) and (4)](https://www.legislation.gov.uk/ukpga/2025/26/section/134/enacted) and [Border Security, Asylum and Immigration Act, section 44(14)](https://www.legislation.gov.uk/ukpga/2025/31/section/44/enacted) use “and”.
* [Finance Act, Schedule 9 paragraph 5(2)](https://www.legislation.gov.uk/ukpga/2025/8/pdfs/ukpga_20250008_en.pdf#page=223) has an extra “to” before (3). We admitted that variant after seeing it. The [Lords Bill extract](../parliament/) has the same sequence and links to (3) and (8). The six units govern changes to section 809L. All eight outward references in them have that destination.

[Addressees](addressees.py) checks titles or definitions against the words. Nineteen of 30 openings contain the full title. Others require the surrounding provision, a definition or the [abbreviations table](https://www.legislation.gov.uk/ukpga/2025/8/section/86/enacted). Mapping names to statute identifiers is an editorial input. Removing every attribute from the reference elements leaves the same assignments. A separate test clears every Text element in the 127 numbered instructions. The openings alone still assign each one to the same section.

## Where the screen stops

[Controls](stress.py) test other ways of introducing changes. They are outside the 172.

* Of 25 lines matching a numbered unit followed by *amend* or *modify* in the active voice, seven direct ten later subsections in the [Health and Social Care (Wales) Act](https://www.legislation.gov.uk/asc/2025/1/enacted#section-14). Section 23(2) instead describes what a separate section does. [Finance Act, Schedule 4 paragraph 1](https://www.legislation.gov.uk/ukpga/2025/8/schedule/4/paragraph/1/enacted) splits its list across two limbs.
* An independent number-pair search accepts more connectors, including “or”, commas and dashes. It found 164 lines also containing the amendment verbs. Nine fell outside the sentence rule. Among them [Schedule 2 paragraph 21(h) of the Visitor Accommodation (Register and Levy) Etc. (Wales) Act](https://www.legislation.gov.uk/asc/2025/5/schedule/2/paragraph/21/enacted) points in parentheses to paragraphs 38–41, which change a heading and sections 118–120. This is useful evidence of scope even though it is no standalone opening.
* There are 1,028 unquoted lines with the verbs and “as follows”. A narrower check for a numbered section at the start of a second-level opening gives 240. One host has two. In [Regulation of Legal Services (Scotland) Act, section 36](https://www.legislation.gov.uk/asp/2025/8/pdfs/asp_20250008_en.pdf#page=44), (2) opens section 40 and (4) opens section 42. Read the repeal in (7) with that second opening.
* The only matching direction inside a block has no siblings (3)–(5) there. [Renters’ Rights Act, Schedule 2 paragraph 58](https://www.legislation.gov.uk/ukpga/2025/26/schedule/2/paragraph/58/enacted) supplies a new opening for [Homelessness Act 2002, section 7](https://www.legislation.gov.uk/ukpga/2002/7/section/7/2026-12-01). Those siblings are in the receiving section. The XML retains the old (1) and marks the new (1) for England. [SI 2026/421, regulation 2(c)](https://www.legislation.gov.uk/uksi/2026/421/pdfs/uksi_20260421_en.pdf#page=1) specifies 1 May 2026 for purposes concerning assured tenancies other than social housing assured tenancies.

These are sensitivity tests. The patterns do not cover all English drafting, analyse Welsh grammar or recover every introduction crossing an XML boundary.

## Addresses and quotations

For all 127 numbered instructions, [the comparison](destinations.py) records the opening and all 125 outward and 85 internal marks. Of 121 first subsection numbers, 53 link out, 67 are plain and one links internally. Six other changes concern headings. A second [XML event pass](crosscheck.py) checks the selected openings, recorded members and link positions independently of the tree traversal. The 172 openings and 604 distinct members give 772 distinct addresses, since four openings are themselves members. In the whole-Act HTML, 759 ids occur once and 13 occur twice on nested spans around the same number.

Short labels are bare parenthesised identifiers or such identifiers introduced by subsection, paragraph or sub-paragraph. Compare both the enactment and section in the official URL. The short label alone would pick up four references in the [new words for sections 212A and 237](https://www.legislation.gov.uk/ukpga/2025/26/section/134/enacted). Their “(1)” belongs to section 83 or 84 of the Enterprise and Regulatory Reform Act 2013. Neither belongs to the Housing Act.

Only two internal links appear in amending words outside quotations. The link in [section 21(8) of the Border Security, Asylum and Immigration Act](https://www.legislation.gov.uk/ukpga/2025/31/pdfs/ukpga_20250031_en.pdf#page=22) refers back to (7), which inserted the (6) named there. In [section 134(3)](checks.md), the opposite reading is supported. A further control is [Finance Act section 27(13)](https://www.legislation.gov.uk/ukpga/2025/8/section/27/13/enacted). Its reference to subsection (8) belongs to the expressly named section 15 of another Act. The games range ended at (11).

The [inline extension](inline.py) took all 831 internal links inside InlineAmendment. Eleven were inside blocks themselves. Of the other 820, 771 led into a block. For 819 we could read an explicit target number. One list item had only implicit numbering. We searched within the host section or paragraph for the same XML level and number in another block, including provisions without ids. This gave 76 links, 21 of which went outside the host. The [reading sheet](inline-readings.tsv) favours the recorded destination in 69 cases and an alternative in seven. Six of those seven are new. The seventh had been flagged previously. No conclusion follows for the unscreened links. The nine new warnings comprise those six, the two endpoints and the first subsection link above.

## Replay

From this directory with Python 3.11 or later, the first two commands use the standard library and saved evidence only.

```sh
python3 -B -S verify.py
python3 -B -S -m unittest -v test_ranges.py
python3 -B -S verify.py --lean /path/to/lean
python3 -B verify.py --pdf
```

The [full register](register.json.gz) has one record for each earlier opening, direction, section group, inline mark and control. The [table](directions.tsv) uses one row per direction. Its endpoint status gives the result for each printed number in order. “Yes” and “no” test local destinations, “plain” and “outward” report the other forms. Indices are one-based within each edition and link sequence.

The Lean run needs [the pinned release](../../../formal/lean-toolchain), its exporter and six bundled checkers. It checks eight [statement types](Statements.lean), all 172 membership traces and 87 link comparisons. Changing *and* to *to* in section 62 breaks the proof. Adding a premise to the uniqueness claim breaks its type check. The basic Python run checks the saved source and result hashes without invoking Lean.

The PDF option uses pypdf and pypdfium2 on 20 file pages across eight Acts. Add `--originals PATH` for the two complete Bill XML files and three Bill PDFs listed in [the parliamentary receipts](../../safeguards/parliament.json.gz). Without them the replay checks the two extracts and their original receipts. Only a run with both `--lean` and `--pdf` can use `--record` to replace results.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) and Parliamentary information licensed under the [Open Parliament Licence v3.0](https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/).
