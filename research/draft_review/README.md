# A second reading of seven draft clauses

[The review](review.json) stands beside the seven original drafts. The source texts for the exercise are the editions used for the comparisons at **1 January 2025**. The events are hypothetical unless identified as a published decision. Two wording changes are suggested for consideration. Neither amounts to an opinion that a court would read the existing draft differently. Five further cases challenge the use of the comparisons outside their original limits.

## Run the tests

From the repository root, with Python 3.10 or later and the standard library, run both commands offline.

```sh
python3 -B research/draft_review/verify.py
python3 -B -m unittest discover -s research/draft_review -p 'test_*.py'
```

[The verifier](verify.py) checks the SHA-256 digest of the text of each unchanged draft. It tries the two substitutions in memory, records the resulting digests and leaves the drafts intact. The digest of the review itself and the results appear in [results.json](results.json). The optional `--record` flag replaces that file after review. [The negative tests](test_review.py) change draft wording, citation targets, source wording, dates, eligibility and amounts. An altered number or unsupported passage must fail even if the example still looks plausible. These are regression cases. There has been no independent legal review, reader trial or fresh Lean run in this directory.

| Draft | Independent comparison | What still has to be supplied |
| --- | --- | --- |
| TX-D1 | Adjust the same £4,100 three ways and run both [earlier thresholds](../work/verify_rules.py) in pence. | Which amounts are included under section 59A(8). No instalment allocation or live tax calculation is tested. |
| DR-INF-01 | Count working days after each candidate receipt in January. Check against the [calendar study](../models/clocks/dates.csv) and [earlier review functions](../information/test_refactors.py). Change promptness separately. | Whether a message is a qualifying written representation. The earlier functions take that classification as given. |
| CJ-D1 | Test the recipient before applying the personal service row. Compare the [earlier clocks](../work/verify_rules.py) only on their assumed valid route. | The company, the officer’s role, the court order and the absence of another route. An unknown role requires review. |
| DR-CON-01 | Compare the dates obtained from availability and receipt against both [earlier calculations](../information/test_refactors.py). In the open cases the same absent receipt coexists with different answers under section 24(6). | Genuine availability for agreed collection, continuing nonconformity, legally effective receipt and which remedies are open. |
| HOU-D1 | Check the independent paragraph 4(c) period and both sides of day 30 using the [deposit comparison](../models/place/experiments.py). | The example assumes an effective conversion. The program leaves signing on the deadline, exceptions and the effect of applying money after a duty accrued unresolved. |
| PLN-D1 | Rank the timed events and run the [recording comparison](../models/place/experiments.py) on either side of the notice. Dropping evidence that predates the hypothetical change loses the valid case. | Valid English consent and notice, authority to write, the contents of the statement and no alternative access route. A date without reliable order gives no positive answer. |
| DR-SENT-01 | Compare the [earlier schedule boundaries](../models/convictions/results.json) with the two first rows extracted from the 2019 schedule. Reverse the records and keep each age attached to its offence. | Only the two specified dates, ages and ordinary conditional discharges are tested. The age comparison extends beyond the earlier adult-only calculation. No surcharge payable is computed. |

The EIR and CPR calendar checks cover the stated January to March examples only. The holiday calendar comes from the [retained publication](../models/clocks/evidence/publications.json). Good Friday and Christmas Day do not intervene. The EIR comparison uses working days across the UK. The court illustration uses the London place of service. A failure of promptness can arise before the numerical limit.

## Sources and provenance

Every entry in the review has a public link, a pinpoint and its evidential purpose. [Source checks](sources.py) compare those URLs, the edition identifiers, the stored body digests and relevant passages. The 32 uses refer to 31 different sources. A shared calendar serves two comparisons. Identifiers in the results refer to CLML elements and can differ from the public website’s fragment identifiers.

The existing [changes](../changes/evidence/manifest.json), [formal](../formal/evidence/manifest.json), [housing](../housing/evidence/manifest.json), [place](../models/place/evidence/manifest.json), [clocks](../models/clocks/evidence/publications.json) and [conviction](../models/convictions/evidence/manifest.json) collections supply most material. The [corpus catalogue](../../data/instruments.csv) gives the source and digest of the full Sentencing Act but no retrieval timestamp. That field is left null. The [two additional CPR captures](evidence/manifest.json) and the [Medway notice extract](evidence/medway.json) were taken on **13 December 2026**. The Ministry’s Practice Direction and HMRC manual are later publication checks, separate from the dated legislation.

The Medway record retains paragraphs 24–25 on page 4. The full PDF, normalised page and extract each have a digest. Only the extract can be rechecked offline. To acquire a fresh copy of the record at a new path, [the optional capture](medway.py) uses curl and pypdf 6.16.1. It keeps the PDF in memory.

```sh
python3 -B research/draft_review/medway.py /tmp/medway-new-observation.json
```

The checks establish the selected text and the tested consequences of the stated assumptions. They cannot determine a disputed fact or show that the two readings exhaust the law. Contains public sector information from The National Archives, HMRC, the Ministry of Justice, GOV.UK and the Information Commissioner’s Office licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
