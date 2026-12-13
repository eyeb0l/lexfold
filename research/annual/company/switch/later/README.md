# What does the third period inherit?

**After a claim in the first new period, I would keep the earlier costs in Step 1.** The stronger conclusion concerns Step 4. It deducts the previous **cumulative** amount. Restarting Step 1 while retaining that deduction can reduce the new base by more than the entire amount previously allowed under the old relief.

The difficult case is a company that elected and qualified in the first new period but made no claim then. A rule that works in the ordinary sequence can then count the same costs twice. I found no express provision reconciling the two steps for that case.

## Change one fact about Company B

[HMRC’s game](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec061100) takes two accounting periods to produce. Keep the costs but let development run into a third period. HMRC gives figures only through Step 2 of the second period. The dates, later calculations and third period below are our assumptions.

| Period | Worldwide costs | Amount left by the territorial test |
| --- | ---: | ---: |
| AP1, calendar 2025, old relief claimed | £1,000,000 | £900,000 European |
| AP2, January to June 2026, separate trade election under Part 14A | £1,000,000 | £600,000 UK |
| AP3, July to October 2026, same game | £1,000,000 | £950,000 UK |

Assume a continuing developer with three [separate periods of account](https://www.gov.uk/change-your-companys-year-end) coinciding with the accounting periods. Production had begun by 31 March 2025. The company meets the certification, spending and other conditions throughout and declares its separate trade. No divided period, excluded cost, retrospective change or other production complicates the figures. Apply the [reading of paragraph 21](../construction/README.md) that includes games and the [revised Step 2](https://www.legislation.gov.uk/ukpga/2026/11/section/32). The law is taken at 1 December 2026.

In AP1 the 80% cap limits the old additional deduction to £800,000. In AP2 the combined £1.5 million falls below the £1.6 million ceiling. Subtracting £800,000 gives £700,000 for the period. **If the company claimed in AP2, Step 4 in AP3 deducts £1.5 million.** The £700,000 has already had the old amount taken off.

| Step in AP3 | Keep AP1 in the total | Count only AP2 and AP3 |
| --- | ---: | ---: |
| 1. Worldwide costs | £3,000,000 | £2,000,000 |
| 2. Apply the territorial tests | £2,450,000 | £1,550,000 |
| 3. Cap at 80% of Step 1 | £2,400,000 | £1,550,000 |
| 4. Subtract £1,500,000 | **£900,000** | **£50,000** |

These are amounts of qualifying expenditure. Both results are positive. A check that only flagged negative amounts would miss the £850,000 difference.

Why at least £800,000? Adding AP1 raises the two limits at Step 3 by £900,000 and £800,000 respectively. Whichever limit binds, the smaller of the two rises by at least £800,000. Step 4 subtracts the same amount in each column. This argument works with any non-negative costs under these assumptions, replacing £800,000 with the old capped amount.

## What supports carrying the costs?

[Section 1179CA](https://www.legislation.gov.uk/ukpga/2009/4/section/1179CA) requires a total across all periods. The subtotal through AP2 already includes AP1 under [paragraph 21(3)](https://www.legislation.gov.uk/ukpga/2024/3/schedule/2/part/5). One can include that subtotal once in AP3 without treating the company as incurring the old expenditure again. Step 4 expressly uses the amount that **was** qualifying expenditure to date for the last period of entitlement and claim. On this reading the two totals cover the same history up to the previous claim.

The objection is substantial. Step 1 never instructs anyone to reuse an earlier subtotal. Section 1179CA(2) defines the expenditure **for a period**. The AP1 costs were brought into account under the old legislation. [Section 1179BB(3)](https://www.legislation.gov.uk/ukpga/2009/4/section/1179BB) and paragraph 20(5) use those costs to find a difference in AP2. Paragraph 21(3) changes a reference in Step 1 expressly for AP2. It does not assign the AP1 costs to AP2 under section 1179CA(2). Paragraph 24A expressly contemplates later periods, but only when filtering a total already established.

Extending both modifications wholesale to AP3 would fail. It would replace the £1.5 million subtraction with £800,000 even after a claim and repeat the £700,000 already used. The distinction is between retaining the result of the AP2 calculation and applying the substitutions again.

I give greater weight to the matching histories. Step 4 has the specific function of removing the previous cumulative amount from the new one. Nothing changes the game, trade or eligibility between AP2 and AP3. The [later Bill notes, paragraph 14](https://publications.parliament.uk/pa/bills/cbill/59-01/0342/en/240342en.pdf#page=67) expressly envisage later claims taking account of earlier costs across the switch. Together these support retaining the subtotal, although the Act never says to reuse it. The [proposition ledger](propositions.md) gives the limits of this reasoning.

## Leave the election in place but remove the AP2 claim

Suppose an omission left a valid election, the required certificates and all other facts establishing entitlement intact. No amendment has added a claim. Paragraph 21(2) still selects AP2 by the first **entitlement**. The normal Step 4 finds no earlier **claim for an expenditure credit**. AP1 involved an additional deduction. The substitution of that deduction for the previous credit calculation in paragraph 21(4) is expressly for AP2.

* Reading Step 4 without a deduction gives £2.4 million with AP1 included, or £1.55 million without it. The first result includes £800,000 already allowed.
* Preserving both the AP1 costs and an £800,000 opening deduction until a credit is actually claimed gives £1.6 million. This equals £700,000 plus £900,000 from the ordinary sequence. It fits the information HMRC asks for at [QE8](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec081400). I cannot find the instruction extending paragraph 21(4) that far.

A previous Step 1 subtotal exists on entitlement alone. There is no comparable past credit claim to inherit. I would seek express clarification of both rules before implementing the second case. Deliberately arranging a larger credit raises [section 1179CI](https://www.legislation.gov.uk/ukpga/2009/4/section/1179CI). This comparison assumes no such arrangement. It gives no filing advice or estimate of tax payable.

## Check the work

From this directory with Python 3.10 or later, run the following commands.

```sh
python3 -B -S ../verify.py
python3 -B -S ../inputs/fields.py
python3 -B -S compare.py
python3 -B -S -m unittest test_later
```

The [comparison](compare.py) checks the statutory anchors, reporting instructions and earlier calculation against archived material. The [register](results.json) records fingerprints and conditional amounts. For completeness it also subtracts the old £800,000 after excluding the costs that generated it. This deliberately mismatched control gives £750,000 and has no suggested legal basis. The [tests](test_later.py) change the period and claim conditions, preserve fractions and signed results, and compare 3,375 small histories with a separate calculation in fifths. They cannot select a legal reading.
