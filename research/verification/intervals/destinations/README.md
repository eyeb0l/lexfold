# Two destinations for every change

Read the [article](essay.md), inspect the [35 notes and further controls](results.json), or start from the [response chains](evidence/manifest.json). The requests took place on 13 December 2026. Each chain starts from a printed note on a page requested for 1 January 2025. Following a link from such a page can leave that edition.

## Selection

The [first comparison](../notes/README.md) examined amendment notes in 61 whole instruments. We selected all ten groups in which a printed reference differed from the address in at least one note. A group consists of occurrences of a single address within a single instrument. We included all 35 references in those groups, including seven which agree. This is a deliberate hunt for problems. The results cannot estimate the risk for a randomly selected note.

Seven of 17 host pages were already in the [display archive](../display/evidence/manifest.json). We requested the ten others and ten pages from the amending Acts as enacted. For each note we checked its own identifier, printed subject, printed reference, supplied link and local F number. F numbers belong to the page displayed and can change in other views.

We requested each of the ten supplied identifiers once using HTTPS on the publisher’s own domain, accepting only same-site redirects. A link is a relative path in the displayed note. Submitting the same path from a dated HTML page drops the date. We record every response status and time, the effective address, any fragment and a SHA-256 digest of the decompressed content for each successful response. Status 404 has a receipt without a saved page. A fragment is local to a page. An HTTP 200 cannot establish its presence. We checked for one element with that identifier and read the enclosing legislative text. Where a complete paragraph had its own address with no fragment, we checked the numbering on the page.

## Results of the first test

The first 20 entries in the manifest are the ten additional dated pages and ten enacted pages. Entries 21 to 30 are the ten requested identifiers. Eight chains ended in pages with the specified fragment, one reached a complete paragraph without a fragment and one ended in a 404.

| Outcome | Notes | What we found |
| --- | ---: | --- |
| Same | 7 | The request led to the numbered instruction named in the note. |
| Other | 26 | It led to a different numbered instruction, sometimes with remarkably similar wording. |
| Lead | 1 | Section 24(12) of the Finance Act 2014 introduces the changes to section 142, expressly pointing on to (13) and (14). The specific change in the note is in (14). |
| Missing | 1 | The address ended in 17(5). The page as enacted has 17(1) and (2). The (5) occurs in the words inserted into the other Act. |

The [verifier](verify_destinations.py) resolves the printed reference within the enacted Act independently of its link, then compares the opening words at the returned number with the same numbered instruction as enacted. It compares text within the relevant numbered paragraphs, allowing for the later territorial marker and spacing around curly quotation marks. An opening can introduce a longer block, including inserted words. Read the whole provision before drawing conclusions. In some enacted pages the same identifier occurs on a span and a nested span belonging to one paragraph. For those we give the page itself. They are distinct from final addresses with a fragment, for which we require a unique target.

Numbers alone cannot show that the printed reference concerns the right subject. Our reading of the instructions gives the following checks.

* Paragraph 10 of Schedule 6 to the Nationality and Borders Act 2022 addresses the provisions numbered 1, 2, 3, 4, 12 and 23 in the six selected clauses. Schedule 7 paragraphs 11–16 and 18 address provisions 1, 4, 6, 12, 17, 23 and 28 respectively. The two instructions in 11 concern different omissions in the same provision.
* The Financial Services Act 2012 changes subsection (1) of section 391 in paragraph 30(2) of Schedule 9. The next instruction covers (1A), (2) and (3). There are three matching notes for that one instruction.
* Paragraph 19 of Schedule 2 to the Finance Act 2017 applies the same substitution in successive paragraphs. Paragraph 3 of Schedule 6 distinguishes an insertion in subsection (1) from new subsections after (3).
* Schedule 7 to the Finance Act 2012 inserts section 178A by paragraph 9 and amends section 209 by paragraph 17. Schedule 6 paragraph 12 of the Finance (No. 2) Act 2015 changes two existing subsections together in (a) and inserts two new ones in (b).
* The last two cases are the introductory words and failed request in the table above. The tests concern where to read. They leave open commencement, exceptions and the law applicable to a particular person.

## Follow-up on the four tax notes

The [additional plan](extension.md) concerns entries 31 to 36. Six more requests complete both sets of four. The check of the displayed notes gives **a, c, b, d** on each side. Seven requests led to identifiable paragraphs. The link for the affected paragraph (d) returned 404. The dated page gives that paragraph a number but omits the 2 from its element identifier. Each observation is recorded separately. We cannot establish the cause of the 404.

The [Lean study](model/README.md) concerns what the supplied pairs reveal. It treats the printed correspondence as an input. Server responses and the application of tax legislation lie outside that model.

## Replay

From the repository root, with Python 3.11 or later and the three publication archives extracted together if working from downloads, run

```sh
python3 -BS research/verification/intervals/destinations/verify_destinations.py
python3 -BS -m unittest discover -s research/verification/intervals/destinations -p test_destinations.py
```

Use `--print` for the reconstructed JSON. Neither command refreshes a live page. Some instructions returned in full are short openings because the publisher has placed their continuation in separately numbered paragraphs.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
