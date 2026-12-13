# Territorial alternatives in the 61 archived instruments

The question is whether following a territorial label supplies zero, one or more candidates. It cannot determine whether those words apply. Read [the study](essay.md) before reusing the data. The common baseline is 1 January 2025.

From the repository root, with Python 3.11 or newer, run:

```sh
python3 research/territories/analyse.py
python3 research/territories/verify.py
python3 research/territories/examples.py
python3 -m unittest discover -s research/territories -p test_verify.py
python3 research/territories/verify.py --lean /path/to/lean
```

The first four commands work offline with the frozen data. The last also requires the official Lean 4.36.0 toolchain. No package resolution, Mathlib, network access or compiled artefacts in this directory are required. With elan, select the pinned version and supply the executable indicated by `elan which lean`.

* **Inputs.** Open every CLML archive listed in `data/analysis.json`, check the decompressed SHA-256 digest and match the dated document path. Identify all `AltVersionRefs` in Primary or Secondary, distinguishing concurrent P1group, P1 and Schedule links from Formula or Span links. This procedure inventories explicit links, not every variation embedded in prose, a table, a child status or an annotation. Only the English-language capture is measured.
* **Identity.** Keep a visited set of version IDs local to each instrument and location. Follow references even if the alternate has a different URI. The Scottish Schedule 5 in the Road Traffic Regulation Act 1984 has the suffix `5n1` and a self-reference. Two alternatives to the Immigration Act 1971 s 28A have reciprocal links. Check the target kind, description, concurrent flag and label. Stop on unrecognised shapes. The other thirteen unmatched references arise on Formula elements. No graphic is needed to count the territorial labels.
* **Text.** The block list preserves source order and case. It retains printed numbers, title, Text, AppendText and table cells once, collapses whitespace and ignores footnote and commentary markers. It does not resolve nested territorial or temporal markup, render equations, remove omission dots, reproduce typography or execute amendments. Different projected words may express the same rule. A shared projection need not be legally equivalent. Digests are over the UTF-8 blocks joined by a single LF with no trailing LF. Raw CLML hashes are separate.
* **Labels.** Parse the stated country tokens directly, accepting the `N.I.` spelling. Count matching distinct version records. Identically worded alternatives stay separate. The dates are the attributes of the linked node without inheritance or correction. In particular, reversed intervals at Environmental Protection Act 1990 ss 36 and 78X are preserved. No date filtering or legal-effect inference is performed.
* **Independent implementation.** `verify.py` streams the XML with Expat, checks the flat set of direct targets and any return links, then tallies the territory labels independently of the ElementTree traversal. It checks the published counts, text fingerprints and specified counterexamples. It does not independently reconstruct every projected text block. Regenerating the full output in an empty copy and comparing the bytes addresses build reproducibility.
* **Formal boundary.** `Routes.lean` implements a three-outcome fold. `Claims.lean` locks the six public theorem types. The Python verifier checks both files against an independent inventory of names and statements. The tests include removing the last two theorems and their matching assignments together. With `--lean`, the verifier appends the locks and 276 closed examples using `by decide`, checking single results by local key. Three negative controls change the fold, compile each broken implementation separately, then require it to fail the proofs. The proof begins after label transcription, so it cannot detect an incorrect official label, an omitted document, a misread country or a bad legal conclusion. These are separate from the payment and repair models.

Contains public sector information licensed under the Open Government Licence v3.0. The source of each observation is identified by instrument, date and version in `results.json`.


## Documentary controls

The three examples draw on 13 separate official XML responses recorded in `evidence/manifest.json`. The script `examples.py` checks the response identity and digest, links the labels to those in the inventory, compares the full inserted text of section 100BA in the Welsh and English Acts, locates the transition in both commencement texts, checks for the retained repeal and tests the changes to the stray dog and housing provisions. These files do not add instruments to the 61 used in the estimate.

For a separate online observation, run `python3 research/territories/capture.py /path/to/new-directory` with a directory that does not exist. It uses the same rate-limited XML downloader as the two-date comparison. Do not run multiple collections against the publisher in parallel. Changes in serialisation or editorial notes alone can alter the digest.
