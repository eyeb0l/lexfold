# Two wrong links that agree

You want to know how Parliament changed the words about a company van. Open [section 114 of the Income Tax (Earnings and Pensions) Act 2003](https://www.legislation.gov.uk/ukpga/2003/1/section/114/2025-01-01) at 1 January 2025. Find the van in subsection (2)(c). Beside the change you’ll see **F6**.

[Note F6](https://www.legislation.gov.uk/ukpga/2003/1/section/114/2025-01-01#commentary-key-01f3b8fee1a93e2e715d0c3282d45696) names section 114(2)(c) and the amendment in Schedule 2, paragraph 19(c) of the Finance Act 2017. It offers a link to each. Follow the first and you reach the provision for **fuel provided for a car**. Follow the second and you reach the instruction to change that provision.

A check that the amendment on the second page fits the words on the first would pass.

## Which words changed?

Read [paragraph 19 as enacted](https://www.legislation.gov.uk/ukpga/2017/10/schedule/2/paragraph/19/enacted). It replaces ‘the cash equivalent of’ with ‘an amount in respect of’ four times. Each instruction names a different paragraph. Instruction (a) changes paragraph (a), (b) changes (b) and so on.

Back on the tax page, [F3](https://www.legislation.gov.uk/ukpga/2003/1/section/114/2025-01-01#commentary-key-58e287d605b9708e24a8870d86e51642) has the other half of the exchange. The note sits beside the words about car fuel. Both links take you to the van.

| Note | Printed letters | Letters in the two addresses |
| --- | --- | --- |
| F2 · Car | a and a | a and a |
| F3 · Fuel for the car | b and b | c and c |
| F6 · Van | c and c | b and b |
| F8 · Fuel for the van | d and d | d and d |

We checked the links in the [displayed page](https://www.legislation.gov.uk/ukpga/2003/1/section/114/2025-01-01) and followed the addresses over HTTPS on 13 December 2026. Seven requests returned pages containing the indicated destinations. One failed. The link labelled 114(2)(d) returned 404, although the paragraph is there on the dated page. Its identifier on that page is `section-114-d`. The address includes a 2. We cannot tell what caused the failure.

The rest of this comparison concerns the letters in the supplied addresses. The response of the server is a separate question.

## How many checks would catch it?

Keep each pair of addresses intact. Deal the four pairs out to the four notes, using each pair once. There are **24** possible arrangements. Every one preserves the inventory of addresses. Every pair leads on paper to a provision and the very instruction that changes it. Just **one** gives every note its own pair.

Suppose you check F2 for the car and F8 for the van’s fuel. Both match. That leaves two possibilities for the middle rows. The page we saved and a fully matching page both fit what you know. Check any third row. Either you find a mismatch or the remaining pair has only one place to go.

What you want to know matters. For the replacement words, even the first check is unnecessary. For the number of the amendment to the van provision, checking just F6 would do.

We used [Lean to check the argument](proof-library.html#destinations). The result depends on having every pair exactly once. If an address can repeat or disappear, the last row can still be wrong.

## How we found the exchange

We started with a different problem. In [six paragraphs of the Immigration Act 1971](intervals.html#two-changes-one-address) twelve labels led to a single address. Reading [paragraph 4](https://www.legislation.gov.uk/ukpga/1971/77/schedule/4A/paragraph/4/2025-01-01) as well brings the number to fourteen. Only the first label names the instruction at that address.

Before counting the other 60 instruments in our collection, we predicted at least one would also use a single address for different Schedule paragraphs in different amendment notes.

We checked [9,004 references](downloads/note-labels.json) in the publisher’s computer-readable files. We required a complete reference to a single paragraph or part of one in a UK Public General Act, marked as operative in the file, and an address just as specific. We counted a repeated address once within each instrument.

**Of 390 addresses used in more than one note, 386 repeated one matching reference.** Four carried different labels, across three Acts. For example, three notes on [section 391](https://www.legislation.gov.uk/ukpga/2000/8/section/391/2025-01-01) concern subsections (1A), (2) and (3). [Paragraph 30(3)](https://www.legislation.gov.uk/ukpga/2012/21/schedule/9/paragraph/30/enacted#schedule-9-paragraph-30-3) changes all three together. The three addresses lead to 30(2), which replaces subsection (1).

The two links to paragraph 19 each occur just once in that count. We found their exchange by comparing each printed reference with its own address.

## What comes back from the server?

We took every group of notes with at least one discrepancy in the [paragraph and section checks](downloads/note-labels.json), including the Immigration Act. That gave us 35 notes on 17 pages, using ten addresses for the amending legislation. We kept the seven matching references in those groups.

Of the 35 links, **26 led to a different instruction**. Seven reached the named instruction. One led to [introductory words](https://www.legislation.gov.uk/ukpga/2014/26/section/24/enacted#section-24-12) which point on to the change. One returned 404. The [note about section 834(5)](https://www.legislation.gov.uk/ukpga/2007/3/section/834/2025-01-01) named paragraph 17(1) but requested 17(5). [Paragraph 17](https://www.legislation.gov.uk/ukpga/2017/32/schedule/8/paragraph/17/enacted) has only two sub-paragraphs. The (5) belongs to the text it inserts.

Those counts describe the [selected notes](downloads/note-destinations.json). They tell us nothing about the frequency of such problems in a random sample. To check the history of a particular change, carry the number printed beside it into the amending Act and read the opening words there. A link can succeed twice and still leave you reading about the wrong vehicle.
