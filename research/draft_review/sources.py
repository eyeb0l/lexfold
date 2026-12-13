"""Checks of the dated source passages behind the seven second readings."""
from __future__ import annotations

from csv import DictReader
from hashlib import sha256
import gzip
import html
import json
from pathlib import Path
import re
from urllib.parse import urldefrag
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
ROOT = RESEARCH.parent
LEGAL = "https://www.legislation.gov.uk/"
BASE = "/2025-01-01"
EVIDENCE = RESEARCH / "changes/evidence"
CLOCKS = RESEARCH / "models/clocks/evidence"
FORMAL = RESEARCH / "formal/evidence"
SENTENCE = RESEARCH / "models/convictions/evidence"
MEDWAY = "https://ico.org.uk/media2/migrated/decision-notices/2013760/fer0655721.pdf"
MANUAL = "https://www.gov.uk/hmrc-internal-manuals/self-assessment-legal-framework/salf303"
PRACTICE = "https://www.justice.gov.uk/courts/procedure-rules/civil/rules/part06/pd_part06a"
CALENDAR = "https://www.gov.uk/bank-holidays.json"

# Each locator names a file and then the CLML identifiers to read within it.
# Quotations here are checks on the retained public sector information.
CHECKS = {
    "tax": ("ukpga/1970/9/section/59A" + BASE, {
        "section-59A-1": ["immediately preceding year", "the relevant amount", "is not less than"],
        "section-59A-8-b": ["under PAYE regulations in subsequent years"],
        "section-59A-8": ["exceeds the aggregate", "PAYE regulations in respect of previous years"],
    }),
    "original": ("uksi/1996/1654/made", {
        "regulation-3": ["paragraph (c)", "the amount of £500"],
        "regulation-4": ["paragraph (d)", "the proportion of one to four"],
    }),
    "fraction_change": ("uksi/1997/2491/made", {
        "regulation-2": ["regulation 4", "for the word “four” there shall be substituted the word “five”"],
    }),
    "money_change": ("uksi/2008/838/made", {
        "regulation-1": ["year 2009-10 and subsequent years"],
        "regulation-2": ["regulation 3", "for “£500” substitute “£1,000”"],
    }),
    "review": ("uksi/2004/3391/regulation/11" + BASE, {
        "regulation-11-1": ["in relation to the applicant’s request", "if it appears to the applicant"],
        "regulation-11-2": ["in writing", "40 working days"],
        "regulation-11-3": ["on receipt of the representations and free of charge"],
        "regulation-11-4": ["as soon as possible and no later than 40 working days after the date of receipt"],
    }),
    "working": ("uksi/2004/3391/regulation/2" + BASE, {
        "regulation-2-1": ["“working day” has the same meaning as in section 10(6) of the Act"],
    }),
    "foia": ("ukpga/2000/36/section/10" + BASE, {
        "section-10-6": ["Christmas Day, Good Friday", "in any part of the United Kingdom"],
    }),
    "personal": ("uksi/1998/3132/rule/6.22" + BASE, {
        "rule-6.22-1": ["a court order", "must be served personally"],
        "rule-6.22-3": ["as if the document were a claim form in accordance with rule 6.5(3)"],
    }),
    "company": ("uksi/1998/3132/rule/6.5" + BASE, {
        "rule-6.5-3-b": ["a company or other corporation", "a person holding a senior position"],
    }),
    "deemed": ("uksi/1998/3132/rule/6.26" + BASE, {
        "rule-6.26": ["served in accordance with these Rules",
                      "Personal service If the document is served personally before 4.30p.m. on a business day",
                      "the next business day after that day"],
    }),
    "business": ("uksi/1998/3132/rule/6.2" + BASE, {
        "rule-6.2-a": ["in the part of the United Kingdom where service is to take place"],
        "rule-6.2-b": ["except Saturday, Sunday, a bank holiday, Good Friday or Christmas Day"],
    }),
    "rights": ("ukpga/2015/15/section/19" + BASE, {
        "section-19-3": ["the short-term right to reject", "right to repair or replacement", "final right to reject"],
    }),
    "receipt": ("ukpga/2015/15/section/22" + BASE, {
        "section-22-3": ["30 days beginning with the first day after"],
        "section-22-7": ["7 days after the waiting period ends", "if later", "extended by the waiting period"],
        "section-22-8": ["begins with the day the consumer requests", "ends with the day on which the consumer receives goods"],
    }),
    "attempt": ("ukpga/2015/15/section/24" + BASE, {
        "section-24-5-a": ["after one repair or one replacement", "do not conform to the contract"],
        "section-24-6": ["for the purposes of subsection (5)(a)", "or made goods available to the consumer"],
        "section-24-7": ["For the purposes of subsection (6)", "indicates that the repairs are finished"],
    }),
    "repair": ("ukpga/2015/15/section/23" + BASE, {
        "section-23-2-a": ["within a reasonable time and without significant inconvenience"],
        "section-23-6": ["without giving the trader a reasonable time"],
    }),
    "holding": ("ukpga/2019/4/schedule/2" + BASE, {
        "schedule-2-paragraph-2": ["fifteenth day of the period beginning with the day", "in writing"],
        "schedule-2-paragraph-3-c": ["before the deadline for agreement"],
        "schedule-2-paragraph-4": ["7 days beginning with", "where paragraph 3(c) applies, the deadline for agreement"],
        "schedule-2-paragraph-6": ["Paragraph 3(a) does not apply", "consent of the person by whom it was paid"],
        "schedule-2-paragraph-7": ["paragraph 6(b)", "on the date of the tenancy agreement"],
        "schedule-2-paragraph-11": ["the tenant fails to take all reasonable steps"],
    }),
    "tenancy": ("ukpga/2004/34/section/213" + BASE, {
        "section-213-3": ["30 days beginning with the date on which it is received"],
        "section-213-6-b": ["30 days beginning with the date on which the deposit is received by the landlord"],
    }),
    "consent": ("ukpga/1990/9/section/8" + BASE, {
        "section-8-2-c": ["after such notice has been given either"],
        "section-8-2-c-i": ["at least one month following the grant", "before the commencement of the works"],
        "section-8-2-c-ii": ["has stated in writing", "they do not wish to record it"],
    }),
    "order": ("uksi/2001/24/made", {
        "article-1": ["England only", "19th February 2001"],
        "article-2": ["for each of the references", "the Commission"],
    }),
    "name": ("ukpga/1990/9/section/91" + BASE, {
        "section-91-1": ["the Historic Buildings and Monuments Commission for England"],
    }),
    "entry": ("ukpga/2020/17/section/2" + BASE, {
        "section-2-1": ["convicted of an offence before 1 December 2020"],
    }),
    "ages": ("uksi/2012/1696" + BASE, {
        "article-4-2": ["table 2", "every one of those offences", "aged 18 or over"],
        "article-4-2-a": ["is the same, that amount"],
        "article-5-2": ["table 1", "condition in paragraph (3)"],
        "article-5-2-a": ["is the same, that amount"],
        "article-5-3": ["was under 18 and at least one", "aged 18 or over"],
    }),
    "prices": ("uksi/2019/985/made", {
        "article-1": ["28th June 2019"],
        "article-2": ["for “over 18” substitute “18 or over”", "for the Schedule substitute"],
    }),
    "saving": ("uksi/2020/310/made", {
        "article-1": ["14th April 2020"],
        "article-3-b": ["more than one offence, at least one of which was committed before"],
    }),
    "exception": ("uksi/2020/1081/made", {
        "regulation-2": ["does not affect the application of article 3", "Order 2020"],
    }),
    "bridge": ("ukpga/2020/17" + BASE, {
        "schedule-24-paragraph-406-b": ["article 4(1) and (2)"],
        "schedule-24-paragraph-406-c": ["article 5(1) and (2)"],
        "schedule-24-paragraph-407-2-a": ["section 80 of the Sentencing Code"],
        "schedule-24-paragraph-407-3-a": ["section 80 of the Sentencing Code"],
        "schedule-24-paragraph-447": ["on or after 1 December 2020", "paragraphs 404 to 407"],
    }),
    "duty": ("ukpga/2020/17/section/42" + BASE, {
        "section-42-3": ["if necessary to nil"],
    }),
}
GROUPS = {
    "TX-D1": ["tax", "original", "fraction_change", "money_change", "manual"],
    "DR-INF-01": ["review", "medway", "working", "foia", "holidays"],
    "CJ-D1": ["personal", "company", "direction", "deemed", "business", "holidays"],
    "DR-CON-01": ["rights", "receipt", "attempt", "repair"],
    "HOU-D1": ["holding", "tenancy"],
    "PLN-D1": ["consent", "order", "name"],
    "DR-SENT-01": ["entry", "ages", "prices", "saving", "exception", "bridge", "duty"],
}


def require(test, why):
    if not test:
        raise ValueError(why)


def one(seq, label):
    rows = list(seq)
    require(len(rows) == 1, f"Expected one {label}")
    return rows[0]


def digest(raw):
    return sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def words(el):
    return " ".join(" ".join(el.itertext()).split())


def body(path, checksum):
    raw = gzip.decompress(path.read_bytes())
    require(digest(raw) == checksum, f"Changed capture {path}")
    return raw


def receipt(name, key):
    url = LEGAL + key + "/data.xml"
    if name == "order":
        folder = RESEARCH / "housing/evidence"
        old = read(folder / "manifest.json")
        row = one((r for r in old["sources"] if r["url"] == LEGAL + key), key)
        return folder / row["snapshot"], row["sha256_xml"], old["retrieved_utc"]
    if name == "bridge":
        with (ROOT / "data/instruments.csv").open(encoding="utf-8") as fp:
            row = one((r for r in DictReader(fp) if r["source"] == url), key)
        return ROOT / "data/raw/ukpga-2020-17.xml.gz", row["sha256"], None
    folder = EVIDENCE
    locator = key
    if name in {"original", "fraction_change", "money_change"}:
        folder, locator = FORMAL, name
    elif name in {"ages", "prices", "saving", "exception", "duty"}:
        folder = SENTENCE
    elif name in {"personal", "company"}:
        folder = HERE / "evidence"
    elif name == "holding":
        folder, locator = RESEARCH / "models/place/evidence", "ukpga/2019/4" + BASE
        url = LEGAL + locator + "/data.xml"
    rec = read(folder / "manifest.json")[locator]
    require(rec["url"] == url and rec.get("http", 200) == 200, f"Wrong record for {name}")
    return folder / rec["file"], rec["sha256"], rec["observed"]


def check_xml(root, key, pins):
    expected = "http://www.legislation.gov.uk/" + key
    require(any(e.get("DocumentURI") == expected for e in root.iter()), f"Wrong edition for {key}")
    hashes = {}
    for loc, fragments in pins.items():
        node = one((e for e in root.iter() if e.get("id") == loc), loc)
        t = words(node)
        for fragment in fragments:
            require(fragment in t, f"Re-read {key} at {loc} for {fragment}")
        hashes[loc] = digest(t.encode())
    return hashes


def amount(root, table):
    tab = one((e for e in root.findall(".//{*}Tabular")
               if e.findtext("{*}Number") == f"Table {table}"), f"Table {table}")
    row = tab.find("{*}table/{*}tbody/{*}tr")
    cells = [words(c) for c in row]
    require(len(cells) == 2 and "conditional discharge" in cells[0]
            and re.fullmatch(r"£[0-9]+", cells[1]), f"Inspect conditional discharge table {table}")
    return int(cells[1][1:])


def text_html(raw):
    return " ".join(html.unescape(re.sub("<[^>]+>", " ", raw)).split())


def check_medway(notice):
    extract = notice["extract"]
    require(notice["url"] == MEDWAY and notice["page"] == 4 and notice["paragraphs"] == "24–25"
            and digest(extract.encode()) == notice["extract_sha256"], "Wrong Medway extract")
    for phrase in ("received the request for an internal review on 12 May 2016",
                   "did not specifically state that an internal review was sought",
                   "clearly expressed dissatisfaction", "until 5 August 2016",
                   "breached regulation 11(4)"):
        require(phrase in extract, f"Re-read Medway for {phrase}")


def evidence():
    receipts = {}
    for name, (key, pins) in CHECKS.items():
        filename, checksum, observation = receipt(name, key)
        root = ET.fromstring(body(filename, checksum))
        record = dict(url=LEGAL + key, file=str(filename.relative_to(ROOT)), sha256=checksum,
                      observed=observation, anchors=check_xml(root, key, pins))
        if name == "prices":
            record["tables"] = {str(n): amount(root, n) for n in (1, 2)}
        receipts[name] = record
    manual = read(FORMAL / "manifest.json")["salf"]
    require(manual["url"] == MANUAL.replace("/hmrc-", "/api/content/hmrc-"), "Manual identity")
    text = text_html(json.loads(body(FORMAL / manual["file"], manual["sha256"]))["details"]["body"])
    require("including any tax that will be deducted under PAYE in a subsequent year" in text
            and "in respect of a previous year will be excluded" in text, "Re-read SALF303")
    receipts["manual"] = {**manual, "url": MANUAL, "api": manual["url"]}
    notice = read(HERE / "evidence/medway.json")
    check_medway(notice)
    receipts["medway"] = {k: v for k, v in notice.items() if k != "extract"}
    pub = read(CLOCKS / "publications.json")
    for name, key, url in (("direction", "practice.html", PRACTICE), ("holidays", "calendar.json", CALENDAR)):
        row = pub[key]
        require(row["url"] == url, f"Changed {key} URL")
        raw = body(CLOCKS / row["file"], row["fragment_sha256"])
        if name == "direction":
            t = text_html(raw.decode())
            require("6.1 Personal service on a registered company" in t and
                    "6.2 Each of the following persons is a person holding a senior position" in t
                    and "a director, the treasurer" in t, "Re-read PD 6A")
        else:
            require(digest(raw) == row["sha256"], "Partial holiday calendar")
            calendar = json.loads(raw)
        receipts[name] = row
    return receipts, calendar


def check_citations(notes, receipts):
    require(set(notes) == set(GROUPS), "Incomplete draft coverage")
    for draft, names in GROUPS.items():
        refs = notes[draft]["sources"]
        require(len(refs) == len(names), f"Reconcile sources for {draft}")
        for item, name in zip(refs, names):
            require(set(item) == {"url", "title", "pin", "supports"} and all(item.values()),
                    f"Incomplete pinpoint for {draft}")
            url, anchor = urldefrag(item["url"])
            require(url == receipts[name]["url"] and anchor == {
                "medway": "page=4", "direction": "6.1", "bridge": "schedule-24-paragraph-406",
            }.get(name, ""), f"Wrong pinpoint URL for {draft} {name}")
