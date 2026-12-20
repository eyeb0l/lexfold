# Reading Lexfold offline

Open **site/downloads/report.epub** in an EPUB 3 reader. The text reflows at the font size you choose. Turn the page after the title to start with the findings. The reader’s contents menu and the **Contents** link in each chapter open the complete reading order. The expanded list sits at the back so you can start reading without paging through the index.

## Follow a question through the book

1. Choose **Find a decision** on the title page. The index groups proposals by the conclusion reached on review. Open **TX-01** to read the evidence about payments on account.
2. **Original proposal** takes you to the earlier intervention and its limitations. **Next step** identifies a test and who could run it. **Original review** separates the objection, evidence and response.
3. Under **Related reading**, choose **A single prospective statement of the statutory payment thresholds** to open draft **TX-D1**. Move between **Draft clauses**, **Source law**, **Later law** and the **Correspondence table** to see which words would change. The second reading and the limits of the model are separate from the draft.

The common historical date is **1 January 2025**. Individual extracts identify their version. Later observations have their own dates. These are AI-assisted studies and illustrative proposals. The reviews do not constitute independent human peer review.

The studies, area analyses, programme, proposals, draft clauses, selected legislative extracts and reviews are included. An external citation needs a connection to open its publisher’s page. A link marked **[site]** opens a note giving the exact path in the companion publication, with a return link. For example, look for `downloads/clock-dates.csv` inside the folder containing `index.html`. Keep any query and fragment when opening a selected view. Interactive tools, research archives and raw court files are outside the book.

## Build and check

The normal `python3 -B tools/build.py` build writes the EPUB and includes it in the download checksums. It uses the dependencies in `requirements.txt` and needs no network access. To test the reading edition without replacing the published files, run this from the repository root.

```sh
python3 -B tests/test_ebook.py -v
```

The tests run the real download writer in temporary directories. They compare two builds byte for byte, check the reading order and metadata, trace the decision and review links, and compare citations, table values, numbered clauses and source extracts with the inputs. They also add a test study, damage navigation and check that a failed build leaves the previous book intact.

For an independent format check, unpack a [W3C EPUBCheck release](https://www.w3.org/publishing/epubcheck/) and run its JAR with Java. Substitute the path to the unpacked JAR.

```sh
java -jar /path/to/epubcheck.jar site/downloads/report.epub
```

For a browser check, install the locked dependencies under `tests/` and the corresponding Playwright browsers. Run from the root after building the downloads. The optional print check needs Chrome or Chromium and the [PDF readers](REPLAY.md#choose-what-to-run).

```sh
python3 -B tests/editions.py chrome --axe --print
python3 -BS tests/editions.py firefox
python3 -BS tests/editions.py webkit
```

The [launcher](../tests/editions.py) extracts the published book and blank TX-01 version 3 masters into a fresh temporary directory. The [browser check](../tests/editions.cjs) opens each file offline at 320 CSS pixels and measures overflow with 16, 24 and 32 pixel root text. It tries a text field and a checkbox on every case. With `--axe`, inspect both the errors and the separate manual review list. With `--print` the launcher checks the blank copies on A4 and US Letter for pagination, blank pages and characters outside the paper. It compares the extracted text of each PDF page in order with its HTML master, including amounts, numbered instructions and printed folios. It ignores whitespace to allow for line wrapping. This cannot catch every visual defect, such as overlapping characters or an invisible checkbox. It discards the test PDFs. Browser checks and EPUBCheck cannot establish how an individual e-reader or screen reader handles pagination, notes, pronunciation or table navigation.

## Maintaining the edition

* `tools/downloads.py` passes the ordered Markdown report to `ebook.publish(target, chapters, report)` before rewriting links for the standalone Markdown file. Add studies to the normal reading order and subject register. The EPUB uses those study keys, titles and groups. It checks the five reference sections against the catalogue and fails if their structure changes unexpectedly.
* The draft wording keeps its literal clause numbers. Source law and later checks come from `research/draft_review/baselines/results.json`. Tables with more than four columns are arranged as labelled groups of field and value pairs. Each value names its record and field through explicit header references. Retest WebKit when changing wrapping or hyphenation. Review new Welsh quotations when extending the language annotations in `tools/ebook.py`.
* Update `MODIFIED` for a new release. The timestamp stays fixed during rebuilds. A content-derived identifier, stable document ordering and fixed ZIP metadata make repeated builds comparable in the same environment. The writer checks the packaged manifest, spine, contents, document identifiers and links before replacing the previous file.
* The title page, notices and package metadata carry the research limits and reuse notices. See [EPUB 3.3](https://www.w3.org/TR/epub-33/) for packaging and navigation and [EPUB Accessibility 1.1](https://www.w3.org/TR/epub-a11y-11/) for accessibility metadata. The book makes no conformance certification claim.
