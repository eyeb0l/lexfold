# Can the recorded inputs support the calculation?

The [article](essay.md) and [question set](protocol.md) concern **selected figures**. The example supplements HMRC’s Company B with a possible amount of earlier UK expenditure. It uses one company, one production and two consecutive periods. The new expenditure credit applies in the second. The earlier deduction is the only previous claim. No reallocation, exclusion, supply on unusual terms or dispute about classification changes the figures.

[The model](model/README.md) establishes a precise limit. Even supplying current UK expenditure in addition to the four expenditure totals still permits different answers. If earlier European expenditure is also supplied, the answer is fixed. The example was designed to distinguish the alternatives. It is no estimate of how often an issue arises.

## What do the instruments ask for?

The [2025 amendment, regulation 6(3)(g)](https://www.legislation.gov.uk/uksi/2025/383/pdfs/uksi_20250383_en.pdf#page=3) sets out the individual-production information in Table 1 of [SI 2024/320](https://www.legislation.gov.uk/uksi/2024/320). We compared the provision for claims from 15 April 2025 with the corresponding text after [SI 2026/249](https://www.legislation.gov.uk/uksi/2026/249/pdfs/uksi_20260249_en.pdf#page=3). The latter came into force on 1 April 2026 and applies to claims on or after 6 April. Paragraph (ba) appears before (c). A count of list entries alone would give the wrong letter.

The following is our mapping to the [reporting guidance](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec081400). The legislation does not prescribe these box names.

| Table 1, item (i) | Information | Treatment in this test |
| --- | --- | --- |
| (i) | Relevant global expenditure to date | QE5. Include earlier qualifying spending under the reading in the [main study](../README.md). |
| (ii) | Current relevant global expenditure | CP3. |
| (iii) | UK expenditure within the amount at (i) | QE4. Keep the literal UK use or consumption test for the cumulative figure. |
| (iv) | Previous relief and qualifying expenditure at the last relevant claim | Yes, QE8. One earlier additional deduction, at the old cap in the two principal histories. |
| (v) | Credit claimed | A result. Withheld as an input, as is the qualifying figure QE9. |

The public instructions also require a separate computation and breakdown for each production. The [earlier regime’s item (j)(iv)](https://www.legislation.gov.uk/uksi/2025/383/pdfs/uksi_20250383_en.pdf#page=3) can require UK and EEA costs where relevant. The [return instructions](../return/README.md) identify current UK expenditure in P35B. Supplying this information using its one-game meaning is an extra test. With several games a single total cannot do this for each game. And if an implementation replaces cumulative UK use with a mixed figure that already contains earlier European costs, it no longer has our assumed inputs.

## Versions, controls and limitations

[The register](fields.json) gives **actual capture dates** for 15 UK Government Web Archive results from five queries on each of three pages, plus the relevant 2026 changes in [the log](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/updates). A requested date can resolve to a later capture. For example, our 19 March query reached the 20 March version. We checked the date built into the resolved URL against the memento timestamp on each response. We make no inference about every intervening day.

* [CREC061100](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec061100) acquired the example separating earlier European spending from current UK spending. The 20 March entry names that addition.
* [CREC092200](https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec092200) already identified the two separate adjustments to Steps 1 and 4. All five archived readings matched the December text.
* CREC081400 changed. The block from “Total relevant global expenditure” through the instructions for QE9, normalising layout, **did not change** across our readings. Other material, including the breakdown instructions, did. See the 9 April entry.

We retain the editorial text and original response hashes, excluding navigation, cookies and analytics. The [checker](fields.py) reads both sets of legislative instructions, verifies the saved text and compares entries word by word in the specified block. The form’s description mentions the optional templates. It directs applicants to the form or says they can request them from HMRC or the BFI. We did not find an independently verifiable public copy of the calculation workbook in our searches. We did not open a claim or request one by email.

## Repeat

From this directory, with the two archives unpacked together, the default commands need only the Python standard library.

```sh
python3 -B -S fields.py
python3 -B -S model/verify.py --offline
python3 -B -S ../return/p35.py
python3 -B -S -m unittest discover -s model
python3 -B -S -m unittest discover -s ../return
```

For a replay from the original HTML bytes, `fields.py --originals DIRECTORY` expects the recorded GOV.UK files and `observations.json` by file name in that directory, with the mementos and their `visits.json` in `versions/`. The [version record](versions.json.gz) has the final addresses, byte counts, dates and hashes. The default run authenticates the retained text projections. The [model instructions](model/README.md) explain how to repeat the exact arithmetic checks against Lean.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
