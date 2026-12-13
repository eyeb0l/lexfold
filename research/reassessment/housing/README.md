# Following a deposit or an emissions estimate

The [eleven reassessments](../housing.json) give the evidence and the source locations. The [observation file](observations.json) preserves a small set of comparisons that depend on a particular web page, document version, date or table. To replay them offline from the project root, run

```sh
python3 research/reassessment/housing/check.py
```

This reads the recorded values and checks the arithmetic and the links to the four scheme PDFs. It cannot establish what text an earlier reader saw or resolve the legal questions in the papers.

## Which rules and forms were linked?

On 13 December 2026 we read the public [mydeposits insured rules page](https://www.mydeposits.co.uk/content-hub/scheme-rules-insured-based-tenancy-deposit-protection/) and the [Deposit Protection Service information page](https://www.depositprotection.com/how-to-use-our-service/protecting-deposits/prescribed-information). For each selected link the file gives the visible label, the address resolved against the page, the destination PDF, its byte count and the SHA-256 digest of the response body. The separate HTML digests identify the pages checked. A page can change for reasons unrelated to those links. The modification date supplied by mydeposits does not establish the links present on 1 December.

The first link in HOU-01 is in the text. The second is the download button. Compare the introductions on page 2 and rule C1.3 on pages 12 and 13 respectively. The later rule also calls for the member to update the protection with each subsequent instalment. The first book refers to an assured shorthold tenancy. We use its answer to illustrate the risk of selecting an older instruction for a new letting.

For HOU-03 use the two links under the question about where to download the form. The page also has an earlier pair of links. The insured addresses differ. We examined the two named blank templates, so the finding does not extend to all versions, completed account exports or agents’ separate delivery logs.

The four scheme PDFs are not redistributed here. With copies saved under their original PDF filenames in one directory, run

```sh
python3 research/reassessment/housing/check.py --pdf-dir /path/to/copies
```

This also compares the files with their recorded lengths and digests. A difference calls for a fresh reading.

## What counted as a Scottish working day?

HOU-02 replays the counts used by the two tribunals. It starts the day after the selected event, ends on the day of payment to the scheme, excludes weekends and applies the specific bank holiday identified in the 2019 reasons. For the 2024 tenancy it also counts up to registration. The second calculation uses the later receipt chosen in those reasons. The calculation supplies no general holiday calendar or rule for belated payments.

## What must appear on an English planning notice?

ENV-01 and LOC-01 use different parts of [article 35](https://www.legislation.gov.uk/uksi/2015/595/article/35/2026-12-01). The [receipt](manifest.json) identifies the legislative XML captured with the download function in the [paired comparison](../../changes/collect.py). The check verifies the digest of the uncompressed response, the dated article identifier and the five passages on biodiversity gain information, conditions and reasons for refusal. Whether any other enactment requires a record sufficient for regulation 7(4) depends on the particular decision.

## Which products belong to the Wressle extension?

Use [North Lincolnshire application PA/2024/275](https://apps.northlincs.gov.uk/application/pa-2024-275). We read the indexed copies of two reports submitted for Egdon Resources. The council’s indexed download links returned HTTP 401 on direct recheck. The citations therefore give the application address and the individual document numbers. The council may ask visitors to complete a browser check.

| Council document | Places to compare |
| --- | --- |
| 2302940, emissions forecast, version 3, 25 July 2025 | Sections 2 and 5.2 give the two study dates and both ends of the range for emissions from using the products sold. |
| 2302941, Category 11 assessment, version 3, 24 July 2025 | The version history identifies the reports referred to. Sections 2 and 7.2 describe the scenarios. Tables 6 and 7 divide sales by product, well and period. |

The data transcribe selected values for the high production forecast. Scenario A distinguishes refined products. Scenario B assumes that all the oil and gas sold is burnt. Table 6 adds the gas from wells 1, 2 and 3 to oil from wells 2 and 3. Table 7 separately shows the oil from well 1 and gives the published total. In both scenarios the two displayed rows add to one tonne more than the total. The table expressly warns about rounding. The comparison retains the published total without attempting to recover unrounded estimates. It does not recalculate the emissions factors, establish an assessment duty for this application or describe the council’s decision.

## When is the stop report due?

TRA-01 assumes an English section 14(2) notice for the authority’s own qualifying works, issued after the relevant provisions take effect. The four times are local civil times on whole minutes. The check uses the three windows in regulation 9(5)(c) of [SI 2026/1202](https://www.legislation.gov.uk/uksi/2026/1202/pdfs/uksi_20261202_en.pdf#page=8). It covers the deadline for reporting the stop, leaving the legal duration of the notice and the physical state of the road as separate enquiries.

The legislative XML contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Other publications retain their own rights and notices.
