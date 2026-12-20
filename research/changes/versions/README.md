# A date check after a failed comparison

[Read the four examples](essay.md) or inspect the [record by provision](results.json). This is an additional reading on 15 December 2026. The [original selection and exclusions](../results.json) are fixed. Neither a row of dots nor words taken from a later version are a valid basis for an ordinary redline.

## What the dated service returned

For each of the four unpaired references, we collected both URLs again as well as the last day before the change and the first day after it took effect. We retained each new receipt and response in [a separate collection](evidence/manifest.json). Observations on 15 December are not contemporaneous records of what a visitor saw on any of the dates requested.

* Compare each response with the requested resource, date, language and digest. Reapply the original exclusion test. Look at the group containing the provision as well as the body. A future dated group with a false match can carry the enacted words. A revoked provision can still have a number.
* The earlier and later retrievals of all eight resources agree after XML canonicalisation. The single byte difference is attribute order on four records of unapplied effects in the January file for regulation 1. The tests compare that list too. A change of wording or other XML content should stop this particular replay.
* For regulation 1 and regulation 84 compare the two pre-revocation streams using the original word selection. For the other two locations compare the normalised text of the individual P1 including printed numbers, joining non-empty text with spaces. A body fingerprint deliberately ignores the surrounding version metadata. That fingerprint alone could not distinguish the day before section 93 started from the day it started.
* Test the two textual changes to section 2 against their instructions. Check the commencement chain separately. The additional restriction in SI 2026/833 is not an edit to the text. Its application depends on a fact about ownership.
* Use the [five earlier controls](../controls/manifest.json) alongside the 59 new XML responses. The [reading for each row](readings.json) identifies the passages to inspect. Its source identifiers are internal to the XML. They need not be anchors in the web edition. These are editorial readings by an AI-assisted researcher, not independent opinions.

## Legal scope

The notice examples isolate two routes in SI 2024/716 regulation 5(3). Other circumstances in the same paragraph can independently preserve an old procedure. The procurement examples assume valid acts and service, the stated buyer and ordinary covered purchases. They cannot establish the validity of a particular award.

The dated request for SI 2026/1202 returned HTTP 404. We recorded that separately and used the instrument **as made**, its printed version and the explanatory memorandum. See [the receipts and physical page starts](publications.json). The future dates are conditional on the regulations staying as made. Check regulation 3(4) and who is carrying out works before applying any of the time examples. The example of an amendment covers one direct amendment. It says nothing about cascades. The hours are whole minutes on ordinary local clock days. The function deliberately rejects times with seconds, fractions of seconds or a time zone. Each actual start and stop has its own submission deadline. Do not use those deadlines as the duration of a restriction.

## A match with earlier history

The [deposit example](deposits/results.json) is separate. The Northern Ireland comparison **passed**. Five [additional responses](deposits/evidence/manifest.json) take the reader back to the day the two periods changed, well before the baseline. Reapply only the two substitutions in section 5 and compare their destinations. Other changes to article 5B took effect too. Compare the later whole provision against both original responses. The example assumes direct receipt by the landlord well after commencement. It does not decide transitional cases, receipt by an intermediary or the consequences of late action.

## Replay

Run from the project root. The first three commands require only the Python standard library.

```sh
python3 -BS research/changes/versions/check.py
python3 -BS research/changes/versions/deposits.py
python3 -BS -m unittest discover -s research/changes/versions
```

With pypdf installed, supply the two original files as `av-digital.pdf` and `av-digital-em.pdf` in a separate directory. Use `python3 -B research/changes/versions/check.py --copies "$copies"` to compare their hashes, page counts and numbered starts. The tests change dates, flags, instructions, the report exception and each of the twelve time bands. They also try every whole minute on a stipulated day. The checks can disprove parts of the recorded chain. They cannot identify every possible saving or certify a legal opinion.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
