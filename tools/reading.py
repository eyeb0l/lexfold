"""Publish essays, the field studies, proposed clauses and their critical record."""
from __future__ import annotations

from collections import defaultdict
import re
import json
import subprocess
import sys

from markupsafe import Markup
from figures import chart
import amending
import assent
import destinations
import direction_reader
import enactments
import field_cases
import finance
import foi
import filing
import interval_pages
import notices
import judgment_readings
import paragraphs
import propositions
import quotations
import report_entries
from library import (
    ROOT, RESEARCH, FIELDS, DRAFT_FIELDS, GROUPS, COMPANIONS, ROUTES, DECISIONS, area_id, read, url,
    reassessments, draft_reviews, draft_baselines, MODEL_LIMITS, locators,
)
from publisher import PlainText, render_article

# Original section identifiers are kept for citations to the first edition.
PROPOSAL_ANCHORS = ("the-decision-at-stake", "applicable-law", "evidence", "proposed-intervention",
                    "rights-duties-and-powers", "who-bears-the-costs", "implementation-and-scope",
                    "the-strongest-objection", "confidence-and-uncertainty")
DRAFT_ANCHORS = ("explanatory-notes", "provision-correspondence", "consequential-changes",
                 "transition-and-savings", "cases-under-both-texts", "limits-of-equivalence")

COMPANION_TEXT = {
    "capacity": "Hold the first five flats steady and change just the evidence about who joined.",
    "corrections": "See which facts can be carried across and which decisions the council still needs to explain.",
    "unpaired": "Open each entry to compare the reason for exclusion with the later reading of the law.",
    "fieldwork": "Test the original and revised tax files. How many wrong rules could still give a perfect answer?",
    "notices": "Open each warning against its appointment, repeal or saving. See the evidence and what could change the answer.",
    "ranges": "Check the text around each link against the instruction and the law it changes.",
    "reports": "Choose one entry to set aside in each of the eight groups. See which decisions a single answer would leave out.",
    "van": "Compare the source paragraph, the printed reference and what came back from its link.",
    "assent": "Check each judge’s paragraph in the judgment. Compare two readings of the same thirteen statements.",
    "twentyfive": "Start in a UK Supreme Court judgment and check who supplied the paragraph number.",
    "follow": "Open the passage and its destination, compare both readings and try the page suggested by a reader.",
    "editions": "Look up a numbered paragraph in any of the 130 judgments. Check both page numbers and open the Court’s PDF at the passage.",
    "opening": "Read the two explanations for any judgment. Inspect the objections and open the Court’s PDF at the cited paragraph.",
    "earlier-text": "Change the evidence to “On the dated page” to find the extra step.",
    "conversion": "The choice of date matters again when a studio files its tax return.",
    "developer": "Look up both companies in the Act’s index and see which provisions define them.",
    "representations": "Choose any of the four receipt dates to check the day on which a public authority would run out of time.",
    "recipient": "A requirement to hand papers to an employee can change who qualifies. Check the proposed wording against both routes to service.",
    "codes": "Read the section about PRA panels alongside the next provision, which establishes the panel in section 2M.",
    "repeat": "Open an instrument and choose Second copy to see which records changed. The filter separates changes to metadata from new dates, territorial labels and a revised note.",
    "narrow": "Inspect the words delivered, the entries in the full document, the next links and the nearby comparisons.",
    "detached": "Compare each introduction with the next list. Separate likely continuations from the places where a different definition begins.",
    "allowances": "Read the formula we extracted from section 675 alongside its warning and compare the definitions in other Acts.",
    "insertions": "Use the reading notes to find the extra words and the two lists of allowances in the same Act.",
    "service": "Find the address that carries the old and new entries. Compare the two full rules and the narrow response.",
    "twin": "Start at section 25. Follow its references to see why the words beside the number matter.",
    "addresses": "Read the 73 enacted texts, look up a reference by number and see where we restored a missing address.",
    "blocks": "Follow each disputed link, see the page in the printed Act and compare the two readings. The register also includes the links the readers support.",
    "safeguards": "Read the restriction in context. Compare the links on Parts 1 and 7 with the plain words that follow them.",
    "certificates": "Take three invented filings and work out what a yes or no reveals about the check that was used.",
    "filing": "The form can matter independently of the date rule. Trace the requirements through three versions of Table 1.",
    "paperwork": "Change the period start and claim date to see how a lapsed certificate could still count.",
    "switch": "Suppose you had to check this answer using only a handful of figures on a form. Reveal one figure at a time and see what you can rule out.",
    "totals": "Follow the reference back to the legislation. Compare the old and revised calculations for six histories.",
    "certificate": "Compare the destinations in the two published editions and check the XML for yourself.",
    "immigration": "Compare the groups of changes to the Private Life rules that took effect on the same day.",
    "omissions": "See the numbered changes without a matching list, their printed pages and the archive editions.",
    "annual": "Compare the 54 passages in two editions and check the number of marked links in every text.",
    "printing": "Follow the two halves of the reference to their different destinations in the Social Security Act.",
    "football": "See what happened to the link in the later edition of the Act.",
    "paired": "See exactly which Acts had no marked internal links in the 2025 survey.",
    "suspension": "How would the proposed record of sentencing dates cope with two changes to the guidance?",
    "edges": "See the two ways of finding references in the original set of 61 instruments.",
    "bilingual": "Find the English definitions that the first search did recognise.",
    "chronology": "Choose a hearing and see which of the judgments it cites had already been delivered. Open either reading at its page in the reasons.",
    "limits": "Read the passages behind the short lists, including the two cases where the readers disagree.",
    "employment": "The proposal for employment status asks which answers to keep and how to handle an uncertain result.",
    "references": "Compare section 3 before and after the change, with the judgment that prompted the search.",
    "statutes": "Open each match in its judgment and compare the selected provisions at three dates.",
    "judgments": "Read the arguments and open the judgment at the relevant page, including the cases the search missed.",
    "liberty": "See where the five uses of the word appear in the opinion and which refer to a person’s wishes.",
    "boundary": "Follow the independent reading of Brown and the cases that fell outside both searches.",
    "masked": "Read the later and earlier texts side by side for the provisions in the original survey.",
    "convictions": "Follow the conviction and offence dates through five examples and the statements proved in Lean.",
    "place": "Explore the receipt and notice examples and inspect the proofs for both drafts.",
    "clocks": "Move one day at a time through the 638 possible starts and see when the answers change.",
    "authority": "Read a short passage from each decision with the court, jurisdiction and date beside it.",
    "formal": "Change the figures or the day of a repair request and see exactly why the answer changes.",
    "territories": "Check which country labels overlap and inspect the different texts at one address.",
    "graph": "See the originating provision and the method used to find each reference.",
    "changes": "Find the later wording for a proposal or a draft, including inconclusive matches.",
    "definitions": "Look up a shared label and compare statutory wording and scope.",
    "review": "Inspect each objection, the evidence checked and what the original authors decided.",
    "roadmap": "Read the case for each decision and the practical test that could change it.",
}


def restored_index():
    """Display the exact numbered scope in the table, taking readers to the parent section."""
    data = read(ROOT/"research/annual/company/identifiers/results.json")["index"]
    rows = []
    for item in data["rows"]:
        pins = [link for link in item["references"] if not link["target"].startswith("part-")]
        terms = []
        for ref in pins:
            key = ref["target"]
            if ref["label"].startswith("("):
                if not terms or key != terms[-1]["id"]+"-"+ref["label"][1:-1]:
                    raise ValueError("Ambiguous subsection in the tax index")
                terms[-1]["number"] += ref["label"]
            else:
                terms.append(dict(id=key, number=ref["label"]))
        remaining = item["wording"]
        for link in terms:
            prefix, token, remaining = remaining.partition(link["number"])
            if not token:
                raise ValueError("Changed index wording "+item["entry"])
            link.update(prefix=prefix, url="atlas-ukpga-2009-4.html#p-"+link["id"])
        entry = item["entry"]
        letter = "A–D" if entry[0].lower() < "e" else "F–P" if entry[0].lower() < "q" else "Q–V"
        rows.append(dict(name=entry, group=letter, links=terms, tail=remaining,
                         source=item["revised"]["2025-01-01"]))
    if len(rows)!=31 or sum(len(r["links"]) for r in rows)!=40:
        raise ValueError("Check the recovered tax index")
    return rows


def reference_lists():
    """Show the literal source and the tempting positional lookup side by side."""
    index = read(ROOT / "research/validation/references/results.json")
    titles = index["candidate"]
    lists = []
    for key, title, url, default, labels, counts, wording in [
        ("scotland", "Sexual offence · 1995 Act",
         "ukpga/1995/46/section/210A/2026-01-05#section-210A-10", "xxviii",
         titles["readings"][1]["labels"], titles["counts"], titles["option_texts"]),
        *(("cma-" + row["date"][:4], "CMA decision · " + day,
           "ukpga/2002/40/section/169/" + row["date"] + "#section-169-6", row["labels"][-1],
           row["labels"], row["counts"], row["option_texts"]) for row,day in
          zip(index["enterprise"],["31 Dec 2024", "1 Jan 2025"], strict=True)),
    ]:
        rows=[]
        for i,(label,count,words) in enumerate(zip(labels,counts,wording,strict=True),1):
            opening=words if len(words)<=170 else words[:166].rsplit(" ",1)[0]+"…"
            rows.append(dict(label=label,position=i,count=count,
                             opening=opening))
        lists.append(dict(id=key,title=title,url="https://www.legislation.gov.uk/"+url,
                          default=default,rows=rows))
    return lists


def insert_before(body, heading, fragment):
    """Insert an illustration at a unique section break in the article."""
    marker = Markup(f'<h2 id="{heading}">')
    if body.count(marker) != 1:
        raise ValueError(f"Check the section for {heading}")
    return body.replace(marker, Markup(fragment) + marker)


def chapter_pages(pub, chapters, stages, guide):
    groups = defaultdict(list)
    sequence = list(chapters.values())
    for pos, chapter in enumerate(sequence):
        k = chapter["key"]
        groups[chapter["group"]].append(chapter)
        body, outline = render_article(pub, chapter["web_body"])
        scripts = []
        if k in {"boundary", "liberty", "references", "twin", "blocks", "addresses", "safeguards",
                 "verbs", "departure", "balance", "allowances", "codes", *finance.FIGURES}:
            if k in finance.FIGURES:
                template, before, make_data = finance.FIGURES[k]
                data = make_data()
                scripts.append("finance")
            elif k == "codes":
                template, before = "restored_index", "three-versions-of-subsection-7"
                data = restored_index()
            elif k == "allowances":
                template, before = "allowances", "could-a-different-start-date-explain-it"
                data = read(ROOT / "research/verification/territorial/results.json")
            elif k == "verbs":
                template, before = "substitution", "the-word-outside-the-bracket"
                data = read(ROOT / "research/verification/sameday/substitution/results.json")["substitution"]
                suffix = data["before"].removeprefix(data["removed"])
                if (data["before"] == suffix or data["expected"] != data["replacement"] + suffix
                        or data["returned"] != data["replacement"] + " do" + suffix):
                    raise ValueError("Check the section 260 word comparison")
                data = dict(data, suffix=suffix)
            elif k in {"departure","balance"}:
                template = k
                before = "where-the-argument-turns" if k == "departure" else "a-result-that-holds-beyond-the-examples"
                figures = read(ROOT / "research/verification/sameday/interval/results.json")["figures"]
                data = figures["dates" if k == "departure" else "releases"]
            elif k == "twin":
                template, before = "twin", "whose-nationality-matters"
                data = read(ROOT/"research/verification/twin/results.json")
            elif k == "safeguards":
                template, before = "safeguard", "which-reading-has-the-stronger-support"
                data = read(ROOT/"research/annual/safeguards/results.json")
            elif k == "addresses":
                template, before = "address_demo", "which-of-the-two-sections"
                data = enactments.example()
            elif k == "blocks":
                template, before = "crossing", "what-a-reader-actually-sees"
                data = quotations.examples()
            elif k == "references":
                template, before = "positions", "how-far-back-can-we-trace-it"
                data = reference_lists()
            elif k == "boundary":
                template, before = "cottage", "the-least-evidence-that-separates-the-readings"
                data = read(ROOT / "research/boundary/interactive.json")
            else:
                template, before = "passages", "a-number-with-the-wrong-date-for-this-question"
                data = json.loads(subprocess.check_output(
                    [sys.executable, str(ROOT / "research/liberty/tables.py")]
                ))
            marker = f'<h2 id="{before}">'
            if body.count(marker) != 1:
                raise ValueError(f"Missing location for {template}")
            posn = body.index(marker)
            body = body[:posn] + Markup(pub.render(template, data=data)) + body[posn:]
            if k in {"boundary","liberty","references"}:
                scripts.append("positions" if k == "references" else "reading")
        if k == "twentyfive":
            body = insert_before(body, "two-directions-that-work",
                                 pub.render("language_reports", editions=direction_reader.editions()))
        if k == "fieldwork":
            body = insert_before(body, "what-would-count-as-an-improvement",
                                 pub.render("field_cases", **field_cases.figure()))
            scripts.append("field_cases")
        if k == "notices":
            body = insert_before(body, "two-questions-about-somebody-else-s-data",
                                 pub.render("substitutions", groups=notices.comparison()))
            scripts.append("notices")
        if k == "ranges":
            pair, checks = amending.figures()
            body = insert_before(body, "which-list-may-the-council-use",
                                 pub.render("range_pair", pair=pair))
            body = insert_before(body, "try-the-next-opening", pub.render("range_links", groups=checks))
        if k == "reports":
            body = insert_before(body, "is-it-a-page-or-a-report-number",
                                 pub.render("reports", data=report_entries.index()))
            scripts.append("reports")
        if k == "intervals":
            body = insert_before(body, "two-changes-one-address",
                                 pub.render("intervals", data=interval_pages.figure()))
            scripts.append("intervals")
        if k == "management":
            example = read(ROOT / "research/judgments/management/holdings/law.json")["examples"]["exercise"]
            body = insert_before(body, "which-missing-record-would-matter", pub.render("holdings", data=example))
            scripts.append("holdings")
        if k == "capacity":
            record = read(ROOT / "research/judgments/management/capacity/record.json")
            examples = {
                key: dict(label=c["label"], facts=c["facts"], question=c["question"], sheet=c["sheet"],
                          order=list(c["sheet"]["facts"]), initial=c["initial"])
                for key, c in record["examples"].items()
            }
            body = insert_before(body, "which-lease-counts", pub.render("capacity", examples=examples))
            body = insert_before(body, "who-can-object", pub.render("invitations", dates=record["dates"]))
            scripts.append("capacity")
        if k == "van":
            body = insert_before(body, "how-we-found-the-exchange",
                                 pub.render("van", data=destinations.diagram()))
            body += Markup(pub.render("van_notes", groups=destinations.notes()))
            scripts.append("van")
        if k == "assent":
            data = assent.evidence()
            body = insert_before(body, "could-they-keep-half", pub.render("assent_names", data=data))
            body = insert_before(body, "would-a-majority-settle-it", pub.render("assent", data=data))
            scripts.append("assent")
        if k == "followup":
            body = insert_before(body, "when-in-time-includes-unfinished-work", pub.render("returns", data=foi.figure()))
            scripts.append("returns")
        if k == "contribution":
            template = "contribution"
            folder = ROOT / "research/judgments/whole/contribution"
            evidence = read(folder/"results.json")
            examples = {r["id"]:r for r in read(folder/"model/results.json")["examples"]}
            pages = {str(r["full_match"]):r["pdf_page"] for r in evidence["court"]["directions"]}
            pages["232"] = evidence["court"]["starts"]["232"]["page"]
            data = dict(initial=examples["admitted"], days={3:"Monday",7:"Friday"},
                        pdf=read(folder/"sources.json")["pdf"]["url"], pages=pages)
            marker = '<h2 id="the-agreement-without-an-admission">'
            if body.count(marker) != 1:
                raise ValueError("Missing contribution comparison")
            body = body.replace(Markup(marker), Markup(pub.render(template, data=data) + marker))
            scripts.append(template)
        if k == "editions":
            marker = '<h2 id="what-can-you-rely-on">'
            if body.count(marker)!=1:
                raise ValueError("Missing assessment of editions")
            body = body.replace(Markup(marker), Markup(pub.render("variants", notes=paragraphs.variants()) + marker))
        if k == "opening":
            marker = '<h2 id="why-the-gain-needs-its-own-calculation">'
            if body.count(marker) != 1:
                raise ValueError("Missing comparison of search coverage")
            example = pub.render("opening", data=judgment_readings.chart())
            body = body.replace(Markup(marker), Markup(example + marker))
            scripts.append("opening")
        if k == "conversion":
            marker = '<h2 id="why-six-files-can-take-four-questions">'
            if body.count(marker)!=1:
                raise ValueError("Missing conversion exercise")
            insert = pub.render("conversion", data=filing.conversion())
            body = body.replace(Markup(marker), Markup(insert + marker))
            scripts.append("conversion")
        if k in {"certificates", "filing"}:
            panels = (
                [("expiry", "why-the-old-rule-gives-a-different-answer", filing.expiry),
                 ("certificate_cases", "what-the-proof-settles", filing.examples)]
                if k == "certificates" else [
                    ("filing_checks", "why-all-three-are-necessary", filing.filing_cases)]
            )
            for template, before, make_data in panels:
                marker = f'<h2 id="{before}">'
                if body.count(marker) != 1:
                    raise ValueError(f"Missing location for {template}")
                point = body.index(marker)
                body = body[:point] + Markup(pub.render(template, data=make_data())) + body[point:]
            scripts.append("filing")
        companion = COMPANIONS.get(k)
        extra = [*propositions.related(k), ("report.html", "Report contents")]
        if k in {"formal","place","clocks","convictions","boundaries"}:
            extra.insert(0,("proofs.html","All seven comparisons"))
        if companion:
            companion=(url(companion[0])+{"convictions":"#DR-SENT-01","place":"#HOU-D1"}.get(k,""),companion[1])
        if k == "roadmap":
            outline.append(("programme", "Programme by proposal"))
            extra.insert(0,("downloads/actions.json","Download the 35 tasks"))
        period = {
            "management": "21 January 2022 · Judgment in 2026",
            "capacity": "England · Checked 20 December 2026",
            "fieldwork": "Law at 1 January 2025 · Pilot design",
            "notices": "1 January 2025 and 1 December 2026",
            "ranges": "2025 legislation as enacted",
            "reports": "2024 to 1 December 2026",
            "van": "1 January 2025 · Links checked 13 December 2026",
            "intervals": "Pages for 1 January 2025",
            "assent": "2024 to 1 December 2026",
            "twentyfive": "Court of Justice · Reports checked 15 December 2026",
            "follow": "2024 to 1 December 2026",
            "contribution": "England and Wales · 21 May 2025",
            "editions": "2024 to 1 December 2026",
            "opening": "2024 to 1 December 2026",
            "scope": "Earlier decisions · Checked 20 December 2026",
            "earlier-text": "1 January 2025",
            "conversion": "Independent films · October 2024 to April 2025",
            "developer": "20 March 2025 to 1 December 2026",
            "representations": "Environmental information · England, 2025 and 2026",
            "recipient": "Civil procedure · England and Wales",
            "codes": "61 instruments · 1 January 2025 and later editions",
            "authority": "Judgments and legislation to 2026",
            "judgments": "2024 to 1 December 2026",
            "statutes": "2024 to 1 December 2026",
            "limits": "2024 to 1 December 2026",
            "chronology": "2024 to 1 December 2026",
            "forum": "Decisions to 3 December 2026",
            "employment": "April 2025 tables and a 2026 decision",
            "references": "Legislation to 1 December 2026",
            "repeat": "1 January 2025 · Checked again on 13 December 2026",
            "verbs": "England and Wales · Amendments to 2022",
            "departure": "England and Wales · 28 June 2022",
            "balance": "Examples in guidance from 2022 to 2026",
            "narrow": "61 instruments · 1 January 2025",
            "detached": "61 instruments · 1 January 2025",
            "allowances": "Great Britain and Northern Ireland · 2003 to 2026",
            "insertions": "61 instruments · 1 January 2025",
            "service": "England and Wales · 1 January 2025",
            "twin": "Immigration Act 1971 · 1 January 2025",
            "annual": "Acts of 2025 · Two editions",
            "addresses": "Enacted texts seen on 13 December 2026",
            "blocks": "Acts of 2025 · Two editions",
            "safeguards": "England · Two Bills from 2023 to 2025",
            "certificates": "UK corporation tax · 20 March 2025",
            "filing": "Six examples · 20 March 2025",
            "paperwork": "UK filing rules · 2003 to 2026",
            "switch": "UK corporation tax · 1 December 2026",
            "totals": "UK corporation tax · December 2026",
            "printing": "Scottish Acts of 2025",
            "certificate": "XML for the 2025 Acts",
            "immigration": "Statements from 2024 to 1 December 2026",
            "omissions": "Statements from 2024 to 1 December 2026",
            "football": "Bill and Act · 2024 to 2025",
            "suspension": "England and Wales · 2026",
            "bilingual": "English and Welsh texts at 1 January 2025",
            "paired": "Welsh and Northern Irish Acts of 2025",
            "titles": "62 Acts of 2025",
            "liberty": "Northern Ireland · 2026",
            "boundary": "England and Wales · Judgment in 2025",
            "formal": "Baseline law and later publications",
            "boundaries": "Independent checks and later publications",
            "changes": "January 2025 to December 2026",
            "appeal": "Later development in 2026",
            "masked": "Reconstructed texts to 1 December 2026",
            "summary": "December 2026 edition",
            "method": "December 2026 edition",
            "roadmap": "December 2026 edition",
            "review": "December 2026 edition",
            "welsh": "Later development in Wales",
            "updates": "After the baseline",
            "timeliness": "Q3 2023 and Q3 2024",
            "clocks": "Baseline law and later calendars",
            "place": "Baseline law and later guidance",
            "followup": "Q3 2023 to Q2 2026",
            "outcomes": "November 2019 to August 2021",
        }.get(k, "Law at 1 January 2025")
        plot = chart(k)
        if plot and k == "followup":
            marker = '<h2 id="what-happened-at-the-archives">'
            if body.count(marker) != 1:
                raise ValueError("Missing timing comparison")
            body = body.replace(Markup(marker), Markup(plot + marker))
        elif plot:
            first = body.find("</p>")
            body = body[:first + 4] + Markup(plot) + body[first + 4:]
        pub.page(
            k, chapter["title"], "chapter", current="report", body_class="reading",
            description=chapter["description"], chapter=chapter, outline=outline, scripts=scripts,
            body=body, period=period, companion=companion,
            companion_text=COMPANION_TEXT.get(k, ""), extra=extra, guide=guide,
            next=sequence[pos+1] if pos+1 < len(sequence) else None, stages=stages,
            index=("Research", chapter["group"], PlainText.read(body)), subjects=chapter["terms"],
        )
    pub.page("report", "Research", "report", groups=groups,
             description="A guide to Lexfold’s studies of UK legislation, precedent and the evidence for reform.")


def change_message(changes, record):
    if not changes:
        return None
    rows = [row for row in changes["rows"] if row.get("draft") == record or record in row.get("dossiers", [])]
    if not rows:
        return None
    altered = sum(row["status"] == "changed" for row in rows)
    unresolved = sum(row["status"] == "unresolved" for row in rows)
    first = f'The wording changed at {altered} of {len(rows)} cited locations between 1 January 2025 and 1 December 2026.'
    if len(rows) == unresolved:
        first = "None of the cited locations could be compared reliably across the two dates."
    elif not altered:
        first = "The wording matched at every location we could compare across the two dates."
    if unresolved and unresolved < len(rows):
        first += f" We could not resolve {unresolved} of the {len(rows)} comparisons."
    return {"message": first}


def record_pages(pub, chapters, dossiers, drafts, areas, reviews, guide, stages, registry, changes):
    deposit = read(RESEARCH/"changes/versions/deposits/results.json")
    items = {d["id"]:d for d in dossiers + drafts}
    critiques = {r["id"]:r for r in reviews}
    classified = {key:s for s in stages for key in s["ids"]}
    routes = {key:r for r in read(ROOT/"data/pathways.json") for key in r["ids"]}
    by_parent = {d["dossier"]:d for d in drafts}
    notes = reassessments()
    if set(notes) != set(guide) or set(classified) != set(guide):
        raise ValueError("Each proposal must have a December decision and a priority")
    by_area = defaultdict(list)
    sections = [(anchor,k,label) for anchor,(k,label) in zip(PROPOSAL_ANCHORS,FIELDS.items(),strict=True)]
    draft_sections = [(anchor,k,label) for anchor,(k,label) in zip(DRAFT_ANCHORS,DRAFT_FIELDS.items(),strict=True)]
    support = [("scrutiny","Critical review"),("source-list","Supporting sources")]
    links = {key: chapter["title"] for key, chapter in chapters.items()}
    links.update(ROUTES)
    links["corrections#which-end-date"] = "One purchasing system, three different dates"
    links.update({"unpaired#which-notice-went-out":"When submission counts",
                  "unpaired#which-record-must-it-keep":"A report, a notice or a record?",
                  "unpaired#when-does-the-council-have-to-send-the-data":"When the council must report a closure"})
    links.update({i:d["title"] for i,d in items.items()})
    links.update({i:g["question"] for i,g in guide.items()})
    links.update({"histories#holiday-pay":"A gap in holiday pay", "histories#parallel-laws":"The same words across a border",
                  "rules#tax":"Test the tax thresholds", "rules#repair":"Test the repair period"})
    rows = []
    if set(guide) != {d["id"] for d in dossiers} or set(items) != set(critiques):
        raise ValueError("Every dossier needs a reading guide and every record needs a review")
    def reading_for(key):
        return list(dict.fromkeys([*notes[key].get("related", []), *guide[key]["links"]]))

    for d in dossiers:
        key = d["id"]
        g = guide[key]
        note = notes[key]
        task = classified[key]["tasks"][key]
        decision = DECISIONS[note["action"]][0]
        draft = by_parent.get(key)
        by_area[d["area"]].append(d)
        kinds = re.findall(r"\b[A-F]\b", d["classification"])
        sources = [name for link in d["sources"] if link in registry
                   for name in locators(link, registry[link]["title"])]
        terms = " ".join([key, d["title"], d["area"],g["scope"],g["question"],g["answer"], d["proposal"],d["law"],
                          *sources,
                          decision, note["title"], note["evidence"], note["consequence"],
                          task["next"],task["owner"],task["why"],task["test"]])
        rows.append(dict(d, kinds=kinds, search=terms, note=note, decision=decision))
        related = [(url(t),links[t]) for t in reading_for(key)]
        sidebar = [("reassessment.html#"+note["action"], "December decisions"), ("catalogue.html","All proposals")]
        if draft:
            sidebar.insert(0,(url(draft["id"]),"Compare the clauses"))
        changed = change_message(changes, key)
        outline = [("reassessment", "December decision"), ("priority","What to try next")]
        outline += [(anchor,label) for anchor,_,label in sections] + support
        if changed:
            outline.append(("later","Check the later text"))
        outline.append(("related","Related reading"))
        pub.page(
            key, g["question"], "dossier", current="catalogue", body_class="reading",
            description=g["answer"], item=d, g=g, guide=guide, area_key=area_id(d["area"]),
            deposit=deposit if key == deposit["proposal"] else None,
            draft=draft, sections=sections, stage=classified[key], task=task, kinds=[GROUPS[k] for k in kinds],
            note=note, decision=decision, changed=changed, outline=outline, links=sidebar,
            critique=critiques[key], registry=registry, related=related, route=routes[key],
            index=("Proposals",key + " · " + d["area"], terms + " " + " ".join(d[field] for field in FIELDS)),
        )
    area_names = [a["name"] for a in areas]
    if set(area_names) != by_area.keys():
        raise ValueError("Unmatched areas")
    pub.page("catalogue","Reform proposals","catalogue",items=rows,guide=guide,options=[
        ("area","Area of law",[(n,n) for n in area_names]),("kind","Intended effect",list(GROUPS.items())),
        ("decision","December decision",[(key, value[0]) for key,value in DECISIONS.items()]),
        ("scope","Study scope",[(n,n) for n in sorted({g["scope"] for g in guide.values()})])])
    decisions = [
        (key, label, explanation, sorted((r for r in rows if r["note"]["action"] == key),
                                         key=lambda r: (r["area"],r["id"])))
        for key, (label,explanation) in DECISIONS.items()
    ]
    pub.page("reassessment", ROUTES["reassessment"],"reassessment", current="catalogue", groups=decisions,
             guide=guide, outline=[(k,f"{label} ({len(items)})") for k,label,_,items in decisions],
             index=("Proposals", "December decisions", " ".join(d["note"]["title"] for d in rows)))
    subjects=read(ROOT/"data/subjects.json")
    all_areas=[*areas, *subjects["additional"]]
    if len(all_areas)!=len(subjects["studies"]) or not (
            {a["name"] for a in all_areas} == subjects["studies"].keys() == subjects["topics"].keys()):
        raise ValueError("Check the areas in the subject index")
    area_rows = []
    for area in sorted(all_areas,key=lambda item:item["name"]):
        name = area["name"]
        linked = by_area[name]
        studies = [chapters[k] for k in subjects["studies"][name]]
        # A shared study can cover an unrelated question in another field.
        # Every search term here should be visible on the matching card.
        topics=subjects["topics"][name]
        preview = studies[:1 if linked else 3]
        terms = " ".join([name, topics, *(guide[x["id"]]["question"] for x in linked),
                          *(chapter["title"] for chapter in preview)])
        enriched = dict(area, key=area_id(name), proposals=linked, search=terms, studies=studies,
                        preview=preview, topics=topics)
        area_rows.append(enriched)
        reading = list(dict.fromkeys(t for r in linked for t in reading_for(r["id"])
                                     if t not in items and t not in subjects["studies"][name]))
        outline=[]
        if linked:
            outline.extend([("context","The legal setting"),("questions","Questions and proposals")])
        if studies:
            outline.append(("studies","Research"))
        if reading:
            outline.append(("further","Further reading"))
        if area.get("sources"):
            outline.append(("sources","Primary reading"))
        pub.page(enriched["key"], name, "area", current="areas", area=enriched, guide=guide,outline=outline,
                 registry=registry, notes=notes, decisions=DECISIONS, readings=[(url(t),links[t]) for t in reading],
                 index=("Areas of law", name, terms+" · "+area["analysis"]))
    pub.page("areas","Areas of law","areas",areas=area_rows,guide=guide)
    baselines = draft_baselines()
    tables = read(ROOT/"data/crosswalks.json")
    second = draft_reviews()
    if not (second.keys() == baselines.keys() == MODEL_LIMITS.keys() == {draft["id"] for draft in drafts}):
        raise ValueError("Check the source, model and second reading for each draft")
    for draft in drafts:
        key = draft["id"]
        parent = items[draft["dossier"]]
        reading = second[key]
        for i,e in enumerate(baselines[key]["extracts"], 1):
            names=locators(e["url"],e["title"])
            # Preserve smaller addresses actually selected in the extract.
            # Inferring arbitrary subparagraph numbers would misdirect readers.
            if match := re.match(r"^(?:Rule|Section|Regulation) [\dA-Z.]+(\([a-z\d]+\))",e["pin"]):
                names += [n+match[1] for n in names]
            body=" ".join([e["note"], *[" ".join((r["number"], r.get("label",""), r["text"])) for r in e["rows"]]])
            pub.include("Source extracts",f"{key}.html#extract-{i}",e["title"]+" · "+e["pin"],
                        body,key+" · "+e["version"],names)
        pub.page(
            key,draft["title"],"draft",current="drafts",body_class="reading",
            item=draft,parent=parent,guide=guide,registry=registry,comparison=baselines[key],
            model_limit=MODEL_LIMITS[key],
            example={"TX-D1":"rules.html#tax","DR-CON-01":"rules.html#repair",
                     "CJ-D1":"calendar.html?date=2025-03-14#dates","DR-INF-01":"calendar.html#dates"}.get(key),
            note=notes[parent["id"]],changed=change_message(changes,key),sections=draft_sections,
            outline=[("later","Later law"),("reassessment","Second reading")] + [(anchor,label) for anchor,_,label in draft_sections] + support,
            table=tables[key],critique=critiques[key],second=reading,
            index=("Drafts",key+" · "+parent["area"], " ".join(
                [*(draft[k] for k in ["text", *DRAFT_FIELDS]), reading["title"], reading["evidence"],
                 reading["recommendation"], reading.get("replacement",""), baselines[key]["note"],
                 *[e["title"] + " " + e["pin"] for e in baselines[key]["extracts"]]])),
        )
    pub.page("drafts","Draft legislation","drafts",drafts=drafts,guide=guide,second=second)
    records = [dict(critiques[k], title=d["title"],kind="Draft" if "dossier" in d else "Proposal") for k,d in items.items()]
    pub.page("reviews","Review records","reviews",current="report",items=records,registry=registry)
    for r in records:
        pub.include("Reviews", "reviews.html#" + r["id"], r["title"], " ".join(
            r[k] for k in ("objection","evidence","disposition")), r["id"] + " review")
