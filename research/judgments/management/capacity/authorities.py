"""Dated English right-to-manage materials. Keep suspect editions out of the legal baseline."""

from datetime import date
import gzip
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

if __package__:
    from .screen import check, digest
else:
    from screen import check, digest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from holdings.law import CHAPTER, ARTICLES, COMPANY, LEG, NS, element, load, membership, text

TODAY = "2026-12-20"
BEFORE, AFTER = "2025-03-02", "2025-03-03"
SCHEDULE = "ukpga/2002/15/schedule/6/"
FORMS = "uksi/2010/825/"
PART = "ukpga/2006/46/part/8/"
ECCTA = "ukpga/2023/56/"
GATEWAY = "2019-03-19"
GATEWAY_SECTIONS = ("74", "75", "78", "79", "112")
MONTROSE = "2010-07-09"
MONTROSE_SECTIONS = ("78", "79", "81")
ILLUSTRATION = "2026-09-15"
EARLY = ("2011-06-14", "2011-08-23", "2011-09-05", "2012-05-29")
FAIRFIELD, WENTWORTH = "2017-04-27", "2017-10-16"
TUDOR_NOTICE, TUDOR_APPLICATION = "2025-09-20", "2025-10-08"
DEFAULT = "ukpga/2002/15/section/107/"
POST = "ukpga/1978/30/section/7/"
TITLE = "ukpga/2002/9/section/"
VIZION = "2024-12-24"
BY_SECTION = {"2019-04-10": "2019-04-09", "2020-09-02": "2021-03-09",
              "2021-04-19": "2021-03-09", "2024-05-10": "2024-07-03"}
CLAIMS = ("2004-01-28", "2007-01-04", MONTROSE, *EARLY, FAIRFIELD, WENTWORTH, GATEWAY,
          "2019-04-06", "2019-04-09", "2019-11-21", "2019-12-06", "2021-03-09",
          "2022-01-21", "2022-02-25", "2022-09-02", "2022-12-12", "2023-02-13", "2023-04-05",
          "2024-07-03", "2024-07-31", "2024-09-11", VIZION,
          "2025-01-13", "2025-03-06", "2025-05-12", TUDOR_APPLICATION, "2025-11-12", ILLUSTRATION, "2026-10-01", TODAY)
STABLE = ("72-1 72-2 74-1 74-4 75 76-2-a 76-2-e 77-5 78-1 78-2-b 78-7 79-1 79-2 79-3 79-4 79-5 "
          "79-6 79-7 79-8 80-3 80-4 81-1 81-2 81-3 81-4 84-1 84-2 106 107-2 109-1 109-2 109-3 "
          "111-1 111-5 112-2 112-3 112-4 112-5").split()
FIRST_ARTICLES = "uksi/2003/2120/"
CA_1985 = "ukpga/1985/6/section/22/"
ELECTION, CENTRAL = "2016-06-30", "2026-01-26"
ARTICLE_DATES = ("2011-08-23", "2012-05-29", "2016-06-29", ELECTION, FAIRFIELD, WENTWORTH,
                 GATEWAY, "2021-03-09", "2024-07-03", BEFORE, AFTER, "2025-05-12", ILLUSTRATION, TODAY)
CA_DATES = ("2024-03-27", "2024-07-03", "2024-07-04", "2026-01-25", CENTRAL,
            "2026-01-27", "2026-02-01", "2026-02-22", "2026-02-23", ILLUSTRATION, TODAY)
EARLY_BOTH = ("2016-07-01", "2017-04-05", FAIRFIELD, WENTWORTH)
# The URL and dc:identifier give the date asked for. The start and end
# attributes instead describe the edition actually returned by the publisher.
OUTSIDE = {
    "2012-05-29": ("2012-03-14", "2012-04-01"),
    **{d: ("2016-06-17", ELECTION) for d in (ELECTION, "2016-07-01")},
    **{d: ("2016-11-30", "2016-12-16") for d in ("2017-04-05", FAIRFIELD, "2017-04-30")},
    **{d: ("2020-07-18", "2020-09-01") for d in ("2020-09-01", "2020-09-02", "2020-09-09")},
    **{d: ("2024-03-27", "2024-04-01") for d in ("2024-07-03", "2024-07-04")},
    **{d: ("2026-01-23", CENTRAL) for d in CA_DATES if CENTRAL <= d < "2026-02-23"},
}
OTHER = (
    FIRST_ARTICLES + "made", "ukpga/2002/15/schedule/3/paragraph/15/" + TODAY,
    TITLE + "27/2022-01-21", TITLE + "27/" + ILLUSTRATION, TITLE + "74/2022-02-09",
    *("ukpga/2002/15/section/79/" + d for d in BY_SECTION),
    DEFAULT + TUDOR_NOTICE,
    COMPANY + "112/enacted", COMPANY + "113/enacted", "ukpga/2015/26/schedule/5/paragraph/13/enacted",
    "uksi/2016/321/made", "uksi/2016/599/made",
    ECCTA + "schedule/1/enacted", ECCTA + "section/46/enacted", ECCTA + "section/47/enacted",
    ECCTA + "section/49/enacted", ECCTA + "section/219/enacted", "uksi/2024/269/made",
    "ukpga/2024/22/section/49/enacted", "ukpga/2024/22/section/51/enacted",
    "uksi/2025/130/made", "uksi/2025/131/made", "uksi/2026/57/made",
    COMPANY + "128H/2022-01-21", COMPANY + "113/" + TODAY, COMPANY + "125/" + TODAY,
    COMPANY + "128ZA/" + TODAY,
)
SERIES = {
    CHAPTER: CLAIMS, ARTICLES: ARTICLE_DATES, SCHEDULE: (VIZION, BEFORE, AFTER, TODAY),
    POST: (VIZION, ILLUSTRATION),
    FORMS: ("2022-01-21", TODAY), CA_1985: CLAIMS[:2],
    PART: (*EARLY, *EARLY_BOTH, "2017-04-30", "2020-09-01", "2020-09-09", "2022-01-21", "2025-05-12",
           *CA_DATES),
    COMPANY + "112/": ("2016-06-29", ELECTION, "2016-11-30", "2017-07-31", *EARLY_BOTH,
                       *(d for d in CA_DATES if d != ILLUSTRATION)),
    COMPANY + "127/": ("2020-09-02", CENTRAL, "2026-02-23", TODAY),
    COMPANY + "284/": (FAIRFIELD, WENTWORTH, TODAY), COMPANY + "318/": (FAIRFIELD, WENTWORTH, TODAY)
}


SEPARATE = {MONTROSE: MONTROSE_SECTIONS, GATEWAY: GATEWAY_SECTIONS}


def keys():
    return (set(OTHER) | {s + when for s, dates in SERIES.items() for when in dates}
            | {f"ukpga/2002/15/section/{n}/{d}" for d, numbers in SEPARATE.items() for n in numbers})


def load_xml(key, row, directory):
    filename = key.replace("/", "-") + ".xml.gz"
    check(row["file"] == filename and row["url"] == LEG + key + "/data.xml" and row["http"] == 200,
          "Wrong receipt " + key)
    raw = gzip.decompress((directory / filename).read_bytes())
    check(len(raw) == row["bytes"] and digest(raw) == row["sha256"], "Changed XML " + key)
    root = ET.fromstring(raw)
    dc = root.findtext(".//{http://purl.org/dc/elements/1.1/}identifier")
    check(root.tag == NS + "Legislation" and dc == "http://www.legislation.gov.uk/" + key,
          "Wrong XML identity " + key)
    return root


def interval(root, key):
    when = key.rsplit("/", 1)[-1]
    if when in {"made", "enacted"}:
        return None
    date.fromisoformat(when)
    start, end = root.get("RestrictStartDate"), root.get("RestrictEndDate", "9999-12-31")
    check(start and start < end, "No edition limits " + key)
    if key.startswith((PART, COMPANY)) and when in OUTSIDE:
        check((start, end) == OUTSIDE[when] and end <= when, "Revisit edition discrepancy " + key)
        return {"requested": when, "start": start, "end": end}
    check(start <= when < end, "Outside requested date " + key)
    return None


def require_words(tree, label, *checks):
    passage = text(element(tree, label))
    check(all(q in passage for q in checks), "Recheck " + label + " " + repr(checks))
    return passage


def comment(root, prefix, *phrases):
    rows = [text(c) for c in root.iter(NS + "Commentary") if text(c).startswith(prefix)]
    check(len(rows) == 1 and all(p in rows[0] for p in phrases), "Check commentary " + prefix)
    return rows[0]


def notice_sources(roots):
    # Several chapter requests failed. The separate section on the day
    # can still be checked against the chapter covering the same interval.
    for day, other in BY_SECTION.items():
        doc = roots[CHAPTER + other]
        separate = roots["ukpga/2002/15/section/79/" + day]
        check(doc.get("RestrictStartDate") <= day < doc.get("RestrictEndDate") and
              text(element(doc, "section-79")) == text(element(separate, "section-79")),
              "Dated invitation rule " + day)
    # Southview [7] names two different years. Check the text for each
    # possibility without treating either year as a repair of the decision.
    for k in (CHAPTER + "2021-03-09", ARTICLES + "2021-03-09"):
        doc = roots[k]
        check(doc.get("RestrictStartDate") <= "2020-09-01" < "2020-09-02" < doc.get("RestrictEndDate"),
              "Earlier Southview dates")
    require_words(roots[CHAPTER + "2019-04-09"], "section-106", "agreement relating to a lease")
    post = require_words(roots[POST + VIZION], "section-7", "properly addressing", "pre-paying",
                         "unless the contrary is proved", "ordinary course of post")
    check(text(element(roots[POST + ILLUSTRATION], "section-7")) == post, "Service by post")
    require_words(roots[CHAPTER + VIZION], "section-111-1", "in writing", "may be sent by post")
    entry = roots[TITLE + "27/2022-01-21"]
    check(entry.get("RestrictStartDate") <= "2022-02-08" < "2022-02-25" < entry.get("RestrictEndDate"),
          "Registration interval")
    require_words(entry, "section-27-1", "does not operate at law until")
    require_words(entry, "section-27-2-a", "a transfer")
    require_words(entry, "section-27-2-b-i", "more than seven years")
    for label in ("section-27-1", "section-27-2-a", "section-27-2-b-i"):
        check(text(element(entry, label)) == text(element(roots[TITLE + "27/" + ILLUSTRATION], label)),
              "Land registration " + label)
    effect = require_words(roots[TITLE + "74/2022-02-09"], "section-74", "entry made in the register",
                           "has effect from the time of the making of the application")
    # Nonet House [2] dates the claim. The interval check does not settle
    # when anybody received a notice or applied for registration.
    nonet = "2022-04-21"
    covering = (CHAPTER + "2022-02-25", TITLE + "27/2022-01-21", TITLE + "74/2022-02-09")
    for key in covering:
        doc = roots[key]
        check(doc.get("RestrictStartDate") <= nonet < doc.get("RestrictEndDate"), "Nonet House " + key)
    return {"section_79_checked_against": BY_SECTION, "post": post,
            "nonet_claim_dated": {nonet: covering},
            "land_registration": {"27": text(element(entry, "section-27")), "74": effect}}


def chapter(roots):
    current = roots[CHAPTER + TODAY]
    sections = {q: text(element(current, "section-" + q)) for q in STABLE}
    for d in CLAIMS:
        doc = roots[CHAPTER + d]
        check(all(text(element(doc, "section-" + q)) == s for q, s in sections.items()), "Dated sections " + d)
    # Both initial chapter requests failed. Compare the later responses
    # against the sections requested separately for each date.
    for when, numbers in SEPARATE.items():
        for n in numbers:
            doc = roots[f"ukpga/2002/15/section/{n}/{when}"]
            check(text(element(doc, "section-" + n)) == text(element(roots[CHAPTER + when], "section-" + n)),
                  when + " section " + n)
    for n, phrase in {"72-1": "two-thirds", "75": "superior", "77-5": "same landlord and the same tenant",
                      "76-2-a": "exceeding 21 years", "76-2-e": "100 per cent.",
                      "78-1": "nor has agreed", "79-2": "at least 14 days", "79-4": "both must be members",
                      "79-5": "one-half of the total number of flats", "81-2": "greater than one",
                      "84-1": "under section 79(6)", "107-2": "more than 14 days",
                      "81-3": "no subsequent claim notice", "81-4": "continues in force",
                      "109-1": "trustees", "109-2": "explicit direction", "109-3": "consent",
                      "112-4": "one or more other flats", "112-5": "both or all"}.items():
        check(phrase in sections[n], "Check count or notice " + n)
    for q in ("73-2", "74-5", "74-6", "78-5", "79-9", "107-1", "112-1"):
        sections[q] = text(element(current, "section-" + q))
    check("appropriate tribunal" in sections["107-1"] and "any person interested" in sections["107-1"]
          and "inspected" in sections["78-5"], "Notice or remedy")
    require_words(roots[CHAPTER + "2024-07-03"], "section-107-1", "county court")
    require_words(roots[CHAPTER + "2025-05-12"], "section-107-1", "appropriate tribunal")
    # Check the chapter recovered on retry against the section at demand
    # and the two surrounding chapters. All four intervals cover both events.
    checks = (DEFAULT + TUDOR_NOTICE, CHAPTER + TUDOR_APPLICATION,
              CHAPTER + "2025-05-12", CHAPTER + ILLUSTRATION)
    for key in checks:
        root = roots[key]
        check(root.get("RestrictStartDate") <= TUDOR_NOTICE < TUDOR_APPLICATION < root.get("RestrictEndDate")
              and text(element(root, "section-107")) == text(element(current, "section-107")),
              "Coverage for Tudor Court " + key)
    require_words(roots["ukpga/2024/22/section/51/enacted"], "section-51-2", "county court", "appropriate tribunal")
    require_words(roots["uksi/2025/131/made"], "regulation-2", "3rd March 2025", "section 49", "section 51")
    require_words(roots["ukpga/2024/22/section/49/enacted"], "section-49", "25 per cent", "50%")
    label = "schedule-6-paragraph-1-1"
    old = require_words(roots[SCHEDULE + BEFORE], label, "exceeds 25 per cent.")
    new = require_words(roots[SCHEDULE + AFTER], label, "exceeds 50%")
    check(old == text(element(roots[SCHEDULE + VIZION], label)) and
          old.replace("25 per cent.", "50%") == new == text(element(roots[SCHEDULE + TODAY], label)),
          "Check non-residential limit")
    return {"dates": CLAIMS, "matched": STABLE, "separate_sections": SEPARATE,
            "current": sections, "floor_area": {VIZION: old, BEFORE: old, AFTER: new},
            "notice_sources": notice_sources(roots),
            "default": {"dates": [TUDOR_NOTICE, TUDOR_APPLICATION], "covered_by": checks}}


def earlier_articles(roots):
    doc = roots[FIRST_ARTICLES + "made"]
    require_words(doc, "regulation-1", "30th September 2003", "England")
    require_words(doc, "regulation-2", "Part 2", "whether or not they are adopted")
    limit = require_words(roots[ARTICLES + TODAY], "regulation-3", "revoked", "before 9th November 2009",
                          "ending on 30th September 2010")
    prefix = "schedule-part-2-crossheading-articles-of-association-of-name-rtm-company-limited_"
    clauses = {}
    for n, words in {4: ("subscribers",), 5: ("jointly with others",), 6: ("once admitted",),
                     7: ("application for membership",), 8: ("all others", "order", "register of members"),
                     9: ("satisfied", "register"), 10: ("subscribers", "cease"),
                     13: ("28 days", "56 days", "some other flat"),
                     37: ("show of hands", "on a poll"), 38: ("one vote", "each flat"),
                     40: ("vote of the senior", "order"), 41: ("register", "entitlements", "on a poll")}.items():
        label = (prefix if n < 10 else "schedule-") + "paragraph-" + str(n)
        clauses[str(n)] = require_words(doc, label, *words)
    modern = text(element(roots[ARTICLES + TODAY], "schedule-paragraph-26-4"))
    check(clauses["6"][2:].casefold() == modern[2:].casefold(), "Joint membership in 2003 and 2009 articles")
    return {"as_made": clauses, "replacement": limit}


def articles(roots):
    def clause(d, n):
        return text(element(roots[ARTICLES + d], "schedule-paragraph-" + n))

    require_words(roots["uksi/2016/599/made"], "regulation-1", "30th June 2016")
    added = require_words(roots["uksi/2016/599/made"], "schedule-3-paragraph-8",
                          "article 26(5)", "article 33(4)")
    insert = re.findall("insert “([^”]*)”", added)
    check(len(insert) == 2 and insert[0] == insert[1] and "section 128B" in insert[0],
          "Central register references")
    stable = ("26", "27", "29-2", "33-1", "33-2", "33-3-c", "33-4")
    articles = {n: clause(TODAY, n) for n in stable}
    for d in ARTICLE_DATES:
        require_words(roots[ARTICLES + d], "regulation-2", "whether or not they are adopted")
        for k, v in articles.items():
            expected = v if d >= ELECTION else v.replace(" " + insert[0], "")
            check(clause(d, k) == expected, "Changed model clause " + k + " " + d)
        changed = d >= AFTER
        check(("“ lease ” means a long lease" in clause(d, "1-1")) == changed
              and ("one third" in clause(d, "33-3")) == changed
              and ("freeholder" in clause(d, "33-3-f")) == changed, "Check voting change " + d)
    require_words(roots["uksi/2025/130/made"], "regulation-1-1", "3rd March 2025")
    require_words(roots["uksi/2025/130/made"], "regulation-2", "long lease", "freeholder", "one third")
    require_words(roots[ARTICLES + TODAY], "schedule-paragraph-26-4", "once admitted", "in respect of that flat")
    require_words(roots[ARTICLES + TODAY], "schedule-paragraph-27-4", "28 days", "56 days", "some other flat")
    require_words(roots[ARTICLES + TODAY], "schedule-paragraph-29-2", "20 per cent", "two members")
    check("section 128B" in articles["26"] and "section 128B" in articles["33-4"],
          "Check earlier election references")
    return {"dates": ARTICLE_DATES, "current": articles, "previous": earlier_articles(roots),
            "inserted_in_26_5_and_33_4": {ELECTION: insert[0]},
            "changes": {d: {n: clause(d, n) for n in ("1-1", "33-3")} for d in (BEFORE, AFTER)}}


def admissions(roots, current, former, outside):
    """An edition's text and the law on the target date are separate observations."""
    section = COMPANY + "112/"
    table = {}
    for when in sorted(set(SERIES[PART]) | set(SERIES[section])):
        keys = [prefix + when for prefix in (PART, section) if when in SERIES[prefix]]
        readings = []
        for key in keys:
            doc = roots[key]
            if when < ELECTION or (key in outside and outside[key]["end"] == ELECTION):
                nodes = element(doc, "section-112").findall(f"./{NS}P1para/{NS}P2")
                check([text(e.find(NS + "Pnumber")) for e in nodes] == ["1", "2"], "Before election " + when)
                rows = {str(i): text(e) for i, e in enumerate(nodes, 1)}
            else:
                rows = membership(doc)
            check(all(rows[i] == current[i] for i in ("1", "2")), "Check admission " + when)
            readings.append(rows)
        check(all(t == readings[0] for t in readings) and len({k in outside for k in keys}) == 1,
              "Section or part " + when)
        if when in SERIES[COMPANY + "127/"]:
            check(text(element(roots[PART + when], "section-127")) ==
                  text(element(roots[COMPANY + "127/" + when], "section-127")), "Evidence of membership " + when)
        wording = readings[0].get("3")
        actual = outside[keys[0]]["start"] if keys[0] in outside else when
        check(wording == (None if actual < ELECTION else former if actual < CENTRAL else current["3"]),
              "Election wording " + when)
        table[when] = {"election_words_present": wording == former, "outside_interval": keys[0] in outside,
                       "election_available_by_law": ELECTION <= when < CENTRAL}
    return table


def company(roots, outside):
    anchor = roots[PART + TODAY]
    current = membership(anchor)
    former = membership(roots[PART + "2022-01-21"])["3"]
    check("under section 128E" in former and "registered by the registrar" in former
          and current["3"].replace(" ", "").strip(".") == "3"
          and "on its registration become members" in current["1"]
          and "agrees to become a member" in current["2"] and "name is entered" in current["2"],
          "Membership limbs")
    table = admissions(roots, current, former, outside)
    # The copies requested around the Southview notices predate the request.
    # Compare their section 127 with the words on either side for diagnosis.
    # None of the three is a valid point-in-time source for September 2020.
    early_register = text(element(roots[PART + WENTWORTH], "section-127"))
    check("prima facie" in early_register and "128H" in early_register
          and text(element(roots[PART + "2022-01-21"], "section-127")) == early_register
          and all(k in outside and text(element(roots[k], "section-127")) == early_register for k in (
              PART + "2020-09-01", COMPANY + "127/2020-09-02", PART + "2020-09-09")),
          "Check the September 2020 register evidence")
    # Read the commencement instrument and prospective markings independently.
    require_words(roots["uksi/2016/321/made"], "regulation-6", "30th June 2016", "section 94", "Schedule 5")
    insertion = require_words(roots["ukpga/2015/26/schedule/5/paragraph/13/enacted"],
                              "schedule-5-paragraph-13", "section 112", "128B")
    check(insertion.replace("’", "'").endswith(former), "Compare 2015 insertion with 2022 wording")
    require_words(roots[ECCTA + "section/219/enacted"], "section-219-2-b", "power to make regulations")
    require_words(roots[ECCTA + "section/49/enacted"], "section-49-2", "Chapter 2A of Part 8")
    require_words(roots[ECCTA + "schedule/1/enacted"], "schedule-1-paragraph-2", "section 112", "omit subsection (3)")
    require_words(roots[ECCTA + "schedule/1/enacted"], "schedule-1-paragraph-3", "Section 127", "128H")
    require_words(roots["uksi/2026/57/made"], "regulation-2", "Section 49", "Schedule 1", "26th January 2026")
    require_words(roots[ECCTA + "section/46/enacted"], "section-46-2", "113A")
    require_words(roots[ECCTA + "section/47/enacted"], "section-47", "rectification")
    require_words(roots["uksi/2024/269/made"], "regulation-2", "4th March 2024", "section 47")
    notes = [
        comment(anchor, "S. 112(3) omitted", "26.1.2026", "2026/57"),
        comment(anchor, "S. 112(4) inserted", "power to make regulations", "otherwise prosp."),
        comment(anchor, "S. 113(2) (2A) substituted", "otherwise prosp."),
        comment(anchor, "Word in s. 113(5) inserted", "otherwise prosp."),
        comment(anchor, "Words in s. 113(6) omitted", "otherwise prosp."),
        comment(anchor, "S. 125(1) substituted", "4.3.2024"),
        comment(anchor, "S. 127(2)-(4) inserted", "26.1.2026"),
    ]
    # A text flattening of the two printed (2)s would mix effective and
    # prospective versions. Match each to the publisher's change markup.
    old = element(anchor, "section-113-2")
    new = element(anchor, "section-113-2n1")
    check(old.find(f".//{NS}Repeal[@RetainText='true']") is not None
          and new.find(".//" + NS + "Addition") is not None
          and "names and addresses" in text(old) and "113A" in text(new), "Printed (2) and replacement")
    now = {n: text(element(anchor, "section-" + n)) for n in
           ("113-1", "113-2", "113-5", "113-6", "125-1n1", "125-2", "126", "127", "128ZA")}
    # Exclude the prospective insertion in (5) and retain the corresponding
    # text in (6). The original and earlier dated sections give independent
    # checks on the resulting passages.
    added = list(element(anchor, "section-113-5").iter(NS + "Addition"))
    retained = list(element(anchor, "section-113-6").iter(NS + "Repeal"))
    check([text(a) for a in added] == ["service"] and len(retained) == 1
          and retained[0].get("RetainText") == "true" and "names and addresses" in text(retained[0]),
          "Changes to particulars")
    now["113-5"] = now["113-5"].replace("single service address", "single address")
    now["113-6"] = now["113-6"].replace("register ,", "register,")
    for n, passage in {"112-1": current["1"], "112-2": current["2"], **now}.items():
        if n.startswith(("112-", "113-")):
            enacted = text(element(roots[COMPANY + n[:3] + "/enacted"], "section-" + n))
            check(passage == enacted.replace("’", "'"), "Compare with enactment " + n)
            for d in (*EARLY, WENTWORTH):
                if n.startswith("112-") or PART + d in outside:
                    continue
                check(passage == text(element(roots[PART + d], "section-" + n)), "Earlier register " + d)
    check("joint holders of shares or stock" in now["113-5"] and "class of members" in now["113-6"]
          and "No notice of any trust" in now["126"], "Register entries and trusts")
    for n in ("113", "125", "128ZA"):
        check(text(element(anchor, "section-" + n)) ==
              text(element(roots[COMPANY + n + "/" + TODAY], "section-" + n)), "Part and section " + n)
    check("may apply to the court for rectification" in now["125-1n1"] and "refuse" in now["125-2"]
          and "prima facie" in now["127"] and "128B(5)(b)" in now["127"] and "128B(6)" in now["127"]
          and "128E(3)" in now["128ZA"] and "1081(1A)" in now["128ZA"], "Register and elections")
    require_words(roots[COMPANY + "128H/2022-01-21"], "section-128H", "prima facie")
    require_words(roots["ukpga/2002/15/schedule/3/paragraph/15/" + TODAY], "schedule-3-paragraph-15",
                  "commonhold association", "section 112(2)")
    for when in SERIES[CA_1985]:
        check(text(element(roots[CA_1985 + when], "section-22-2")) == current["2"],
              "Earlier and modern company membership " + when)
    meetings = {}
    for n in ("284", "318"):
        prefix = COMPANY + n + "/"
        passages = {d: text(element(roots[prefix + d], "section-" + n)) for d in SERIES[prefix]}
        check(len(set(passages.values())) == 1 and prefix + TODAY not in outside, "Meeting provisions " + n)
        meetings[n] = passages[TODAY]
    require_words(roots[COMPANY + "284/" + TODAY], "section-284-4", "subject to", "articles")
    require_words(roots[COMPANY + "318/" + TODAY], "section-318-1", "only one member", "one qualifying person")
    require_words(roots[COMPANY + "318/" + TODAY], "section-318-2", "any other case", "subject to")
    return {"subscribers": current["1"], "ordinary": current["2"], "former_election": former,
            "company_register": now, "meetings": meetings, "changes": notes, "comparisons": table}


def forms(roots):
    directory = HERE / "forms"
    records = load(directory / "manifest.json")
    expected = {f"r{i:05d}" for i in range(1, 8)}
    check(records.keys() == expected | {"application"} == {f.stem for f in directory.glob("*.gif")},
          "Application, invitation and claim images")

    def image(tree, name, ref):
        row = records[name]
        url = element(tree, ref)[0].get("URI").replace("http:", "https:")
        raw = (directory / (name + ".gif")).read_bytes()
        check(url == row["url"] and row["http"] == 200 and raw.startswith(b"GIF")
              and len(raw) == row["bytes"] and digest(raw) == row["sha256"], "Check form image " + name)

    earlier = roots[FIRST_ARTICLES + "made"]
    old = element(earlier, "schedule-part-2-crossheading-articles-of-association-of-name-rtm-company-limited_paragraph-7")
    check([v.get("ResourceRef") for v in old.iter() if v.get("ResourceRef")] == ["r00000"], "Model application")
    image(earlier, "application", "r00000")
    for when in ARTICLE_DATES:
        # The application is a sibling of paragraph (1) in this XML.
        require_words(roots[ARTICLES + when], "schedule-paragraph-26", "address of flat",
                      "wish to become a member", "any other form")
    for when in SERIES[FORMS]:
        doc = roots[FORMS + when]
        require_words(doc, "regulation-8", "Schedule 1", "Schedule 2")
        refs = {k: [v.get("ResourceRef") for v in element(doc, "schedule-" + k).iter() if v.get("ResourceRef")]
                for k in ("1", "2")}
        check(refs == {"1": sorted(expected)[:4], "2": sorted(expected)[4:]}, "Invitation and claim resources")
        for name in expected:
            image(doc, name, name)
        comment(doc, "Sch. 2 Note 1:", "words", "omitted", "1.7.2013")
    return {"dates": SERIES[FORMS], "links": refs, "images": records}


def audit():
    directory = HERE / "evidence"
    manifest = load(directory / "manifest.json")
    check(keys() == manifest.keys() and {r["file"] for r in manifest.values()} ==
          {p.name for p in directory.glob("*.gz")}, "Edition coverage")
    roots = {k: load_xml(k, r, directory) for k, r in manifest.items()}
    outside = {k: problem for k, root in roots.items() if (problem := interval(root, k))}
    check(all(k.startswith((COMPANY, PART)) for k in outside), "Rejected text outside diagnostic series")
    extra = load(directory / "rechecks.json")
    for k, row in extra.items():
        first = manifest[k]
        check(row["observed"] > first["observed"] and dict(row, observed=first["observed"]) == first,
              "Repeat observation " + k)
    check(len(extra) == 5, "Repeat coverage")
    failed = load(directory / "attempts.json")
    expected = {CA_1985 + CLAIMS[0]: [0], **{CHAPTER + when: [500] for when in SEPARATE},
                CHAPTER + "2019-04-10": [500], CHAPTER + "2020-09-01": [504], CHAPTER + "2020-09-02": [500],
                PART + "2020-09-02": [504], ARTICLES + "2020-09-01": [504],
                CHAPTER + "2021-04-19": [0, 502], CHAPTER + "2024-05-10": [0, 500],
                POST + VIZION: [502], TITLE + "27/2022-02-09": [504],
                COMPANY + "318/" + WENTWORTH: [500], COMPANY + "284/" + FAIRFIELD: [502],
                CHAPTER + TUDOR_NOTICE: [504, 504], CHAPTER + TUDOR_APPLICATION: [0],
                DEFAULT + TUDOR_APPLICATION: [502, 500], **{FIRST_ARTICLES + when: [404] for when in CLAIMS[:2]}}
    check(len(failed) == sum(map(len, expected.values())), "Missing initial requests")
    for k, codes in expected.items():
        rows = [r for r in failed if r["url"] == LEG + k + "/data.xml"]
        check([r["http"] for r in rows] == codes and all(
            r["failure"] == (f"HTTP {r['http']}" if r["http"] else "curl exited 28")
            and (k not in manifest or r["observed"] < manifest[k]["observed"]) for r in rows),
              "Original requests " + k)
    return {"checked": TODAY, "xml": len(roots), "outside": outside, "chapter": chapter(roots),
            "articles": articles(roots), "company": company(roots, outside), "forms": forms(roots),
            "failed_requests": failed}


def documents(assets, copies=None, pages=False):
    records = load(HERE / "documents.json")
    readings = load(HERE / "readings.json")
    earlier = load(HERE.parent / "holdings" / "documents.json")
    check(records.keys() == readings.keys() and len({d["url"] for d in records.values()}) == len(records),
          "Documents and readings")
    for k, doc in records.items():
        starts = doc["starts"]
        indices = list(starts.values())
        date.fromisoformat(doc["date"])
        check(doc["http"] == 200 and doc["url"].startswith("https://")
              and re.fullmatch(r"[0-9a-f]{64}", doc["sha256"]) and doc["bytes"] > 0
              and indices == sorted(indices) and 1 <= min(indices) <= max(indices) <= doc["pages"]
              and readings[k].keys() == {"use", "finding", "limit"} and all(readings[k].values()),
              "Check source " + k)
        check(re.fullmatch(r"(?:papers/p[0-9]{3}-[0-9]+|primary/[a-z0-9-]+)", doc["copy"]), "Copy name " + k)
        if "same_as" in doc:
            check(all(doc[a] == earlier[doc["same_as"]][a] for a in ("url", "bytes", "sha256", "pages")),
                  "Earlier copy " + k)
        if doc["copy"].startswith("papers/"):
            a = assets[doc["copy"].split("/")[1]]
            check(all(doc[n] == a[n] for n in ("url", "bytes", "sha256", "observed")) and doc["pages"] == a["sheets"],
                  "Screened document " + k)
        if copies:
            path = copies / doc["copy"]
            raw = path.read_bytes()
            check(raw.startswith(b"%PDF-") and digest(raw) == doc["sha256"] and len(raw) == doc["bytes"],
                  "Original PDF " + k)
            if pages:
                check_pages(k, path, doc)
    return {k: dict(d, **readings[k]) for k, d in records.items()}


def check_pages(key, path, doc):
    import pypdf
    with pypdf.PdfReader(path) as reader:
        check(len(reader.pages) == doc["pages"], "Page count " + key)
        by_number = {n: reader.pages[n-1].extract_text() for n in set(doc["starts"].values())}
        if key == "novel":
            # The order and the evidence on service use different dates.
            # The acknowledgement on 4 December is distinct again.
            text = {i: " ".join(t.split()) for i, t in by_number.items()}
            order = " ".join(reader.pages[0].extract_text().split())
            check("relevant date (18 November 2024)" in order and
                  "By email dated 4 December 2024" in text[8] and "on about 19-20 November" in text[9]
                  and "“given” on 24 October 2024" in text[27], "Dates in Novel House")
        for para, n in doc["starts"].items():
            if key in ("form2003", "form2009"):
                number, sub, numeral = para.partition("(")
                if sub:
                    phrase = {"26(4)": "A person who, together", "26(5)": "Applications for membership",
                              "33(4)": "In the case of any persons"}[para]
                    check("(" + numeral + " " + phrase in " ".join(by_number[n].split()), "Article " + para)
                else:
                    check(re.search(r"^\s*" + number + r"\.", by_number[n], re.M), f"Article {key} {para}")
                if para == ("7" if key == "form2003" else "26"):
                    wording = " ".join(by_number[n].replace("ﬂ", "fl").split())
                    check("qualifying tenant of [address of flat] and wish to become a member of" in wording,
                          "Capacity in application " + key)
            elif key == "forms":
                prompt = {"invitation": "NOTICE OF INVITATION TO PARTICIPATE",
                          "members": "The names of the members", "claim": "The full names of each person",
                          "leases": "PARTICULARS OF LEASES"}[para]
                check(prompt in " ".join(by_number[n].split()), "Form wording " + para)
            elif key == "leasehold8":
                page = "".join(by_number[n].split())
                prompt = ("noticeissuedmorethan14daysearlier." if para == "application" else
                          "acopyofthenoticewhichhasnotbeencompliedwith")
                check("Section107" in page and prompt in page, "Default application " + para)
            else:
                if key == "maltings":
                    pattern = r"^\s*\(" + re.escape(para) + r"\)\s+"
                else:
                    pattern = r"^\s*" + re.escape(para) + (r"\s+" if "." in para else r"\.\s*")
                check(re.search(pattern, by_number[n], re.M), f"Paragraph start {key} {para}")
