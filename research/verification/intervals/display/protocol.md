# Can the dates predict the page?

Follow-up plan written on 13 December 2026 before collecting the 810 additional pages below. We have looked at the whole XML files and the 32 overlapping HTML pages. These choices reflect that work. We have no independent prospective registration.

## Frame

Start from all 33,682 first-level provision occurrences in [the original extraction](../../../../data/corpus.json.gz) of 61 instruments on 1 January 2025. [The interval study](../README.md) reproduces the date fields and describes the exclusions. Take every provision with a nearest end date on or before that day **or** a nearest start date after that day. This gives 561 and 281 addresses, all in UK Public General Acts. Keep all 842, including apparently empty entries, conflicting dates, amendment material and alternative readings. No selection on outcome.

The [title comparison](../../pinpoints/reading/protocol.md) already used 32 of these addresses. Its 17 earlier ends gave 16 sets of dots and one title still present. Its 15 later starts gave 15 warnings showing a date. Freeze those as the initial cases. Read the other 810 as a separate check. We know the XML and have read some of the legislation for other purposes. This is a comparison of representations from one publisher. The two groups are different in composition. The second group comprises the remaining selected addresses, not a random sample of all provisions.

## Questions fixed before the additional requests

1. Ask for each remaining **individual HTML provision** on the same day, retaining statuses, addresses, times and successful bodies. Keep failures in the frame, separating a missing page or unavailable edition from a delivered page showing no words. Check the dated alternate or equivalent identity before counting a response.
2. On an earlier end, predict a page showing dots instead of a provision. Separate a blank body, a row of dots, a remaining heading or number, and surviving words. Set aside the publisher’s notes and navigation. For a second prediction, expect dots only when the nearest XML `Match` indicator is false as well. Compare the failure counts and identify where these predictions disagree. Inspect any territorial or date qualification and the wording of the relevant notes in the counterexamples.
3. On a later start, predict a block marked *Valid from* with the same date. Separate other warnings, matching warnings that cover only part, surviving ordinary text, and unsuccessful responses. Compare those results with the separate XML status field. Describe cases that would lead a reader astray if the presence of body wording were enough.
4. Give the counts for each group and the combined frame. Check sensitivity to ambiguous headings, date equality, reversed bounds and a stricter definition of wording where useful. Record the failure of any conjecture and any revisions to the classification. The comparison is about the page as supplied. Neither output establishes commencement, legal application or repeal.
