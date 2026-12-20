# Following a published correction back to the award

The [reading](essay.md) and [field comparisons](results.json) add evidence to [four earlier readings](../notices.json) for PR-01 and PR-02. The earlier work used indexed pages of the official PDFs. On 15 December 2026 a further direct request for each PDF still returned HTTP 403. The evidence here is separately dated. It checks the selected notice particulars without treating XML as evidence of PDF pagination.

## Selection and source

* The [Cabinet Office](https://www.gov.uk/government/publications/open-contracting) describes two ways of obtaining Find a Tender data. We used the published daily ZIP files linked by data.gov.uk and the Find a Tender [Open Contracting Data Standard service](https://www.find-tender.service.gov.uk/Developer/Documentation). They share a source. Neither is a check of the underlying decision file.
* We took the two notices identified by each of the NHS and Hull readings, the correction and the notice it names. The response for the NHS process had three releases and Hull’s had 88. The other releases in those processes are outside this comparison. In particular, the absence of a calendar date in the original duration field is a finding about that field alone.
* The two East Suffolk readings identified the same award. We took **all** the releases returned for its process, including the earlier tender. Each of the three process requests specified a limit of 100 and an [upper bound on last update](https://www.find-tender.service.gov.uk/apidocumentation/1.0/GET-ocdsReleasePackages) of 2026-12-01T23:59:59. None returned a next link. This is what the service returned on 15 December with that filter. It cannot reconstruct the whole service as it stood on 1 December.
* For all 16 selected IDs, repeat the same query by notice number. Require the complete release object to match the one in the process response. In each case find the XML by its document ID in the daily archive for the **publication** date. Require the publication number, form, buyer, title, date controls and selected fields to agree. The original tender’s release timestamp is recorded separately. Its XML publication date precedes the timestamp by nearly a year.
* The [receipts](receipts.json) identify all 37 responses by URL, retrieval time, body length and SHA-256. There are three guidance pages, seven monthly catalogue records, eight archives, three process responses and 16 individual responses. August 2023 has the catalogue slug ending in `august-20232`. Each archive was located in the published resource list. The [projection](fields.json) includes a digest of each complete XML member and the unmodified `CHANGES` block of each correction. Only the selected fields are distributed. The archives and releases also contain contact details and material about other procurements.
* Contains public sector information from Find a Tender, published by the Cabinet Office under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). See the [credits](../../../../docs/CREDITS.md).

## Where a match can go wrong

F14 names an earlier publication in VI.6. Compare that number with the notice number in the original. A process identifier spans both the invitation and the award. Even the two award corrections and their repeat carry the feed tag `tenderUpdate`. The tag is insufficient to identify the original.

Keep source section, label, lot, old and new values and any additional explanation. Preserve paragraph breaks in the Hull entry and both stops in East Suffolk’s malformed old value. Times on the two April 2024 dates are noon in the UK, corresponding to the feed’s +01:00. Date-only entries stay dates. A correction to an estimate and a total may describe the same variation. The amount paid is a different question.

Group by original publication and that complete instruction, including the explanation. For the groups observed here compare digests of the XML change blocks as a further check. This comparison does not require the complete notices to be identical. It retains every publication and makes no assumption about withdrawal, mistake, republication, priority or legal effect. No general procedure for importing other kinds of change has been tested.

## Replay

From this directory, with the repository’s Python version, run

```sh
python3 -BS verify.py
python3 -BS -m unittest discover -s . -p test_releases.py
python3 -BS verify.py --copies /path/to/responses
```

The first two commands need only the distributed readings, projections and receipts. The last one needs the response bodies named in each receipt’s `file` field. It checks all the digests, opens the ZIPs without extracting them to disk, parses the form fields, compares the two API routes and requires the resulting projection to match. There is no background download. New responses may differ, even when the notice text has not changed. Keep them as a separate observation. The checks do not establish the status of any contract or the lawfulness of a variation.
