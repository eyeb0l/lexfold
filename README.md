# Project Lexfold

An independent, AI-assisted study of how people find, interpret and apply UK law. Open [Lexfold](site/index.html), [read the findings](site/summary.html) or [pick up the work](docs/STATE.md). The publication works offline.

The original legal baseline is **1 January 2025**. The December 2026 follow-up compares dated texts, revisits all 35 proposals and follows specific points through Supreme Court judgments up to **1 December 2026**. Later observations have separate dates. The [method](site/method.html) sets out what each collection can establish.

On **20 December** we revisited [what the earlier judges actually decided](site/scope.html) and [who counts towards the right to manage](site/capacity.html). Compare three readings of a charter’s insurance clause or change the leases and dates in a five-flat building. The [checks](docs/CHECKS.md) distinguish the source evidence from what the examples prove.

The **15 December** work follows up [the missing earlier judgments](site/opening.html#what-changed-when-we-found-the-reports), [joint leases and incomplete membership records](site/management.html#five-flats), [four difficult version checks](site/unpaired.html), [award corrections](site/corrections.html) and [a reference in 23 languages](site/twentyfive.html). The [revised payment exercise](site/fieldwork.html) has yet to be run with people.

For a fresh reading of the earlier judgments, start with the [question pack](site/downloads/earlier-questions.zip). It keeps the later pairings and Lexfold’s answers out of the reader’s materials.

## Read or serve the publication

Open **site/index.html** directly, or serve the ready-built static directory from this repository.

```sh
python3 -m http.server 8472 --bind 127.0.0.1 --directory site
```

Open **http://127.0.0.1:8472/**. A static web host can serve the contents of **site/** without a backend, build step, client routing or absolute site-root paths. No public deployment has been performed.

| Deliverable | Location |
|---|---|
| Report and executive summary | site/report.html, site/summary.html, site/downloads/report.md, site/downloads/executive-summary.md |
| Proposals and sector studies | site/catalogue.html, site/areas.html, site/downloads/catalogue.json |
| Draft clauses, correspondence, tests and limitations | site/drafts.html, site/downloads/draft-legislation.md, data/crosswalks.json, research/{housing,information,work,institutions}/ |
| Critical review, rejected options and implementation | site/review.html, research/reviews/, site/repeal.html, site/roadmap.html |
| Reproducible empirical work | research/empirical/ and research/information/foi_timeliness.py |
| Sources and primary captures | data/sources.json, data/raw/, research/*/evidence/, research/work/publication-check.json |
| Provision dataset and graph | data/corpus.json.gz, data/analysis.json, data/instruments.csv, site/atlas.html |
| Audit and research continuity | docs/AUDIT.md, docs/STATE.md, docs/editorial-review.md, docs/corpus-review.md |

The corpus contains public sector information licensed under the Open Government Licence v3.0. The National Archives and contributing legislatures are the sources of the CLML, not sponsors of this publication. Empirical extracts identify their publisher and terms in their respective research directories. External publications and judgments retain their own notices.

## Reproduce from the frozen inputs

Use Python 3.11 or newer. The analytical core uses the standard library. Site generation requires Jinja2 and markdown-it-py. If working from downloads, extract the three archives named in the [replay guide](docs/REPLAY.md) into the same directory. Install the pinned build dependencies in a virtual environment. The computations thereafter can run offline. See [credits and reuse](docs/CREDITS.md) for source acknowledgements.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/corpus.py
.venv/bin/python tools/diagnostics.py
.venv/bin/python tools/corpus_sensitivity.py
.venv/bin/python tools/definitions.py
.venv/bin/python tools/passages.py
.venv/bin/python tools/build.py
.venv/bin/python tests/audit.py
```

To check the whole reconstruction against an existing publication, run `.venv/bin/python tests/rebuild.py`. See the [validation record](docs/CHECKS.md) for the separate research, proof and reader checks.

Use the included data/sources.json and data/comparisons.json for offline builds. For a new observation, tools/corpus.py --fetch fetches *missing* captures from the fixed date and data/sample.txt. Work in a copy and retain the old captures and digests. Never describe a later fetch as an exact replication. tools/sources.py updates the citation-use index and fetches titles for new URLs. A successful title request is not a legal verification. tools/compare_sources.py refreshes the anchored legislative extracts. See the field directories for individual evidence acquisition, assumptions and test commands.

```sh
python3 tools/query.py find 'meaning of'
python3 tools/query.py edges ukpga/2000/36
python3 tools/query.py path ukpga/2000/36 ukpga/2018/12
python3 tools/query.py effects ukpga/2000/36
python3 tools/query.py preamble uksi/2015/102
python3 tools/temporal_cases.py
python3 research/work/verify_rules.py
python3 research/information/test_refactors.py
python3 research/information/foi_timeliness.py
python3 research/empirical/analyse.py
```

## Extend the research

1. Place a field's evidence and data.json under research/. Include arrays named areas, dossiers and drafts. Reuse an existing area name when adding an intervention. Dossier identifiers remain stable through revision. Cite the precise provision, version, case or report section in the text and supply its URL.
2. State which facts the legal test requires, where its effect extends and applies, which prior forms survive, and how the proposal affects people who cannot supply the evidence. Separate an observed discrepancy, its inferred mechanism and a policy choice. Make any contrary authority or later development visible.
3. Give consequential proposals to a different investigator. Preserve the objection, independently checked evidence, revision, disposition and sources in research/reviews/. Do not silently replace an earlier result.
4. For a draft, provide its corresponding dossier, clauses, notes, transition, individual test outcomes and remaining limits. Add a provision table in data/crosswalks.json, an original-source extract in tools/compare_sources.py and a controlled finite test where the rule permits it. For a new sector, add it to data/sample.txt only when the sampling question warrants a changed denominator.
5. Edit narrative chapters in research/chapters/ or the relevant study directory. Register the chapter in tools/library.py, add its subjects in data/subjects.json and link related cases in data/pathways.json. Regenerate sources, publication and audits. Preserve a dated branch or copy before changing the legal baseline.

Original research and metadata are separated from web/assets, web/templates and the static builder. The publication does not load analytics, remote fonts, third-party scripts or external images. Native links, tables, disclosure elements and raw downloads work without JavaScript. JavaScript adds local filtering.

For the separate table sensitivity experiment run `python3 tools/corpus_sensitivity.py` after `tools/diagnostics.py`. The independent housing comparisons run with `python3 research/housing/test_drafts.py`; verify their frozen evidence with `python3 research/housing/verify_sources.py`. The code reports test combinations separately from expected-outcome controls.

The definitions study has its own measurement perimeter. Run `python3 tools/definitions.py` and inspect **data/definitions.json**. Its published term index is **site/terms.html**. External source-access receipts are in **docs/source-access.json**. Use `python3 tools/source_access.py --sync` to check newly registered sources, leaving older observations dated.

Run `python3 tests/rebuild.py` to extract the three generated archives into an empty temporary directory, regenerate the corpus, graph, definitions and empirical results, and compare the rebuilt publication with the release bytes. It uses the same interpreter and installed build dependencies as the caller.
