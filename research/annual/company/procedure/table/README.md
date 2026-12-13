# What Table 1 asks for

**All three versions require the British Film Institute certificate reference number and the certificate(s) for each film or video game in the [filing examples](../protocol.md).** On 20 March 2025 the company also had to explain any difference between the production name and the name on the certificate. That item disappeared for claims made from 15 April 2025.

This entry says nothing about a certificate having effect at upload or filing. Its wording alone cannot settle eligibility, the effect of a form instruction or what HMRC’s service accepts. The manual’s filing-day test is a separate proposition.

## Which text applies?

[SI 2024/320](https://www.legislation.gov.uk/uksi/2024/320/pdfs/uksi_20240320_en.pdf) commenced on 1 April 2024. Under regulation 2(1) a claim is invalid unless the Table 1 information is provided to a Revenue and Customs officer by the date the company makes or amends the claim under paragraph 83W. The later instruments say “claims made”. We compare **first claims** and leave the treatment of amendments to earlier claims open.

| First claim in this study | Archived version | Reason |
| --- | --- | --- |
| 20 March to 14 April 2025 | [19 March 2025](https://www.legislation.gov.uk/uksi/2024/320/2025-03-19/data.xml) | Its version interval includes 20 March. The table agrees with the as-made text. SI 2025/383 was made on 24 March. |
| 15 April 2025 to 5 April 2026 | [15 April 2025](https://www.legislation.gov.uk/uksi/2024/320/2025-04-15/data.xml) | [SI 2025/383](https://www.legislation.gov.uk/uksi/2025/383/pdfs/uksi_20250383_en.pdf), regulation 1, sets both commencement and claim application at 15 April 2025. |
| 6 April to 1 December 2026 | [1 December 2026](https://www.legislation.gov.uk/uksi/2024/320/2026-12-01/data.xml) | [SI 2026/249](https://www.legislation.gov.uk/uksi/2026/249/pdfs/uksi_20260249_en.pdf), regulation 1, commences on **1 April** and applies to claims made from **6 April**. The revision date alone gives the wrong answer for five days. |

### What changed?

**March 2025.** On printed pages 3–4 the topic is **Complete for every individual production**. Paragraph (h) in **Specified information** covers expenditure credits and named reliefs, including Film Tax Relief and Video Games Tax Relief. Items (i)–(iii) give the reference, certificate(s) and conditional explanation. Other entries cover company, officer and adviser details, relief types and counts, production name, pre-production start, any abandonment date, computation and expenditure information, totals per relief type and company-level credit redemption.

The as-made XML nests both tables inside Schedule paragraph 2. Dated versions place them after it. Paragraph 2 concerns connected parties and Table 2. Regulation 2(1) and Schedule paragraph 1 independently require Table 1. The Schedule title ends “creative claims”, while regulation 2’s heading and some later descriptions use “creative industry claims”.

**SI 2025/383, regulations 3–6.** Removing the count per relief type leaves “and” in claim details (a). Regulation 6 adds status at (ba), inserts “and” after “computation” at (d), changes theatre, orchestra and exhibition details and replaces the per-relief topics with production figures at (i) and (j). Paragraph (k) covers certified low-budget films. A new topic covers additional visual effects credit. Outside Table 1, regulation 4(c) corrects “section 117CA” to “section 1179CA” in regulation 2(4)(b), a Step 1 reference. The original table’s notes on Steps 4 and 5 already use 1179CA.

**SI 2026/249, regulations 3–4.** Claim details gain questions about earlier claims and a proposed Part 13 claim. The company-level credit topic goes. Schedule paragraph 1(5)(a) uses section 1179AA for “production” under Parts 14A to 15B. The highest-value rule concerns Parts 15C to 15E. For 11 or more productions it selects the ten largest additional deductions, with specified summaries for the rest. The amendments adjust (e), (f), (g) and (j), leaving (h) untouched.

### The missing word

Regulation 6(3)(f)(i) of SI 2025/383 quotes **“Children’s Television Relief”**. The original says **“Children’s Television Tax Relief”**. The missing word prevents exact substitution. The revision reads “for films, television programmes and video games:”. Either opening covers these examples. Separate instructions in (ii) and (iii) remove the final “and” and the mismatch explanation. Both certificate fields survive.

The [register](findings.json) preserves the unmatched strings and four other differences. Regulation 6(5) uses hyphens for two en dashes. At 6(3)(e)(ii) the revision drops a full stop before the inserted “, and”. Regulations 4(d) and (e) both supply “; and” and the revision has one. These comparisons document editorial choices without deciding their legal effect.

HMRC’s [2024 memorandum](https://www.legislation.gov.uk/uksi/2024/320/pdfs/uksiem_20240320_en_001.pdf) at 5.1–5.2 describes online collation and risk assessment. The [2025 memorandum](https://www.legislation.gov.uk/uksi/2025/383/pdfs/uksiem_20250383_en_001.pdf) at 5.4 describes automatic totals from production data and at 11.1 identifies 6(3)(f)(i) as the response to the Committee’s drafting objection. The [2026 memorandum](https://www.legislation.gov.uk/uksi/2026/249/pdfs/uksiem_20260249_en_001.pdf) at 5.1–5.6 links the changes to duplication with CT600P, risk assessment and the burden on cultural claimants.

## Reproduce offline

From here with Python 3.10 or newer, the first two commands need only the standard library. The third needs pypdf and pypdfium2.

```sh
python3 -B -S verify.py
python3 -B -S test_table.py
python3 -B verify.py --print-check
```

The [verifier](verify.py) checks [archive hashes](../evidence/manifest.json), compares March with the original and applies each amendment to its predecessor. It compares ordered topics and labels, regulations 1, 1A where present and 2, and both Schedule paragraphs. It normalises spacing and excludes footnote markers and marked deletion dots. In the register dots separate nested labels and `null` denotes omission. Use `--record` only for a deliberate refresh.

The [18 tests](test_table.py) include changed dates, moved or qualified fields and silent repairs. The [optional check](printed.py) reads 32 passages in the instruments and eight in the [memoranda](../electronic/evidence/manifest.json) with each engine, ignoring white space. It checks selected PDF text, without comparing page images.
