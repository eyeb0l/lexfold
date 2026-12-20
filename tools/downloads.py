"""Stable public exports and reproducible, local-only release archives."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

from markdown_it import MarkdownIt

import ebook
import earlier_reader
from field_sheets import print_kit
import field_revision
from propositions import TOPICS, proof_kit
from library import DOWNLOAD, ROOT, RESEARCH, area_id, FIELDS, DRAFT_FIELDS, ROUTES, DECISIONS, read, reassessments, draft_reviews, draft_baselines

DATA_FILES = ("instruments.csv","analysis.json","sources.json","corpus.json.gz","sensitivity.json",
              "definitions.json","passages.json","comparisons.json","guide.json")
CREDITS = ROOT / "docs/CREDITS.md"
ARCHIVES = ("research-materials.zip", "official-captures.zip", "companion-captures.zip")
COMPANIONS = {"blocks", "display", "safeguards", "football", "company"}
EVIDENCE = {
    "payment-tests.json":"fieldwork/v3/results.json",
    "earlier-reasons.json":"judgments/whole/earlier/results.json",
    "corrections.json":"reassessment/work/releases/results.json",
    "earlier-review.json":"judgments/whole/earlier/review/results.json",
    "earlier-checks.json":"judgments/whole/earlier/checks/results.json",
    "pdf-retries.json":"verification/pinpoints/retries.json",
    "holdings.json":"judgments/management/holdings/law.json",
    "capacity.json":"judgments/management/capacity/record.json",
    "tribunal-search.json.gz":"judgments/management/capacity/attachments.json.gz",
    "notices.json":"changes/notices/register/results.json",
    "amending-directions.tsv":"annual/company/ranges/directions.tsv",
    "amending-words.json.gz":"annual/company/ranges/register.json.gz",
    "amending-links.json":"annual/company/ranges/results.json",
    "report-index.json":"judgments/reports/results.json",
    "report-entries.tsv":"judgments/reports/occurrences.tsv",
    "report-readings.json":"judgments/reports/readings.json",
    "matched-pairs.json":"verification/intervals/destinations/model/results.json",
    "display-dates.json":"verification/intervals/display/results.json",
    "note-labels.json":"verification/intervals/notes/results.json",
    "note-destinations.json":"verification/intervals/destinations/results.json",
    "note-responses.json":"verification/intervals/destinations/evidence/manifest.json",
    "matching-cases.json":"judgments/whole/intersection/results.json",
    "orders.json":"judgments/assent/orders/results.json",
    "bank-summary.json":"judgments/assent/orders/bank.json",
    "assent.json":"judgments/assent/issues/results.json",
    "assent-first.json":"judgments/assent/issues/positions.json",
    "assent-second.json":"judgments/assent/second/reading.json",
    "assent-changes.json":"judgments/assent/second/results.json",
    "follow-notes.json":"judgments/whole/follow/notes.json",
    "follow-pages.json":"judgments/whole/follow/places.json",
    "language-reports.json":"judgments/whole/follow/reports/results.json",
    "follow-others.json":"judgments/whole/follow/whose/results.json",
    "follow-sources.json":"judgments/whole/follow/witnesses.json",
    "possible-returns.json":"longitudinal/distribution/results.json",
    "foi-example.csv":"longitudinal/distribution/witness.csv",
    "foi-choices.csv":"longitudinal/distribution/choices.csv",
    "follow.tsv":"judgments/whole/follow/register.tsv",
    "follow.json":"judgments/whole/follow/results.json",
    "follow-review.json":"judgments/whole/follow/contest.json",
    "follow-test.json":"judgments/whole/follow/comparison.json",
    "payment-cases.json":"judgments/whole/contribution/model/results.json",
    "payment-readings.json":"judgments/whole/contribution/observations.json",
    "payment-trail.json":"judgments/whole/contribution/results.json",
    "annexes.json":"judgments/whole/finder/divisions.json",
    "skykick.json":"judgments/whole/finder/appendix.json",
    "paragraphs.json":"judgments/whole/finder/results.json",
    "editions.json":"judgments/whole/editions/results.json",
    "edition-checks.json":"judgments/whole/editions/context/claims.json",
    "edition-sources.json":"judgments/whole/editions/context/sources.json",
    "directions.json":"judgments/whole/references/results.json",
    "whole-readings.json":"judgments/whole/results.json",
    "judgment-locations.json":"judgments/whole/locations/results.json",
    "same-proposition.json":"judgments/whole/agreements/results.json",
    "court-objections.json":"judgments/whole/review/results.json",
    "detours.json":"verification/pinpoints/reading/detours/results.json",
    "dated-excerpts.json":"verification/pinpoints/reading/results.json",
    "title-dates.json":"verification/pinpoints/reading/dates.json",
    "xml-dates.json":"verification/intervals/results.json",
    "canonical-check.json":"verification/pinpoints/reading/canonical/results.json",
    "film-documents.json":"annual/company/conversion/documents.json",
    "film-cases.json":"annual/company/conversion/cases.json",
    "certificate-terms.json":"annual/company/terms/results.json",
    "fifty-targets.json":"annual/company/identifiers/fifty/evidence.json",
    "fifty-readings.json":"annual/company/identifiers/fifty/readings.json",
    "recipients.json":"draft_review/recipient/results.json",
    "representations.json":"draft_review/representations/results.json",
    "identifiers.json":"annual/company/identifiers/results.json",
    "identifier-links.tsv.gz":"annual/company/identifiers/links.tsv.gz",
    "retrieval.json":"verification/retrieval/results.json",
    "detached.json":"verification/detached/results.json",
    "locations.tsv":"verification/detached/locations.tsv",
    "section-675.json":"verification/territorial/results.json",
    "placements.json":"verification/territorial/scan/results.json",
    "copies.json":"verification/sameday/wording/results.json",
    "second-copy.json":"verification/sameday/results.json",
    "appointment.json":"verification/sameday/notes/findings.json",
    "substitutions.json":"verification/sameday/substitution/results.json",
    "departure.json":"verification/sameday/transition/sources.json",
    "calendars.json":"verification/sameday/interval/results.json",
    "guidance-editions.json":"verification/sameday/interval/guidance/receipts.json",
    "guidance-readings.json":"verification/sameday/interval/guidance/readings.json",
    "guidance-examples.json":"verification/sameday/interval/independent/examples.json",
    "repeated.json":"verification/repeated/results.json",
    "narrow.tsv":"verification/retrieval/readings.tsv",
    "service.json":"verification/service/results.json",
    "twin.json":"verification/twin/results.json",
    "source-readings.json":"verification/reviews.json",
    "judgments.json":"judgments/results.json",
    "employment.json":"employment/results.json",
    "forum.json":"forum/results.json",
    "references.json":"validation/references/results.json",
    "annual.json":"annual/results.json",
    "addresses.json.gz":"annual/display/alignment.json.gz",
    "restorations.json":"annual/display/recovery.json",
    "browsers.json":"annual/display/browsers.json",
    "quotations.json":"annual/blocks/results.json",
    "safeguards.json":"annual/safeguards/results.json",
    "clauses.json.gz":"annual/safeguards/parliament.json.gz",
    "outward.json":"annual/display/outward/notes.json",
    "outward-survey.json.gz":"annual/display/outward/survey.json.gz",
    "ranges.json":"annual/display/outward/local.json",
    "instructions.json":"annual/company/ranges/local.json",
    "certificate-dates.json":"annual/company/timing/cases.json",
    "certificate-results.json":"annual/company/timing/results.json",
    "filing-dates.json":"annual/company/procedure/model/cases.json",
    "filing-table.json":"annual/company/procedure/table/findings.json",
    "electronic-filing.json":"annual/company/procedure/electronic/comparison.json",
    "switch.json":"annual/company/switch/results.json",
    "switch-history.json":"annual/company/switch/history.json",
    "switch-cases.json":"annual/company/switch/model/cases.json",
    "switch-later.json":"annual/company/switch/later/results.json",
    "inputs.json":"annual/company/switch/inputs/fields.json",
    "input-cases.json":"annual/company/switch/inputs/model/cases.json",
    "return-rules.tsv":"annual/company/switch/return/rules.tsv",
    "further-readings.json":"annual/blocks/limits/comparisons.json",
    "further-reasons.tsv":"annual/blocks/limits/readings.tsv",
    "quotation-pairs.json":"annual/blocks/model/results.json",
    "blocks.json.gz":"annual/blocks/survey.json.gz",
    "primary.json":"annual/primary/results.json",
    "implementation.json":"immigration/results.json",
    "certificate.json":"annual/certificate/results.json",
    "readings.json":"annual/readings.json",
    "links.json.gz":"annual/links.json.gz",
    "football.json":"annual/football/results.json",
    "printing.json":"annual/printing/results.json",
    "titles.json":"annual/titles/results.json",
    "paired.json":"annual/paired/results.json",
    "bilingual.json":"validation/bilingual/results.json",
    "edges.json":"validation/edges/results.json",
    "second-reading.json":"draft_review/review.json",
    "baselines.json":"draft_review/baselines/results.json",
    "actions.json":"reassessment/actions/actions.json",
    "pdf-readers.json":"judgments/statutes/independent/results.json",
    "limits.json":"judgments/limits/results.json",
    "chronology.json":"judgments/chronology/results.json",
    "hearings.json":"judgments/chronology/hearings/hearings.json",
    "authorities.json":"judgments/statutes/results.json",
    "boundary.json":"boundary/results.json",
    "liberty.json":"liberty/results.json",
    "authority.json":"authority/records.json",
    "clocks.json":"models/clocks/results.json",
    "clock-dates.csv":"models/clocks/dates.csv",
    "followup.json":"longitudinal/results.json",
    "foi-panel.csv":"longitudinal/panel.csv",
    "change-audit.json":"changes/audit.json",
    "convictions.json":"models/convictions/results.json",
    "place.json":"models/place/results.json",
    "changes.json":"changes/results.json",
    "versions.json":"changes/versions/results.json",
    "deposit-dates.json":"changes/versions/deposits/results.json",
    "territories.json":"territories/results.json",
    "formal.json":"formal/results.json",
    "boundaries.json":"validation/rules/results.json",
    "Rules.lean":"formal/Rules.lean", "Claims.lean":"formal/Claims.lean",
    "Locks.lean":"formal/Locks.lean", "Savings.lean":"authority/Savings.lean",
    "History.lean":"authority/History.lean",
    "Boundaries.lean":"validation/rules/Boundaries.lean",
}
GROUPS = {
    "Read offline": [
        ("executive-summary.md","Executive summary","The findings and the decisions they affect."),
        ("report.epub","Research report for e-readers","A reflowable book with a contents list, an index by proposal and the source passages behind the draft clauses."),
        ("report.md","Research report in Markdown","All studies, area investigations, proposals, draft clauses and reviews in one searchable text file."),
        ("draft-legislation.md","Draft legislation","Illustrative clauses with correspondence tables, savings and test cases."),
        ("roadmap.md","Implementation programme","The evidence needed before each proposal could proceed."),
        ("adversarial-review.md","Objections and decisions","A separate AI critique of each proposal and draft."),
    ],
    "Plan a reader study": [
        (field_revision.REVIEW_PACK,"Payments on account · independent review","Start here for a fresh reading. Sixteen files, source locations and a blank return. No answers, card or digest."),
        (field_revision.STUDY_PACK,"Payments on account · version 3 print masters","Organisers only. Includes answers, staff records and a local agreement template. No participants or live draw."),
        ("payment-tests.json","Which payment rules pass?","All 512 eligibility tables tested against both versions. Includes the answers and the material conflicts."),
        ("TX-01-masters.zip","Earlier version 2 print masters","Retained for comparison. Includes answers to the original twelve files."),
    ],
    "A claim for tax relief": [
        ("film-documents.json","The film certificate window","Dated provisions, correction and commencement checks, the Treasury letter and the two instruments."),
        ("film-cases.json","A choice of five dates","Thirty classes of example, twelve rival checks, four patterns of delay and a decision tree."),
        ("certificate-terms.json","The 15 parts of section 27","Compare the original wording, the Bill, the Act and four editions of Part 14A."),
        ("fifty-targets.json","Fifty reconstructed links","Provision numbers, wording, extent and the dates surrounding each candidate."),
        ("fifty-readings.json","Fifty readings","Which words each reference takes in, how to tell and where the original quotation falls short."),
        ("certificate-dates.json","Certificate histories","Eighteen tests of issue, expiry, revocation, replacement and completion."),
        ("certificate-results.json","When a claim counts","Three date rules and the effect of two readings for a later claim."),
        ("filing-dates.json","The upload and the return","Six dated examples and the predictions of five different checks."),
        ("filing-table.json","The certificate fields","Table 1 across three versions of the duty to give information."),
        ("electronic-filing.json","Who has to file electronically?","Follow 56 changes to the 2003 rules and the provisions about creative credits."),
        ("switch.json","Where the games credit starts","The three named reliefs, dated texts, published costs and our continuation of the calculation."),
        ("switch-history.json","From the draft to the Act","Prints, pages, paragraph numbers, the territorial tests and the date of the switch."),
        ("switch-cases.json","Six histories","Current expenditure alone, the two instructions in isolation and the combined result."),
        ("switch-later.json","The third period","Alternative ways to count earlier costs after a claim or a missed claim."),
        ("inputs.json","The additional information form","The five named boxes, release history and 15 readings from the UK Government Web Archive."),
        ("input-cases.json","Matching totals","Use these eight histories to check which spending figures distinguish the results."),
        ("return-rules.tsv","Published return checks","The checks we identified for the relevant CT600P entries in versions 1.994 and 1.995."),
    ],
    "Prison and departure": [
        ("substitutions.json","The extra verb","Reconstruct the six amendments to section 260 and compare the earlier editions."),
        ("departure.json","A night between events","The assumptions, competing readings and underlying legislative and judicial authorities."),
        ("guidance-editions.json","Archived guidance","Nine release pages, six archived PDFs and a direct copy of the March 2026 instruction."),
        ("guidance-readings.json","What the pages say","Where the guidance uses each date, with the numbers extracted from 21 pages."),
        ("guidance-examples.json","Eight illustrations","The separate transcription used to test the calendar arithmetic."),
        ("calendars.json","Release and expiry","The 14 statements, the six examples displayed in the articles and the test results."),
    ],
    "Following a provision": [
        ("notices.json","The 23 notices","The requested provisions, flags, dates, legal readings, counterexamples, sources and the five trial substitutions."),
        ("amending-directions.tsv","What the 172 openings name","The words giving the instruction, the numbers named and the subsections or paragraphs covered."),
        ("amending-words.json.gz","Which changes belong together?","The place of each instruction, the reading of each marked reference, the printed pages and the control examples."),
        ("amending-links.json","Where a short link leads","Counts for links in the amending words and in the new provisions. Includes checks on the proof."),
        ("matched-pairs.json","How four pairs can change places","The four notes, all assignments of the two sets of addresses and which checks are sufficient."),
        ("display-dates.json","Dates and the pages they return","How well two tests predict 842 official pages and where a reader can see warnings about the version."),
        ("note-labels.json","When two labels share a link","The check across 61 instruments, including addresses that lead two neighbours to exchange places."),
        ("note-destinations.json","Two wrong links that agree","The 35 selected amendment references and a closer look at both sets of links in four tax notes."),
        ("note-responses.json","The requests and replies","Every request for a further page, redirect and final address in the follow-up on amendment notes."),
        ("detours.json","Two routes to the Employment Rights Act","Every pair whose shortest path changes, two alternative routes and the seven statements checked in Lean."),
        ("dated-excerpts.json","When the words disappear","Each title and its context, the paragraph marker, start warnings and alternative routes."),
        ("title-dates.json","The day the page changed","Check each provision on the date recorded in the XML and the previous day."),
        ("xml-dates.json","What the XML retains","Start and end dates across 33,682 provisions, including 561 with an earlier or simultaneous end."),
        ("canonical-check.json","Northern Ireland addresses","The suggested permanent address and the link to the dated text in the separate controls."),
        ("identifiers.json","When codes travel","Original and revised links for 31 tax index entries, two lists of panels and a rule on service."),
        ("identifier-links.tsv.gz","Internal references in 61 instruments","Locations, labels, address fields, local matches and candidate documents for all 8,435 occurrences."),
        ("copies.json","The same date twice","61 comparisons of statutory words, notes, territorial labels and editorial records."),
        ("second-copy.json","Rebuilding the atlas","Replaying the five extraction programs with the second copies. All 16 new end dates."),
        ("appointment.json","A future date","Ten commencement records checked against the instructions, and a separate Scottish commencement note."),
        ("twin.json","Which paragraph (b)?","The definition, amendment, test case and recorded XML responses."),
        ("repeated.json","Shared addresses","All 48 entries with their paths, positions, wording and editorial markers."),
        ("retrieval.json","What the server returned","The narrow requests, comparisons and next links for 23 addresses."),
        ("detached.json","A subsection without its definitions","The count across 61 instruments and seven requests compared with their enclosing texts."),
        ("locations.tsv","Words next to a list","All 158 numbered entries with the end of each passage and a sample of labels from the following list."),
        ("section-675.json","The Northern Ireland definitions","Two lists, the legal instructions, 37 placements and the effect on our index."),
        ("placements.json","Checking amendment notes","The test of 799 notes, a second comparison of 3,979 and the readings behind five decisions."),
        ("narrow.tsv","Reading the entries","The short reading notes from the register in tab-separated form."),
        ("service.json","Service abroad","The move from one rule to another and the dates in a charging order example."),
    ],
    "Reading a judgment": [
        ("earlier-reasons.json","What the earlier court decided","47 questions, first readings and the later Court’s account. Sixteen earlier texts were missing on the first pass."),
        ("holdings.json","Which flats count?","Joint leases, repeated names and the two notice periods, with dated provisions and tribunal decisions."),
        ("capacity.json","Can A join twice?","Fifteen arrangements, two timing tests, dated law, 58 documents and five provisional tribunal readings."),
        ("tribunal-search.json.gz","Finding the tribunal decisions","Two GOV.UK searches, attachment receipts and both sets of PDF page locations. Dates fourteen days apart and possible matches with a missing year are separate."),
        (earlier_reader.PACK,"Read the earlier judgments","For a fresh reader. All 47 questions, a separate source list, blank return and local checker. Contains no answers or later pairings."),
        ("earlier-review.json","What the earlier reports add","Two insurance questions, nine recovered sets of reasons, one reported order and six open searches."),
        ("earlier-checks.json","Does a second reason count?","Two fresh AI readings, seven open searches, three transcription checks and comparisons of passages quoted by later courts."),
        ("report-index.json","Which report identifies the judgment?","The paired citations in 130 judgments, rival readings of each reference and the sixteen largest consistent indexes."),
        ("report-entries.tsv","Neutral citations and law reports","Each recognised court reference with its paragraph, first page in the PDF and the report if the two appear together."),
        ("report-readings.json","Two courts or two ways to cite the same case?","Individual assessments of the eight conflicts, further readings and sources for checking them."),
        ("matching-cases.json","Two ways to get 49","Which readings share a legal point, cite the same earlier decision and still stand after objections? All 57 pairs with two positive answers."),
        ("orders.json","One order per appeal","The proposed results in 52 opinions, grouped by the 28 case numbers in 22 judgments."),
        ("bank-summary.json","The dissenting judge","Who appears on each side in the Court’s summary of the Royal Bank of Canada appeal, with page references."),
        ("assent.json","One order, four opinions","The bylines, paragraph locations, counts and proof checks for Rukhadze."),
        ("assent-first.json","First reading of Rukhadze","Each opinion on each of thirteen statements, with the reasons for each answer."),
        ("assent-second.json","Second reading of Rukhadze","The same questions put to a second reader without the first set of answers."),
        ("assent-changes.json","Where the readings differ","Four differences in Lady Rose’s reasons. Compare the relevant paragraphs and explanations."),
        ("follow-notes.json","Further up the chain","Eight checks against related paragraphs, other decisions, guidance or parliamentary evidence."),
        ("follow-pages.json","Pages to try instead","Twenty-five proposed passages in eleven judgments, including two more directions questioned on the second reading."),
        ("language-reports.json","Which paragraph 25?","References and links across 23 languages, with the page locations and source receipts."),
        ("follow-others.json","Whose paragraph?","The earlier speaker, the source and destination and an account of each of 25 directions set aside."),
        ("follow-sources.json","Nine supporting documents","The addresses, dates and file fingerprints of the additional documents checked directly."),
        ("follow.tsv","Where a direction leads","All 1,378 phrases, with both readings where available and links to the Court editions."),
        ("follow.json","Paragraphs and pages","Every direction, its web location and the page carrying it in the PDF. Keep the two word orders separate."),
        ("follow-review.json","Eleven difficult references","A further assessment of the disagreements. The first and second counts remain as recorded."),
        ("follow-test.json","Would a number check work?","Compare the eight warnings with the readings of the web text. Check the pairs that share an address."),
        ("payment-cases.json","Agreement and payment","Ten worked examples, the independent replay and 17 statements checked in Lean."),
        ("payment-readings.json","Two references to paragraph 228","Where each limb appears in the judgment, the differences between two PDFs and all twelve readings of the scans."),
        ("payment-trail.json","Four pages of legislation","The paragraph and page comparisons alongside the dates supplied by each reading."),
        ("annexes.json","Annexes and appendices","Where to find the 14 headed attachments, including a site plan with no printed page number."),
        ("skykick.json","Two paragraphs numbered 476","The 33 appendix paragraphs of SkyKick with both labels and the PDF and printed pages."),
        ("paragraphs.json","Where each paragraph starts","The PDF page to open and the number printed on the sheet, for all 16,672 paragraph starts."),
        ("editions.json","Two editions of each judgment","The comparison of 16,672 passages, with numbered locations and checks on the selected readings."),
        ("edition-checks.json","How we checked the differences","Eighteen assessments covering all 23 passages with differences in the words or references in the body of the reasons."),
        ("edition-sources.json","Evidence for each comparison","The keys used in the assessments, with URLs, locations and a record of which materials are archived."),
        ("directions.json","Look above or below","The directional references, the numbers on the page and the judgments where the two editions give different directions."),
        ("judgments.json","Supreme Court judgments","Dated citations, the individual matches, paragraph numbers, page references and readings."),
        ("limits.json","Searching by example","How the result changes when an editor knows only the patterns in two other years."),
        ("whole-readings.json","Two readings of each judgment","The 260 initial answers, the original search decisions, counts and attainable bounds under three sets of assumptions."),
        ("judgment-locations.json","Where the readings point","1,085 numbered paragraphs with the physical and printed PDF pages, HTML locations and competing numbers."),
        ("same-proposition.json","Did they choose the same point?","Compare the authorities and the propositions in all 57 judgments with two positive assessments."),
        ("court-objections.json","Arguing the other side","132 challenges, objections and further readings of 130 judgments, with the sources of possible error."),
        ("chronology.json","Citations between judgments","92 pairs of decisions, the dates, both readings of 97 passages and the recorded proof checks."),
        ("hearings.json","Court calendar","Cover dates, conflicting listings, linked cases and earlier announcements of results."),
        ("authorities.json","Legislation in judgments","Title matches, legal readings and the provisions compared on three dates."),
        ("pdf-readers.json","Two PDF readers","Compare the title matches and paragraph numbers on the same pages."),
        ("forum.json","Directions to other courts","The Privy Council judgments, matched appeals and the passages behind the distinctions."),
        ("authority.json","Case histories","Dated events, speakers, short quotations and judgment pages."),
        ("boundary.json","A boundary dispute","Which periods of reasonable belief could separate two readings of the statute?"),
        ("liberty.json","A test for deprivation of liberty","The record of the reference, alternative extracts and the limits of the conclusion."),
    ],
    "Examine the studies": [
        ("possible-returns.json","Which bodies improved?","Compare what could have happened at each of 39 bodies with what had to happen overall."),
        ("foi-example.csv","One way to allocate the replies","Two years, 39 bodies and the counts behind one possible result."),
        ("foi-choices.csv","When more bodies lose ground","How much of the maximum combined gain each body costs if its own rate has to fall. Ranked with and without the Archives."),
        ("recipients.json","Who can receive an envelope?","Six controlled handovers and the difference between service by place and service on a senior person."),
        ("representations.json","Four dates for a review","Check the council’s dates, the statutory maximum and the two alternative starts."),
        ("employment.json","Who paid the helper?","The 72 routes in HMRC’s tables and the effect of withdrawing two answers."),
        ("references.json","Which paragraph?","Bill versions and 130 Roman lists, including the 13 inside quotations."),
        ("implementation.json","Changes to the Immigration Rules","Fourteen statements, each instruction, the dates on the lists and the observed archive changes."),
        ("annual.json","Links in the four original series","All 67 texts, the 54 flagged passages, Scottish Bill versions and the HTML comparisons."),
        ("addresses.json.gz","Every link in the 73 texts","19,976 occurrences matched to the published words and the XML address."),
        ("restorations.json","Missing addresses","The 515 places restored in the reading copies, plus the number without an incoming link."),
        ("browsers.json","The browser checks","Compare the published pages with the results after restoring the missing addresses."),
        ("quotations.json","Which paragraph (5)?","140 marked references, both readings, the printed pages and the comparisons of the two HTML views."),
        ("outward.json","Outward links to check","Thirty warnings. Each identifies the words, published address, reason and alternative."),
        ("outward-survey.json.gz","Outward references","All 6,040 marked references, including those that lead back to the same Act."),
        ("ranges.json","Internal ranges","Four endpoints and the provisions that the words appear to indicate."),
        ("instructions.json","Reading an amendment","Nine references checked against the instruction and the legislation it changes."),
        ("safeguards.json","Which Chapter 9?","Seven Bill prints, thirteen passages in five Acts, the earlier model and both chapters of Part 9."),
        ("clauses.json.gz","The Renters Bills","The new clause, 1,233 amendment listings, 39 motion summaries and the checked prints. Contains Parliamentary information under the Open Parliament Licence v3.0."),
        ("further-readings.json","Further readings","69 references, their context, printed pages and corresponding links in two editions."),
        ("further-reasons.tsv","Further readings · reasons","One or more numbered links per explanation. Join on Act and link number."),
        ("quotation-pairs.json","When two links look identical","The 37 pairs, the precise information supplied to the checker and its limits."),
        ("blocks.json.gz","Quotations within Acts","Counts, crossings and possible alternatives in 73 texts from 2025 and a separate comparison from 2015."),
        ("primary.json","Local Acts and Church Measures","The other six entries in the 2025 primary register and all 434 of their marked internal links."),
        ("readings.json","Reading the flagged passages","Short commentaries indexed by Act and link number."),
        ("certificate.json","A second check of the links","Counts for each file from an independent reading of the XML."),
        ("links.json.gz","19,542 observations","A compressed record of each internal link, including context, comparisons and XML addresses."),
        ("printing.json","Changes before Royal Assent","The record of the 15 Scottish Acts and the printed and digital readings of selected references."),
        ("football.json","Links across four editions","Check 51 references through three versions of the Football Governance Bill and the Act."),
        ("paired.json","Which subsection?","Welsh and English references compared at matching addresses and a Northern Ireland check."),
        ("titles.json","Titles and years","Short titles in the 62 Acts, the competing years and the bilingual checks."),
        ("bilingual.json","Welsh definitions","Parallel wording, omitted definitions and results after changing the search."),
        ("edges.json","Counting legislative connections","The original 705 pairs and alternative ways of identifying EU instruments."),
        ("place.json","Receipts and notices","How several payments, a conversion and the order of notices affect the two comparisons."),
        ("formal.json","Tax and repair rules","Statements, example inputs, results and changes that break the proofs."),
        ("boundaries.json","Independent boundary checks","Competing readings of the tax rules and calendar examples."),
        ("changes.json","Two dates, one provision","Every location, result and changed passage including inconclusive comparisons."),
        ("corrections.json","Which £5 million?","Original fields, correction instructions and data receipts for 16 procurement notices."),
        ("versions.json","Four unpaired provisions","Why the words and the law diverged, with the dated evidence, limits and examples for each comparison."),
        ("deposit-dates.json","The two deposit deadlines","Northern Ireland’s earlier periods, the day they changed and an example counting from receipt."),
        ("clocks.json","Working days","The calendar tests, comparisons at the service cut-off and the evidence checked."),
        ("clock-dates.csv","638 trigger dates","Compare days of posting, sending and receiving under the two rules."),
        ("foi-panel.csv","Requests by body and quarter","The counts and bounds behind the twelve-quarter study, ready for a spreadsheet."),
        ("followup.json","Twelve quarters of requests","Compare timing and disclosure across the 39 monitored bodies."),
        ("change-audit.json","Checks on the comparison","Targeted notices, controls and a record of the differences found during review."),
        ("convictions.json","Conviction and offence dates","Entry to the Code, later proceedings and three schedules of charges."),
        ("territories.json","Territorial versions","Country labels, alternative records and raw text projections."),
    ],
    "Inspect the proofs": [
        ("Lean-studies.zip",f"All {sum(map(len, TOPICS.values()))} runnable studies","Includes the English guide, a machine-readable index and every study below."),
        ("proof-index.json","Statements by study","Names, readings, Lean declarations, line numbers and digests for each reading copy."),
        *((s["file"],s["question"],s["example"]) for entries in TOPICS.values() for s in entries)
    ],
    "Original proof modules": [
        ("Rules.lean","Statutory comparisons","Definitions of the two thresholds and the waiting period."),
        ("Claims.lean","Claims about the rules","Proofs of the boundaries and comparisons."),
        ("Locks.lean","Checks on the claims","Fixed types against which the proof statements are tested."),
        ("Boundaries.lean","Three diagnostic examples","Distinguishing eight readings with three questions."),
        ("Savings.lean","Retroactive changes","Settled claims, determined proceedings and incomplete files."),
        ("History.lean","Judicial treatment","Which court took a step, which judgment tells us about it and when each decision was given."),
    ],
    "Reuse the catalogue": [
        ("reassessment.json","December decisions","The evidence, pinpoints and new recommendation for every proposal."),
        ("actions.json","What to try next","The task, evidence, suggested owner and test for each of the 35 proposals."),
        ("catalogue.json","Proposals","Stable identifiers, proposed effects, uncertainties and priorities."),
        ("guide.json","Reader’s guide","Questions, short answers, scope and selected connections."),
        ("drafts.json","Drafts","Clauses and the corresponding legislative provisions."),
        ("second-reading.json","A second reading","The new cases, source pinpoints and two suggested changes to the draft wording."),
        ("baselines.json","The law beside each draft","26 extracts with numbered paragraphs, amendment instructions, dates, XML locations and digests."),
        ("comparisons.json","Earlier extracts","The short quotations and XML digests used in the first edition."),
        ("areas.json","Areas of law","The original subject studies and their references."),
        ("reviews.json","Review records","Objections, evidence and decisions."),
    ],
    "Explore the legislation": [
        ("instruments.csv","Instrument inventory","The instruments, measures and hashes of the archived files."),
        ("corpus.json.gz","Extracted corpus","Compressed provision, status, amendment and reference records."),
        ("analysis.json","Citation graph","Directed pairs, methods and source addresses."),
        ("passages.json","Match contexts","Words around every full-title match and prospective status checks."),
        ("sensitivity.json","Table cells","References recovered by including tables in the search."),
        ("definitions.json","Shared definitions","Normalised wording and dated pinpoints."),
        ("sources.json","Citation register","Titles, publishers, web addresses and the pages that use them."),
        ("source-access.json","Source checks","Retrieval dates, identities, digests where recorded and access limits."),
        ("source-readings.json","Follow-up readings","What we could establish after a failed request or a mismatch, with the supporting passages and earlier readings."),
        ("pdf-retries.json","PDF page checks still open","52 page references in 38 files. Includes failed requests and a separate reading of Commons Bill 205."),
    ],
    "Reproduce the publication": [
        ("research-materials.zip","1. Code and research","Studies, reviews, evidence, templates, tests and instructions. To rebuild the whole publication, extract all three numbered archives into the same directory."),
        ("official-captures.zip","2. Legislation and Bills","The 61 original XML files, dated atlas pages, the annual collection, Bill editions, print copies and the extract from the Scottish minutes."),
        ("companion-captures.zip","3. Further statutory materials","Supporting XML, HTML and PDFs for lists, displayed links, safeguards, football and company tax."),
        ("credits.md","Credits and reuse","Source acknowledgements, licences and conditions of reuse."),
        ("SHA256SUMS","SHA-256 checksums","Check the integrity of every other file listed here."),
    ]
}


def file_members(paths):
    for path in sorted(set(paths)):
        relative=path.relative_to(ROOT)
        if not path.is_file() or path.is_symlink():
            continue
        if any(s.startswith(".") or s in {"__pycache__","node_modules","gathering","build"} for s in relative.parts):
            continue
        if path.suffix in (".olean",".pyc",".tmp",".log",".swp",".bak"):
            continue
        yield relative.as_posix(),path.read_bytes()


def write_archive(target, members):
    """Read back every member before replacing a usable download."""
    digests={}
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        stage=Path(scratch)/target.name
        with stage.open("wb") as stream:
            with zipfile.ZipFile(stream,"w") as archive:
                for name,data in members:
                    if (name in digests or "\\" in name or ":" in name or
                            any(p in ("",".","..") for p in name.split("/"))):
                        raise ValueError("Unsafe or repeated archive path " + name)
                    info=zipfile.ZipInfo(name,(2026,12,1,0,0,0))
                    info.compress_type=zipfile.ZIP_STORED if name.endswith(".gz") else zipfile.ZIP_DEFLATED
                    digests[name]=sha256(data).digest()
                    archive.writestr(info,data)
            stream.flush()
            os.fsync(stream.fileno())
        with zipfile.ZipFile(stage) as check:
            if check.namelist()!=list(digests):
                raise ValueError("Archive entries changed in "+target.name)
            for name,digest in digests.items():
                if sha256(check.read(name)).digest()!=digest:
                    raise ValueError("Archive differs from its source at "+name)
        stage.replace(target)


def archive_for(name):
    """Use the same partition for archive members and their links in the source library."""
    if name.startswith("data/raw/") and name.endswith(".xml.gz"):
        return "official-captures.zip"
    if name.startswith(("research/judgments/whole/editions/context/statutes/",
                        "research/judgments/whole/contribution/statutes/")) and name.endswith((".pdf.gz",".html.gz")):
        return "official-captures.zip"
    if name.startswith(("research/verification/pinpoints/reading/",
                        "research/verification/intervals/destinations/evidence/",
                        "research/verification/intervals/display/evidence/")) and name.endswith(".html.gz"):
        return "official-captures.zip"
    if name.startswith("research/annual/") and name.endswith((".html.gz",".xml.gz",".pdf.gz")):
        return "companion-captures.zip" if name.split("/")[2] in COMPANIONS else "official-captures.zip"
    return "research-materials.zip"


def archive_credits(name):
    # Each archive carries its own attribution. All paths stay disjoint on extraction.
    return "CREDITS-" + Path(name).stem + ".md"


def archives():
    sources=[]
    for folder in ("tools","research","web","tests","docs"):
        sources.extend((ROOT/folder).rglob("*"))
    sources.extend(p for p in (ROOT/"data").iterdir() if p.is_file() and p.name not in {
        "analysis.json","definitions.json","sensitivity.json","corpus.json.gz","passages.json","instruments.csv"
    })
    sources.extend((ROOT/"data/propositions").glob("*.json"))
    sources.extend([ROOT/"README.md",ROOT/"requirements.txt"])
    sources.extend((ROOT/"data/raw").glob("*.xml.gz"))
    groups = {name: [] for name in ARCHIVES}
    for path in sources:
        groups[archive_for(path.relative_to(ROOT).as_posix())].append(path)
    def members(name):
        if name != "research-materials.zip":
            yield archive_credits(name), CREDITS.read_bytes()
        yield from file_members(groups[name])
    for name in ARCHIVES:
        write_archive(DOWNLOAD/name, members(name))


def dump(name,data):
    (DOWNLOAD/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")


def data_files(dossiers,drafts,areas,reviews,stages,tables):
    shutil.copyfile(CREDITS, DOWNLOAD/"credits.md")
    for name in DATA_FILES:
        shutil.copyfile(ROOT/"data"/name,DOWNLOAD/name)
    guide=proof_kit()
    for name,body in guide.items():
        if name!="README.md":
            if name in EVIDENCE:
                raise ValueError("Conflicting proof downloads " + name)
            (DOWNLOAD/name).write_bytes(body)
    write_archive(DOWNLOAD/"Lean-studies.zip",guide.items())
    write_archive(DOWNLOAD/earlier_reader.PACK,earlier_reader.kit().items())
    write_archive(DOWNLOAD/"TX-01-masters.zip",print_kit().items())
    for name, files in field_revision.kits().items():
        write_archive(DOWNLOAD/name, files.items())
    for name,source in EVIDENCE.items():
        shutil.copyfile(RESEARCH/source,DOWNLOAD/name)
    shutil.copyfile(ROOT/"docs/source-access.json",DOWNLOAD/"source-access.json")
    priorities={key:s["stage"] for s in stages for key in s["ids"]}
    pathways=read(ROOT/"data/pathways.json")
    relations={k:[other for other in path["ids"] if other!=k] for path in pathways for k in path["ids"]}
    notes=reassessments()
    dump("reassessment.json", notes)
    dump("catalogue.json",[dict(d,priority=priorities[d["id"]],related=relations[d["id"]],
                               decision=notes[d["id"]]["action"]) for d in dossiers])
    dump("drafts.json",[dict(d,table=tables[d["id"]]) for d in drafts])
    dump("areas.json",areas)
    dump("reviews.json",reviews)


def navigable_report(report, chapters, dossiers, drafts, areas, reviews):
    """Single Markdown file with explicit targets, including headings that repeat."""
    toc=["## Contents"]
    sections=[]
    def entry(key,title):
        return f"- [{title}](#read-{key})"
    def anchor(key):
        return f'<a id="read-{key}"></a>'
    def within(match):
        label, target = match.groups()
        page = target.partition(".html")[0]
        if page in keys:
            return f"[{label}](#read-{page})"
        return match[0]
    def shift(text):
        return re.sub(r"^#(?=#* )","##",text,flags=re.M)

    keys=set(chapters) | {r["id"] for r in dossiers+drafts} | {area_id(r["name"]) for r in areas}
    previous=None
    for key, chapter in chapters.items():
        if chapter["group"]!=previous:
            previous=chapter["group"]
            toc.append("\n**"+previous+"**\n")
        toc.append(entry(key,chapter["title"]))
        sections.extend((anchor(key),shift(chapter["text"].strip()),"[Contents](#read-contents)"))
    parts = re.split(r"(?m)^# (.+)\n","\n\n".join(report[2+len(chapters):-1]))
    if parts[0].strip() or len(parts)!=11:
        raise ValueError("Check the structure of the report appendices")
    toc.append("\n**Reference sections**\n")
    tables=[
        ("programme", []),
        ("areas", [area_id(r["name"]) for r in areas]),
        ("proposals", [r["id"] for r in dossiers]),
        ("drafts", [r["id"] for r in drafts]),
        ("reviews", ["review-"+r["id"] for r in reviews]),
    ]
    for (key,ids),title,body in zip(tables,parts[1::2],parts[2::2],strict=True):
        toc.append(entry(key,title))
        sections.extend((anchor(key),"## "+title))
        if not ids:
            sections.append(shift(body.strip()))
            continue
        intro,*rows = re.split(r"(?m)^## ",body)
        if intro.strip() or len(rows)!=len(ids):
            raise ValueError("Check the report index for "+key)
        contents=[]
        blocks=[]
        for target,row in zip(ids,rows,strict=True):
            label=row.partition("\n")[0]
            contents.append(entry(target,label))
            blocks.extend((anchor(target),shift("## "+row.strip()),
                           f"[{title}](#read-{key}) · [Contents](#read-contents)"))
        sections.extend(("\n".join(contents),*blocks))
    manuscript="\n\n".join([*report[:2],anchor("contents"),"\n".join(toc),*sections,report[-1]])
    manuscript=re.sub(r"\[([^\]\n]+)\]\(([\w-]+\.html[^)\s]*)\)",within,manuscript)
    anchors=re.findall(r'<a id="(read-[^"]+)">',manuscript)
    destinations=set(re.findall(r'\]\(#(read-[^)]+)\)',manuscript))
    if len(anchors)!=len(set(anchors)) or destinations!=set(anchors):
        raise ValueError("Unreachable or duplicated Markdown destinations")
    return manuscript


def documents(chapters,dossiers,drafts,areas,reviews,registry,stages,tables,guide):
    notes = reassessments()
    second = draft_reviews()
    baselines = draft_baselines()

    def second_reading(key):
        r=second[key]
        citations="\n".join(
            f"- [{c['title']}]({c['url']}) · {c['pin']} — {c['supports']}" for c in r["sources"]
        )
        replacement="\n\n> "+r["replacement"] if "replacement" in r else ""
        comparison=baselines[key]
        later="\n".join(f"- [{c['label']}]({c['url']})" for c in comparison["later_sources"])
        return (f"### Second reading · {r['finding']}\n\n**{r['title']}**\n\n{r['evidence']}"
                f"{replacement}\n\n{r['recommendation']}\n\n{citations}"
                f"\n\n### Later law · 1 December 2026\n\n{comparison['later']}\n\n{later}")

    def decision(key):
        note=notes[key]
        action=DECISIONS[note["action"]][0]
        citations="\n".join(
            f"- [{c['title']}]({c['url']}) · {c['pin']} — {c['supports']}" for c in note["sources"]
        )
        return (f"### December 2026 decision · {action}\n\n**{note['title']}**\n\n{note['evidence']}"
                f"\n\n**What we would do now**\n\n{note['consequence']}\n\n{citations}")

    def refs(row):
        return "\n".join(f"- [{registry[u]['title']}]({u})" for u in row["sources"])

    def record(r,fields):
        heading=f"## {r['id']} · {r['title']}"
        if r["id"] in guide:
            introduction=guide[r["id"]]
            heading+=f"\n\n**{introduction['question']}** {introduction['answer']}\n\n{introduction['scope']}"
            heading+="\n\n"+decision(r["id"])+"\n\n### Original proposal · 1 January 2025"
        elif r["id"] in second:
            heading+="\n\n"+second_reading(r["id"])+"\n\n### Original draft · 1 January 2025"
        return "\n\n".join([heading]+[f"### {label}\n\n{r[k]}" for k,label in fields.items()]+["### Sources\n\n"+refs(r)])

    labels={**ROUTES,**{k:v["title"] for k,v in chapters.items()},**{d["id"]:d["id"] for d in dossiers+drafts}}
    def convert(match):
        label, path = match.groups()
        route=path.partition(".html")[0]
        return label+" (website · "+labels.get(route,route)+", `"+path+"`)"

    def save(name,text):
        # The Markdown files stand alone. References into the site become
        # human-readable cross-references and sibling downloads remain relative.
        text=re.sub(r"\[([^\]\n]+)\]\(([\w-]+\.html[^)\s]*)\)",convert,text)
        text=re.sub(r"\]\(downloads/([^)]*)\)",r"](\1)",text)
        (DOWNLOAD/name).write_text(text.strip()+"\n")

    draft_text="\n\n".join(
        record(r,{"text":"Draft provisions",**DRAFT_FIELDS})
        +"\n\n### Correspondence table\n\n| Existing provision | Draft destination | Function |\n|---|---|---|\n"
        +"\n".join("| "+" | ".join(row)+" |" for row in tables[r["id"]]) for r in drafts
    )
    save("draft-legislation.md","# Proposed legislation and legal effects\n\nHistorical baseline, 1 January 2025. These are illustrative drafts.\n\n"+draft_text)
    decisions="\n\n".join(
        f"## {r['id']}\n\n{r['objection']}\n\n{r['evidence']}\n\n{r['disposition']}\n\n"+refs(r) for r in reviews)
    priorities="\n\n".join("## "+s["stage"]+"\n\n"+s["gate"]+"\n\n"+
        "\n\n".join(
            f"### {i} · {guide[i]['question']}\n\n{DECISIONS[notes[i]['action']][0]} · {guide[i]['scope']}\n\n"
            f"{a['next']} {a['why']}\n\n**Who could try it** {a['owner']}\n\n**What to check** {a['test']}"
            for i,a in s["tasks"].items()) for s in stages)
    save("roadmap.md",chapters["roadmap"]["text"]+"\n\n"+priorities)
    save("adversarial-review.md",chapters["review"]["text"]+"\n\n"+decisions)
    save("executive-summary.md",chapters["summary"]["text"])
    report=[
        "# Lexfold · Research report",
        "December 2026 edition. AI-assisted research on UK legislation. The common historical date is 1 January 2025. Later observations are marked separately.",
        *[c["text"] for c in chapters.values()],"# Programme by proposal",priorities,
        "# Areas of law · 1 January 2025",*[f"## {r['name']}\n\n{r['analysis']}\n\n"+refs(r) for r in areas],
        "# Reform proposals",*[record(d,{"classification":"Classification",**FIELDS}) for d in dossiers],
        "# Draft legislation",draft_text,"# Objections and decisions",decisions,
        CREDITS.read_text().strip()
    ]
    ebook.publish(DOWNLOAD/"report.epub",chapters,report)
    save("report.md",navigable_report(report,chapters,dossiers,drafts,areas,reviews))


def publish(pub,chapters,dossiers,drafts,areas,reviews,registry,stages,guide):
    tables=read(ROOT/"data/crosswalks.json")
    data_files(dossiers,drafts,areas,reviews,stages,tables)
    documents(chapters,dossiers,drafts,areas,reviews,registry,stages,tables,guide)
    archives()
    files={f for items in GROUPS.values() for f,_,_ in items}
    sums="".join(f"{sha256((DOWNLOAD/f).read_bytes()).hexdigest()}  {f}\n" for f in sorted(files-{"SHA256SUMS"}))
    (DOWNLOAD/"SHA256SUMS").write_text(sums)
    groups={section:[(name,label,description,(DOWNLOAD/name).stat().st_size) for name,label,description in entries]
            for section,entries in GROUPS.items()}
    body = CREDITS.read_text().partition("\n")[2].replace("\n## ", "\n### ")
    pub.page("downloads","Data and downloads","downloads",groups=groups,
        credits=MarkdownIt("commonmark", {"html": False}).render(body),
        index=("Research","Reuse the research"," ".join(f+" "+label for entries in GROUPS.values() for f,label,_ in entries)))
