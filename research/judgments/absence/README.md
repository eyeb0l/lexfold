# What the searches missed

In 2025, 28 of the 49 judgments in the Court’s HTML collection contained
none of the expressions in [either search](../protocol.md). In **six of
those 28**, I found a present majority rejection of an identifiable earlier
legal proposition that makes its continued application untenable. Five more
are open to reasonable disagreement. These counts include rejection of
dicta. A positive reading does not establish a formal overruling.

| Period | Distinct judgments in scope | Outside both searches | Yes | Uncertain | None found |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2025, main question | 49 | 28 | 6 | 5 | 17 |
| 2024, extension | 43 | 17 | 6 | 2 | 9 |
| 2026 to 1 December inclusive, extension | 38 | 18 | 4 | 3 | 11 |
| Total | 130 | 63 | 16 | 10 | 37 |

## Where the distinction matters

- In [[2025] UKSC 48, paragraphs 97–104](https://supremecourt.uk/uploads/uksc_2023_0172_0177_judgment_f5229abd4f.pdf#page=31),
  the Court answers *Le Patourel* with a simple disagreement. A claim can
  survive summary disposal and still be very weak. Paragraph 102 identifies
  the earlier proposition. Paragraph 103 identifies its recurrence in the
  appeal itself. A reader looking only at the reversal could miss the first.
- In [[2025] UKSC 39, paragraphs 61–68](https://supremecourt.uk/uploads/uksc_2024_0106_judgment_updated_7ceea2730b.pdf#page=21),
  the Court rejects deemed fulfilment of a prevented condition as a rule of
  English law. It identifies four English authorities supporting the rule.
  Their outcomes might be explained by damages. Treating the Scottish
  decision in *Mackay v Dick* itself as displaced would overstate the result.
- In [[2025] UKSC 7, paragraphs 40–41](https://supremecourt.uk/uploads/uksc_2024_0044_judgment_updated_6_march_2025_237329f8bf.pdf#page=15),
  the Court says the thinking behind an earlier assumption was wrong. It
  rejects the construction, but did *Zarb v Parry* actually state a rule?
  The point had gone unargued and could make no difference on the facts.
  I left this uncertain. In [[2026] UKSC 13, paragraph 50](https://supremecourt.uk/uploads/uksc_2025_0039_judgment_47d06d9e8a.pdf#page=17),
  the Court identifies a power accepted or asserted across several judgments
  and explains the underlying mistake. Paragraphs 84–89 deny that the High
  Court has inherent jurisdiction to revoke a valid adoption order.
- The Court can give an instruction in a form the searches miss.
  In [[2024] UKSC 13, paragraphs 64–69](https://supremecourt.uk/uploads/uksc_2022_0113_judgment_1ad6b5b94b.pdf#page=25)
  it tells courts and tribunals they “should not try to follow” the guidance
  in *RA (Iraq)* in future. It gives specific reasons despite accepting
  that applying the guidance can produce the right answer.
- Simply adding another phrase would bring its own errors. In
  [[2026] UKSC 31, paragraph 75](https://supremecourt.uk/uploads/uksc_2025_0170_judgment_be9272fc1b.pdf#page=24)
  the Court asks whether a dictum from *A1 Properties* ought to be followed
  and answers that it ought not. In [[2026] UKSC 27, paragraphs 122–125](https://supremecourt.uk/uploads/uksc_2025_0058_A_judgment_a699d61279.pdf#page=30)
  the words “ought not to be followed” appear together. The Court is there
  recounting what it had decided in *Nexus*.

## How to check the readings

The [ledger](review.tsv) gives one row per judgment. `reasons_by` records
the author or authors and the number expressly supporting those reasons
out of the panel. A separate concurrence in the outcome need not join the
reasons. `paragraphs` lists places to inspect in that judgment. Numbers
within the explanation can also refer to the earlier authorities named
there. `focus` marks the entry point for the Court PDF link, counting the
cover as page one. If a viewer ignores the page fragment, use the numbered
paragraph in the linked HTML or PDF.

I wrote the [plan](plan.md) before inspecting the 2025 reasons, then added
the other periods after initial findings in 2025. I finished 2025 before
reading those groups. The 76 in-period HTML pages outside both searches
collapsed to 63 citations with consistent dates and normalised text within
each set of duplicates. Three other unmatched citations handed down on
2 December 2026 fall outside the cut-off. The separate Court PDF search
receipts also record no matches for the 63.

This was one exploratory reading by an AI assistant working from the
Court’s own reasons, without the classifications of the matching judgments.
I inspected headings, speakers, issues and conclusions, looked for references
to authorities and scanned for disagreement, error, doubt, assumptions and
directions for future cases. I used changing word stems and excerpts to
navigate, then read candidate paragraphs in context and checked attribution.
I made no line-by-line reading of every judgment and did not independently
reconstruct the earlier decisions. A silent conflict, an attribution in a
quotation or a qualification elsewhere could change a reading. The search
terms and the fact that these judgments had no hits were known. The
comparisons are exploratory extensions. The results give neither an
estimate of recall nor a list of precedents currently binding.

From the repository root, run `python3 -B research/judgments/absence/check.py`.
It checks coverage, dates, duplicate consistency within this group, fields,
reference ranges, Court links and page bounds against [HTML receipts](../readings.json)
and [PDF receipts](../papers.json). With a private copy of the frozen files
and `pypdf` installed, append `--originals FOLDER` where the folder contains
`observed/` and `editions/`. That also verifies file hashes, repeats the
HTML projection and compares the start of every cited paragraph across
both formats. It uses up to 26 letters and digits after each number and
requires the focus paragraph on the linked PDF page. Numbered quotations
can repeat a marker. Neither check adjudicates the legal reading.
