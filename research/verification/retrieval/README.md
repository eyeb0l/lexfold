# Does a dated address select one passage?

The [census](../repeated/README.md) found 23 dated addresses occurring at 48 positions. The [article](essay.md) starts with the Sentencing Act. The [register notes](readings.tsv) are keyed by the first entry’s identifier. The build checks that every note has one recorded group.

## Four decisions, in order

1. We knew the [Immigration Act example](../twin/README.md) before writing the [first protocol](protocol.md). We fixed the 18 repeated addresses inside a single physical P1, their enclosing texts, unique comparison addresses and nine different spellings before requesting the other 64 URLs. Three discovery requests are reused.
2. We fixed a [separate comparison](extension.md) for all five remaining groups. These include printed table rows that are themselves P1s. Four pairs of contexts are disjoint. For rule 2.1, the paragraph and rule each contain the same three rows.
3. We [followed the XML links](follow.md) after inspecting the replies. Only the exact relation next qualifies. We stopped on the first repetition, the first link leaving the tested text, no link, a failed request or exhaustion of four links. The [four-link result](results.json) stays separate.
4. [One extra request](continuation.md) checks where rule 65.11(2)(be) leads. The six-link loop is a follow-up finding.

These documents have local SHA-256 records. They are neither externally time-stamped nor evidence of independent registration.

## Results

| Test | Addresses compared | Result |
| --- | ---: | --- |
| First 18 narrow requests | 18 | One match apiece, always the first of two or three |
| Same test without discovery case | 17 | First in all 17 |
| Nearest numbered parent | 15 distinct | Complete order and multiplicity in all 18 groups |
| Containing P1 | 15 distinct | Complete for all 18 groups |
| Nearby unique entry | 17 distinct | Expected entry in all 18 comparisons |
| Changed spelling | 9 | All HTTP 404 |
| Other five narrow requests | 5 | Four identifiable by text, one pair of identical (a) entries requires ancestry |
| Other contexts | 8 distinct | Complete when combined within each group, counting nested contexts separately |
| Alternative addresses in those groups | 5 | All HTTP 404 |

The first comparison used 67 distinct addresses with 58 successful responses. The second used 18 with 13 successful responses. Counts by role overlap. The tests of alternative spellings concern exactly these addresses. They make no claim that no other route can work.

The initial walks from the first 18 addresses found 11 direct repetitions and three two-link loops. Two sequences ended, one left the chosen text and one reached the limit. Of the other five, three ended and two left the text. An HTML reader may use different links.

Each successful comparison checks the returned identifier and the dated reference text against the corresponding full document. The valid dates agree. The modification dates differ from the original full files in four instruments. See the [repeat of the full requests](../sameday/README.md) for the difference between the requested date, the date of the text and the maintenance of an edition.

## Replay

Run from the project root using Python 3.11 or later.

```sh
python3 -B -S research/verification/repeated/replay.py
python3 -B -S research/verification/retrieval/verify.py
python3 -B -S -m unittest discover -s research/verification/retrieval
```

The verifier uses saved responses, including those in the discovery folder, and checks the protocols, queries and results. Use its `--write` option only to regenerate the comparison. The files in `civil` are additional reading texts for the article. Published addresses and recorded replies are kept separate from our interpretations. A match does not establish legal effect.
