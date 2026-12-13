# A penny and a day

Start with £5,000 of income tax assessed and £4,000 deducted at source. The difference is £1,000. Add one penny to **both** figures. The difference is still £1,000, yet the answer to a question about payments on account has changed.

We followed this example from an Act of Parliament into HMRC’s published spreadsheets. In three versions of a test workbook the instruction a person can read disagrees with the formula a spreadsheet would use. The formula has the stronger case.

## Which amount has to reach £1,000?

Take an ordinary UK income tax assessment for the previous year. Assume the deductions have already been adjusted as the law requires. [Section 59A(1) of the Taxes Management Act 1970](https://www.legislation.gov.uk/ukpga/1970/9/section/59A/2025-01-01) distinguishes the **assessed amount** from the **relevant amount**, the excess over those deductions. It tests the excess twice. How much remains? What fraction of the assessment is that?

The [1996 Regulations](https://www.legislation.gov.uk/uksi/1996/1654/made) started with £500 and one quarter. [Regulation 2 of the 1997 amendment](https://www.legislation.gov.uk/uksi/1997/2491/made) changed the denominator to five. [Regulations 1 and 2 of the 2008 amendment](https://www.legislation.gov.uk/uksi/2008/838/made) raised the amount to £1,000 for 2009–10 onwards. Both minima include equality. These are the values at the study date, 1 January 2025.

| Assessed | Deducted | Excess | Result under section 59A(1) |
| --- | --- | --- | --- |
| £5,000 | £4,000 | £1,000 | Meets both minima exactly |
| £5,000.01 | £4,000.01 | £1,000 | Misses one fifth |
| £2,000 | £1,500 | £500 | Misses £1,000 |

The first two rows show why a rounded percentage is unsafe. Five times the excess in the second row is one penny short of the assessment. Rounding one fifth down before comparing would give the opposite answer.

The last row catches a different mistake. Read the parenthesis in [the printed 2008 instrument, page 1](https://www.legislation.gov.uk/uksi/2008/838/pdfs/uksi_20080838_en.pdf). It calls the figure prescribed by regulation 3 the “assessed amount”. But the amending instruction substitutes one sum for another. Regulation 3 still points to paragraph (c) of the Act, where the excess is tested. The explanatory note on page 2 also speaks of tax outstanding.

On whole-penny figures, testing the assessed amount in place of the excess can give a different answer only between £1,000 and £4,999.95 assessed, inclusive. The largest possible excess below the cash limit is £999.99. Multiply that by five to see the upper bound. Above it, any whole-penny excess reaching a fifth already passes the cash test.

[Try the tax examples](rules.html#tax) · [Read the proposed regulation](TX-D1.html)

## The instruction and the formula

Two HMRC manuals use different words. [SAM121490](https://www.gov.uk/hmrc-internal-manuals/self-assessment-manual/sam121490) excludes “80 per cent or more” deducted. [SALF303](https://www.gov.uk/hmrc-internal-manuals/self-assessment-legal-framework/salf303) says “more than 80%”. Holding the inputs fixed, only the latter preserves equality. The [paper calculation for 2023–24, page 26](https://assets.publishing.service.gov.uk/media/667978b77cca63d35059c885/SA110-Notes-2024.pdf#page=26) agrees with SALF303. It checks whether A356 falls below A358.

The first assessment at which excluding exactly 80% deducted can change the answer is £5,000. Thereafter, exact equality is possible only at multiples of five pence. **No single assessment can expose both this error and the gross-amount error.** Even a tester willing to try every deduction needs at least two assessments.

We then examined the test case generators in HMRC’s [2025 developer release](https://www.gov.uk/government/publications/self-assessment-technical-specifications-2025-for-individual-returns) and [2026 release](https://www.gov.uk/government/publications/self-assessment-technical-specifications-2026-for-individual-returns). Look at the sheet called **POAs (c13)**. The files mark it as hidden in versions 2.4.0 and 1.5.4 and visible in 2.4.1.

- Cells **E63 and E64** describe a zero payment if the difference between boxes c13.13 and c13.11 equals zero.
- Cell **I71** tests whether I51 **exceeds** I42. The formula at I51 calculates 20% of I48 once the cash minimum is met. Both published Stage 13 specifications also use a strict comparison.

Suppose the balance in I42 is £1,000, the total in I48 is £5,000 and there is no claim to reduce payments. The label points to zero. The formula continues to a £500 instalment. Increase I48 to £6,000 while leaving I42 at £1,000. The label read literally now lets payment through. The formula stops it.

The test files are later observations, inspected on 13 December 2026. We read their stored text and formulae without running macros or submitting a return. The figures above test the comparison in isolation. We have no evidence of an incorrect bill. The immediate case is for correcting the label and reconciling the manuals, then checking the live calculation with controlled inputs. [The tax proposal](TX-01.html) sets out when to stop.

There is another reason to keep the calculation separate from its inputs. [Finance Act 2025, Schedule 10 paragraph 9](https://www.legislation.gov.uk/ukpga/2025/8/schedule/10/enacted) generally treats a temporary repatriation facility charge as income tax but expressly excludes it from section 59A. In the 2026 developer release, the calculation identifies that charge as c9.39h. Stage 13 subtracts it when constructing **both** c13.11 and c13.12. A comparison can remain unchanged while the work needed to supply its figures changes.

## The watch that stopped twice

In [Example 21 of the March 2015 business guidance, page 46](https://www.flintshire.gov.uk/en/PDFFiles/Business-AdviceGuidance/Guidance-for-Business-Consumer-Rights-Act.pdf#page=46), a customer asks for a watch to be repaired on day 25. The watch comes back two weeks later and stops again after two days. The guide gives the customer five more days to reject it.

An incorrect rule that **always** gives seven days after receipt passes that example. Move just the request to day 23 and keep receipt on day 39. The shortcut now takes a day away.

Under [section 22(6)–(8) of the Consumer Rights Act 2015](https://www.legislation.gov.uk/ukpga/2015/15/section/22/2025-01-01), the pause includes the request or agreement day and the day the consumer receives the goods in response. If the goods still do not conform, compare the extended deadline with seven days after receipt. Take the later date.

| Request day | Days already used | Days remaining from the original 30 | Last day if received on day 39 |
| --- | --- | --- | --- |
| 23 | 22 | 8 | 47 |
| 24 | 23 | 7 | 46 |
| 25 | 24 | 6 | 46 |

The day of receipt moves the deadline but cannot change which calculation wins. A day-24 request always produces a tie. A day-one request leaves all 30 days unused. **Twenty-three days** is therefore the largest loss from giving every customer just seven. This is a mathematical limit. We have no estimate of how often anyone loses time in practice. Both the [explanatory notes, paragraphs 130–131](https://www.legislation.gov.uk/ukpga/2015/15/section/22/notes) and [Northern Ireland’s consumer guide](https://www.nidirect.gov.uk/articles/buying-goods-and-services) already describe the longer period.

This example assumes the watch remained defective. The calculation covers one qualifying attempt during a running period. Day one follows the last relevant event under section 22(3), which may include notice of installation. Perishable goods can have a shorter period. [The commencement order, articles 3 and 6](https://www.legislation.gov.uk/uksi/2015/1630/made) preserves earlier contracts. [Section 19](https://www.legislation.gov.uk/ukpga/2015/15/section/19/2025-01-01) governs when the remedy exists and [section 20](https://www.legislation.gov.uk/ukpga/2015/15/section/20/2025-01-01) governs its exercise. If nothing has arrived, the return date is unknown. [Section 23](https://www.legislation.gov.uk/ukpga/2015/15/section/23/2025-01-01) still requires attention to reasonable time and significant inconvenience.

[Change the dates](rules.html#repair) · [Read the proposed wording](DR-CON-01.html)

## What the proofs settle

[Lexifina’s account of its US case-law project](https://lexifina.com/blog/formalizing-all-us-case-law-in-lean) suggested a discipline for this exercise. Keep the claim separate from its proof, preserve the source passage and deliberately break the rule to see whether the check notices.

We wrote two versions of each calculation in Lean. One tax version multiplies the excess by five, the other calculates the smallest qualifying number of pence. One repair version adds a day for each day of the wait, the other measures the interval directly. The proofs cover every input meeting their stated mathematical conditions.

Six checking programs accepted the same set of 19 exported statements and proofs. We also compared the Lean calculations with Python on 64,251 tax inputs and 29,435 repair histories. All 12 deliberately altered rules changed a worked answer and broke a named proof. For each one, Lean also proved that the original claim was false under the altered rule.

The interpretation still belongs to the reader. A wrong choice of statutory input can survive every arithmetic test. The [research materials](downloads.html) include the source extracts, the spreadsheet cells, the exact statements and instructions for rerunning the checks.
