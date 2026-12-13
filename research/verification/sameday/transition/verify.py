"""Check the historical sources for the two dates. No legal conclusion is inferred."""
from argparse import ArgumentParser
from contextlib import closing
from datetime import date
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
INTERVAL = HERE.parent / "interval"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
CONSTRUCTION = {
    "at-large.xml": ["section-49-2", "section-49-2-a", "section-49-3A"],
    "chapter.xml": ["section-242", "section-260", "section-261", "section-263", "section-264"],
    "custody.xml": ["section-13-1", "section-13-2"],
    "deportation.xml": ["schedule-3-paragraph-2-4"],
    "entry.xml": ["section-11-1"],
    "immigration.xml": ["schedule-2-paragraph-18-4"],
}
TEXTS = {
    "regulation-2": ("dayappointed", "schedule1is28thjune2022"),
    "schedule-1-paragraph-24": ("section47", "andschedule8"),
    "schedule-2-paragraph-9": ("donotapplyinrespectoftheremovalofaprisonerfromtheunitedkingdomundersection260",
                                "beforetheappointedday"),
    "section-47-11": ("schedule19bsetoutinschedule8",),
    "section-261-1": ("afterbeingremovedfromprisonundersection260", "hasbeenremovedfromtheunitedkingdom"),
    "section-261-2": ("fromthetimeofhisentryintotheunitedkingdom", "whicheveristheearlier",
                       "beginningwiththattimeandequalinlengthtotheoutstandingcustodialperiod"),
    "section-261-3": ("ifatlarge", "section49oftheprisonact1952"),
    "section-260-4A": ("notspentanypartoftheday", "unlessthesecretaryofstateotherwisedirects",
                        "forthepurposesofanyprovisionofthischapter"),
    "section-261-a": ("removedfromprisonundersection260onoraftertheday",),
    "section-261-b": ("removedfromtheunitedkingdomfollowingthatremovalfromprison",),
    "section-261-c": ("returnstotheunitedkingdom",),
    "section-11-1": ("forpurposesofthisact",),
    "schedule-2-paragraph-18-4": ("inlegalcustody",),
}
PRINT = {
    "authority": (92, ["84transitionalandconsequentialprovision", "transitional,transitoryorsavingprovision"]),
    "saving_note": (6, ["paragraph9ofschedule2", "donotapplytoprisonerswhowereremovedundersection260",
                         "savesthepreviousversionofsection261"]),
    "act_notes": (62, ["482subsection4", "483subsection5", "484subsection6", "485subsection7",
                       "487subsection9", "489subsection11insertsschedule6asnewschedule19btothe2003act"]),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(ok, why):
    if not ok:
        raise ValueError(why)


def normal(s):
    return "".join(s.lower().split())


def words(element):
    return normal("".join(element.itertext()))


def verify_source(folder, item):
    raw = (folder / item["file"]).read_bytes()
    body = gzip.decompress(raw)
    require(item["http"] == 200 and sha256(body).hexdigest() == item["sha256"], "Capture " + item["url"])
    return body


def anchors(doc, identifiers):
    for identifier in identifiers:
        hits = doc.findall('.//*[@id="' + identifier + '"]')
        require(len(hits) == 1, "Anchor " + identifier)
        for fragment in TEXTS.get(identifier,()):
            require(fragment in words(hits[0]), "Missing phrase at " + identifier)


def balance(doc):
    """Subsection (6) ends before the list in the file, despite introducing it."""
    parent = doc.find(".//" + LEG + "P1para/" + LEG + "P2[@id='section-261-6']/..")
    require(parent is not None, "Parent of the definition list")
    pos = [e.get("id") for e in parent].index("section-261-6")
    require(pos+1 < len(parent) and parent[pos+1].tag == LEG+"UnorderedList", "Adjacent definitions")
    require(words(parent[pos]) == "6inthissection—", "Content of the introduction")
    text = words(parent[pos+1])
    require("outstandingcustodialperiod" in text and "beginningwiththedateofhisremovalfromtheunitedkingdom" in text
            and "endingwiththedateonwhichhewould,butforhisremoval,haveserved" in text, "Statutory start and end")


def page(body, name):
    from pypdf import PdfReader
    from pypdfium2 import PdfDocument
    number, phrases = PRINT[name]
    first = normal(PdfReader(BytesIO(body)).pages[number-1].extract_text())
    with PdfDocument(body) as book, closing(book[number-1]) as p, closing(p.get_textpage()) as text:
        require(normal(text.get_text_bounded()) == first, "Two PDF readings at " + name)
    require(all(q in first for q in phrases), "Print reading " + name)


def dates(report):
    facts = report["facts"]
    p,u,c = (date.fromisoformat(facts[k]) for k in ("removed_from_prison", "removed_from_uk", "commencement"))
    require(c == date(2022,6,28) and p < c == u and (u-p).days == 1, "Illustrated interval")
    for name, earlier in [("prison_handover",p),("uk_departure",u)]:
        case = report["readings"][name]
        require(case["saving_applies"] is (earlier < c) and case["new_s261_date_met"] is (c <= p),
                "Comparison " + name)
        require(set(case["sources"]) <= set(report["sources"]), "Unknown cited source")


def interpretation(full, part, n):
    marker = f"section-{n}"
    anchors(part,[marker])
    query = f'.//*[@id="{marker}"]'
    a,b = full.find(query),part.find(query)
    require(a is not None and words(a)==words(b), "Interpretation Act section " + str(n))


def check(pdf=False):
    report = read(HERE/"sources.json")
    dates(report)
    manifests = {k:HERE/v for k,v in report["capture_manifests"].items()}
    manifests["arithmetic"] = INTERVAL/"construction/evidence/manifest.json"
    books = {k:read(p) for k,p in manifests.items()}
    require(set(books["arithmetic"]) == set(CONSTRUCTION), "Construction inventory")
    records = {row["url"]:row for row in read(INTERVAL/"guidance/receipts.json").values()}
    rows = dict(report["sources"])
    for name, entries in CONSTRUCTION.items():
        rows[name] = {"capture":["arithmetic",name],"anchors":entries}
    n = count = 0
    verified = set()
    for name, item in rows.items():
        if "capture" not in item:
            if "sha256" in item:
                require(records[item["url"]]["sha256"] == item["sha256"], "Guidance edition " + name)
                verified.add(name)
            continue
        book,key = item["capture"]
        body = verify_source(manifests[book].parent, books[book][key])
        count += 1
        if key.endswith(".pdf"):
            require(body.startswith(b"%PDF-"), "PDF signature")
            if pdf:
                page(body,name)
            continue
        root = ET.fromstring(body)
        anchors(root,item["anchors"])
        n += len(item["anchors"])
        if name in ("return_before","chapter.xml"):
            balance(root)
        if name == "continuity":
            for key,section in (("rights.xml",16),("continuity.xml",17)):
                narrow = verify_source(manifests[book].parent, books[book][key])
                interpretation(root,ET.fromstring(narrow),section)
                count += 1
            # Count the 65 and 13 locators in the two reading registers separately
            # from these section-level text comparisons.
    require(count == 28 and n == 78, "Number of sources and locators")
    require(verified == {"guidance_2022","guidance_2026"}, "Issue dates")
    return count,n


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--pdf",action="store_true")
    args = parser.parse_args()
    total,n = check(args.pdf)
    print(f"{total} legislative captures, {n} XML anchors, two guidance receipts",
          "and three print comparisons" if args.pdf else "(PDF re-reading omitted)")
