# The same section of which Act?

The [article](essay.md) follows four cases in which the same title and section number appear with different years. The [protocol](protocol.md) records which examples prompted the searches. The [results](results.json) contain the counts, the competing references and the bilingual comparisons. The study is exploratory. It cannot estimate the prevalence of mistaken citations.

## Replay

Run from the repository root with Python 3.10 or later. Both commands use only the standard library and the archived files.

```sh
python3 -B -S research/annual/titles/verify.py
python3 -B -S -m unittest discover -s research/annual/titles -p 'test_*.py'
```

The [replay](verify.py) recomputes the report and compares its complete serialisation with the saved file. The `--save` option replaces that file. The [tests](test_titles.py) work on copies in a temporary directory. Each changed passage starts from a fresh parse. The tests leave the records in the repository untouched.

The [register reader](../register.py) checks the [seven annual feeds](../registers/manifest.json), including counts, chapter numbers, year and series. Four feeds define the 2025 frame of 36 UK Public General Acts, 15 Scottish Acts, six Northern Ireland Acts and five Senedd Acts. We use the 62 English texts and compare each of the five Welsh texts with its English partner. The extra Scottish text from 2010 in the [shared collection](../evidence/manifest.json) stays outside the frame.

The replay checks requested URLs, file names, recorded HTTP status, SHA-256 of decompressed captures and each XML root’s `DocumentURI`. The [annual audit](../audit.py) also checks the shared manifest digests, Dublin Core identifiers, titles and Senedd language fields. These are the as-enacted editions observed on 13 December 2026. A later correction can appear in such an edition.

## Reading a pin

For example, `["ukpga/2025/31", "section-46", 811, true]` identifies the 811th `Text` element across the body and schedules of chapter 31. It occurs in section 46 inside a quoted block. The ordinal runs from one within the document. A pin can recur when a single element contains several references.

The reader takes text from the CLML `Primary` body and schedules in document order, joins inline content, applies Unicode NFKC normalisation and collapses whitespace. It never joins separate `Text` elements. Titles and table cells composed solely of other elements supply no words. The unit is the enclosing numbered `P1` with a document address, or the schedule where appropriate. A quoted provision keeps its host’s address. Dropping `BlockAmendment` and `BlockExtract` leaves inline substitutions in scope.

## What the comparisons distinguish

- **Occurrences and names.** Search for *Act* followed by a year from 1000 to 2099, allowing *(Northern Ireland)* between them. Work backwards within the element using the capitalised words, connectors, exclusions and parentheses in `PREFIX`. We recovered a candidate at every one of 3,758 endings. In chapter 1, section 2, the fourth element gives *Lords Spiritual (Women) Act 2015 (Extension) Act 2025*. Both years terminate candidates in that one title. There are 597 distinct names and 686 name and year combinations.
- **Sections.** Keep the leading number and uppercase suffix in an immediately preceding *section … of* or *section … of the*, accepting an initial capital. Drop parenthesised subdivisions. Two of the six 2004 Housing references say section 1(4). They share a group with references to section 1. A group can span Acts. The separate within-Act count asks whether both years occur in one source.
- **Registers.** Compare complete names including the year against the titles in the available feeds. The extra feeds cover UK Public General Acts of 1995 and 2010 and Scottish Acts of 2010. The check for each Act’s own title separately requires its registered English title to occur in that Act. Neither comparison determines the law a writer intended.
- **One character.** Within each year compare every unordered pair of distinct names once. A single letter, space or punctuation mark can be inserted, removed or substituted. Keep case. The tests independently calculate edit distance and compare all the qualifying names and their pins. The wider section search separately admits names lacking the usual *Act* ending. It includes abbreviations and other kinds of legislation.
- **Two languages.** Pair numbered units by identifier. Compare sets of years in their text, regardless of order and repetition, and separately compare the first child tag in each paragraph body. Keep unnumbered material separate. Pair amendment blocks by position only within a unit with equal block counts. Of 172 pairs, ten contain English title candidates on both sides, 26 on the English side alone and 136 on neither. Only the ten enter the ordered title comparison. Equal sequences cannot establish that two translations agree.

## What can fail

The tests recount endings independently by element and revisit the words and enclosing blocks for all 19 occurrences in the four section groups. These occupy 17 elements because each of the two Education substitutions contains both years. Changing only *210A* to *210B* removes a section match but leaves a title absent from the registers. Restoring *Act* in *Education 1996* moves a passage between screens. Other tests switch the order of two names without changing their years, remove a partner, introduce a duplicate address and redirect a Finance Act link to an existing provision.

The two [correction slips](slips/manifest.json) are retained as supplied. The XML metadata give different sizes from the captured PDFs. The replay checks the listed URI and the PDF digest and records both sizes and the XML wording at each correction in both languages. The PDF readings, comparison with the original printed Acts and legal interpretations are manual. The tests can detect a changed file or pin. They cannot settle the meaning of a disputed reference.
