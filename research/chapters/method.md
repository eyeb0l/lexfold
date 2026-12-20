# How to read the evidence

Take a claim that a rule changed. Which words changed? On what day? For which people? Could someone acting that day have found the text we are reading now?

Those questions need different evidence. A dated Act can include an editor’s later correction. A new Act can leave the old rule in force for a particular transaction. A correct quotation can come from the losing side in a judgment.

## Start with the date

The original studies ask a common historical question at **1 January 2025**. We collected those texts in November 2026. The publisher can reconstruct an earlier version using material that became available later. Treat the date of the law, the date of the event and the date of observation separately.

The follow-up studies use their own dates. [The comparison of cited provisions](comparison.html) takes two dated views, 1 January 2025 and 1 December 2026. It covers 125 distinct locations in 51 instruments cited 262 times. A whole schedule and a single paragraph each count as one location. Of the 51 locations cited by the seven drafts, 11 changed. Only seven were places the drafts would amend directly. [One of those seven changed](changes.html#one-insertion-point-different-tenancies).

Keep a failed comparison in the count even after finding a way to answer a narrower question. In the [four follow-ups](unpaired.html), we requested the files again, checked which versions the publisher returned and read the commencement and saving provisions against specific facts. The resulting answers leave the original comparison intact.

A later decision can also change the reading of words that stayed the same. Before using a proposal, check its [reassessment](reassessment.html), [later developments](updates.html) and the law for the facts and date in question. No study here supplies a comprehensive current citator.

## Choose the right collection

| Question | Where to look | What to watch for |
| --- | --- | --- |
| What else must I open to understand this section? | [The original atlas](atlas.html) of 61 selected instruments | A title can be mentioned without controlling the answer. An essential connection can go unmarked. |
| Does the published link take me to the words it names? | [Primary legislation for 2025](acts.html), 68 enactments in 73 texts | An address can work perfectly and still point to the wrong paragraph. |
| Whose view is this, and what did the court decide? | [Two readings of 130 Supreme Court judgments](readings.html) | Check the issue, the judge, who agreed and the actual order. It covers 2024, 2025 and 2026 up to and including 1 December. |
| Would a different presentation prevent error? | [A proposed reader study](fieldwork.html) | The files, marking rules and simulated checks are available. We have no participant results. |

These collections answer different questions. A count of links, time spent finding a rule and the cost of a missed deadline each matter in their own right. We have no defensible way to combine them into a single score for an Act.

## Follow a claim back to the words

[Lexifina’s account of formalising US case law in Lean](https://lexifina.com/blog/formalizing-all-us-case-law-in-lean) suggested a useful discipline. Identify a proposition, keep the passage that supports it and make the reasoning open to challenge. The courts, powers and rules for following precedent have to be established for the system hearing the case. [Two appeals heard by the same five judges](forum.html) show why the name of the court matters.

For the Supreme Court readings we kept the web and PDF answers separately. [Open the two accounts](opening.html), follow the paragraph numbers and look at the reasons either side. An argument made by counsel, a comment in passing and a ground of decision can each use exactly the words a search is looking for.

The readers were AI systems. Different assignments can repeat the same mistake. Where we could not verify an earlier judgment we kept the gap visible. An agreement rate measures what those assignments returned. A lawyer still needs to check the characterisation, its scope and any subsequent treatment.

Check what the number belongs to as well. In [one judgment in 23 languages](twentyfive.html), paragraph 29 mentions paragraph 25 twice. The first directs the reader back within the judgment. The second refers to a different case. A working link on one number cannot vouch for the other.

## Try to break the rule

In [the right-to-manage example](management.html), we chose a simple building with a different qualifying tenant for each qualifying flat. Then we asked how often replacing the number of flats with the number of tenants could change a calculation. The [proof register](proofs.html) shows the assumptions and statements alongside the Lean source.

Lean checks what follows from the definitions we wrote. It cannot establish that they are a complete reading of the Act. A separate implementation can expose a programming error. Both implementations can share a mistaken reading. Change one fact, look for the smallest disagreement and take it back to the source.

## How we counted the original atlas

We chose Westminster and devolved legislation, orders and statutory instruments by title for comparison across fields. The sample favours contrasts. It cannot supply a UK rate. We measured English-language revised legislation in the publisher’s XML format, CLML. [Welsh texts](bilingual.html), [alternative versions](repeal.html) and [tables](graph.html) need separate checks.

The unit is an addressable `P1` element, usually a section, regulation or schedule paragraph. We exclude quoted amendments and alternate-version containers. A repealed stub or a provision yet to commence can still have an address. For section 133 of the Criminal Justice Act 1988, the Scottish text sits in a separate version. The main text alone cannot answer the Scottish question.

We take both date limits from the nearest element giving either one and leave a missing value unknown. Nine intervals run backwards in the source. We preserve them with the flag `invertedSourceInterval` and exclude them from date arithmetic. Extent identifies a legal system. Application can depend on where a property lies, who made a decision or whether a saving covers the event.

We count marked citations, citation sub-references and internal links within those provisions. A second search looks for full titles of other sampled instruments in text elements, ignoring case and an initial “The”. It misses abbreviations, indirect references and titles outside the sample. [Compare the two searches](graph.html#a-matched-comparison) before interpreting a blank entry.

The publisher’s lists of effects record what was available when we collected the files. They can include duplicates, later legislation and changes that leave the words intact. Counting those rows would give a misleading measure of amendment at the baseline.

## From a finding to a proposal

For each proposal we ask who faces a decision, what could go wrong, which source resolves the question, what example would defeat the proposed remedy and who could put it into practice. The [critical reviews](review.html) retain objections. The [decisions on the proposals](reassessment.html) record what changed as a result of further work.

To repeat an observation use the [frozen research files](downloads.html). The XML digests cover the decompressed files. A fresh request to the publisher creates new evidence. Neither a working link nor a matching digest settles the interpretation.
