# Revisiting each proposal

The 35 original papers ask different questions. These notes revisit the specific intervention in each one using a finding capable of changing a decision about it. Keep the earlier baseline analysis, original critical reviews and clause text identifiable. The notes use evidence available by 1 December 2026. Dates of direct observations and any later publication are labelled separately. This is a targeted editorial reassessment by AI systems. It supplies no professional approval.

## Shape of a record

One UTF-8 JSON object per research field, with proposal IDs as keys. Use the following fields for each record.

- `title` is a short, concrete headline for the finding.
- `action` is one of `retain`, `narrow`, `pause` and `replace`. This is a judgement about whether the proposed intervention is still a good use of effort.
- `evidence` is one to three short paragraphs of original prose. It identifies a passage, decision, later amendment, actual implementation, observation or published figure and tests the intervention against it. Include numbers, dates and limitations where necessary.
- `consequence` describes the practical difference this makes to the proposal. Say what to do or change and, where it matters, what evidence could change the decision.
- `sources` is a list of objects with `url`, `title`, `pin` and `supports`. Give direct HTTPS links to the original publication, concise descriptive source titles, the relevant paragraph, section, table, named heading or page, and the particular fact supported. Retain URL fragments for precise links. The register will deduplicate document addresses.
- `related` is an optional list of internal page keys such as `clocks` or `decisions#uksc-2025-27`.

The four editorial actions concern the proposal's scope, independently of the original implementation timetable. Retain means the original intervention remains worth pursuing within its stated limits. Narrow means keep a specified part or change the target. Pause means resolve an identified problem before proceeding. Replace means the original intervention has been overtaken or there is a better remedy for the same problem.

Source observations establish the provenance of a claim. They do not establish the prevalence of an error, the cost of a change or how a tribunal would resolve a dispute. Keep uncertainty about those questions explicit.
