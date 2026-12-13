# Independent second reading

On 13 December 2026 a second AI reader made these decisions before seeing the first reader’s classifications or findings. The reader shared the protocol, search code, receipts and source pages. This checks interpretation by another reader using the same materials. It does not provide independent human review or a separate survey of the law.

## Sources and checks

The sources are the UK Supreme Court’s [public sitemap](https://supremecourt.uk/sitemap.xml) and its judgment pages. See [the receipts](../readings.json) for addresses, observation times and hashes. The notes in [decisions.tsv](decisions.tsv) paraphrase the reasons. No decisions were supplied from another publication.

I checked the frozen sitemap hash and matched the 167 judgment addresses to 166 page receipts and one mock entry. I re-extracted every page using the supplied parser and search, checked the file hashes, projections, case identifiers, years and dates, and compared repeat copies. Five pages dated 2 December 2026 fall outside the cut-off. Within it, the 161 pages represent 130 distinct citations, with no internal gaps in sequences 1–43, 1–49 and 1–38. This shows what the site exposed. It cannot establish whether all decisions were published or whether a terminal number is absent.

Three in-period citations have different normalised copies. [2025] UKSC 17 differs in punctuation, [2025] UKSC 29 in a heading before [212], and [2026] UKSC 32 in the wording of [104] and [107]. I found the same matching blocks and dates in each pair. I used the first copy in receipt order for indexing. The number in a quotation is sometimes from a different decision. For example, [2025] UKSC 22 [26] quotes [41] and [2026] UKSC 25 [32] quotes [64].

## How to read the file

Each row is one neutral citation. `match_pins` gives one family and paragraph per occurrence in receipt order, including repetitions. A leading `h` means the heading immediately before that paragraph. A family names the expression in [the search](../screen.py). In particular, `overrule` includes its prescribed inflections. A nearby word can prevent a literal hit, as in [2024] UKSC 1 [122] and [2024] UKSC 37 [67].

I read all matched passages, checked speakers and agreement, and traced the disputed propositions through the reasons. I also looked for other expressions of rejection, the treatment of cited cases and conclusions within matching judgments. This was targeted reading. Neither an unflagged passage nor an unmatched judgment has been certified free of relevant decisions.

* `narrow_direct` requires at least one use of the overrule family expressing the majority’s own present rejection of an identifiable earlier judicial proposition.
* `wide_direct` applies that test to the union of all five families. Counsel’s request, a question heading, general power, past event, conditional example or separate view cannot qualify by proximity alone. A court expressly adopting the rejection on its own reasoning can qualify, as in [2026] UKSC 37 [93,152].
* `reviewed_context` includes direct positives plus any such rejection elsewhere in the passages examined. I included discarded legal propositions even when expressed as dicta or when the earlier result survived. I excluded simple distinctions, changes to legislation, factual disagreements and ordinary corrections in the same proceedings.

| Period | Narrow direct / matching | Wide direct / matching | Yes in context | Uncertain in context |
| --- | ---: | ---: | ---: | ---: |
| 2024 | 2/8 | 6/26 | 11 | 0 |
| 2025 | 1/6 | 2/21 | 6 | 2 |
| 2026 to 1 December | 3/12 | 5/20 | 9 | 0 |

## Decisions that affect the counts

* [2024] UKSC 40 [64,69,106–107,162] expressly targets the binding effect of the section 298 ruling below while dismissing the appeal. I treated that as more than ordinary reversal. A strict exclusion of **all** same-litigation rulings would reduce the 2024 counts to 1/8, 5/26 and 10 in context.
* [2025] UKSC 21 [71–77] criticises a premise already displaced by earlier authority and postpones the disputed accrual issue. [2025] UKSC 29 [142–148,158] goes beyond a factual mistake about another trial. The Court rejects the legal suggestion in a separate appeal that one element could be dealt with under another. [2025] UKSC 42 [81,92,97–101] rejects treating interjurisdictional practice as binding law. I did not count a conditional statement about O’Donnell as a rejection of its merits.
* [2025] UKSC 34 [82–83] and [2025] UKSC 47 [130–131,138] remain uncertain in context only. The former confines a ratio after intervening decisions. The latter replaces a potentially misleading formulation while retaining part of the guidance. Counting both as rejections would raise the 2025 contextual count to eight. Neither changes a direct count.
* [2026] UKSC 6 [114–118,141–143,155] has majority support for the section 9 rejection despite disagreement on a distinct section 8 issue. [2026] UKSC 16 [205–207] rejects the legal test while reserving an individual outcome. [2026] UKSC 38 [74–79,83] answers a matched heading in passages outside the search.
