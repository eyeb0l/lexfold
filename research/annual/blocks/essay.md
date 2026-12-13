# Which paragraph (5)?

An assessment finds that a Universal Credit claimant has limited capability for work and does not meet the severe conditions criteria. What evidence would justify looking at that second finding again?

In both [Great Britain](https://www.legislation.gov.uk/ukpga/2025/22/pdfs/ukpga_20250022_en.pdf#page=13) and [Northern Ireland](https://www.legislation.gov.uk/ukpga/2025/22/pdfs/ukpga_20250022_en.pdf#page=18), the Act requires evidence suggesting that the decision overlooked or mistook a material fact, or that circumstances relating to the claimant’s physical or mental condition have changed in a relevant way. That opens the possibility of a further assessment. Now try to find the rule that would govern it.

The Universal Credit Act 2025 gives a definition twice. Both times it begins ‘For the purposes of paragraphs (4) and (5)’. In the first Schedule, follow the [link on (5)](https://www.legislation.gov.uk/ukpga/2025/22/enacted#p00901). It takes you back a few lines. In the second Schedule, [try it again](https://www.legislation.gov.uk/ukpga/2025/22/enacted#p01418). It takes you back to the first Schedule.

You could read every word at the destination and still miss what happened. The two paragraphs say the same thing. **You have crossed from Northern Ireland to Great Britain.**

Look one level up, at the instructions Parliament gave. [Schedule 1, paragraph 7(d)](https://www.legislation.gov.uk/ukpga/2025/22/pdfs/ukpga_20250022_en.pdf#page=12) replaces part of regulation 41 of the 2013 Regulations. [Schedule 2, paragraph 2(7)(d)](https://www.legislation.gov.uk/ukpga/2025/22/pdfs/ukpga_20250022_en.pdf#page=17) replaces part of regulation 42 of the Northern Ireland Regulations of 2016. Each supplies a paragraph (5) restricting review of a particular determination and a paragraph (6) defining the evidence needed. The definition belongs with the rule it follows.

## What a reader actually sees

The two links in the whole Act lead to [the same place in Schedule 1](https://www.legislation.gov.uk/ukpga/2025/22/enacted#p00887). If you open [just the Northern Ireland paragraph](https://www.legislation.gov.uk/ukpga/2025/22/schedule/2/paragraph/2/enacted#p01418), the same number is plain text. In the [whole Act dated 1 December 2026](https://www.legislation.gov.uk/ukpga/2025/22/2026-12-01#p01418) it is plain there too.

Those are editions we retrieved in December 2026. We cannot tell from them when anyone first saw this behaviour. Nor do we know of a claim decided on the strength of the link. If your next question is whether the rule has since changed, however, you now have two different sets of Regulations to follow. The words alone cannot tell you which history to open.

## An attractive repair that fails

An editor might tell the computer to prefer a matching number inside the same quotation. That would keep the two definitions of evidence apart. Try it on the [Data (Use and Access) Act 2025, PDF pages 165–166](https://www.legislation.gov.uk/ukpga/2025/18/pdfs/ukpga_20250018_en.pdf#page=165).

One amendment supplies a subsection (6A) about an offence by an entity. Another supplies a subsection (6A) about an offence by a senior manager. The manager provision refers back to the entity’s offence. The words **section 109** in front of (6A) do the work. Staying inside the quotation for section 110 would turn that reference into a circle. [Compare the two readings](quotations.html#mark-23cd2877).

The reverse problem arises in Scotland. Look at the appointment of a valuer on [PDF page 85 of the Land Reform (Scotland) Act 2025](https://www.legislation.gov.uk/asp/2025/15/pdfs/asp_20250015_en.pdf#page=85). Paragraph 4(3) requires notice of the appointee’s name and address. The appointment is in the preceding sub-paragraph, 4(2). The [link on (2)](quotations.html#mark-606340f5) goes to **3(2)** in a different Schedule for a different Act. Keeping the address 3(2) and changing only the Schedule would still miss the appointment. Five references on that page defeat that repair.

## How often could we put it to the test?

A [2015 change to National Insurance](https://www.legislation.gov.uk/ukpga/2015/5/schedule/1/enacted) suggested looking for parallel amendments. We went back to the [2025 survey](annual.html), including the two local Acts and four Church Measures we examined separately. Across 73 texts we found 19,976 internal links. Of those, 8,660 start inside a quotation that inserts or substitutes law.

Of the 8,660, **6,103** stay in the same quotation, **433** leave for text outside any such quotation and **2,124** enter another one. We could give 1,897 of the latter destinations a full numbered address inside their quotation. In just **63** cases the same address existed exactly once in the quotation we had started in. All 63 passed a check on the visible number.

We mixed those with 77 links which stayed inside their quotation despite an exact copy of the destination at the same address elsewhere. Two AI readers worked separately from the printed Acts. They could see the provision making the amendment. We withheld the electronic destinations and the division into groups. For each mark we asked whether the reference in print stayed inside the quotation.

| Where the electronic link goes | Both readers stay inside | Both readers go outside |
| --- | ---: | ---: |
| Stays inside | [77](quotations.html?result=stays#checks) | 0 |
| Leaves the quotation | [59](quotations.html?result=disputed#checks) | [4](quotations.html?result=across#checks) |

The readers agreed on this narrow question for every mark. They are related AI systems and could share a mistake. The [register](quotations.html) gives you both reasons and the printed pages to challenge them.

The 59 disputed links occur in 40 units of text. **51 are in a single Scottish Act.** Parallel wording can repeat the same problem dozens of times. The other eight are [five about tenants](quotations.html#mark-2669237c), [two about legal privilege](quotations.html#mark-240084b1) and the one about universal credit. These are selected cases. Dividing 59 by 140 would tell us nothing reliable about the likelihood of a bad link elsewhere.

All 63 crossings had working links in the whole Acts as enacted. Only six did in the individual section or Schedule paragraph. In 56 of those shorter views the link address was empty. The remaining number was plain text. We replayed the links offline in three browsers. A working link tells us which provision opens. It leaves the question of which provision belongs there to the reader.

## What could a computer know?

Give a checker a generous head start. Tell it which Act it has, the numbers inside the quotation, the marked paragraph, the words that carry the link, the exact destination and the text both there and at the matching local address. Even give it the readers’ answer about whether the reference should stay inside. Withhold the identity and outer address of the source quotation.

Now ask whether the link agrees with the readers on that last question. In the two universal credit examples, everything the checker sees is identical. The answer changes. If the checker must give the same answer to identical inputs, it must get one of the two wrong.

There are [31 separate pairs like this](quotations.html?pair=exact#checks) among the 140 marks. So even a checker designed specifically for this collection must either give **at least 31 wrong answers** if it answers every time, or **send at least 62 marks for review** if it is to make no mistakes. Each pair costs one mistake or two referrals. Take away the paragraph and there are 37 pairs.

The [Lean proof](downloads/Quotation.lean) checks the bound and shows it can be attained on this collection. It proves nothing about a reader’s interpretation of a statute. The [underlying pairs](downloads/quotation-pairs.json) let you test the choice of inputs.

Here is how narrow the result is. Ask whether the local provision at that address has an electronic identifier. That extra fact distinguishes all 37 pairs in this collection. The Great Britain paragraph has one. The Northern Ireland paragraph has none. But a rule that treats a missing identifier as a fault would also flag three of the four crossings that both readers support. It would miss five disputed crossings too.

## What to keep with a citation

Keep the instruction that introduces the quotation. Record the legislation receiving the words, the provision it changes and the address within it. Store the electronic destination separately. If the two disagree, preserve both and give a reader the full sentence to decide between them.

That is a small, testable use of the approach in [Alan Yahya’s account of formalising US case law](https://lexifina.com/blog/formalizing-all-us-case-law-in-lean). It makes a proposed check answer for the information it discards. Here a single fact, whether the destination is in the same quotation, settles the comparison once we supply the reading. It cannot by itself get a claimant to the right rule or a tenant to the right valuer.
