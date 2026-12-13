# December 2026 checks

The [handover](STATE.md) lists the work still open. These checks cover the local publication and its research records. For the earlier edition see the [November audit](AUDIT.md).

## What was checked

| Check | Observation | Limit |
| --- | --- | --- |
| Publication | 311 HTML pages, 4,988 search entries, 2,291 source records. The audit follows internal links and fragments, hashes the original 61 XML files and compares downloads and archive members with the checkout. | It cannot check an interpretation by following a URL. |
| Reconstruction | Extracting the three archives into an empty directory and rerunning the analyses and publication build reproduced all 577 site files byte for byte. | This uses the frozen inputs and the same Python environment. It does not repeat acquisition. |
| Publication tests | All 62 tests under `tests/test_*.py` passed. The site audit resolved 60,095 internal links and assets. | The link audit covers locally generated targets. |
| Research replay | All 351 registered commands passed across split runs and corrected reruns, covering 287 core, 30 PDF, 33 Lean and one CSS command. We matched successful commands by profile, path and arguments against the register. The explicitly launched research suites ran 1,907 tests with no skips. | The [56 exclusions](../tests/research.toml) include acquisition and checks that need additional originals. Earlier runs failed on the stale inputs described below. The corrected results combine separate runs. |
| Search | 130 citations in each order, 42 intervention IDs, 61 atlas identifiers, 68 enactments, 2,293 change references, 15 topics and 14 reading questions ranked the intended record first. | A fixed set of queries. It includes hard negatives for lookalike numbers and short terms. |
| Browser journeys | 39 journeys each in Chrome 159, Firefox 162 and WebKit 27.2 from local files with requests to the network blocked. Search and area filtering were repeated after the last index changes. | Chrome’s first run logged two cancelled requests for the local mark. A full repeat passed. All three engines are desktop browsers. |
| Layout and accessibility | 24 automated views in Chrome with axe 4.14.1. Home, findings, method, right to manage, whole judgments and areas at 320, 390, 820 and 1,280 CSS pixels. No automated violations or unresolved checks in these views. | A targeted sample. Screen readers, reader comprehension and physical devices remain open. |
| Statutory reading copies | The Chrome run checked 73 texts, 6,557,667 characters, 19,976 internal references and 6,040 outward links. It activated all 515 restored destinations. The page comparisons are [recorded separately](../research/annual/display/fidelity/results.json). | Navigation and text preservation on saved copies. The 30 annotated outward links still carry warnings. |
| Lean files | Each of the 32 standalone downloads compiled alone with Lean 4.36.0 and warnings treated as errors. The [library](STANDALONE.md) explains the separate proof and statement checks. | Compiling a file does not establish the adequacy of its definitions or evidence. |
| Right to manage | All 14 stated results passed the six export checkers. The grid through 60 flats agreed with the separate Python implementation on 39,711 triples. Of 22,278 that met the building conditions, 2,099 changed outcome with the alternate denominator. | These are hypothetical counts. The [study](../research/judgments/management/README.md) explains the restrictions on holdings. |
| Source locations | [8,617 distinct fragments](../research/verification/pinpoints/results.json) across 2,264 documents. The register separates counts from reported pages, alternative copies, unverified PDFs and deliberate examples of missing anchors. | Archived receipts and selected original files. No claim that every live link works today. |

## Repeating the checks

Run the commands in [STATE](STATE.md#working-on-the-edition) and [REPLAY](REPLAY.md). The browser launchers accept `LEXFOLD_OUTPUT` for a JSON report. The layout sample above uses the following command with Chrome and the packages from [tests/package-lock.json](../tests/package-lock.json).

```sh
LEXFOLD_PAGES=index,summary,method,management,opening,areas node tests/layout.cjs chrome --axe
```

The first replay identified stale digests and two test assumptions affected by the expanded publication. The Scottish Parliament minutes now distinguish the full source from the one-page extract. The clock chapter added two links. The display study added a qualification field to its 842 records. We compared the affected results, updated the downstream file digests and retained the original checks. The launcher now copies the documentation needed by source-link tests and the judgment tests check both added tables.

A generated ZIP on removable storage was unreadable during development. The inputs remained intact. We rebuilt the archive from those inputs and checked the files against them. Check each archive member, then extract and rebuild in an empty directory with [tests/rebuild.py](../tests/rebuild.py) before relying on a fresh copy. The three archives contain disjoint paths. The [credits](CREDITS.md) describe the source extracts and reuse conditions.
