# Can we prove where a link goes?

Take the reference *(5)(a)* in [Schedule 6, paragraph 2(c) of the Renters’ Rights Act 2025](https://www.legislation.gov.uk/ukpga/2025/26/schedule/6/paragraph/2/enacted). It looks like a simple instruction. Find subsection (5), then look inside it for paragraph (a).

In the XML, the link on *(5)* leads to [section 1](https://www.legislation.gov.uk/ukpga/2025/26/section/1/enacted), where the Act inserts section 4A into the Housing Act 1988. The link on *(a)* leads to Schedule 6. Can we check that the two destinations really are apart?

## A clock for a page

Read the XML from the beginning. Advance a counter once when an element opens, once when it closes and once for every character apart from whitespace. Record the two numbers for each element.

| Fragment | Link opens | Link closes | Destination opens | Destination closes |
| --- | ---: | ---: | ---: | ---: |
| (5) | 454,345 | 454,349 | 9,348 | 9,702 |
| (a) | 454,350 | 454,354 | 453,823 | 454,093 |

The links are neighbours. The second opens one tick after the first closes. Their destinations are far apart. **The first destination has already closed when the second opens.**

We proved two general facts in Lean, a proof checker. For elements in a properly nested document, this one-tick gap identifies consecutive siblings once whitespace has been set aside. One element sits strictly inside another exactly when it opens later and closes earlier.

## Check the count

We read the [67 files](annual.html) again with a second program. It recorded the numbers, destinations and words for all 19,542 internal links. We compared the two programs link by link. They agree on all the structural tests. Lean checked the counts from the second set of records.

| Question | Occurrences tested | Outside the expected place |
| --- | ---: | ---: |
| Does the second target sit inside the first for neighbouring links? | 4,550 | 11 |
| Does the target surround the link for expressions such as *this section*? | 659 | 40 |

A run of three links gives two pairs. Leaving out blocks marked as amendments or extracts gives seven exceptions in 2,303 pairs and 39 in 658 self-references. The [annual review](pointers.html) also compares printed numbers. That is a separate test.

## Read the amendment

For an existing tenancy, paragraph 2 tells us to read section 4A with changes. Paragraph 2(b) supplies a replacement for (5)(a). Paragraph 2(c) then refers to the first rent period provided for by (5)(a).

There is an (a) under the original (5). It has no XML identifier of its own. The replacement has one. Following the two links takes us to the original subsection and the replacement paragraph. **That is a coherent reading of the modified provision.** Forcing the second link to stay inside the first destination would lose it.

Lean checks the structure of the supplied records. The choice of files, the reading of the XML and the matching of identifiers remain open to inspection. Deciding what Parliament’s words do still takes a reader.

[Inspect the 51 flagged occurrences and source records](downloads/certificate.json) or [download the Lean proof and its inputs](downloads/Certificate.lean).
