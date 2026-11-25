# How to read the evidence

The legal baseline is **1 January 2025**. It gives every field the same historical question and puts recently enacted regimes alongside their transitional predecessors. The texts were collected in November 2026. Later official editorial work, retrospective amendments and present-day metadata can appear in an earlier dated view. The baseline does not describe current obligations. A reference to later guidance identifies evidence about presentation and cannot establish what a person saw in 2025.

## Four different difficulties

| Dimension | Observable question | What would test its consequences? |
|---|---|---|
| Structural | Which texts and versions must be opened to answer a specified question? | Record necessary documents on a verified path, then compare the errors of readers using alternative presentations. |
| Semantic | Does the same expression select the same people, events or days in context? | Test one fact on either side of the boundary, including statutory exceptions and judicial qualifications. |
| Procedural | Who must act, when, and with what evidence? | Follow actual transactions, separating waiting time from time spent by each party. |
| Practical | Who suffers if the answer is wrong or arrives late? | Examine correction, appeal, exclusion and costs by user group, including people who abandon a process. |

We do not add these dimensions. A dense but stable professional code and a short, frequently misunderstood citizen-facing deadline cannot be ranked on a common scale without deciding whose time, risk and rights count most.

## The computational perimeter

The sample deliberately includes Westminster Acts, Acts of the devolved legislatures, orders and statutory instruments. It is a set of institutional and sectoral contrasts, selected by title before graph extraction. It is neither a random sample nor a denominator for the entire statute book. English-language revised CLML is the measurement surface. Welsh-language divergence, local and private Acts, case law, regulator handbooks and much delegated law lie outside the graph.

The unit is an addressable P1 XML element, commonly a section, regulation or schedule paragraph. We count occurrences outside quoted amendment blocks and alternate-version containers. A repealed stub or a prospective provision can still have an address. Heading and extent use ancestor markup where present. The date bounds come as one pair from the nearest element declaring either bound. An unspecified bound remains unknown. This avoids constructing an impossible interval by joining dates from different levels. Extent identifies the legal systems of which a provision forms part. Application can turn on the location of land, a public authority, a person, an event or a saving. We make no automatic inference of territorial application or commencement. The raw XML preserves alternative versions, commencement and editorial annotations that the compact table omits.

We count explicit citation, citation sub-reference and internal-link elements inside addressable provisions. Independently we match the normalised full titles of other sample instruments inside Text elements. Title matching ignores case and a leading “The”. It misses abbreviations, renumbered provisions, anaphora and references to out-of-sample titles. It can find a mention with no substantive dependency. A citation in legislative text may amend, define, except, cite a historic rule or merely supply a name. The graph groups identifiable targets by instrument, retaining originating provision addresses and detection method. Bare fragment identifiers and unfamiliar URI schemes that the normaliser cannot classify remain in the downloaded corpus. Open-text requirements and judicial authorities have no automatic edge.

The effects list is a retrieval-time editorial feed attached to a historical document. It can include later enactments, duplicates, non-textual effects or changes marked as not requiring application. Its rows do not measure amendment frequency at the baseline. The preambles of sampled instruments preserve evidence of makers and enabling powers; no universal current-owner classifier is claimed. Checksums cover the uncompressed XML. Rebuilding from the included captures is a replication. Refetching is a new observation.

## From a lead to a recommendation

For each candidate we ask for an identifiable decision, a plausible error pathway, the legal source that resolves it, a counterexample and an implementer. A legal proposition can be well established when both the prevalence of error and the benefit of intervention remain unknown. An editorial defect is evidence about the text. It is not a finding that courts, authorities or claimants have in fact reached the wrong result. The dossiers label factual observations, interpretations, proposals and confidence separately. Where there is no material identified judgment, the textual exercise makes no judicial prediction. Research does not include a comprehensive citator search for every provision.

The initial ambition of around fifty proposals was a search target. Several superficially similar opportunities collapse into a single underlying intervention. Some are unsupported by evidence about real users; others require a substantive political choice. The catalogue counts identified interventions once, including trials subject to explicit gates. We give no national savings figure. Dated snapshots and finite models do not warrant an opinion on any individual case.

The compensation investigation supplies a concrete test of the alternate-version exclusion. In the dated XML for Criminal Justice Act 1988 s 133, the Scottish section group is in a Versions element. The main group cannot answer the Scottish question. A complete jurisdiction-aware corpus must preserve alternatives and link them back to the affected location; this edition's counts deliberately describe the main extraction surface. [Read the territorial test](repeal.html)

An additional integrity check found nine reversed date intervals in the source elements themselves. The compact records retain the supplied dates and flag these cases with `invertedSourceInterval`. They cannot support date arithmetic. The initial pipeline had also combined boundaries from separate ancestors; that error was corrected before publication. XHTML tables are examined in a separate sensitivity analysis. [Results and counterexamples](graph.html)
