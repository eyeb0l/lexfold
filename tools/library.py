"""The reading order, public routes and editorial metadata for the edition."""
from __future__ import annotations

import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
RESEARCH = ROOT / "research"
DOWNLOAD = SITE / "downloads"
BASELINE = "1 January 2025"
EDITION = "December 2026"

# The December decision is about the proposal. The stage answers a different
# question, namely who could do what next, if the proposal proceeds.
DECISIONS = {
    "pause": ("Pause", "Leave the provision in place while the case for repeal is unresolved."),
    "replace": ("Replace", "An existing process can do the job. Try a different intervention."),
    "narrow": ("Narrow", "Test only the part that addresses the difficulty the evidence reveals."),
    "retain": ("Retain", "The original idea still merits testing. Its benefits remain to be measured."),
}

NAV = [
    ("Research", "report"),
    ("Areas of law", "areas"),
    ("Proposals", "catalogue"),
    ("Drafts", "drafts"),
    ("Atlas", "atlas"),
    ("Sources", "sources"),
]

GROUPS = {
    "A": "Repeal",
    "B": "Consolidation",
    "C": "Harmonisation",
    "D": "Simplification",
    "E": "Administrative reform",
    "F": "Substantive policy reform",
}
FIELDS = {
    "problem": "The practical problem",
    "law": "What the law says",
    "evidence": "What the evidence shows",
    "proposal": "What could change",
    "effects": "Rights, duties and powers",
    "distribution": "Who bears the costs?",
    "implementation": "Putting it into practice",
    "objection": "The strongest objection",
    "confidence": "What remains uncertain",
}
DRAFT_FIELDS = {
    "notes": "Explanatory notes",
    "correspondence": "Where each provision goes",
    "consequences": "Consequential changes",
    "savings": "Transition and savings",
    "tests": "Cases under both texts",
    "limitations": "Limits of the comparison",
}

# The reading route is a sequence of questions. A chapter and its working
# material have separate, stable URLs, so either can be cited independently.
READING = {
    "Start here": {
        "summary": "The findings, the decisions they affect and the limits of the evidence.",
        "method": "What the historical date means, how the sample was chosen and how to challenge the findings.",
    },
    "Reading a judgment": {
        "judgments": "The Supreme Court used forms of one word 26 times in 2025. Only once did the court use it to reject an earlier decision.",
        "opening": "All six judgments were worth opening. Only one quotation did the work. Two readings of every case show how much a longer list still leaves out.",
        "scope": "A joint insurance policy, a defective heating system and the difference between using a reason and being bound by it.",
        "assent": "One judge appears on both sides in the Court’s own summary. In a second appeal, all seven agree on the result. Which reasons command a majority?",
        "editions": "A cross-reference in a Supreme Court judgment points one paragraph too far. The same problem survives in both editions. Would a second copy help?",
        "reports": "Two courts. The same case, report reference and paragraph number. Why does keeping as many entries as possible in an index lose a useful citation?",
        "twentyfive": "A judgment mentions paragraph 25 twice. Only one reference works. Follow the numbers across 23 languages.",
        "follow": "A judgment with 36 paragraphs asks you to look at paragraph 72. The easier mistake to miss is the reference to paragraph 12.",
        "contribution": "A firm agrees compensation on Monday and pays on Friday. When does the clock start if the agreement never happened?",
        "chronology": "What is missing from a file closed on the last hearing day? Follow the cases delivered while the court was considering its decision.",
        "limits": "An editor uses two years of decisions to pick judgments to read in a third. Why does the list miss all eleven?",
        "statutes": "Two searches find exactly 95 links between cases and legislation. Which two links changed places?",
        "forum": "The same five judges heard two appeals between the same parties. In which did they give a direction to the English courts?",
        "boundary": "A survey challenges a long-standing belief about a garden. Which of eleven years should the tribunal count?",
        "liberty": "The Northern Ireland reference removes a test for deprivation of liberty. What did the court leave undecided?",
        "authority": "Follow the part of a ruling that survived and the part a later court rejected.",
        "management": "A missed invitation at Cresta Court and a choice between counting flats and counting tenants.",
        "capacity": "One lease of two flats, two overlapping pairs and a company director. Which missing records can change the count?",
        "service": "Does a creditor need permission to serve a bank abroad? The case predates a change to the rules, and a misplaced paragraph later moved.",
        "suspension": "Two judges consulted the same table before ordering immediate custody. Why did the route to the table change between hearings?",
    },
    "Testing the drafts": {
        "formal": "Two ways to misread a tax threshold, and the time a customer can lose after a failed repair.",
        "boundaries": "Three examples distinguish eight possible readings of the tax rules. Then a different test asks who qualifies for a repair.",
        "fieldwork": "A checker could pass the original trial with a rule that fails when two payments differ. What do the revised files catch?",
        "clocks": "On the same Monday an email counts as served and an English council is already late. Which calendar should each use?",
        "recipient": "A cashier refuses an envelope. A security officer accepts it. Has a bank been served, and would the answer change under the proposed wording?",
        "representations": "A council counts 30 working days. The Commissioner counts 43. Their calendars agree. Which email started the review?",
        "place": "Split one deposit across two days, then check which public body needs to see a demolition notice.",
        "convictions": "Two people are convicted on the same day. Why does the surcharge table give them different figures?",
    },
    "Following a reference": {
        "addresses": "Three links point to a rule about detaining a dog. How can two of them work when the section itself seems to be missing?",
        "blocks": "Two definitions in a Universal Credit Act say exactly the same thing. One click takes a reader across the Irish Sea.",
        "safeguards": "A housing Act points to a chapter that does not exist. What would a council’s information notice authorise?",
        "annual": "In a Scottish Act two different links lead to the same place. Parliament’s printing records explain why those particular numbers matter.",
        "certificate": "Can we check thousands of destinations in Lean? One rule about rent shows where a proof has to stop.",
        "printing": "A reference begins in section 4 and ends in section 5. Which number leads to the words that Parliament meant to change?",
        "ranges": "Two numbers lead to the right provisions. The word between them decides whether you should also take a third. Try reading the changes to English housing law.",
        "football": "A provision about a board points to a different panel. When the paragraphs moved, which one did the link follow?",
        "paired": "In two languages the words say subsection (3). When is it safe to look for the number in the section in front of you?",
        "titles": "Two Acts with the same name, two sections numbered 1. When would correcting a year introduce a mistake?",
        "references": "Two paragraphs name the same Scottish Act with different years. A second trap waits inside the definition.",
    },
    "A claim for tax relief": {
        "certificates": "A developer supplies its certificate in January. It expires before the claim in March. Could it still count?",
        "filing": "Three dates, five different checks. How many cases does it take to work out which check someone used?",
        "paperwork": "The filing rules name paragraph 83WA(1). What if the paragraph has no such number?",
        "developer": "One games studio makes the claim. Another finishes the game and files the certificate. Which return determines whether the first studio keeps the credit?",
        "conversion": "An application arrives on 30 April. HMRC says to get in touch before 1 May. Is the producer already a day late?",
        "switch": "Parliament located a games tax relief in the part about films. Which of the studio’s costs can it bring into a new scheme?",
        "totals": "Give one studio two spending histories with identical totals. Which earlier record changes the qualifying amount by £100,000?",
    },
    "When the law changes": {
        "verbs": "An early removal power in England and Wales comes with an extra verb. Where did it enter the sentence?",
        "departure": "Suppose a prisoner leaves prison on Monday and the UK on Tuesday. If the law changes overnight, which date counts?",
        "balance": "Two rules predict release on 2 November. Only the expiry date gives away which one was used.",
    },
    "Inside the atlas": {
        "repeat": "Two copies of the same Act share a modification date, 197 records of changes and every statutory word. One gives a new commencement date.",
        "narrow": "Subsection (4) is about electronic monitoring. Its official address delivers a paragraph on drug testing. What else did the narrower requests leave out?",
        "detached": "Two requests for a definition each return the right subsection. One contains just three words. Where did the list go?",
        "allowances": "The list excludes Northern Ireland. Why do its two definitions send you to a Northern Ireland Order?",
        "insertions": "An amendment to the rules for company vehicles names subsection (2). How did the same change reach (3)?",
        "twin": "Two paragraphs share the same letter. A search that finds only one changes whose nationality counts in an immigration offence.",
        "graph": "The references a search for titles finds and the ones no title can reveal.",
        "earlier-text": "A rule about continuous employment is still in the XML. The dated page shows a row of dots. What happens to a map built from those words?",
        "intervals": "A note says Parliament changed the words in 2022. The official file gives them an end date in 2016. What did readers see on 842 dated pages?",
        "van": "Follow the links beside a change to the company van rules. Each one can confirm the other and still leave you looking at the wrong vehicle.",
        "edges": "Two numbers, one EU Regulation and two different reasons to apply it. How many connections should an index show?",
        "codes": "Both exceptions lead to a real list of panels. Which one is missing? Try the same test on a tax index and a rule about service.",
        "definitions": "Identical wording about a road leads to different definitions on either side of the Irish Sea.",
        "bilingual": "An amendment puts a second Act between a definition and its source. The Welsh wording helps an English reader recover the reference.",
    },
    "Which text applies?": {
        "territories": "An agenda in Wales, a stray dog in Scotland and a test of every linked territorial version in the sample.",
        "changes": "Compare the provisions cited by the reform proposals at two dates and trace the changes back to their sources.",
        "corrections": "Two corrections in the same minute both give a value of £5 million. Can the council rely on one?",
        "unpaired": "The council sent a notice on Sunday. It appeared on Monday. Which day decides what records to keep? Revisit the four comparisons set aside.",
        "notices": "Five notices flag substitutions. On the page, the old words survive in all five. What should you do with the text on 1 December 2026?",
        "immigration": "Two changes to one immigration route take effect on the same day. Do both apply to someone already waiting for a decision?",
        "omissions": "Nine changes appear in the next edition of the Rules. What can we establish about the day they took effect?",
        "appeal": "An amendment to compensation law points to an appeal. Which tribunal can actually quash the conviction?",
        "masked": "One instruction to replace eight phrases in six provisions. Why did only three change?",
        "welsh": "Check a Welsh planning cross-reference against both languages of the legislation.",
    },
    "What can be measured": {
        "timeliness": "How a fall in the headline response rate can conceal an improvement across most of the sample taken together.",
        "followup": "Twelve quarters of information requests show why an improvement in timeliness need not mean more people got an answer.",
        "employment": "In HMRC’s published tables, who pays a helper can change the answer. What happens when someone corrects a fact?",
        "outcomes": "How the mix of people using HMRC’s status tool changes the apparent difficulty of a decision.",
    },
    "Reform in practice": {
        "repeal": "Would a decision on entitlement in November 2008 affect the amount of compensation assessed later?",
        "history": "What became of earlier reforms, from the Sentencing Code to level crossings.",
        "impact": "How to measure serious errors, time, costs and who bears them.",
        "roadmap": "Which proposals merit a correction, a trial or a place in a future Bill.",
        "review": "The objections that changed the proposals and the questions left for specialist review.",
        "updates": "Selected developments after January 2025 that affect the earlier research.",
    },
}
FILES = {
    "management": "judgments/management/essay.md",
    "capacity": "judgments/management/capacity/essay.md",
    "fieldwork": "fieldwork/essay.md",
    "notices": "changes/notices/essay.md",
    "ranges": "annual/company/ranges/essay.md",
    "reports": "judgments/reports/essay.md",
    "van": "verification/intervals/destinations/essay.md",
    "intervals": "verification/intervals/essay.md",
    "assent": "judgments/assent/essay.md",
    "twentyfive": "judgments/whole/follow/reports/essay.md",
    "follow": "judgments/whole/follow/essay.md",
    "contribution": "judgments/whole/contribution/essay.md",
    "editions": "judgments/whole/editions/essay.md",
    "opening": "judgments/whole/essay.md",
    "scope": "judgments/whole/earlier/checks/essay.md",
    "earlier-text": "verification/pinpoints/reading/essay.md",
    "conversion": "annual/company/conversion/essay.md",
    "developer": "annual/company/terms/essay.md",
    "representations": "draft_review/representations/essay.md",
    "recipient": "draft_review/recipient/essay.md",
    "codes": "annual/company/identifiers/essay.md",
    "addresses": "annual/display/essay.md",
    "judgments": "judgments/essay.md",
    "boundary": "boundary/essay.md",
    "chronology": "judgments/chronology/essay.md",
    "blocks": "annual/blocks/essay.md",
    "safeguards": "annual/safeguards/essay.md",
    "repeat": "verification/sameday/essay.md",
    "verbs": "verification/sameday/substitution/essay.md",
    "departure": "verification/sameday/transition/essay.md",
    "balance": "verification/sameday/interval/essay.md",
    "narrow": "verification/retrieval/essay.md",
    "detached": "verification/detached/essay.md",
    "allowances": "verification/territorial/essay.md",
    "insertions": "verification/territorial/scan/essay.md",
    "service": "verification/service/essay.md",
    "twin": "verification/twin/essay.md",
    "certificates": "annual/company/timing/essay.md",
    "filing": "annual/company/procedure/essay.md",
    "paperwork": "annual/company/procedure/electronic/essay.md",
    "switch": "annual/company/switch/essay.md",
    "totals": "annual/company/switch/inputs/essay.md",
    "limits": "judgments/limits/essay.md",
    "statutes": "judgments/statutes/essay.md",
    "liberty": "liberty/essay.md",
    "authority": "authority/essay.md",
    "forum": "forum/essay.md",
    "references": "validation/references/essay.md",
    "annual": "annual/essay.md",
    "certificate": "annual/certificate/essay.md",
    "football": "annual/football/essay.md",
    "printing": "annual/printing/essay.md",
    "paired": "annual/paired/essay.md",
    "titles": "annual/titles/essay.md",
    "suspension": "suspension/essay.md",
    "bilingual": "validation/bilingual/essay.md",
    "edges": "validation/edges/essay.md",
    "employment": "employment/essay.md",
    "territories": "territories/essay.md",
    "boundaries": "validation/rules/essay.md",
    "formal": "formal/essay.md",
    "changes": "changes/essay.md",
    "corrections": "reassessment/work/releases/essay.md",
    "unpaired": "changes/versions/essay.md",
    "immigration": "immigration/essay.md",
    "omissions": "immigration/omissions.md",
    "appeal": "changes/appeal.md",
    "welsh": "changes/welsh.md",
    "masked": "changes/masked.md",
    "convictions": "models/convictions/essay.md",
    "clocks": "models/clocks/essay.md",
    "place": "models/place/essay.md",
    "followup": "longitudinal/essay.md",
}
COMPANIONS = {
    "fieldwork": ("fieldwork#nine-possibilities", "Test the nine comparisons"),
    "notices": ("notices-register", "Read the 23 notices"),
    "ranges": ("annotations?group=scope#checks", "Examine nine links within the Acts"),
    "reports": ("reports#eight-conflicts", "Try building the index"),
    "van": ("van#links-in-the-notes", "Trace each of the 35 notes"),
    "assent": ("assent#judge-by-judge", "Compare the four opinions"),
    "twentyfive": ("directions#dir-24-5-67-1", "Read the original reference"),
    "follow": ("directions", "Follow the references"),
    "editions": ("paragraphs", "Find a paragraph"),
    "opening": ("readings", "Compare the readings"),
    "scope": ("opening#did-the-insurance-clause-decide-the-case", "Read the first comparison"),
    "capacity": ("management#five-flats", "Try the original five flats"),
    "earlier-text": ("atlas?from=ukpga%2F1988%2F50&to=ukpga%2F1996%2F18&mode=core#trace", "Trace the housing reference"),
    "conversion": ("filing#five-checks", "Try a three-file test"),
    "developer": ("codes#reconstructed-index", "Compare the two index entries"),
    "representations": ("calendar?date=2025-02-20#dates", "Count from 20 February"),
    "recipient": ("CJ-D1#reassessment", "Read the revised proposal"),
    "codes": ("atlas-ukpga-2000-8#p-section-2LA", "Find section 2LA in the atlas"),
    "repeat": ("atlas?repeat=metadata#instruments","Find the 14 metadata-only changes"),
    "narrow": ("shared","Check all 23 addresses"),
    "detached": ("lists","Read the 158 neighbouring lists"),
    "allowances": ("terms#term-income-based-jobseeker-s-allowance","See the entry in the index"),
    "insertions": ("atlas-ukpga-2003-1#p-section-116","Find the provision in the atlas"),
    "service": ("shared#rule-73-3-8","Follow the move in rule 73"),
    "twin": ("atlas-ukpga-1971-77#p-section-25", "Find section 25 in the atlas"),
    "addresses": ("acts","Read the legislation"),
    "blocks": ("quotations","Compare the 140 references"),
    "safeguards": ("act-ukpga-26#section-132-4-b","Read section 132"),
    "certificates": ("filing#five-checks","Try the five checks"),
    "filing": ("paperwork","Read the filing rules"),
    "paperwork": ("certificates#change-the-dates","Test the dates"),
    "switch": ("totals#range-of-answers","Test the spending figures"),
    "totals": ("switch#worked-amounts","Compare the calculations"),
    "annual": ("pointers","Inspect the links"),
    "certificate": ("pointers#ukpga-26-1763","Examine the rent example"),
    "paired": ("pointers?texts-coverage=none#inventory","See the unlinked texts"),
    "football": ("pointers#ukpga-21-1014","See the link to paragraph 31"),
    "printing": ("pointers#asp-2-3","Examine the split"),
    "immigration": ("implementation#hc836-5","Check the saving"),
    "omissions": ("implementation?trigger=missing#instructions","Read the nine changes"),
    "suspension": ("LX-CRIM-01#reassessment","Revisit the proposal"),
    "edges": ("atlas","Follow a reference"),
    "bilingual": ("terms","Browse the definitions"),
    "references": ("authorities#uksc-2025-19-ukpga-1971-77", "See the earlier section"),
    "employment": ("EM-01#reassessment", "Revisit the proposal"),
    "chronology": ("hearing-dates", "Move the date"),
    "limits": ("decisions", "Compare the judgments"),
    "statutes": ("authorities", "Find an Act in a judgment"),
    "judgments": ("decisions", "Explore the judgments"),
    "liberty": ("decisions#uksc-2026-16","Inspect the passages"),
    "boundary": ("decisions#uksc-2025-7","Find the judgment"),
    "formal": ("rules", "Test the two rules"),
    "authority": ("histories", "Follow the judgments"),
    "masked": ("comparison", "Compare the versions"),
    "clocks": ("calendar", "Compare the dates"),
    "place": ("proofs", "Examine the worked cases"),
    "convictions": ("proofs", "Examine the worked cases"),
    "territories": ("versions", "Compare the versions"),
    "changes": ("comparison", "Inspect the comparisons"),
    "corrections": ("PR-02", "Can an award notice replace the report?"),
    "unpaired": ("comparison?status=unresolved#evidence", "Inspect the four comparisons"),
    "definitions": ("terms", "Browse the definitions"),
    "graph": ("atlas", "Explore the atlas"),
    "review": ("reviews", "Read the review records"),
    "roadmap": ("reassessment", "Read the 35 decisions"),
}
ROUTES = {
    "index": "Home",
    "report": "Research",
    "areas": "Areas of law",
    "drafts": "Draft legislation",
    "catalogue": "Reform proposals",
    "reassessment": "Which proposals survived review?",
    "downloads": "Downloads",
    "sources": "Source library",
    "atlas": "Legislative atlas",
    "acts": "Acts and Measures of 2025",
    "pointers": "Where the links lead",
    "quotations": "References inside amendments",
    "annotations": "Links worth a closer look",
    "shared": "When provisions share an address",
    "lists": "Where the definitions begin",
    "implementation": "Changes to the Immigration Rules",
    "histories": "Case histories",
    "decisions": "Supreme Court judgments",
    "readings": "Two readings of each judgment",
    "paragraphs": "Find a judgment paragraph",
    "directions": "Where does the reference lead?",
    "hearing-dates": "When did the court hear the case?",
    "authorities": "Legislation in judgments",
    "versions": "Territorial versions",
    "rules": "Test the rules",
    "proofs": "Seven drafts put to the test",
    "proof-library": "The proof library",
    "calendar": "Which day counts?",
    "comparison": "Compare the law at two dates",
    "notices-register": "The 23 notices of change",
    "terms": "Statutory definitions",
    "reviews": "Review records",
    "search": "Search",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def slug(text):
    return re.sub("[^a-z0-9]+", "-", text.lower()).strip("-")


def area_id(area):
    return "area-" + slug(area)


def instrument_id(instrument):
    return "atlas-" + instrument.replace("/", "-")


def url(key):
    page, separator, fragment = key.partition("#")
    name, query, fields = page.partition("?")
    return name + ".html" + query + fields + separator + fragment


# Readers use the conventional abbreviated title with a locator. Scope
# those abbreviations to the instrument, including where an SI supplies
# the rule. An occurrence of "11" elsewhere is not a hit for EIR 11.
SHORT_NAMES = {
    "ukpga/1970/9": ("TMA 1970", "TMA"),
    "ukpga/2000/36": ("FOIA 2000", "FOIA", "FOI Act"),
    "ukpga/2004/34": ("HA 2004",),
    "ukpga/2015/15": ("CRA 2015", "CRA"),
    "ukpga/2019/4": ("TFA 2019", "Tenant Fees Act"),
    "ukpga/2020/17": ("Sentencing Code",),
    "uksi/1998/3132": ("CPR", "Civil Procedure Rules"),
    "uksi/2004/3391": ("EIR", "EIRs", "EIR 2004"),
    "uksi/2015/102": ("PCR 2015", "PCR"),
    "eur/2016/679": ("UK GDPR", "GDPR"),
}


def locators(address, title):
    """Names of the provision supported by the URL, without a date or fragment."""
    parsed = urlsplit(address)
    fields = parsed.path.strip("/").split("/")
    if parsed.hostname!="www.legislation.gov.uk" or len(fields)<5:
        return []
    part, number=fields[3:5]
    if part not in {"section","article","regulation","rule","schedule"}:
        return []
    name=title.split(" · ")[0].removeprefix("The ")
    short=SHORT_NAMES.get("/".join(fields[:3]), ())
    full=[f"{n} {part} {number}" for n in [name,*short]]
    return full+[n+" "+number for n in short]


def chapter_files():
    for group, studies in READING.items():
        for key, description in studies.items():
            path = RESEARCH / FILES.get(key, "chapters/" + key + ".md")
            yield key, group, description, path


def in_print(key, text):
    """Supply printable versions of tables otherwise built by the templates."""
    if key == "conversion":
        from filing import conversion
        from datetime import date
        content = conversion()
        heading="## Try the twelve checks"
        before="## Why six files can take four questions"
        if text.count(heading)!=1 or text.count(before)!=1:
            raise ValueError("Check the film case tables")
        def abbreviated(iso):
            value=date.fromisoformat(iso)
            return str(value.day)+" "+("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[value.month-1])
        lines=["The ordinary application is always dated 4 September 2024. Its grant is 22 November in file A and 16 October in B to F. All dates below are in 2025.", "",
               "File | Enquiry | Application | Decision","--- | --- | --- | ---"]
        for item in content["files"]:
            row=[abbreviated(item["dates"][k])
                 for k in ("enquiry","application","decision")]
            lines.append(" | ".join([item["letter"],*row]))
        lines+=["","Each check requires the first event before 30 October 2024. The second must be by the stated date. Check 1 is our reading.","",
                "First event | Later event | Last day | Files passing","--- | --- | --- | ---"]
        for row in content["rules"]:
            lines.append(f'Check {row["id"]} · {row["first"]} | {row["later"]} | {row["last"]} Apr | {row["passes"]}')
        lines+=["","Start with A. A yes leaves the application as the first event. A no leaves the grant. Try B next. After a yes ask about E, then F if E passes. After a no ask about C, then D if C passes.","",
                "For example, our reading gives yes for A, no for B, yes for C and yes for D (YNYY). Only check 1 remains. You can check this by crossing out whole rows as you go.",""]
        return text.replace(before,"\n".join(lines)+"\n"+before)
    if key != "codes":
        return text
    heading = "## Reconstructed index"
    rows = read(RESEARCH/"annual/company/identifiers/results.json")["index"]["rows"]
    extra = ["Term | Corporation Tax Act 2009", "--- | ---"]
    extra += [r["entry"]+" | "+r["wording"] for r in rows]
    if text.count(heading)!=1 or len(rows)!=31:
        raise ValueError("Check the tax index in the report")
    return text.replace(heading, heading+"\n\n"+"\n".join(extra))


def articles():
    chapters = {}
    subjects = read(ROOT/"data/subjects.json")
    for key, group, description, path in chapter_files():
        original = path.read_text(encoding="utf-8")
        source = in_print(key, original)
        title, _, body = source.partition("\n")
        if not title.startswith("# "):
            raise ValueError(f"Missing Markdown title in {path}")
        chapters[key] = {
            "key": key,
            "group": group,
            "title": title[2:],
            "description": description,
            "subjects": [area for area, entries in subjects["studies"].items() if key in entries],
            "terms": subjects["terms"][key],
            "path": path,
            "text": source,
            "body": body.strip(),
            "web_body": original.partition("\n")[2].strip(),
            "minutes": max(1, round(len(re.sub(r"\]\([^)]*\)", "]", body).split()) / 200)),
        }
    if chapters.keys()!=subjects["terms"].keys():
        raise ValueError("Update the subject terms for the new contents")
    for name, entries in subjects["studies"].items():
        if len(entries)!=len(set(entries)) or set(entries)-chapters.keys():
            raise ValueError("Check the studies for "+name)
    return chapters


def fields():
    return [read(path) for path in sorted(RESEARCH.glob("*/data.json"))]


def catalogue():
    sets = fields()
    dossiers = [d for batch in sets for d in batch["dossiers"]]
    drafts = [d for batch in sets for d in batch["drafts"]]
    areas = sorted((a for batch in sets for a in batch["areas"]), key=lambda a: a["name"])
    reviews = [r for file in sorted((RESEARCH / "reviews").glob("*.json")) for r in read(file)]
    return dossiers, drafts, areas, reviews


def reassessments():
    """Stable proposal numbers tie the December notes to the earlier texts."""
    notes = {}
    for path in sorted((RESEARCH / "reassessment").glob("*.json")):
        for key, note in read(path).items():
            if key in notes:
                raise ValueError("Duplicate review of " + key)
            notes[key] = note
    return notes


def draft_reviews():
    return read(RESEARCH / "draft_review/review.json")


def draft_baselines():
    return read(RESEARCH / "draft_review/baselines/results.json")


def priorities():
    """Group tasks by what has to happen first. Each suggestion has a single home."""
    groups = read(ROOT / "data/priorities.json")
    actions = read(RESEARCH / "reassessment/actions/actions.json")
    if {g["phase"] for g in groups} != {a["phase"] for a in actions.values()}:
        raise ValueError("Unknown or unused priority")
    result=[]
    for group in groups:
        entries = {k:a for k,a in sorted(actions.items()) if a["phase"] == group["phase"]}
        result.append(dict(group, tasks=entries, ids=list(entries)))
    if sum(len(g["tasks"]) for g in result) != len(actions):
        raise ValueError("Duplicate phase")
    for key,entry in actions.items():
        if entry.keys() != {"next","why","owner","test","phase"} or not all(entry.values()):
            raise ValueError("Incomplete action for " + key)
    return result


# The reader must be able to distinguish a theorem about the original model
# from a proposal for a further test or amendment to the natural language.
MODEL_LIMITS = {
    "TX-D1": "The proof starts with the adjusted deduction. It cannot decide which tax year a payment belongs to.",
    "CJ-D1": "The date comparison assumes valid service. It does not test the suggested amendment about who can receive a document for a company.",
    "DR-INF-01": "The clock starts with qualifying representations. It cannot test the suggested change from “about the failure” to “in relation to the request”.",
    "DR-CON-01": "The clock needs a date of receipt. A message saying the goods are ready for collection cannot supply that date on its own.",
    "HOU-D1": "The proof concerns the deposit clock under the earlier law. It leaves open whether a repayment was already due before the parties signed.",
    "PLN-D1": "When two events happen on the same day, the date alone cannot show which came first. The example turns on two minutes.",
    "DR-SENT-01": "The adult example cannot tell us which rules apply to two offences committed on opposite sides of an eighteenth birthday.",
}
