# Can you find what was promised?

The [15 December follow-up](reports/README.md) traces two references to paragraph 25 across 23 language editions and adds direct report pages to three entries in the register. The earlier decisions below stand.

Across 130 UK Supreme Court judgments delivered from 2024 to 1 December 2026, the [main search](../references/phrases.py) found 1,364 directions such as “paras 53 to 58 above”. The [earlier reading](../references/README.md) considered the first such direction in each of the 116 judgments with a match. This reading includes **all 1,364**, and keeps the 14 hits from a supplementary search for a different word order separate.

The earlier study, including the *Lipton* exception, was known when the [plan](protocol.md) was written. The numbers are descriptive results for two wording patterns in an observed collection. They cannot estimate a court-wide error rate.

## First reading of every occurrence

| Web text | Phrases | Found | Partial | Miss | Other text or scheme | Open |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Main, 2024 | 455 | 427 | 22 | 3 | 3 | 0 |
| Main, 2025 | 493 | 465 | 13 | 5 | 10 | 0 |
| Main, 2026 to 1 December | 416 | 377 | 15 | 13 | 11 | 0 |
| All main | 1,364 | 1,269 | 50 | 21 | 24 | 0 |
| Supplementary | 14 | 12 | 0 | 1 | 1 | 0 |

We count a whole direction once. A list can work cumulatively. A range includes the paragraphs in between. A reference to point (v) asks for more than the paragraph containing it. When only a subdivision changes the proposed aid appears in the explanation. The [division labels](parts.json) restore 46 subdivisions in 45 phrases. Punctuation, order, ranges, main numbers and direction come from the earlier study. An empty list of alternatives does not imply success.

Of the 1,340 main phrases left after setting aside other numbering schemes, 1,269 supplied the promised material. Accept the 50 partial answers too and the count is 1,319. None of the 21 remaining misses would be caught by testing whether the printed numbers exist and lie in the direction stated. Nor would the one supplementary miss. The [structural comparison](comparison.json) records eight flagged main phrases containing nine suspect numbers. Six of those phrases concerned other texts, one was usable and one partial.

Among the 12 pairs with the same encoded direction and address in one HTML block, only the [two in *URS v BDW*](../contribution/README.md) received different initial classifications. This comparison was suggested by that case. It is exploratory.

## Who read what

Twelve AI reading assignments, four per period, worked on the private HTML sheets in [answers](answers/). Each received its own sheet, the plan and retrieval instructions. Readers could consult every paragraph of the corresponding cases. They were instructed to read each occurrence, destination, subdivision and range interior. They reported no unread entries. Coverage of the written responses can be verified. Quality of attention cannot.

On the 116 overlaps the earlier reading and this one agreed on 114 labels after mapping supported, external and wrong to found, other and miss. The other two were moved from found to partial. They are *QX* at [6] and *Fimbank* at [88]. The earlier labels are retained.

We sealed all twelve files before issuing the [challenge](challenge/). Its 202 entries consist of all 72 misses and partials across the two searches, which already include those two disagreements, then every tenth remaining entry within each category. That adds 128 found and two other. We sorted the selected IDs by their SHA-256 digest and dealt successive entries to three assignments. The first answers and the reason for selecting any particular entry were withheld.

| First reading | Second found | Second partial | Second miss | Second other |
| --- | ---: | ---: | ---: | ---: |
| Found | 126 | 2 | 0 | 0 |
| Partial | 5 | 43 | 2 | 0 |
| Miss | 0 | 0 | 22 | 0 |
| Other | 0 | 0 | 0 | 2 |

All nine changes concern the main search. Substituting the challenge wherever available gives 1,272 found, 45 partial, 23 misses and 24 other. No one read the entire series twice in this exercise. In particular, this comparison does not license an estimate of how often readers would agree on the full set. The assignments use the same family of AI models. Errors can be shared, and answers are not independent human judgements. A separate [editorial assessment](contest.json) addresses the nine changes and two earlier disagreements. It is kept outside both counts.

## Inspect or replay

[register.tsv](register.tsv) gives the two readings, addresses and URLs. [results.json](results.json) also distinguishes the page on which the direction occurs from a block in the web text. The key is the year with the century removed, UKSC number, source paragraph and occurrence in that paragraph. A final component beginning with “r” marks the supplementary grammar. In four paragraphs the two grammars each have a first match. Keep the prefix. Use the [page index](../finder/results.json) for destination pages.

```sh
python3 -BS verify_follow.py
python3 -BS -m unittest
```

The default check rebuilds the two sets, reconciles the 130 citation pairs and the first study, checks the seals and repeats the challenge selection. It also compares the three public outputs byte for byte. With the original files described in the [edition study](../editions/README.md), use a **new directory outside the project** for the unabridged worksheets.

```sh
python3 -BS worksheets.py /private/court /private/new-sheets
python3 -BS verify_follow.py --prepare /private/new-sheets
```

Those commands reproduce the assignments. They do not reproduce a reader’s decision. No Court reasons are redistributed in the sheets published here.

## When the address alone is insufficient

We made a second comparison after seeing the pair in *URS*. Take a main direction into this judgment and group it by **judgment, exact address and direction**. An address includes its subdivisions, punctuation and range marks. With the 24 other schemes removed, this leaves 1,340 observations in 1,151 groups. Of the 151 groups with more than one member, twelve contain at least two different answers. See [comparison.json](comparison.json) for every mixed group.

Suppose a table must give one of found, partial or miss for each such address. Even a table constructed with sight of all the answers must disagree on at least twelve occasions. In each group at most the frequency of its largest class can be matched. Choosing a most frequent answer for each group attains that bound. Substituting the later readings where available changes the minimum to ten. Extra knowledge of the source paragraph brings either minimum down to one, still the pair at paragraph 264 of *URS*. A paragraph may contain several blocks of web text, which is why the number of repeated groups within a paragraph can exceed the number found in a single block.

This is a constraint on reproducing the readings. A human editor might reject a reading. A system using the particular claim, ordinal or surrounding words has more information.

## Going to the suggested page

There are 22 initial misses across the two searches, with two additional misses on challenge. For these 24 phrases in eleven judgments, [places.json](places.json) identifies 25 passages. Eight are beyond the page on which their paragraph begins. For the three changes of subdivision the main paragraph stays the same. The comparison with other sources is separate in [notes.json](notes.json). One check in *Northumbria* concerns wording outside either search.

To check the [page choices](places.py) we selected a small string in each proposed HTML paragraph. Keep just the letters and digits of its lower-case text. Start at the recorded zero-based offset and keep the recorded number of characters. Check that the string is unique within that paragraph, matches its digest and occurs on the stated PDF page using both PDFium and pypdf. The stored digest is no test of punctuation, italics or interpretation. The original case of interest in *Perry* still calls for looking at the full stop on the page.

## Whose paragraph is this?

Three AI assignments followed up all 25 set-aside directions, using the existing labels as leads. The [plan](whose/plan.md) was written after the example in Northern Ireland was known. Of the 24 main matches, 19 supplied the material, two were partial and two missed. The [*Veale* question](whose/three.json) remains open. Committee evidence corroborates the dilemma. It cannot show where an earlier memorandum printed the cross-reference. The supplementary match in *Abbasi* joins two citations. The references to earlier judgments, articles and repeated directions in the same quotation are counted by occurrence.

[The separate results](whose/results.json) keep the location of the reference in the earlier text and the destination there. Read the accompanying source notes. They distinguish the passages that could be inspected directly, indexed extracts, substitute copies and indirect evidence. They leave the original numbers and classifications intact.

The default offline checks use the saved tables and their digests. For private replay, the originals directory has the layout described above. Put the nine additional PDFs in a separate directory under the keys from [witnesses.json](witnesses.json), adding the extension `.pdf`. The optional check confirms file identity and page counts. It does not repeat a reading.

```sh
python3 -BS other.py
python3 -BS places.py
python3 -B places.py --originals /private/court
python3 -B other.py --documents /private/supplement
```
