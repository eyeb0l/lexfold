"""Separate primary-source checks prompted by the added bilingual entries."""
from __future__ import annotations

import io
import json
from xml.etree import ElementTree as ET

if __package__:
    from .scan import LEG, SITE, clean, expand, require
else:
    from scan import LEG, SITE, clean, expand, require

HOUSING = "anaw/2016/1"
ENVIRONMENT = "anaw/2016/3"
FILES = {
    "english.xml": ENVIRONMENT + "/enacted/data.xml",
    "welsh.xml": ENVIRONMENT + "/enacted/welsh/data.xml",
    "printed.pdf": ENVIRONMENT + "/pdfs/anaw_20160003_mi.pdf",
    "housing-en.xml": HOUSING + "/enacted/data.xml",
    "housing-cy.xml": HOUSING + "/enacted/welsh/data.xml",
    "reg-5.xml": "wsi/2022/799/regulation/5/made/data.xml",
    "art-14.xml": "wsi/2022/906/article/14/made/data.xml",
}


def irregular(row, candidates):
    # These two near misses and one absence were reviewed in place, not automatically aligned.
    if row.first == "Minister of the Crown" and row.unit.act == ENVIRONMENT:
        require(candidates and not any("1975" in c.text for c in candidates), "Review minister entry")
        return dict(kind="absent")
    if row.first == "registered charity" and row.unit.act == HOUSING:
        marker = '“elusen gofrestredig“ (“registered charity”)'
        kind = "quotation mark"
    elif row.first == "relevant separation agreement law" and row.unit.act == "anaw/2019/4":
        require("cytundebaugwahanu" in row.second, "Recheck joining in the English XML")
        marker = '“cyfraith berthnasol y cytundebau gwahanu”'
        kind = "space"
    else:
        raise ValueError("Unreviewed Welsh mismatch for " + row.first)
    cy, = [c for c in candidates if marker in c.text and f"“{row.first}”" in c.text]
    return dict(kind=kind, unit=cy.number, status=cy.status, text=cy.text)


def load(folder):
    receipts = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    require(receipts.keys() == FILES.keys(), "Missing control or unreviewed file")
    files = {}
    for name, suffix in FILES.items():
        item = receipts[name]
        require(item["http"] == 200 and item["file"] == name + ".gz", "Control receipt " + name)
        destination = SITE + suffix
        if suffix.startswith("wsi/"):
            require(item["first"]["http"] == 301 and item["resolved"] == destination and
                    item["first"]["url"] == item["url"] == destination.replace("/wsi/", "/uksi/"),
                    "Changed Welsh instrument redirect")
        else:
            require(item["url"] == destination, "Wrong URL for " + name)
        raw = expand(folder / item["file"], item["sha256"])
        if name.endswith(".pdf"):
            require(raw.startswith(b"%PDF-"), "Wrong printed document")
            files[name] = raw
        else:
            root = ET.fromstring(raw)
            address = destination.removesuffix("/data.xml").replace("https:", "http:")
            require(root.get("DocumentURI") == address or
                    (suffix.startswith("wsi/") and root.find(f".//{LEG}P1[@DocumentURI='{address}']") is not None),
                    "Control does not identify requested text " + name)
            files[name] = root
    return files, {k: v["sha256"] for k, v in receipts.items()}


def check_printed(folder):
    """Optional independent reading of the two pages. The standard-library replay checks their hash."""
    from pypdf import PdfReader
    raw = load(folder)[0]["printed.pdf"]
    pdf = PdfReader(io.BytesIO(raw))
    for page, title in ((21, "Ministers of the Crown Act 1975"), (22, "Gweinidogion y Goron 1975")):
        text = clean(pdf.pages[page - 1].extract_text())
        require(all(s in text for s in ("Minister of the Crown", "Gweinidog y Goron", title)),
                f"Review printed page {page}")


def at(root, identifier):
    hit, = root.findall(f".//*[@id='{identifier}']")
    return hit


def words(node):
    return clean("".join(node.itertext()))


def minister(root, english):
    texts = [words(e) for e in at(root, "section-6-9").iter(LEG + "Text")]
    entries = [s for s in texts if "1975" in s]
    require(any(("public authority" if english else "awdurdod cyhoeddus") in t for t in texts),
            "Missing neighbouring definition in s 6(9)")
    if english:
        require(len(entries) == 1 and "Ministers of the Crown Act 1975" in entries[0] and
                "Gweinidog y Goron" in entries[0], "Recheck the English entry")
    else:
        require(not entries and all(x not in words(root) for x in ("1975", "Minister of the Crown",
                                                                   "Gweinidog y Goron")),
                "Check the Welsh minister entry")
    return entries


def history(enacted, dated, welsh_enacted, welsh_dated):
    def section(root):
        return [words(e) for e in at(root, "section-252").iter(LEG + "Text")]

    def road_to_trust(root, before):
        entries = section(root)
        position, = [i for i, t in enumerate(entries) if t.startswith("“housing trust”")]
        prior = entries[position - before:position]
        require(len(prior) == before and prior[0].startswith("“housing association”") and
                "Housing Associations Act 1985" in prior[0], "Recheck order of English definitions")
        return prior + [entries[position]]

    earlier = road_to_trust(enacted, 1)
    later = road_to_trust(dated, 2)
    require(earlier == [later[0], later[2]] and later[1].startswith("“housing association tenancy”")
            and "Rent Act 1977" in later[1] and later[2].count("that Act") == 2,
            "Recheck the inserted entry and its neighbours")
    cy = []
    for root in (welsh_enacted, welsh_dated):
        line, = [t for t in section(root) if "“housing trust”" in t]
        require("ymddiriedolaeth dai" in line and "Cymdeithasau Tai 1985" in line and "adran 2" in line,
                "Welsh housing trust reference changed")
        cy.append(line)
    return dict(english_enacted=earlier, english_dated=later, welsh_trust=cy)


def graph_check(data, dated):
    section = at(dated, "section-252")
    tags = [n.get("URI", n.get("Ref")) for n in section.iter()
            if n.tag in {LEG + "Citation", LEG + "CitationSubRef", LEG + "InternalLink"}]
    require(tags == ["http://www.legislation.gov.uk/id/ukpga/1977/42"], "Review s 252 links")
    graph = json.loads((data / "analysis.json").read_text(encoding="utf-8"))["graph"]
    targets = {r["target"]: r["methods"] for r in graph if r["source"] == HOUSING}
    hits = [(t, method) for t, methods in targets.items() for method, pins in methods.items()
            if HOUSING + "/section/252" in pins]
    require(hits == [("ukpga/1977/42", "Citation")] and "ukpga/1985/69" not in targets,
            "Review the published graph boundary")
    return dict(tags=tags, source_targets=sorted(targets))


def controls(here, data, en, cy):
    docs, digests = load(here / "controls")
    sequence = history(docs["housing-en.xml"], en[HOUSING], docs["housing-cy.xml"], cy[HOUSING])
    reg = words(at(docs["reg-5.xml"], "regulation-5-4"))
    order = words(at(docs["art-14.xml"], "article-14"))
    require("in the appropriate place" in reg and "housing association tenancy" in reg and
            "Rent Act 1977" in reg and "regulation 1" in order and "1 December 2022" in order,
            "Check the inserting instrument and commencement change")
    return dict(sha256=digests, housing=sequence, regulation=reg, order=order,
                graph=graph_check(data, en[HOUSING]),
                minister=dict(english_enacted=minister(docs["english.xml"], True),
                              welsh_enacted=minister(docs["welsh.xml"], False),
                              english_dated=minister(en[ENVIRONMENT], True),
                              welsh_dated=minister(cy[ENVIRONMENT], False), printed_pages=[21, 22]))
