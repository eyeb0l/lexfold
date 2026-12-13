# What counts as a destination?

Exploratory audit, 13 December 2026. Preliminary inspection had already found the split between 1,956 bare references and 153 full URLs, the unusual identifier at section 1119 of the Corporation Tax Act 2009 and seven overlaps between two European URL forms. It had also checked the effect of omitting inline amendment and extract content. This is an independent replay and investigation of those findings.

1. Read the same 61 frozen English XML texts dated 1 January 2025. Check hashes, root identities and the frame. Reconstruct title mentions and eligible citation, citation sub-reference and internal-link elements in numbered provisions. Compare source, address, channel, destination and multiplicity with the first edition. Compare all resulting non-self instrument pairs and the sets of originating addresses by channel.
2. Parse complete URLs by scheme, host and path. Distinguish same-document links, bare identifiers, numbered instrument identifiers, European paths and residual strings. Check every bare identifier against all XML ids of that source. Inspect the labels and metadata behind irregular URLs. A reference to a unique node does not settle whether the node is right.
3. Retain standard European paths in a separate sensitivity count. Compare the raw source and URL pairs with a purely syntactic key made of type, year and integer number. Count collisions with numbered identifiers at both target and directed-pair level. Check all collisions at the source. Inspect the remaining irregular full URL against the named authority, keeping any suggested reading separate from the original.
4. Measure what changes when omitting just inline amendment and extract content, and when omitting entire text units containing such elements. Keep the original table sensitivity study separate and identify any overlap between its incremental pairs and these additions. Report both the 61-instrument comparison and the wider graph. Neither proves that a linked destination governs the facts or resolves in a web browser.

During inspection we found that some numbered identifiers themselves use leading zeroes. We consequently apply the numeric comparison to **both** URL forms. We also compare the Ref of every addressed internal link with the same document’s XML ids and count citation tags with no visible text. These are follow-up checks. The case at Enterprise Act 2002 section 126 was selected from the missing ids.

## Reproduction

Use Python 3.10 or newer and its standard library. The script imports no production code and makes no web requests. In a source checkout it reads `data/raw/*.xml.gz`, `data/corpus.json.gz`, `data/analysis.json` and `data/sensitivity.json`. From the downloads, extract the code and research archive together with the legislation and Bills archive and put the separately distributed corpus, graph and table-cell files in `data/` under those names. Run from the project root.

```sh
python3 -B research/validation/edges/verify.py
python3 -B -m unittest -v research.validation.edges.test_verify
```

The first command compares the reconstructed report with `results.json`. Only `--save` replaces the report. The field `citation_url_pins` records each full citation URL, its originating provision pins and the number of tags at each pin. Provision pins use the part after `/id/`. The proposed local id and the EUR-Lex reading are separate fields. A title hit gets the target identifier from the supplied 61-title list. Only citations in the three European series undergo numeric grouping. For those citations the year, number and class in the XML are checked against each URL before grouping. The published overlap uses the source and destination together. Identical destinations reached from different sources remain separate pairs.
