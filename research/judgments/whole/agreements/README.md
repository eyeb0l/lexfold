# Did the two readings pick the same legal point?

13 December 2026. I compared the examples selected by the two AI readings in every judgment both marked yes under the [whole-judgment plan](../protocol.md). I recorded the [criteria](criteria.md) before comparing the accounts and classified the pairs before consulting the [referee](../referee/README.md). This checks the content of the selections. It cannot establish the correctness of either reading or count all the propositions rejected.

| Period | Both yes | Same | Part | Distinct | Unclear |
|---|---:|---:|---:|---:|---:|
| 2024 | 24 | 22 | 0 | 2 | 0 |
| 2025 | 18 | 15 | 0 | 3 | 0 |
| 2026 to 1 December | 15 | 14 | 1 | 0 | 0 |
| All | 57 | 51 | 1 | 5 | 0 |

The [register](results.json) separates the proposition (`overlap`) from its source (`authority`). Of 50 pairs naming the same earlier decision, 49 select the same point. In [Lipton, paragraphs 63–66, 77 and 80](https://supremecourt.uk/cases/judgments/uksc-2021-0098), both use Varano, but choosing the applicable law and investigating an unargued change are separate questions. Of six pairs naming different decisions in a connected line, two select the same point, one overlaps in part and three select distinct points. The remaining pair, [Evans, paragraphs 102 and 152](https://supremecourt.uk/cases/judgments/uksc-2023-0172), differs on both counts.

In 55 pairs the readings share at least one paragraph. Three of those pairs select distinct points and one overlaps in part. Conversely, seven of the 13 pairs with different focal paragraphs select the same point. In [Re X and Y, paragraphs 50 and 86](https://supremecourt.uk/cases/judgments/uksc-2025-0039), the Court traces a single misconception about revocation of adoption orders through Re W and Re O.

Two choices are particularly sensitive to how narrowly one defines the point.

* [Jwanczuk, paragraphs 79–84 and 92–100](https://supremecourt.uk/cases/judgments/uksc-2023-0152) distinguishes what binds a tribunal from the practice between appellate courts. I count distinct rules. Counting the common rejection of cross-border precedent as a shared proposition would move one pair from distinct to part.
* [Great Asia Maritime, paragraphs 84–95](https://supremecourt.uk/cases/judgments/uksc-2025-0178) addresses a general presumption about damages and its narrower application on cancellation. I count partial overlap. Treating the narrower rule as an illustration would raise the same-point count to 52.

## Checks

I read the relevant reasons in context, checked the case titles and paragraph openings against the archived HTML and PDF, and cross-checked the close comparisons on the Court’s website. [Additional checks on the earlier decisions](sources.md) qualify the account of Varano in particular. The 189 references in `pin` include both readings’ focal paragraphs. Only [Hopcraft, paragraph 197](https://supremecourt.uk/uploads/uksc_2024_0157_0158_0159_judgment_updated_3rd_Sept_4a120f2cfa.pdf#page=65) adds a reference outside both lists. Its `additional` entry gives the number and physical PDF page, counting the cover as page one.

Run from the repository root. The first two commands use the standard library and the [location register](../locations/results.json). The third repeats the passage checks against both private editions with pypdf and pypdfium2. These checks verify coverage and locations. The comparison remains an editorial judgement.

```sh
python3 -B research/judgments/whole/agreements/verify_agreements.py
python3 -B research/judgments/whole/agreements/test_agreements.py
python3 -B research/judgments/whole/agreements/verify_agreements.py --originals /tmp/lexfold-pubtools/court
```
