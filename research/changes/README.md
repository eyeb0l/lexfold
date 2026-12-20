# Dated legislative references

This study asks which of Lexfold’s own cited texts changed between **1 January 2025** and **1 December 2026**. It is a comparison of publisher-supplied XML reconstructed on 13 December 2026, with separate legal readings. The sample is purposive and the endpoint is fixed. Nothing here certifies that a proposal is ready for use under later law.

- [The findings](essay.md) lead with the public procurement transition, followed by draft sites, company thresholds, retrospective amendment and the measurement checks.
- [The follow-up on the four excluded pairs](versions/README.md) takes the two commencement questions and the two revocations through to worked examples. It also checks the earlier change to Northern Ireland deposit periods.
- [Which appeal quashes the conviction?](appeal.md) examines a cross-reference in both territorial versions of section 133 of the Criminal Justice Act 1988.
- [The right number, the wrong consent](welsh.md) compares six descriptions in bilingual Welsh legislation.
- [One amendment, eight destinations](masked.md) compares each target of one substitution with a later amendment to the same six provisions.
- [results.json](results.json) contains all 125 observations. [audit.json](audit.json) contains the checks, including outcomes that changed during the investigation.

## Reproduce without a network

Use Python 3.11 or newer and the standard library. Run these commands from the project root.

```sh
python3 research/changes/compare.py
python3 research/changes/audit.py
python3 -m unittest discover -s research/changes -v
```

The first two commands regenerate their output in memory and compare it with the checked-in copies. Use `--write` with an output filename to save a regenerated copy. The tests exercise the published figures and deliberate changes to the inputs, including a corrupt archive, a missing territorial version, an unavailable response, a table cell containing a text node and a nested territorial repeal.

The study needs the four field files under `research/{housing,information,work,institutions}/data.json` and, for one control, the earlier [housing capture](../housing/evidence/manifest.json). The independent review has its own [validation records](../validation/changes/). No downloaded document is executed.

## Sampling and provenance

[collect.py](collect.py) takes every distinct legislation.gov.uk locator ending in `/2025-01-01` in the `sources` lists of areas, dossiers and drafts. The 19 areas, 35 dossiers and seven drafts account for 70, 141 and 51 uses respectively. All 262 uses point to 125 distinct locations in 51 instruments. Each dated pair has equal weight. Section, regulation, paragraph and whole-schedule targets therefore differ in size. The frame excludes undated links, original versions, effects feeds, guidance and judgments.

The draft subset contains 51 locations. Seven are sites that six drafts would amend in the compared texts. [compare.py](compare.py) records the manual mapping in `AMENDMENTS`. In HOU-D1 both the place where words would be inserted and the paragraph that would be replaced count. For TX-D1 the three proposed revocations concern instruments linked as made. The three dated references accompanying that draft are supporting material. The study neither assumes a missing amendment site unchanged nor estimates the percentage of drafts rendered obsolete.

| Archive | Purpose |
| --- | --- |
| [evidence/manifest.json](evidence/manifest.json) | 250 dated CLML responses. Two initial HTTP 502 responses, for the earlier Housing Act 2004 sections 213 and 214, were retained as receipts. Both succeeded at the next attempt. |
| [controls/manifest.json](controls/manifest.json) | 63 additional texts for checking the close readings, amendments and time conditions, including Welsh-language and made or enacted versions. They do not add to the sample. |
| [treaty.json](treaty.json) | Manual transcription of the entry-into-force line from Treaty Series No. 30 (2026), volume I, title page. The audit parses that date. Verification against the linked PDF and the Government’s summary is a human check. |
| [readings.json](readings.json) | Short editorial readings of the 24 changed locations. They are attached after measurement. The release check fails if their keys cease to agree with the measured set. |

The two manifests use relative legislation.gov.uk paths as keys. Digests are SHA-256 of uncompressed XML bytes. They protect against an altered local capture relative to its manifest. They cannot authenticate an edited manifest or establish the historical truth of the publisher’s version.

## Rules for comparing the words

1. Require a CLML document, the requested instrument and day in its document URI, the requested dated locator in the Dublin Core identifier and a matching provision URI. Check the publisher’s version date. It may be earlier than the requested day. Reject conflicting version labels and out-of-period, prospective or repealed targets, including a negative match on an ancestor. A failed fetch is unresolved. A corrupt local copy fails release verification.
2. Locate the addressable `P1` or whole `Schedule` by its absolute identifier. Check linked concurrent versions, extents and alternative references. Unpaired versions, duplicate unlabelled targets, nested alternatives and non-text objects such as formulas are reasons to withhold comparison. A date printed on a URL cannot override these checks.
3. Compare the ordered `Text` blocks and XHTML table cells in each version. A cell is read once including nested text. Collapse whitespace and preserve punctuation, case and inline joins. Omit commentary and footnote references. Headings, renumbering alone, stand-alone list labels, annotation changes and formatting lie outside the main stream. Text inside an amending provision or an inserted quotation is included. A repeated dot marker is left as printed.
4. Suppress words inside `Repeal RetainText="true"` to examine the amended wording. The suppressed words may still govern saved cases. If the repeal bears an explicit `Extent`, partition the enclosing extent by the inline labels and retain the text outside the repeal. This handles the supplied limited repeals. It is **not** a general territorial consolidation engine. Without a scoped repeal or an explicit concurrent version the observation is the publisher’s combined text. Commencement for particular purposes, variations within a provision and application to people or transactions still require legal reading.
5. Compare the sequences of text blocks within labelled versions. For display, group by printed paragraph path and cell position. A sequence alignment reports only changed runs of complete blocks. Both old and new XML identifiers survive a replacement. Display grouping is an aid to reading, never evidence of legal correspondence. If grouping and the sequence comparison disagree, withhold the result.

In `results.json`, `status` is `changed`, `same` or `unresolved`. No null or absent paragraph is silently described as a repeal. In a segment, `before` or `after` is null when that side of the aligned run is empty. A null end can reflect a retained deletion or realignment. `before_blocks` and `after_blocks` are inclusive, one-based ranges **within the displayed paragraph, extent and cell**, after projection. `anchor` is the first available identifier, preferring the later text. `variants` lists compared concurrent branches or partitions of a scoped repeal. `retained` counts marked XML nodes, not legal changes. `new_operative_links` contains newly observed URIs marked operative in linked textual annotations. Neither these links nor the prose in `reason` determines the measured status.

## What we changed during review

| Initial rule or tempting shortcut | Counterexample and disposition |
| --- | --- |
| Accept a dated document if the root and locator agree | Four responses have `Match="false"` on the enclosing group. A comparison without that check calls Procurement Act 2023 s 2 and Public Contracts Regulations 2015 regs 1 and 84 changed, and Automated Vehicles Act 2024 s 93 unchanged. All four are withheld. See `measurement.unresolved`. |
| Require the version start to equal the date in the URL | In 224 of 250 files the metadata’s `dct:valid` predates the requested day. Exact equality would reject valid earlier-starting versions. The date in the document and locator must still agree with the request. |
| Discard every retained deletion irrespective of extent | The Welsh revocation masks the English words in SI 2007/797 art 2. The initial result was a match. The operative-link check exposed a new amendment. The corrected English branch reproduces SI 2026/325 reg 7, while the Welsh branch remains empty at both dates. |
| Keep every retained word, or ignore table cells | The first alternative misses the omission of Housing Act 2004 s 215A. The second misses both Companies Act size tests. These are deliberate sensitivity runs. |
| Treat the XML hierarchy as a legal citation | One version of CJA s 133 has `section-133-h` directly below the section. The enacted instruction explicitly names subsection (5)(h). Only the displayed citation was adjusted. Both recorded ids remain unchanged. |
| Treat a change to a section as evidence that a particular amendment was applied | The six destinations of the Data (Use and Access) Act 2025 s 88(12) were all updated for s 70. Five of the eight s 88 targets still reproduce the earlier wording. The underlying sample counts the words supplied. It does not impute a change. |
| Search the whole amendment paragraph for the expected Welsh term | The correct term occurs in the introduction. Only the quoted words inserted into s 88(4) reveal the mismatch. The English s 161(6) control has an extra terminal full stop in the revised XML. That punctuation discrepancy is recorded separately from the agreement of the consent terms. |

The `target_notices` list in [audit.json](audit.json) keeps 23 distinct unapplied effect entries from 11 of the 125 later responses. A URI beneath `AffectedProvisions` must identify the location itself or a descendant, on a slash boundary. A range counts once when either endpoint matches. This is a reproducible list of leads. It misses effects affecting a larger unit, a range with neither endpoint inside the target, and non-textual changes without such identifiers. Neither a dated notice nor a prospective flag establishes commencement. SI 2026/360 supplied a useful counterexample to the idea that all absent amendments are late. SI 2026/746 moved the relevant change to May 2027.

The final 121 comparable pairs split 24 to 97. [audit.py](audit.py) also follows the `CommentaryRef` identifiers within each target to F annotations, collecting only their `Operative="true"` links. All 24 changed targets gained at least one such link, and the other 97 did not. The checks are correlated and the first discrepancy informed the code. This is neither held-out validation nor evidence of perfect detection.

An earlier public-data retrieval on 25 November 2026 permits a different test. The 50 identical URLs in the housing archive keep the legal date fixed. Bytes changed for 28 documents. The compared bodies matched in all 49 usable pairs. The remaining one was the uncommenced automated vehicles provision. The results do not imply that the publisher never revises the historical body text.

## What the close readings establish

- Four substitution exercises replay the exact instructions for Housing Act s 213, the 2007 order and the two Companies Act tables against every compared block of each target. The company example counts conditions for a first, twelve-month financial year. It does not decide accounts or audit obligations.
- The procurement check rebuilds both international-agreement lists from SI 2025/1337 and SI 2026/297. It compares illustrative event dates with the transcribed treaty date. The legal conclusions assume a valid saved framework or system and the events specified in the essay. Individual treaty coverage, procurement geography and the facts constituting notice or contact remain open.
- In the appeals case, the enacted instruction is applied once in each version. The comparison set is every destination following the fixed formula in s 133(5). The tests check the words of the enabling provisions. A court’s construction of the reference and any right to compensation are outside the test.
- In the Welsh case, the program compares the consent terms inside each insertion, the revised host and the corresponding destination, separately in each language. The vocabulary and legal interpretation are editorial. The six comparisons make no claim about bilingual legislation generally.
- The data access check follows every entry in s 88(12) of the Data (Use and Access) Act 2025. The program reads the numbers from the list and resolves the five tagged instrument citations and one Act named in prose. It compares each entire specified passage against the earlier text and against the enacted substitution. Any third outcome is classified separately. XML effect notices are matched by amending Act, subsections, operation and target. The matched control uses all six overlapping destinations of s 70(9), omitting the two INSPIRE instruments. These results were investigated after the discrepancy came to light. Commencement and the scope of savings require a legal reading.
- The notices in `audit.json` are the instrument-level correction slips and outstanding effects returned with specified fragments. A list for the instrument may contain matters unrelated to the section in question. An empty list cannot rule out unpublished corrections.

## Taking another observation

Use a fresh directory. The collector needs `curl`, spaces network requests by at least five seconds within a run and stops on HTTP 429 or 503. Review the publisher’s [fair use policy](https://www.legislation.gov.uk/fair-use-policy) and [robots guidance](https://www.legislation.gov.uk/robots.txt) before starting. These commands repeat the same requested dates at a later retrieval time.

```sh
capture_dir="$(mktemp -d)"
python3 research/changes/collect.py "$capture_dir/paired"
python3 research/changes/collect.py "$capture_dir/controls" --controls
python3 research/changes/compare.py --evidence "$capture_dir/paired" --measure-only --write "$capture_dir/results.json"
```

Reusing the staging directory resumes a partial run. Use `--retry-failed` for one further pass when appropriate. The tool records the earlier failed receipts. The published evidence directories cannot be used as staging directories. A new observation needs a fresh review of the differences, scope, readings and controls before publication.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). CLML is supplied by The National Archives via legislation.gov.uk. The retained European text is the UK version of Regulation (EU) 2016/679. The source Acts, publishers and external decisions retain their own notices. No endorsement is implied.
