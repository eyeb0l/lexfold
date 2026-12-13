# Two clicks on section 2(8)

Who pays for detaining a dog after an attack on livestock? A 2025 Act gives the court a power to order payment of reasonable expenses after conviction. The offence has to fall on or after the date the new provision comes into force. The precise power used to seize and detain the dog also matters. The [printed Schedule](https://www.legislation.gov.uk/ukpga/2025/32/pdfs/ukpga_20250032_en.pdf#page=9) sends you to section 2(8) and (9).

On the [whole Act page](https://www.legislation.gov.uk/ukpga/2025/32/enacted#p00533) the three numbers are separate links. When we selected the 8, the page took us to the power of seizure. When we selected the 2, the page stayed where it was.

## Which of the two sections?

The Dogs (Protection of Livestock) (Amendment) Act 2025 has its own section 2. It also supplies a new section 2 for the 1953 Act. Both are headed “Seizure and detention of dogs”. You can see them together on [page 6 of the PDF](https://www.legislation.gov.uk/ukpga/2025/32/pdfs/ukpga_20250032_en.pdf#page=6).

The first tells you to substitute the second. It is the second that has subsections (8) and (9). A search for the number and the exact heading still leaves a choice. Following the instruction resolves it.

In the [source XML](https://www.legislation.gov.uk/ukpga/2025/32/enacted/data.xml), the second section has an identifier, `p00166`. The link on the 2 asks for it. The published page carries the words and the link, but lacks the identifier. In the [reading copy](act-ukpga-32.html#ref-15) we put it on the number just inside the opening quotation mark. The link itself is unchanged.

## A gap at the destination

We compared all 73 whole-document texts in the [2025 collection](acts.html) with the corresponding XML. Every marked internal reference in the body and schedules appeared as a link on the page, asking for the same identifier. In the XML every request had exactly one answer.

| Answers on the web page | Different addresses | Links asking for them |
| --- | ---: | ---: |
| One | 8,352 | 17,185 |
| None | 515 | 2,040 |
| Two markers on one number | 290 | 717 |
| Markers at separate headings | 3 | 34 |
| Total | 9,160 | 19,976 |

An address counts once per text. Follow [section 41A](act-ukpga-4.html#ref-11) in the Arbitration Act 2025 and you will find one of three links to the same missing address. One repair serves all three.

All 515 missing addresses belonged to numbered provisions inside amendments. The distinguishing feature was how the **quoted words** were classified. It made little difference whether the amending instruction itself appeared in the body of the Act or in a schedule.

| Where the instruction appears | Quotation marked as main text | Quotation marked as a schedule |
| --- | ---: | ---: |
| In the body | 434 missing out of 434 | 0 out of 56 |
| In a schedule | 82 missing out of 82 | 0 out of 145 |

This second count includes every first-level numbered provision inside an amendment that had its own XML identifier. It catches one more, section 41T in the [Finance Act](https://www.legislation.gov.uk/ukpga/2025/8/enacted/data.xml), because no internal link points to it. We excluded 1,111 numbered provisions without an XML identifier from this comparison.

This is a clue for someone maintaining the publication software. We have not traced the fault to a particular line of that software. And the test cannot find a reference that nobody marked. Twenty-three texts, including both languages of every Senedd Act in the collection, had no internal marks to follow. [Reading a sample of them by hand](paired.html) tells a different story.

## Did the click work?

A changed address in the browser bar is poor evidence. It changed on all 2,040 failed clicks. What mattered was whether the browser selected an element at that address.

We replayed the pages saved on 13 December 2026. In Chrome, Firefox and WebKit the same 2,040 clicks found no target. The links were spread across 26 Acts. In 292 cases the link **started outside** an amendment quotation. Skipping quoted source material would still leave these readers stranded.

To test the repair we aligned the 6,853 top-level numbers in order. A separate pass matched the missing numbers to their headings, the preceding instructions and the words of the provisions. Both methods located all 515. We supplied just those identifiers in a fresh copy of each affected page. Every one of the 2,040 clicks then selected its recorded destination in view in each browser. We repeated the comparison at a width of 390 pixels and with scripts and styles switched off.

A second check stopped us reporting another 518 failures. In WebKit an invisible marker sometimes ended up above the window. We repeated all 4,422 clicks to markers of this kind in each browser and checked the first printed character of the heading. It was visible and unobscured every time.

The replays used saved pages with external traffic blocked. They cannot tell us when an online fault began, whether it persists today or whether a person relied on it. The tests measured navigation. They did not measure anyone’s understanding of the law.

## Where a working link can still mislead

In the [Football Governance Act](act-ukpga-21.html#ref-669), four separate markers claim to be section 66. All three browsers chose the first. For the [Commonwealth Parliamentary Association](act-ukpga-2.html#ref-24), two markers enclose the same 8. Treating every duplicate as a choice between two provisions would exaggerate the problem.

A more serious case has exactly one destination. In a [Northern Ireland amendment](act-ukpga-22.html#ref-40), clicking (5) takes a reader to Great Britain. There is no missing marker to restore. [The two schedules](blocks.html) explain why a test of the surrounding law needs different evidence.

The [reading copies](acts.html) retain those distinctions. Dotted underlines mark restored addresses. Double underlines mark repeated ones. Shading takes you to a further check. We have kept each link’s published destination even when we dispute it.

[Compare the 19,976 marks](downloads/addresses.json.gz) · [Inspect the proposed locations](downloads/restorations.json) · [Check the browser observations](downloads/browsers.json).
