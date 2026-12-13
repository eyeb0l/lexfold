# Why can two missing links add at most one step?

Both missing links end at the **Employment Rights Act 1996**. After removing both, each has exactly one two-step replacement in this sample. Any journey that used both would have visited the same Act twice. Cut out the part between the two visits. Only one missing link now needs replacing.

## The two routes

The [reading study](../protocol.md) compared 1,853 full-title mentions in dated XML with the legislative bodies of the corresponding HTML pages for 1 January 2025. In 16 cases the title was absent from that body. These mentions supported seven directed links between the 61 selected instruments. Five links still had other support. Holding every citation tag fixed, the graph fell from 358 direct links to 356.

| Starting Act | Missing reference to the Employment Rights Act 1996 | Only possible intermediate Act | Two surviving mentions |
| --- | --- | --- | --- |
| Housing Act 1988 | Schedule 5, paragraph 10(1), no. 1265 | Social Security Contributions and Benefits Act 1992 | Section 41A of the 1988 Act, no. 1254, then section 6(6) of the 1992 Act, no. 1002 |
| Environmental Protection Act 1990 | Schedule 10, paragraph 15, no. 1306 | Local Government Act 1972 | Section 90(5) of the 1990 Act, no. 1300, then section 80B(6) of the 1972 Act, no. 1729 |

The numbers count [XML mentions](../../../../../data/passages.json) from one, in the order of the [HTML readings](../results.json). Where a surviving link has several mentions, the table gives the first one matched at its intended marker.

The two absent passages concern how earlier employment counts after a transfer. Follow the first replacement and the subjects are housing benefit and Class 1 contributions. Follow the second and they are delegation and an employee’s notice. Each route recovers a title. Neither recovers the information in the absent paragraph. A chain through these selected instruments cannot establish a legal dependency, the effect of a repeal or what a reader would do in the wider statute book.

## What changes

A step follows one directed link. Of the 3,660 ordered pairs of **different** instruments, 893 stayed unreachable. The other 2,767 stayed reachable. Of these, 2,742 kept the same shortest distance and 25 needed one more step.

| Old distance | New distance | Pairs that changed |
| ---: | ---: | ---: |
| 1 | 2 | 2 |
| 2 | 3 | 10 |
| 3 | 4 | 9 |
| 4 | 5 | 2 |
| 5 | 6 | 2 |

The largest finite distance stayed at seven. The [register](results.json) lists every changed pair, covering five starting instruments and nine destinations. Eleven increases depend on losing the arrow from the Housing Act and fourteen on losing the arrow from the Environmental Protection Act. None is tied between those two explanations.

## The proof

[Detours.lean](Detours.lean) works with any type of vertices and any directed relation on it. Walks may repeat vertices and include loops. A vertex reaches itself in zero steps. A shortest distance exists whenever a walk does, since the possible lengths form a non-empty set of natural numbers.

Write G for the original graph, H for a subgraph on the same vertices and t for the common target of the deleted arrows. Write d for shortest distance in H, with an unreachable leg treated as infinite. The original distance from x to y is the lesser of

* d(x, y), and
* the least value of d(x, a) + 1 + d(t, y) over deleted arrows a → t.

An empty set of candidate routes contributes infinity. The theorem `distance_formula` states this using a test for a walk of at most n steps, so it also covers pairs that become unreachable. To prove it, keep the walk before the first deleted arrow, that arrow itself and the walk after the last deleted arrow. The two outer parts lie in H and the endpoints meet at t. In the other direction, the proposed pieces form a walk in G. When the second term is strictly smaller, the register’s `via` field names the source a of the minimising deleted arrow.

The theorem `one_target` gives an equivalence. Every deleted arrow has a replacement walk of at most b + 1 steps in H **if and only if** reachability is unchanged and every shortest distance grows by at most b. The formula gives sufficiency by replacing the one deleted arrow. Necessity follows by considering its own endpoints, whose original distance was at most one. Passing to a subgraph cannot shorten any distance.

With several targets, `many_targets` adds one allowance per target. Assign a cost to each target and require every deleted arrow into it to have a replacement in the final graph costing at most one step plus that allowance. Remove the arrows one target at a time. Each replacement is available at every intermediate stage. Repeating a target in the list gives a valid, possibly larger, bound.

The sum can be necessary. On the line 0 → 1 → 2 → 3 → 4, add the shortcuts 0 → 2 and 2 → 4. Deleting them changes the distance from 0 to 4 from two to four, although either shortcut costs only one extra step to replace. The theorems `chain` and `sharp` extend this to k consecutive blocks of b + 1 steps each on the forward line of natural numbers. The smallest uniform allowance is exactly k × b, including k = 0 and b = 0.

## What was checked

The theorem `certificate` checks the two deleted links and the uniqueness of both intermediaries against the adjacency lists in the file. The theorem `dated` proves that the smallest uniform allowance for these two encoded graphs is exactly one. The [seven descriptions](descriptions.json) follow the order of the [independent statements](Statements.lean).

[Python](crosscheck.py) checks the correspondence with the recorded evidence and calculates the counts of reachable and changed pairs. It starts with one unit of support for each citation location and each title occurrence, cancels the absent occurrences and keeps every positive total. It computes both distance matrices by the Floyd–Warshall algorithm. It then reconstructs the entire original matrix from the retained one by the formula above and compares the results with the [reading study’s](../compare.py) graph totals and routes. The study used breadth-first search. Lean proves the bound for the encoded graphs. The count of 25 comes from the matrix calculation.

The input digest covers the edition, instrument identifiers and titles, in-sample evidence by method and location, and each ordered mention’s number, source, target, origin, anchor, title and reading. It leaves unrelated HTML research fields free to change. This replay takes the readings as inputs. The parent study checks the captured pages.

Run these commands from this directory with Python 3.11 or later.

```sh
python3 -B -S verify.py
python3 -B -S -m unittest discover -v
python3 -B -S verify.py --lean /path/to/lean-4.36.0/bin/lean
```

The first checks the offline register without running Lean. The second runs eleven tests, including all 19,683 ways of marking each possible arrow on three vertices as absent, retained or deleted. Of these cases, 4,160 have at most one deletion target. The tests also cover tagged links surviving absent mentions, ties, cycles and malformed records.

The full run uses the [pinned Lean release and six export checkers](../../../../formal/README.md). It compares [Lean’s two edge indicators](Trace.lean) with Python for all 3,721 ordered pairs including the diagonal. It checks four altered definitions against concrete witnesses and confirms that adding a distinct-endpoints premise fails the independent type check. Only a full run can replace the register with `--record`. To check the mathematical results alone, run Lean 4.36.0 directly on `Detours.lean`.
