# Can we prove where a link goes?

The [article](essay.md) follows one reference through the [Renters’ Rights Act 2025](https://www.legislation.gov.uk/ukpga/2025/26/schedule/6/paragraph/2/enacted). The [results](results.json) record all 67 editions and the 51 structural flags. The [single Lean source](Certificate.lean.gz) includes the structural proofs, input rows and checked totals. It imports only `Init`.

## Check it

Run from the repository root with Python 3.10 or later. The first two commands require only the standard library and the retained evidence. They recreate every byte of the uncompressed Lean source and compare the Python readings with the annual audit. They do not invoke Lean.

```sh
python3 -B research/annual/certificate/verify.py
python3 -B -m unittest discover -s research/annual/certificate -p 'test_*.py'
```

To repeat the kernel check, the independent statement checks and four negative tests, supply the executable for the pinned Lean 4.36.0 release, commit `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`.

```sh
python3 -B research/annual/certificate/verify.py --lean /path/to/bin/lean
```

The runner uses one Lean worker. A standalone check took about 42 seconds on the development machine and used about 1.3 GB of memory. Times and memory will vary. To check the source separately, decompress `Certificate.lean.gz` into an empty working directory and run `lean -j1 Certificate.lean` there. It prints the dependencies of the three main theorems. All three report no axioms.

The standalone command checks the file supplied to it. The Python replay regenerates that file from the evidence. With `--lean`, it also compiles the regenerated file as a temporary module and checks the three public theorems against [separately written propositions](Statements.lean). These require both directions of each forest equivalence, the document count, all twelve numerical fields of the scan and the validity flag. Only `--record` together with `--lean` replaces the archived proof and report, after all checks pass.

## What the second reading shares

We knew the earlier totals, the [original protocol](../protocol.md) and the [later diagnostic rules](../follow-up.md). This is a second implementation on the same observations. It shares the study design, the captures and their manifests. It uses CPython’s Expat callbacks instead of constructing an ElementTree. The two interfaces may share the underlying XML parser. This comparison would miss a defect common to both, a shared mistaken selection rule or an earlier defect in the source data.

[projection.py](projection.py) independently reads the four 2025 Atom feeds, requires one page and checks the ordered number ranges as sets of entry IDs, including multiplicities. There are 36 UK Public General Acts, 15 Scottish Acts, six Northern Ireland Acts and five Senedd Acts. Taking both languages for the last five gives 67 editions. We use the annual archive’s [register records](../registers/manifest.json) and [source records](../evidence/manifest.json). We check the URLs, response codes, filenames, SHA-256 digests of the decompressed bodies, document identities and the two Senedd language markers. The editions are as enacted, observed on 13 December 2026. We make no claim about the bytes on the original publication dates.

The program keeps each CLML InternalLink within a Body or Schedules directly under Primary. It resolves Ref against every element with an id in that file, requiring exactly one match for each selected link. It would stop for nested links. No InternalLink fell outside this selection. A link is counted as quoted if a BlockAmendment or BlockExtract surrounds it. Quotation marks in the words alone do not set this flag.

The callback clock starts at one for the root opening. Opening and closing elements and each non-whitespace character in parsed text cost one tick each. Python’s Unicode whitespace test is used. Attributes, comments and processing instructions use no ticks. Splitting character data across parser callbacks has no effect. For a label we concatenate the text, collapse whitespace and lower-case it. Only the seven complete phrases in [Check.lean](Check.lean) count. The label test for an individual printed number or letter in the wider audit falls outside this certificate.

## What the kernel checks

[Tree.lean](Tree.lean) models a balanced ordered forest. A node has a forest of children and a forest of later siblings. A text event accounts for one retained character. The definition of ancestry considers the child and sibling forests. Adjacency means two consecutive elements on the same level with no retained character or other element between them. Neither structural definition tests the endpoint inequalities.

- `Forest.nested_iff` proves that the executable strict containment test holds exactly for structural ancestry, given two elements in the same forest.
- `Forest.adjacent_iff` proves that the next opening is exactly one tick past the previous close precisely for those adjacent elements.

[generate.py](generate.py) also emits the measured rows. Each edition begins with its ordinal and total number of ticks. Even editions without links get a marker. Every link row records the ordinal, opening and closing ticks of the link and target, Ref, the target’s own id, the normalised label and two flags for quoted material and schedules. Text fields are UTF-8 bytes read as unsigned big-endian integers. An XML text value cannot start with a zero byte. The two identifier fields come separately from the link and the target element.

`Lexfold.Annual.annual` checks the [fixed statement](Claim.lean) on these supplied rows. The scanner checks consecutive edition markers, positive bounds, ordered non-overlapping link spans, in-range destination spans, agreement of nonempty anchors and the edition number of each row. It computes phrase membership, adjacency, strict nesting, both flag counts and their quoted subsets. A run of three links contributes two pairs. The quoted counts for a pair use its second link. Adjacent siblings share their enclosing blocks.

The generator proposes intermediate states in batches of up to 64 rows. Each state must agree by definitional equality with the result of the Lean scanner. The `stitch` theorem passes the last state of each batch into the next, so a cut inside a pair retains its first target. The final proposition fixes the numerical results separately from the generated state proposals. It requires the validity flag to be true. There is no call to a native evaluator or an external arithmetic oracle.

**The kernel does not read XML.** It does not establish that the measured intervals came from an actual balanced event stream, that every link was retained, that an id was unique, that its interval was copied from the right node, or that text normalisation and quotation flags were correct. The forest theorems say what the endpoint tests mean when the projection is faithful. The closed count theorem checks a concrete table. Neither decides the legal reading of a passage.

## Check the join between the two readings

Only after both the independent report and Lean input exist does [verify.py](verify.py) open [the earlier occurrence records](../links.json.gz) and [the audit totals](../results.json). It compares edition sets, counts, occurrence numbers, regions, quotation flags, nearest source IDs, labels, references, match counts, destination IDs and element kinds. It also compares which previous link forms a pair, whether its target contains the next target and whether each self-reference leads to an ancestor. The two implementations agree on all 19,542 rows. The certificate makes no claim about the 3 separate literal-label flags.

The adverse Lean tests first check the unchanged two-row rent example. They then retain the proposed result and independently change the target id, widen the first destination to contain the second, or put a tick between the two link elements. The verifier requires each altered proof to fail at the corresponding equality.

The fourth test proves only that the scan ends at document 67. Lean must accept this weaker theorem on the same rows, then reject it with a type mismatch when offered as proof of the full annual statement. This tests the proposition independently of the archived file and its digest. The [Python tests](test_certificate.py) also compare the counts in both statements with the second reading and exercise cases including an intervening empty element, duplicate and missing identifiers, the same target twice, a changed record in the earlier audit and a previously absent identifier.

## Limits of the rent example

The inspection checks the wording in [section 1](https://www.legislation.gov.uk/ukpga/2025/26/section/1/enacted) and [Schedule 6 paragraph 2(b) and (c)](https://www.legislation.gov.uk/ukpga/2025/26/schedule/6/paragraph/2/enacted). In this file, occurrences 1762 and 1763 point to `p00779` and `p24020`. The first contains two P3 children below a P2para element. Neither has an id. The second is the P3 in the substitution in paragraph 2(b). This explains why treating the physically disjoint pair as an automatic error would be unsafe. We draw no conclusion about how the links were assigned or how the provision applies to a particular tenancy.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
