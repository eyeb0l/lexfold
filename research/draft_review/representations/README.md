# What can a dated email prove?

The [article](essay.md) starts with an actual review. These notes separate the findings in the notices, our interpretation, the calendar arithmetic and a later change of authority. [Results](results.json) give the dates in a reusable form.

## The question before the clock starts

[Regulation 11 on 1 January 2025](https://www.legislation.gov.uk/uksi/2004/3391/regulation/11/2025-01-01) asks four different questions. The words of the provision are the same in [the December 2026 comparison](https://www.legislation.gov.uk/uksi/2004/3391/regulation/11/2026-12-01).

1. Does the applicant perceive a failure to comply in relation to the request? They may be wrong on the merits.
2. Did they make representations about that request in writing, no later than 40 working days after the day on which they believed the authority failed to comply? That belief need not arise when the authority sends its first answer.
3. When did the authority receive the qualifying representations? This starts the review obligation. The officer's later acknowledgement can supply evidence of receipt.
4. Did the authority notify the applicant as soon as possible and within 40 working days after receipt? A notice within the outer limit can still be too late.

This is the 2004 UK regime as applied to an English county council. Check [regulation 2(3)](https://www.legislation.gov.uk/uksi/2004/3391/regulation/2/2025-01-01) before applying it elsewhere. [Scottish regulation 16](https://www.legislation.gov.uk/ssi/2004/520/regulation/16/2025-01-01) has different triggers for the applicant and a 20-working-day outer limit for the authority.

The [code, Part XII paragraphs 60–63](https://ico.org.uk/media2/aufidefk/environmental_information_regulations_code_of_practice.pdf#page=20), is guidance under regulation 16 of the UK regulations. A written objection can trigger a review even if the author never uses the word “review”. The code encourages acknowledgement and a target date. Neither a label on a file nor a date set by a case officer can determine the statutory issue.

## What happened in Warwickshire

[IC-382353-T9V0, 21 November 2025](https://ico.org.uk/media2/c0kbv2ra/ic-382353-t9v0.pdf) gives the chronology at paragraphs 7–9. The Commissioner found that the council's refusal was late and missing a reason, and that its review response was late. There was no dispute over whether the council held the requested information. Read paragraphs 1–6, 15–25 and 28–34 together. Treating this as a failure to supply information known to exist would misstate the findings.

* **11 February.** The applicant warned of a possible review and objected to uncertainty over the reply. The published summary cannot determine whether either message was itself sufficient.
* **14 February.** The applicant expressed dissatisfaction. We test same-day receipt as a possibility. The council acknowledged this email on 20 February. That is consistent with earlier receipt.
* **20 February.** The applicant expressly sought a review of the delay and the council acknowledged it the same day. Paragraphs 28 and 33–34 identify this request. Anything earlier would only strengthen the finding of lateness.
* **11 March.** The council answered the underlying request. Its own review response used this as the starting date. Paragraph 31 accepts that there can be good reasons to wait for that response before completing a full review. Paragraphs 32–33 explain why waiting did not solve the timing problem on these facts.
* **13–14 March.** The applicant asked for clarification before the review proceeded. The council reported receipt in its legal team on 14 March. Compare the two accounts of referral on [20 February and 11 March, paragraph 9](https://ico.org.uk/media2/c0kbv2ra/ic-382353-t9v0.pdf#page=3). We cannot verify when the file was passed on. We include that as a possible input to a data system. The notice does not say the council adopted that date as the statutory trigger.
* **25 April.** The council dealt with the original complaint and the later points together. The Commissioner would have separated them. We use the response date in paragraphs 9, 20 and 34 as the notification date. There is no independent delivery record here.

### Why four dates are useful

Compute day 40 after each candidate. A date of notification on or before day 40 passes the outer limit. Equivalently, fewer than 40 working dates intervene strictly between receipt and notification. The latter test works even on a Sunday immediately after the fortieth working date. Use [regulation 2(1)](https://www.legislation.gov.uk/uksi/2004/3391/regulation/2/2025-01-01) and [section 10(6)](https://www.legislation.gov.uk/ukpga/2000/36/section/10/2025-01-01). The [calendar study](../../models/clocks/README.md) checks the UK holidays and the general equivalence in Lean.

Counting backwards, a reply on 25 April passes the outer limit exactly when receipt is on or after 25 February, up to and including 25 April. We tried all 103 possible receipt dates from the original request date through that reply, comparing day 40 and day 41 with the [published series](../../models/clocks/dates.csv). We also tried all 64 notification dates from the last candidate trigger through the day after the last deadline.

| Which two starts are being compared? | Only notification dates giving different answers, inclusive | Working dates |
| --- | --- | ---: |
| 14 February and 20 February | 15–22 April | 4 |
| 20 February and 11 March | 23 April–12 May | 13 |
| 11 March and 14 March | 13–15 May | 3 |

A three-question test could ask about **17 April, 25 April and 13 May**. For each question, keep the four candidate dates fixed and ask only whether the notification clears the 40-day limit. Each adjacent pair needs a date from its own row. The intervals are disjoint and a date from each row distinguishes all four columns. There are 8 × 20 × 3 = 480 minimum sets of dates, of which 4 × 13 × 3 = 156 use working dates only. The tests enumerate every pair and triple in the 64-day window independently. These are possible inputs to an arithmetic test. The exercise makes no claim that a council would notify on a holiday or that every other aspect of the file could remain unchanged.

## How far can the notices take us?

These were targeted searches for objections, mixed messages and later treatment. They cannot estimate prevalence. The notices record the Commissioner's view on the correspondence. We did not inspect the parties' files.

| Notice | What to compare |
| --- | --- |
| [Medway, FER0655721, paragraphs 24–25](https://ico.org.uk/media2/migrated/decision-notices/2013760/fer0655721.pdf#page=4) | An objection to the response counted without an express review request. The original PDF still matched the [earlier check](../evidence/medway.json) by SHA-256 on 13 December 2026. It cannot establish what the Warwickshire emails said. |
| [Manchester, FER0889890, paragraphs 11–13](https://ico.org.uk/media2/migrated/decision-notices/2617910/fer0889890.pdf#page=3) and [75–77](https://ico.org.uk/media2/migrated/decision-notices/2617910/fer0889890.pdf#page=15) | Representations on 20 April 2019, an explicit request on 12 July, acknowledgement on 13 August and review on 2 October. Even ignoring every holiday, at most 36 weekdays followed the acknowledgement through the response. Using it as receipt could not explain the finding that the 40-day limit was exceeded. The [register](https://ico.org.uk/action-weve-taken/decision-notices/2020/06/fer0889890/) records a withdrawn appeal. |
| [Lambeth, IC-115239-N9H0, paragraphs 9–10](https://ico.org.uk/media2/migrated/decision-notices/4021774/ic-115239-n9h0.pdf#page=3) and [24–28](https://ico.org.uk/media2/migrated/decision-notices/4021774/ic-115239-n9h0.pdf#page=7) | Proposing a list to clarify which scheme was meant did not dispose of the request to revisit an earlier decision. The finding concerns the adequacy of the review under regulation 11(3). It cannot tell us how to classify every additional question in a mixed message. |
| [Rhondda, IC-279045-D6B3, paragraphs 10–15](https://ico.org.uk/media2/migrated/decision-notices/4030189/ic-279045-d6b3.pdf#page=4) and [62–66](https://ico.org.uk/media2/migrated/decision-notices/4030189/ic-279045-d6b3.pdf#page=11) | The finding concerns the objection to the second response on 1 December 2023. The authority sought more detail. The applicant was reluctant to repeat it. We use the date repeated in paragraphs 12 and 62. We preserve the five-digit year in paragraph 10 as printed and exclude it from arithmetic. |

## The appeal that changed one question

Paragraphs 19–20 of [Warwickshire](https://ico.org.uk/media2/c0kbv2ra/ic-382353-t9v0.pdf#page=6) expressly consider the Upper Tribunal's approach in O’Hanlon. Three events in that case are easy to confuse.

1. The Health and Safety Executive received the request on **27 April 2020** and first answered it under the Freedom of Information Act on 6 May. It came to hold two relevant contravention letters on **15 May** and **26 August**. The applicant also asked for review on 15 May. Nothing here establishes the order of events within that day. See [the Upper Tribunal's directions, paragraph 2](https://assets.publishing.service.gov.uk/media/6867ecc281dd8f70f5de3b6a/UA-2023-000436-GIA.pdf#page=3), and [the regulator's notice, paragraphs 8–12](https://ico.org.uk/media2/migrated/decision-notices/4018592/ic-69441-c4s5.pdf#page=3).
2. On **5 August 2021** the Executive told the regulator it had reconsidered its answer. Its fresh response to the applicant was dated **9 August**. [The notice, paragraphs 11–14](https://ico.org.uk/media2/migrated/decision-notices/4018592/ic-69441-c4s5.pdf#page=4), treats this as the review despite the applicant still seeking one. [Paragraphs 51–53](https://ico.org.uk/media2/migrated/decision-notices/4018592/ic-69441-c4s5.pdf#page=11) record a breach of regulation 11(4).
3. The [Upper Tribunal, paragraphs 45–46](https://assets.publishing.service.gov.uk/media/6867ecc281dd8f70f5de3b6a/UA-2023-000436-GIA.pdf#page=22), used **5 August** as the reconsideration date. The [Court of Appeal, paragraphs 9 and 17–18](https://caselaw.nationalarchives.gov.uk/ewca/civ/2026/838), refers to **9 August**. Both letters existed by either date. The appeal turns on the much earlier **27 April 2020**. The four-day difference has no bearing on that point.

On 1 July 2026 the Court of Appeal allowed the appeals. [Paragraphs 76–84](https://caselaw.nationalarchives.gov.uk/ewca/civ/2026/838) tie the procedure to the earlier request. On review of a refusal under [regulation 12(4)(a)](https://www.legislation.gov.uk/uksi/2004/3391/regulation/12/2025-01-01) the date for determining what was held and applying regulation 12(1) is receipt of that request. Paragraph 82 leaves the operation of the public interest test in such a case open. This finding is about the facts to which the test applies. Later evidence may still reveal what an authority held earlier.

In Warwickshire no evidence of new material had appeared by the review. In [Durham, paragraphs 77–79](https://ico.org.uk/media2/o24mmpif/ic-360117-m1z3.pdf#page=13), the council expressly confirmed that it had not created or held new material within scope between the request and review. The Commissioner compared the response deadline and review. In [the energy department case, paragraphs 18–21](https://ico.org.uk/media2/phgh4zxe/ic-375103-k5n8.pdf#page=6), the applicant invoked O’Hanlon. The Commissioner reported a stay and addressed different exceptions. We have no stay order here and infer no date or breadth for it.

### Follow the decision past its own page

On 13 December 2026 the [original notice entry](https://ico.org.uk/action-weve-taken/decision-notices/2021/09/ic-69441-c4s5/) reported an appeal allowed in part. The [Upper Tribunal page](https://www.gov.uk/administrative-appeals-tribunal-decisions/ohanlon-v-information-commissioner-and-health-and-safety-executive-2025-ukut-066-aac) recorded permission to appeal. Neither page's main text named EWCA Civ 838. The [review guidance](https://ico.org.uk/for-organisations/foi/freedom-of-information-and-environmental-information-regulations/internal-reviews-under-the-environmental-information-regulations-eir/) and [public interest guidance](https://ico.org.uk/for-organisations/foi/freedom-of-information-and-environmental-information-regulations/how-exceptions-and-the-public-interest-test-work-in-the-environmental-information-regulations/) both opened with the Court of Appeal ruling. [The information held guidance](https://ico.org.uk/for-organisations/foi/freedom-of-information-and-environmental-information-regulations/determining-whether-we-hold-environmental-information/) records a further update on 26 August 2026.

There is a reason to read those opening notices first. Under “What if the circumstances have changed?” the review guidance also mentions the time limit for answering a request. A mechanical 20-working-day cut-off would reach at least the first contravention letter. The Executive first held it only 18 **calendar** days after the request. The Executive had already answered by then. That is a test of how a general passage could mislead in isolation. The specific notice at the top directs the reader to receipt for regulation 12(4)(a).

## Consequence for DR-INF-01

Retain the [earlier amendment](../review.json) in proposed regulation 11(1). Its purpose is to avoid inviting insistence on a technical pleading. A reasonable reader could still understand “about the failure” to cover an ordinary expression of dissatisfaction. The cases do not prove that the proposed substitution would change the outcome.

Separately we would restore “Representations and reconsideration” as the heading. [O’Hanlon at paragraph 73](https://caselaw.nationalarchives.gov.uk/ewca/civ/2026/838) explains why a heading can assist a reader, and why the operative text matters more. The verifier applies this option after the earlier change in memory. The original draft, second reading and formal comparison remain intact. A pilot could test the acknowledgement and notice wording [before changing the statute](../../reassessment/actions/README.md).

## Reproduce the calculations

Run from the project root with Python 3.11 or later. No network service or browser is required.

~~~sh
python3 -B -S research/draft_review/representations/verify.py
python3 -B -S -m unittest discover -s research/draft_review/representations -p 'test_*.py'
~~~

An optional run evaluates **355 distinct receipt and answer pairs** in the existing [Lean definitions](../../models/clocks/Rules.lean). Four pairs occur in both sweeps. The program checks the version and commit, copies the definitions to a temporary directory and builds a dated test there. It adds no theorem. Follow the calendar study for the proofs themselves.

~~~sh
python3 -B -S research/draft_review/representations/verify.py --lean /path/to/lean-4.36.0/bin/lean
~~~

The [source records](sources.json) give the URL, local save time in UTC, size and digest of nine PDFs and six web pages. For a PDF we retain one-based page numbers, the digest of each selected page after whitespace normalisation, and its full dates in extraction order. For HTML we record the same information for the main text without scripts or styles. We used the official [Court of Appeal text](https://caselaw.nationalarchives.gov.uk/ewca/civ/2026/838) by direct reading. It is outside this byte comparison. No full judgments, notices or case correspondence are redistributed here.

To compare separate local copies, save the bodies under the filenames in the register and use Python with pypdf 6.16.1. A changed page can have different bytes for reasons unrelated to this study. Use the optional fresh observation output to investigate a mismatch.

~~~sh
python3 -B research/draft_review/representations/records.py /path/to/originals
python3 -B research/draft_review/representations/records.py /path/to/originals --out /path/to/new.json
~~~

We also cross-checked the dates on all 34 selected PDF pages with pypdfium2 5.7.1. Use the following option with both packages installed.

~~~sh
python3 -B research/draft_review/representations/records.py /path/to/originals --pdfium
~~~

The offline checks depend on those recorded observations and the legislative captures. They cannot authenticate unseen files or turn a disputed date of receipt into a fact. The legal readings, selection of relevant paragraphs and interpretation of the messages remain open to challenge.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
