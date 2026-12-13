# What did the earlier court decide?

Set on 13 December 2026, after the whole-judgment comparisons, before the new searches. The enquiry concerns the earlier decision named in each question. Give an account of what that court actually did with the point. Do not use a later decision as evidence of the earlier court’s reasons.

## Instructions for each reading

Open the assigned questions only. For each, find the text of the **earlier judgment itself**. Prefer the official text. A complete public transcription from a recognised law report, court archive or legal database can also be used. A case summary, editorial headnote, quotation in another judgment or result snippet on its own does not qualify. Check the court, date and citation against the text. Capture a durable public link to the reasons you read. Give the most precise paragraph references possible, using printed page and speaker for unnumbered reports. Do not reproduce substantial text.

Classify what the earlier court **did** with this particular issue.

* **applied** — the court used its own answer to dispose of a live issue. A reason sufficient on its own may qualify if actually adopted in disposing of the issue.
* **aside** — the judge addressed the point but did not use the answer to dispose of a live issue. Include a hypothetical, an illustration, discussion explicitly left open and an acknowledged aside. Explain any relevant reservation.
* **unclear** — the text is available but it is hard to separate assumption from determination, identify support for the exact proposition or tell whether it affected any live issue. Give the specific reason.
* **unseen** — the original reasons could not be verified. Say what was looked for and give a reference for unresolved identification if one was found. Do not reconstruct an answer from subsequent authority.

The question may rest on a mistaken premise. Correct it openly. Do not infer the result on an issue from who won the case. Do not treat a single opinion, advocates’ argument, editorial material or an agreed assumption as the court’s decision. A finding here is a description of the role of an answer in particular reasons, with no conclusion about what binds anyone today. Distinguish the reasons of individual judges where necessary.

## Record

Return one JSON object per question in the given order, in one JSON array. Keep the id. Record a short case title, best citation, court and decision date in ISO format. Use null for unavailable information. For an unseen case give any reliable identification found, but leave the citation, court or date null if unverified. Record the following fields.

* `id`, `name`, `citation`, `court`, `date`.
* `finding`, exactly one of the four labels above.
* `answer`, a short account of the court’s actual conclusion in your own words, or null if unseen.
* `reason`, a concise explanation of the classification referring to the issue decided and the order or a specific reason it cannot be determined. If unseen give your search limitation.
* `speaker` and `pin`, the judge or judges and the relevant paragraphs or page as text. Both null if unseen.
* `url`, the full address of the original judgment you actually read or null if unseen. If a secondary record helped identification or a partly readable text fell short, put its address in `lead` and describe it in `reason`. Otherwise `lead` is null.
* `exposure`, a short description if a later view of this point became apparent during the search, otherwise null. Do not deliberately consult it.

Writing should be precise, economical British English. Aim for 15–50 words in each of the answer and reason. Do not include opinion about the merits of the later law. Leave a real gap visible.

## Design limits

We chose the questions after reading the later judgments. We shuffled them with seed 490 and dealt them across three sets of questions. Each set goes to a separate AI reading with the instructions above, the question list, public web access and no later case key supplied. The selection, wording, public searches and prior knowledge can all suggest answers. This is a source-finding and checking exercise. It supplies neither a blind validation sample nor a population estimate. Preserve the first returns. Record challenges, revisions, additional source retrieval and links to the later judgments separately.
