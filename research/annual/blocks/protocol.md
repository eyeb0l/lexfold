# Which set of numbered paragraphs?

13 December 2026. This is a follow-up to the [link survey](../protocol.md). We know its results, including examples where a matching number is insufficient. A check on the 2015 changes to National Insurance contributions suggested a different failure. An amending Act can set out two almost identical sets of numbered provisions for different jurisdictions. A link can keep the right printed number, and even reproduce the right words, while taking the reader into the other set. We saw that 2015 example before choosing this test. It is a positive control, outside the survey.

## Question and perimeter

Take the frozen as-enacted XML from all four original 2025 series in both available languages. Report the 62 Acts and 67 texts separately from the additional two local Acts and four Church Measures in the wider check. Reconcile the number of InternalLink elements in the body and schedules with the earlier counts. Do not add made instruments or infer anything about unmarked references.

For each source in a BlockAmendment, identify the innermost such block and the unique element identified by the link's Ref in the same document. Keep missing or ambiguous Ref values apart. Count links staying in their block, leaving for ordinary text, and entering a different amendment block. Preserve the direction in the surrounding text. Do not infer which statute is being amended from the instrument's own jurisdiction or from a generated identifier.

## Tests

1. For every link between different blocks, take the address of the target inside its own block. Use the ordered labels of all containing numbered P1 to P7 elements down to and including the target, with their hierarchy. Require a numbered target. Look for a unique local counterpart at the same address in the source block.
2. Where such a counterpart exists, compare the visible words of the two target provisions after collapsing whitespace. Keep punctuation, capitalisation and numbers. Report overlapping text and complete matches separately from address matches. Also report how often a conventional number check can be made at the source. Review the cross-block results even if no exact match is found.
3. Run the same tests against Schedule 1 to the National Insurance Contributions Act 2015. Read the enclosing directions in paragraphs 3 and 12 and compare printed text, XML and the linked HTML where available. Keep apart the meaning, the XML destination and the human-readable destination. A correct local link with a second possible destination elsewhere is a useful negative control. Look for one and report its provenance.
4. Separate a legitimate reference to material in another quotation from a conflict with the governing direction. Identify missing evidence. Leave unresolved cases open. A mechanical test can identify the effect of changing an address, but it cannot establish that the two provisions have the same history, scope or legal effect.

Record source, target, any candidate in the source block and stable pinpoints for the findings. Keep all denominators in the machine-readable result. Preserve the earlier analysis and distinguish later exploratory checks from this plan.
