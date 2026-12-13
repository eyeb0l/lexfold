# Is the missing `/ni` confined to dated provision pages?

The [reading study](../) found a difference in 11 canonical links on pages for 1 January 2025. **The same three characters are missing on six whole Acts as enacted and two statutory rules as made.** This is a post hoc comparison of saved HTML from one publisher. It cannot estimate the frequency of the pattern across the site.

## What the files show

The closest comparison holds the instrument year and page type constant. It covers 73 pages for 68 instruments as enacted in 2025. All six `nia` pages show the difference. The 36 `ukpga`, 15 `asp`, ten `asc` and four `ukcm` pages supply canonicals on the recorded host. The two `ukla` pages supply none. Each language counts separately. The five Welsh-language `asc` pages retain `/welsh` when they drop `/enacted`.

| Saved pages | Official host | Initial `/ni` missing | No canonical |
|---|---:|---:|---:|
| Whole 2025 instruments as enacted | 65 | 6 | 2 |
| Other archive controls | 190 | 0 | 52 |
| All archive controls | 255 | 6 | 54 |
| Same archive, one per route | 249 | 6 | 49 |
| Separate statutory-rule check | 0 | 2 | 0 |

The [six Acts](../../../../annual/display/evidence/manifest.json) have paths `/nia/2025/1/enacted` through `/nia/2025/6/enacted`. In each canonical, the host ends with one extra `a` and the path starts with `/2025/`. Compare the official origin followed by the edition-free path. Removing precisely `/ni` (U+002F, U+006E, U+0069) at that join reproduces the whole attribute value. The remaining `a` (U+0061) becomes part of the parsed hostname.

For a separate check we selected [two previously captured statutory rules](nisr/manifest.json) because the archive controls contained no `nisr` pages. Both have the same omission, leaving `sr` (U+0073, U+0072) attached to the host. The first canonical path is `/2017/190` and the second is `/2022/132/made`. Stripping every edition suffix would miss the second match. The four archive controls ending in `/made` are all `uksi` pages without a canonical, so they offer no host comparison. The controls include no further `nisi` pages.

All eight pages supply a separate XML alternate equal to the original path, including `/enacted` or `/made`, plus `/data.xml`. Among the 315 archive controls, 299 XML alternates use that same path rule, ten omit a `/resources` segment and six are absent.

## Evidence and limits

[Inputs](inputs.json) fixes the directories under `research/` and their `manifest.json` keys. We took 319 successful, hash-backed legislation.gov.uk HTML captures from other research folders. Four share a body digest and route with the [main set](../evidence/manifest.json) and are excluded. Of 315 left, seven routes recur, with identical response bytes within each group. None of those repeats is an NI page. The two additional rules are kept separate. Missing canonical links supply no evidence about the host.

Each receipt records HTTP 200 for the saved body on 13 December 2026. The six Acts were recorded at 06:33–06:34 UTC and the two rules at 14:40 UTC. Those times describe capture. The edition comes from the path. We used the effective address where recorded and otherwise the requested address, keeping queries and dropping fragments when counting routes. Of the 315 controls, 97 record a chain and 218 have no chain record. A zero in `chain_steps` means no record. Both rules have single-step receipts.

The verifier reads `link` elements in the HTML head, parses hostnames with `urllib.parse.urlsplit` and compares the complete decoded attribute with each candidate, allowing retention or omission of the edition segment. No candidate was resolved or visited. The comparison establishes only what the saved metadata says. Cause and client behaviour remain untested.

## Reproduce offline

From this directory with Python 3.11 or later, using only the standard library, run

```sh
python3 verify.py
python3 test_canonical.py
python3 verify.py --rows
```

The first command checks the selection, manifest records and decompressed SHA-256 digests, then reproduces [results.json](results.json) byte for byte. The last prints per-capture evidence, including the exclusions. New captures do not enter the count automatically.
