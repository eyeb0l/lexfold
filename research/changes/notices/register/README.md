# Five notices with the same flags

Five XML notices describe “words substituted”. Each gives `RequiresApplied="true"`, `Applied="false"` and `Prospective="true"`, with a blank qualification and no date in the commencement fields. At all five destinations the passage still reads as it did in the earlier edition. **Should an editor make the substitution?**

| Notices | What the additional sources tell us |
| --- | --- |
| 1–2 · Tax payments | Leave both references to section 9 in place on the evidence checked. Parliament [repealed Schedule 14](https://www.legislation.gov.uk/ukpga/2026/11/section/258/enacted#section-258-6) on 18 March 2026. It had been [due to start](https://www.legislation.gov.uk/uksi/2024/422/made) on 6 April. |
| 11 · Job applicants | Keep the question open. [Section 70(2)–(3)](https://www.legislation.gov.uk/ukpga/2017/16/part/3/2026-12-01) allows different appointment dates. We found no appointment for the additional reference to section 49C(12). |
| 16–17 · Environmental information | For a new case outside the savings, read both provisions with section 78A added. [Section 88(11)–(12)(c)](https://www.legislation.gov.uk/ukpga/2025/18/section/88/enacted) [commenced on 5 September 2025](https://www.legislation.gov.uk/uksi/2025/996/made). |

The question uses a deliberately narrow set of inputs. Match the XML type, `RequiresApplied` and **all** `InForce` attributes, then check whether the old words remain. A rule restricted to those observations and forced to choose yes or no must disagree with one of the two pairs above, conditional on these legal readings. The pairs represent two legal events. This observation supplies no general error rate. The environmental regulation even contains [two later edits](https://www.legislation.gov.uk/ukpga/2025/18/section/70/enacted) in paragraph (6). A comparison of the regulation as a whole misses the difference.

## What we counted

Following the [selection protocol](../protocol.md), the [register](results.json) covers all 23 target effects in the [earlier audit](../../audit.json). The 11 destination files include seven with matching wording, three with differences and one where a comparison was unresolved. Fourteen source instruments give 14 groups of reasons, tests and primary references. The [two additional readings](readings.json) extend the [tax appointment check](../../../draft_review/baselines/README.md) to both subsections and follow the [environmental comparison](../../masked.md). The other groups come from [contributions](../contributions/README.md), [planning and suspension](../planning/README.md), [commencement](../commencement/README.md) and [procurement](../procurement/README.md).

* Fifteen effects carry a prospective flag and nine carry a date. Notice 8 carries both. Its separate entries include the appointment of 6 April 2014. Retain the dates, their qualifications and the publisher’s notes together.
* The two express ranges in 12 and 23 supply two endpoints each. The 25 target references resolve to 23 distinct target URIs. Nineteen have matching elements in the January XML and 16 in December. The three missing in December alone are regulation 84(4)–(6) of the Public Contracts Regulations 2015. Presence here requires the exact `id` and `IdURI` on one element. A present paragraph can still contain repeal dots.
* Each of the 125 pairs has the same ordered sequence of parsed notices, including the 52 pairs with none. Fourteen selected effects have a `Modified` calendar date after 1 January 2025. The two tax substitutions show 30 March 2026, twelve days after repeal. Both editions were retrieved on 13 December 2026. They cannot tell us what the website showed readers in January 2025.

### Two checks outside the 23

These are follow-up checks of the measurement. We made no legal assessments of the additional entries.

Each edition carries 1,150 appearances in 73 responses, including effects elsewhere in the instrument. Grouping by `EffectId` gives 475 labels. Grouping by `URI` gives 480 addresses. Five labels each have two addresses in the entries for the Universal Credit Regulations’ table of contents. In 20 addresses the final segment differs from the identifier. Keep both fields when comparing records.

Of 480 addresses, 468 have a `Modified` timestamp. Five give 7 December 2026, after **both** edition dates. One such effect concerns paragraph 61D of Schedule 1 to the Freedom of Information (Scotland) Act 2002. It accompanied a request for section 21. None of the five addresses or repeated labels enters the 23. These dates are fields in the records. We cannot date editorial decisions from them.

## Reproduce

From the repository root, with Python 3.11 or later and no network access, run

```sh
python3 -B -S research/changes/notices/register/verify.py
python3 -B -S -m unittest discover -s research/changes/notices/register -p 'test_register.py'
```

[Selection](records.py) checks frozen inputs and all 250 responses. It compares parsed nodes including text, child order and attributes, ignoring attribute order and whitespace outside each notice. Only the requested URI or a descendant inside `AffectedProvisions` qualifies. A range contributes its explicit endpoints. We do not expand it. [Substitutions](substitutions.py) compares the full targeted passages with the instructions applied once. It folds whitespace after joining inline content. [Verification](verify.py) retains every earlier field and links each notice to a reading by that group’s first ordinal. The `related` numbers also refer to group starts. They join studies of the same target and the two sides of the procurement saving. `setting` is an editorial judgement.

The checks test the observations behind the readings. They cannot establish the absence of every possible saving or commencement order. The four sibling studies retain their own source tests. To revise the edition, review new inputs and their digests before running the verifier with `--write`.
