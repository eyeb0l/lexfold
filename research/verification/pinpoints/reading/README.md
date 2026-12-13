# Can the reader find the quoted words?

[Read the findings](essay.md) or [start with the questions](protocol.md). We knew about missing markers, repeal notes and a counterexample before this comparison. We used the full set of title matches to see how far the problems extended. This is a check on two products of the same publisher. Shared omissions can survive it.

## Units and access

Begin with all 1,853 full-title mentions in the [first XML extraction](../../../../data/passages.json). A number `n` in [the results](results.json) counts from **one** in that file. One address can contain several mentions. There are 1,704 distinct combinations of dated page and marker, on 1,366 provision pages in seven legislation series. The 17 pairs supplied by citation tags alone or together with other evidence stay eligible in the network comparisons. This exercise does not audit those tags. It excludes the separate search of table cells.

[The register](evidence/manifest.json) identifies each response by its exact dated URL (without fragment), UTC observation time and SHA-256 of the uncompressed body. The archive holds 1,365 compressed pages and reuses one identical file from the second-copy research. Five observations had already been made. Of 1,361 further requests, 1,331 succeeded first time, nine after a 502, twenty after a timeout and one after a timeout and a 500. All finally returned 200. The access date was 13 December 2026. We asked for 1 January 2025 throughout. This is a later reconstruction of that edition.

The replay requires the dated alternate XML link on every page and the expected undated canonical link, allowing only [one precisely specified difference](canonical/README.md). All seven Northern Ireland Assembly pages and all four Northern Ireland Order pages omit the leading `/ni` at the join after the official host. The HTML response came from the requested official address. We do not resolve or send requests to the host obtained from the altered value.

## What counts as a match

1. Parse the XHTML and take the single legislative body. Ignore the classes listed in [compare.py](compare.py), including amendments in the notes, commentary markers, extent labels and footnotes. Keep the words of the legislation, text after each ignored node and ordinary punctuation. Where a footnote reference alone is enclosed in a pair of parentheses, remove those two characters. This affects four matches. The check discards whitespace but preserves case, punctuation and spelling. A difference confined to word spacing may disappear.
2. Remove the editorial ellipses added at the outer ends of excerpts. Seek the complete prefix, title and suffix together. Keep every eligible start of the title in this compacted text as a zero-based character offset. Compute whether the whole excerpt fits between the requested numbered marker and the next different marker outside its descendants. For markers repeated at the same offset keep one start. Retain the independent whole-document ID counts from the [fragment study](../README.md). These tests do not establish where a particular browser lands.
3. Prefer complete matches in this window. If there is no marker, accept a match in the provision separately. Stop for inspection if the title alone is present or if a marked excerpt appears only elsewhere. An absence here requires a missing marker, no title, only dots with at most a number in the body, and a note recording repeal. In the current set 1,797 matched at the marker, 40 elsewhere in a provision without that marker, and 16 met the absence test.
4. Check that different XML occurrences can be assigned to distinct starts in each page by finding an injective matching. Fifteen excerpts occur more than once in the page and three have multiple possible positions in their own marker windows. A successful assignment establishes that the counts can coexist. It does not resolve territorial application, distinguish every duplicated ID or prove a unique correspondence.

## Labels and dates

Of the 1,797 matches at a marker, 1,758 have a single ID, 35 have nested repetitions and four have competing locations. All 20 titles inside XML repeal markup have an excerpt at a marker. The [separate study of replacements](../README.md) explains why a rule suppressing these would lose incoming text. None of the 16 missing titles falls inside that markup.

For each provision address use the union of the nearest recorded start and end flags in the [corpus](../../../../data/corpus.json.gz), including any territorial alternatives. Count an end on or before the reference date and a start strictly after it. Also record the original prospective flag for that title. Locate the displayed start warnings around the matches separately. In this set the warnings exactly reproduce the union of the future dates and the prospective flag. These are publisher labels. In particular a start warning here means a heading around a block of legislative text. It excludes timeline labels elsewhere on the page.

[The second comparison](dates.json) takes every one of the 32 addresses flagged by the dates in this set. For each, [dates.py](dates.py) reads the [previous day and the day itself](boundaries/manifest.json). The 16 absent excerpts are present at their markers the day before and replaced by dots on the day. The one other past end coincides with an insertion note. The earlier request in that pair returned 404 and we make no claim about its content. The 15 later starts contain 18 matches. Their warnings disappear on the stated date while the excerpts remain. For an analysis beyond provisions that mention a title, see [the full interval study](../../intervals/README.md).

## How the paths are counted

Each surviving source and destination forms one directed link however many excerpts or tags support it. The 61 instruments give 3,660 ordered pairs of distinct instruments. For each selection we count pairs connected by a finite directed path, pairs lost and the increase in minimum steps among pairs still connected. The table in the article uses `all`, `html`, `markers` and `unflagged` in [the results](results.json). The other selections remove earlier ends, both date flags, repeal markup, prospective labels or combinations of them. The `difference` field compares sets in the last two article rows directly.

[Detours](detours/README.md) derives the two replacements, checks the two graph encodings in Lean against all possible ordered pairs including the diagonal and proves the one-step bound. The count of changed pairs comes from an independent shortest-path calculation. Neither analysis infers a legal dependency or a reader’s actual route.

## Replay offline

From the repository root, using Python 3.11 or later, run the following commands. Each comparison checks its input digests and the saved results. To replace a result deliberately, use the corresponding script with `--write` and inspect the change.

```sh
python3 -BS research/verification/pinpoints/reading/compare.py
python3 -BS research/verification/pinpoints/reading/dates.py
python3 -BS -m unittest discover -s research/verification/pinpoints/reading
python3 -BS research/verification/pinpoints/reading/canonical/verify.py
python3 -BS research/verification/pinpoints/reading/detours/verify.py
```

The [full replay](../../../../docs/REPLAY.md) also covers the separate control tests, source extractions and optional Lean run. Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
