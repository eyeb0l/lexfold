# Can you recover the reference from the address?

The [notes on section 114(2) of the Income Tax (Earnings and Pensions) Act 2003](../../../../data/raw/ukpga-2003-1.xml.gz) give four references to paragraph 19 of Schedule 2 to the Finance Act 2017. Look at the final letter of each link.

| Words described in the note | Printed paragraph | End of supplied address |
| --- | --- | --- |
| Section 114(2)(a) | 19(a) | `/19/a` |
| Section 114(2)(b) | 19(b) | `/19/c` |
| Section 114(2)(c) | 19(c) | `/19/b` |
| Section 114(2)(d) | 19(d) | `/19/d` |

Counting the addresses gives four. Checking that all four letters are present works too. **Keeping each link beside its label reveals the exchange.** We found it while testing a different prediction.

## What we expected

In the [page study](../display/README.md), six of 25 selected paragraphs in Schedule 4A to the Immigration Act 1971 carried twelve different references to Schedule 7 to the Nationality and Borders Act 2022. They all gave the address for paragraph 11(a). We checked these first, then [wrote down the test](protocol.md) before counting the remaining notes.

Could we find even one other instrument in which two separate amendment notes gave **different paragraph references at the same address**? We required a complete reference, an address just as specific, and at least one printed reference agreeing with the address. We used the whole XML files for **1 January 2025**. An instrument carrying the notes is called a host here. The target is the Act named in a link.

## What the whole Immigration Act adds

The [Act](../../../../data/raw/ukpga-1971-77.xml.gz) contains 594 textual amendment notes, marked F. The notes on Schedule 4A paragraph 4 add references to 12(a) and 12(b). That makes **14 different references at 11(a)** across seven paragraphs. Another six print 10(2), (3), (4), (5), (6) or (10) of Schedule 6 to the same 2022 Act. All give the address for 10(3).

Of 182 eligible paragraph references, 18 differed from their addresses. All 18 fall in those two groups. Nine more addresses recur with an agreeing reference. For example, notes on Schedule 5 paragraph 8 print `Sch. 6 para.37` and `Sch. 6 para37`. The punctuation differs. The reference is the same.

## The other 60 instruments

We examined 37,954 F notes. Forty-five hosts had at least one eligible paragraph reference and 42 had two or more notes containing one. In 32 hosts at least two notes shared an address. We count a shared address once within each host.

**Of 390 shared addresses, 386 repeated a single agreeing reference. Four carried different references, in three Acts.** Each of those four had two different labels. None approached the 14 in the opening example.

| Host and subject of notes | Act cited and Schedule | Printed paragraphs | Address ends in |
| --- | --- | --- | --- |
| [Financial Services and Markets Act 2000](../../../../data/raw/ukpga-2000-8.xml.gz), s 391 | Financial Services Act 2012, Sch 9 | 30(2) once, 30(3) three times | `/30/2` |
| [Income Tax (Earnings and Pensions) Act 2003](../../../../data/raw/ukpga-2003-1.xml.gz), s 554C | Finance Act 2017, Sch 6 | 3(2), 3(3) | `/3/2` |
| [Income Tax Act 2007](../../../../data/raw/ukpga-2007-3.xml.gz), s 297A | Finance (No. 2) Act 2015, Sch 6 | 12(a) twice, 12(b) once | `/12/a` |
| Same Act, ss 178A and 209 | Finance Act 2012, Sch 7 | 9, 17 | `/paragraph/9` |

We could read one of the four amending Acts in the archive. In the [Financial Services Act 2012](../../../../data/raw/ukpga-2012-21.xml.gz), Schedule 9 paragraph 30(2) addresses subsection (1) of section 391. Paragraph 30(3) has its own identifier. It names (1A), (2) and (3), exactly the three subsections whose notes print 30(3) and supply the address for 30(2). This further check uses a separate document from the same publisher.

Across **9,004** paragraph references in 8,999 notes, nine labels differed from the address. Six were in the table. Three more had an address to themselves. Two are the exchange above. The note on section 834(5) of the Income Tax Act 2007 prints paragraph 17(1) of Schedule 8 to the Finance (No. 2) Act 2017 at the address for 17(5).

The comparison for sections gave **no** different labels among 75 shared addresses. One of 993 references differed from its address. The note on section 142(3) of the 2003 Act prints section 24(14) of the Finance Act 2014 at the address for 24(12). In all 28 disagreements across both samples and both kinds of reference the XML field `SectionRef` repeats the address components.

Dropping the requirement for one agreeing label adds no cases. Including references without the operative mark gives four cases among 540 shared paragraph addresses in the other 60 hosts. Excluding the Nationality and Borders Act 2022 leaves all four in place.

## How much did the pages show?

On 13 December 2026 the [display study](../display/results.json) collected or reused 842 individual pages requested for 1 January 2025. Of these, 551 carried F notes. **607 appearances represent 100 distinct notes.** We joined 582 appearances by exact identifier. For 25 on the two territorial pages of the Environmental Protection Act 1990 a further check removed a suffix of the form `E+Wv00103` and required the entire note text to match after spacing was collapsed.

All 4,970 citation links in the first group and 155 in the second matched in order, label and address. The comparison keeps every occurrence, reads inline formatting as part of one anchor and allows a relative link in place of an absolute one. The pages include twelve of the 14 Schedule 7 references and four of the six Schedule 6 references. They include **none of the four new cases**. The results for those cases come from the XML alone.

## What the test counts

* Read all `CitationSubRef` elements inside F notes, 2,362 in the Immigration Act and 136,288 in the other files. Use the unique note ID within a host. Require a single matching `CitationRef` in that note with consistent UK Public General Act metadata. For the main test require `Operative="true"`, an editorial flag.
* Read a whole singular `Sch. 7 para. 11(a)` or `s. 87(1)` label, allowing spacing and stops to vary. Accept numbers 1 to 999 with up to two capital letters and at most one parenthesised component. That component may also be one or two lower-case letters or three or four lower-case Roman numeral characters from `ivx`. Keep case in identifiers. Exclude range markup, incomplete labels, continuations and evidence of a range across tags. Where a complete label precedes a separate link printed as a bare number, only the complete label qualifies. A date beside a label stays outside it.
* Require the supplied identifier to specify the same Act, kind and depth. A general paragraph address shared by several more precise labels cannot pass. Compare each component. The short subject extracted for some examples is a locator only. A range in the words being amended remains one subject. The [report](results.json) gives the first reason for each exclusion by host and the totals retained under each rule.
* These restrictions favour a comparison we can check and leave many citations unexamined. The 61 instruments were deliberately selected for other work. Neither the sample nor the 842 pages supports a statute-wide estimate. We compared supplied links without following redirects. The evidence cannot settle legal effect, what a reader saw or where a browser would land.

## Offline replay

Use Python 3.11 or newer from this directory. The [verifier](verify_notes.py) checks the source digests against the two earlier reports and compares its result byte for byte. The [tests](test_notes.py) include altered targets, incomplete inputs and an exchange of the amending instructions.

```sh
python3 -BS verify_notes.py
python3 -BS -m unittest discover -s . -p test_notes.py
python3 -BS verify_notes.py --inspect ukpga/2003/1
```

Inspection prints each eligible XML reference as a JSON line, including references without the operative mark. Positions start at one within each note. In [results.json](results.json), `other_hosts` gives the separate test and `instruments` includes the opening Act. Each example records the original link, printed label, note identifier and any matched display pages. The section 114 sequence, the comparison with the amending text and the check of territorial suffixes are additional investigations.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
