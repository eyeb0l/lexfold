# Lexfold handover · 13 December 2026

Start with [the findings](../site/summary.html), [the research index](../site/report.html) and [the December decisions](../site/reassessment.html). If you only have an hour, review the two insurance questions under **First research session** below. The [November audit](AUDIT.md) and screenshots in `docs/verification/` belong to the earlier edition.

This is a local working edition. The review material comes from AI-assisted research. No practitioner has approved the drafts, no volunteers have taken the reader trial and nothing has been published externally.

## What is here

- **Reading and navigation.** The [home page](../site/index.html), 80 chapters, [22 areas](../site/areas.html), search and evidence registers work from disk. The [downloads](../site/downloads.html) include an [EPUB](../site/downloads/report.epub), a Markdown edition, trial materials, the standalone proof files and three reconstruction archives.
- **Law over time.** Keep the original **1 January 2025** baseline. Later work compares 125 cited locations with **1 December 2026**. The [comparison](../site/comparison.html) records 97 matches, 24 changes and four unresolved version checks. The dates a publisher supplied a file, an amendment took effect and a person acted can all differ.
- **The 2025 primary legislation collection.** There are 68 enactments in 73 texts, including five Welsh pairs. The [offline readings](../site/acts.html) preserve the captured words and restore 515 missing destinations used by 2,040 internal links. The repairs are local. [The fidelity audit](../research/annual/display/fidelity/README.md) compares the pages with the captures. The original atlas of 61 selected instruments is a separate collection.
- **Judgments.** There are two readings each of 130 distinct UK Supreme Court judgments in the collection for 2024, 2025 and 2026 through 1 December. Use [the paired readings](../site/readings.html) and [paragraph finder](../site/paragraphs.html) together. The [earlier-court exercise](../research/judgments/whole/earlier/README.md) is a selected follow-up on 47 points.
- **Proofs.** [The register](../site/proofs.html) links 352 named results in 32 studies to the statements and source. Three studies use Lean directly. The other 29 also check exported proofs with six checkers. A proof establishes a consequence of its definitions. The interpretation, classification of passages and completeness of inputs need legal review.
- **Reform.** Of 35 proposals, the editorial reassessment retained 15, narrowed 18, replaced one and paused one. Read the [next steps](../research/reassessment/actions/README.md) separately from those decisions. Keep the seven earlier drafts and the objections to them. The proposal to repeal the compensation provision remains on hold.

## First research session

1. **Separate two insurance questions.** Read [the return for oak-4](../research/judgments/whole/earlier/oak.json), the linked Court of Appeal judgment at paragraphs 66, 83 and 89 and *The Polar* at [41–42](../site/readings.html#case-2024-2). Record the earlier court’s use of a general presumption separately from its interpretation of clause 12. A second ground can resolve an issue without needing every general statement made on the way to it. Log the new view separately from the first return.
2. **Obtain the missing originals.** The [list of 16](../research/judgments/whole/earlier/README.md#what-to-check-next) gives the return IDs and later citations. Search authorised reporting services and library holdings. Check identity, speaker, exact proposition, pinpoint, order, any separate opinions and subsequent treatment. Keep inaccessible originals marked `unseen`. The other 31 source reports also need an independent reader. Fourteen searches may have exposed the reader to later material. Do not present the comparison as a blind estimate of accuracy.
3. **Review one model against the law.** Start with [Half of what?](../site/management.html) and the [assumptions and replay](../research/judgments/management/README.md). Check sections 72, 75, 78, 79, 81 and 112 of the 2002 Act at the claim date. Then test joint leases and one person holding several flats in a separate extension. Keep qualifying flats, tenants, agreements to join, actual membership and service distinct. Check the procedural issue in *Avon* against *A1 Properties* independently of the arithmetic.

## Then, in order of value

- **Recheck dates and citations.** Resolve the four [version failures](../research/changes/essay.md) before using those comparisons. The baseline files for Procurement Act 2023 s 2 and Automated Vehicles Act 2024 s 93 carried later text. The later files for Public Contracts Regulations 2015 regs 1 and 84 were marked repealed. Trace savings against a specified transaction. Record any new retrieval separately.
- **Finish source work.** Use [the access ledger](source-access.json), [the exception reviews](../research/verification/reviews.json) and [the pinpoint method](../research/verification/pinpoints/README.md). The 2,291 source entries include restricted, reading-only and uncertain records. A successful response or PDF signature establishes little about the proposition cited. The pinpoint audit still has 59 unverified PDF destinations. Two missing HTML anchors are kept deliberately as worked examples. Five bill targets use alternative copies. Some original PDFs and court texts are outside the distribution. Preserve the receipts, obtain authorised originals where necessary and compare their digests before repeating extraction.
- **Test with people.** Review the [trial audit](../site/fieldwork.html) before recruiting for [the tax study](../research/fieldwork/README.md). The original files cover only six of nine threshold combinations. Include the missing distinctions and test when conflicting amounts matter. Freeze the revised design and scoring, arrange consent and data handling, then measure errors, uncertainty, time and access. This compares a check card with existing materials. Draft legislation needs a separate assessment.
- **Editorial work.** Try starting from [the Northern Ireland deposit question](../site/HOU-02.html) and follow the change of date into [the comparison](../site/comparison.html#nisi-2006-1459-article-5B). Put the effective date and supporting provision next to the opening answer. Revisit the entry into [the two schedules](../site/blocks.html#two-schedules) from a shared link. Watch someone unfamiliar with the collection find the correct territory and return to their place. Use observed difficulty to shorten the route through the research index.
- **Independent scrutiny.** Seek review in the relevant jurisdictions, including original Welsh texts and territorial alternatives. Check keyboard use, screen readers, zoom and an EPUB reader on real devices. Browser automation cannot establish comprehension, assistive technology behaviour or the practical costs of a mistake.

## Working on the edition

Edit chapters under `research/`, the reading order in [tools/library.py](../tools/library.py), the area index in [data/subjects.json](../data/subjects.json) and the templates and assets under `web/`. Rebuild `site/` from those inputs. It is a generated publication. A manual change there will disappear. Keep the source and the regenerated downloads together when preserving the work.

Use Python 3.11 or later. Install [the build dependencies](../requirements.txt) in a virtual environment. For a fresh extraction follow [REPLAY](REPLAY.md) first. From an existing checkout, the main offline commands are below.

```sh
python3 -B tools/build.py
python3 -B -m unittest discover -s tests -p 'test_*.py'
python3 -B tests/audit.py
python3 -BS tests/pinpoints.py
node tests/search.cjs
python3 -B tests/rebuild.py
```

The [research launcher](REPLAY.md) has separate PDF, CSS and Lean profiles. The [standalone check](STANDALONE.md) compiles the actual downloads. To run the browser checks install the locked Node dependencies under `tests/`, with browsers available to Playwright. Run `node tests/browser.cjs chrome`, then repeat with `firefox` and `webkit`. The layout and axe checks live in `tests/layout.cjs`. Use `node tests/statutes.cjs chrome --click` for the statutory links.

A change to a sealed input can invalidate several later studies. Compare the old and new evidence and the derived results before updating a digest. If the statutory page template changes, inspect the [fidelity comparison](../research/annual/display/fidelity/README.md) before recording a new baseline. Keep original search returns and all deliberate counterexamples. Check [credits and redistribution](CREDITS.md) before adding any source text to an archive.

## Validation record

See the [December checks](CHECKS.md) for what was run and the limits of that evidence.
