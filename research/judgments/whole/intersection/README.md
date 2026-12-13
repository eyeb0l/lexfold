# Which 49?

**In 47 of the 57 judgments where both readings said yes, the readers selected the same legal point, shared at least one earlier decision as a target and each chose an example that withstood objection.** Two counts of 49 can obscure this result. Among the 51 pairs selecting the same point, 49 shared a target and 49 had both examples withstand objection. The two groups differ in four judgments.

| Period | Both yes | Same point | Same point and shared target | Same point and both held | All three |
| --- | --- | --- | --- | --- | --- |
| 2024 | 24 | 22 | 21 | 21 | 20 |
| 2025, primary | 18 | 15 | 15 | 14 | 14 |
| 2026 to 1 December | 15 | 14 | 13 | 14 | 13 |
| All | 57 | 51 | 49 | 49 | 47 |

This is a post hoc comparison of the [two readings](../README.md), the [comparison of points and earlier decisions](../agreements/criteria.md) and the [objections to each example](../review/README.md). Each neutral citation counts once. A target is an earlier decision to which the reader attributes the proposition. A passing citation does not suffice. The two readers can share one target even if they also name others.

## The four judgments

In two pairs the readers followed the same rule through different decisions in a connected line. Both examples in each pair withstood objection.

* In *Potanina v Potanin* [2024] UKSC 3, both readers chose paragraph 98. The HTML reader traced a restriction on reconsidering leave granted without notice to *Agbaje*. The PDF reader chose its extension in *Traversa*.
* In *Re X and Y (Adoption Order)* [2026] UKSC 13, the readers chose paragraphs 50 and 86 respectively. The supposed power to revoke a valid adoption order appeared in *Re O* and *Re W*. The [earlier reasons](../agreements/sources.md) show how the same proposition could be express in one decision and common ground in the other.

In two other pairs the readers shared a target. Both examples in each pair remained open.

* In *George v Cannell* [2024] UKSC 19, both readers chose paragraph 103. Did *Fielding* exclude damages for injured feelings generally, or did the remark concern the particular claimants? A company cannot suffer distress.
* In *Re Secretary of State for Northern Ireland* [2025] UKSC 47, both chose paragraph 130. The objection leaves open whether the Court rejected the rule attributed to *Litvinenko* or clarified it.

An open example remains unresolved. A judgment can contain another qualifying example. The [original question](../protocol.md) needed only one, and none of these comparisons changes the original answers.

## What can the totals tell us?

Within 51 pairs, two groups of 49 must share at least 49 + 49 − 51 = 47 pairs. They can share all 49 if their omissions coincide. With only those totals, the two omissions from each group can coincide in zero, one or two places. All three counts from 47 to 49 are possible.

Keeping the yearly totals narrows the possibilities. In 2025 every pair selecting the same point shared a target. In 2026 every such pair withstood both objections. Those years therefore contribute exactly 14 and 13. In 2024 two groups of 21 among 22 can share 20 or 21. Together the years allow 47 or 48. Matching the citations shows that the two 2024 omissions were different, giving 47. These ranges describe what is knowable from fewer records. They carry no probabilities.

The choice of question matters. Requiring a shared target and two examples that held gives 48 if the points may differ. The extra pair is *Lipton v BA Cityflyer* [2024] UKSC 24. Both readers chose *Varano*. One asked which regulation applied and the other whether a judge had to investigate a change without a party asking. The [source check](../agreements/sources.md) qualifies the attribution of the second point. Allowing partial agreement on the point while retaining the other two requirements adds nothing. The one partial pair, *Great Asia Maritime* [2026] UKSC 23, chose different decisions.

The AI readings used a common model family. The reviewers knew how the examples had been selected. The three conditions measure agreement and the outcome of recorded objections. They cannot establish the correctness of the readings, count every proposition rejected or estimate the frequency of overruling.

## Replay offline

Run from this directory with Python 3.11 or later and its standard library.

```sh
python3 -BS verify.py
python3 -BS -m unittest discover -s . -p 'test_intersection.py'
python3 -BS verify.py --emit | cmp - results.json
```

The [verifier](verify.py) checks the [reading seals](../seals.json), the [follow-up input digests](../review/inputs.json) for the comparisons and objections, and a separate digest of the [review register](../review/results.json). It selects the pairs from all 260 original answers, joins by citation, checks both focal paragraphs against both follow-ups and compares the objections with the published review records. Only the objection records count here. Two judgments also appear in the referee study. This replay reads the preserved assessments without reopening the Court texts.

In the [derived register](results.json), use `citation` to find the readings and comparison, and `review_id` to find the objections. The `web` and `paper` fields give the objection outcomes. The two focus fields identify the paragraphs selected in the original readings. The summaries give each condition alone, the three pairwise intersections and the joint count. The `bounds` field uses the two totals within the same point group. The `stratified_bounds` field adds the yearly endpoints.

The [tests](test_intersection.py) exchange the target labels of *Potanina* and *George*. This preserves both groups’ sizes but changes the intersection to 48. Another exchange preserves every summary count while changing which judgments qualify. The recorded rows expose both changes. The tests also enumerate all pairs of subsets of up to six items to check the formula for the endpoints.
