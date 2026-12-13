# How often can a narrower request lose part of the answer?

Recorded locally on 13 December 2026 before the 64 further requests. The list
is conditional on examining the full documents and the Immigration Act example.
That is the discovery case. We already knew its narrow XML response had only
the first of two entries, its next link pointed back to itself, the neighbouring
letter worked and the parent retained both. We also knew that the full files
contain territorial alternatives, mixed labels and retained repealed text.
No random draw, external registration or population estimate is claimed.

* Hold the 18 groups in selection.json fixed. Each shares a nested id, IdURI
  and dated DocumentURI within a single physical P1 in the 61 source files.
  All measurements concern the edition requested for 1 January 2025.
* Request each shared DocumentURI as XML over HTTPS, its nearest numbered
  parent, its P1 and one nearby unique DocumentURI. Prefer the closest sibling
  of the same level under that parent, then a different nearby numbered node
  within the P1, then the nearest node of the same level in the file, in
  document order with earlier ties first. A control may be shared between
  groups. Compare controls once per distinct URL too.
* As a secondary test, replace the last identifier component with each
  different printed number in the group, retaining any territorial suffix.
  A plausible spelling can also lead to other text. Do not infer a correction.
* Reuse three recordings from the discovery case. Deduplicate the remaining
  requests by exact URL. Preserve unsuccessful replies in the ledger and
  distinguish network failures, non-200 responses, redirects and other text.
* For each route, inspect the returned identifier, the matched numbered
  nodes, their labels, order and normalised visible wording against the full
  source. Count shared-address occurrences and compare the ordered sequences
  including multiplicity. Attribute first or last only if the wording and
  number distinguish them. Check whether a next link names the request again.
  Record any version change or uncertainty. Do the wider requests recover
  every occurrence? Does the nearby unique target return its own text?
* These are tests of delivery and representation. Preserved text need not
  be in force. An edit, an extent difference or a second legislative branch
  can explain a difference without indicating a defect in the law.

SHA-256 of selection.json
`025ee67328a53f1d80f0aeac06dc824de9d8a46fde919e15130a0e1880c521dc`

SHA-256 of routes.py
`c16484121303be8c1b558fa6fcadc9b42f14ca15f03945f3b45b0f6db1b839d2`
