# Two comparisons and a date check

Run `python3 research/reassessment/information/verify.py` from the project root. The checks use the Python standard library and local files only. They reproduce specific results in [the notes](../information.json).

## What could change the order of two departments?

The [Cabinet Office annual return](../../longitudinal/evidence/manifest.json) contains a revised workbook for 2025. Its [archived worksheet data](../../longitudinal/evidence/2025-annual.xml.gz) include reviews of requests where the authority initially withheld information. In table 14b take columns B to F of rows 20 and 24. Add partial confirmations to overturns, following the bulletin’s treatment of a partial change. Subtract known outcomes from all reviews to find the missing counts.

Hold every known result fixed. Assign a reversal to all seven missing cases at Work and Pensions, giving the highest possible proportion for that department. Test every possible additional number at the Home Office in ascending order until its proportion exceeds that maximum. The program compares exact fractions before rounding the display. It makes no forecast. An unknown outcome need not mean a review is still in progress, and the workbook does not identify corrections to a legal route.

## Which holdings carry the right to require an audit?

[The legislative receipt](manifest.json) records the publisher’s XML for 1 December 2026, retrieved through the same `download` function as the [paired comparison](../../changes/collect.py). The [guidance receipts](guidance.json) identify the GOV.UK content record and the Companies House WebFiling help page retrieved on 13 December. Both dates on the guidance side are metadata. GOV.UK’s `updated_at` field and the WebFiling server’s `Last-Modified` header cannot tell us when an individual sentence was written. No live filing was made.

The check matches the relevant passages, fixes the nominal value of every share at £1 and varies which class the member holds. It assumes all other conditions, including a valid, timely notice. It cannot establish how a member read the guidance or whether any accounts went unaudited.

## When was day 30?

The date check uses the day after possession as day one in [DRN-5816600, page 2](https://www.financial-ombudsman.org.uk/decision/DRN-5816600.pdf#page=2). Days 30 and 35 are elapsed calendar days before accounting for any suspension. The dates alone cannot establish what the parties agreed.

The receipts give SHA-256 digests of the uncompressed response bodies. The captures contain public sector information under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The source bodies retain their own rights and notices.
