"""Test which of two versions a reference to regulation 23 could identify in Rice."""

from datetime import datetime
import gzip
from hashlib import sha256
import re
from xml.etree import ElementTree as ET

from collate import HERE, load, require

DIRECTORY = HERE / "vat"
BASE = "https://www.legislation.gov.uk/uksi/"
NUMBER = re.compile(r"([0-9]{4})/([0-9]+)")
# Read from the printed sheets. The early instruments are image-only PDFs.
SCANS = {
    "1985/1650": {"sheets": [1, 2, 3, 4], "targets": "4–7, 11, 42–43, 53, 55, 65–66 and Form 5"},
    "1986/71": {"sheets": [1], "targets": "58, 65 and 66"},
    "1986/305": {"sheets": [1], "targets": "65"},
}
MISSING = {"1991/2312", "1992/1617", "1992/2868"}
DIGESTS = {
    "manifest": "26461851de84217e19b29de86a5ba0290dd1c52ebbed46e8656e8909fa4ed146",
    "attempts": "ca775c3d571615c5a9f0cae3273df31be6b746bc4c08a872e644cf950bb98455",
}


def source(name):
    path = DIRECTORY / (name + ".json")
    require(sha256(path.read_bytes()).hexdigest() == DIGESTS[name], "Changed VAT " + name)
    return load(path)


def words(node):
    return " ".join(" ".join(node.itertext()).split())


def regulation(root, n):
    nodes = root.findall(f'.//{{*}}P1[@id="regulation-{n}"]')
    require(len(nodes) == 1, "VAT regulation " + str(n))
    return nodes[0]


def capture(receipts):
    roots = {}
    for key, row in receipts.items():
        seen = datetime.fromisoformat(row["observed"])
        require(row["url"].startswith(BASE) and row["http"] == 200 and seen.tzinfo
                and seen.date().isoformat() == "2026-12-20", "VAT receipt " + key)
        if "copy" in row:
            require(key in SCANS or key == "printed", "VAT print " + key)
            continue
        body = gzip.decompress((DIRECTORY / row["file"]).read_bytes())
        require(len(body) == row["bytes"] and sha256(body).hexdigest() == row["sha256"], "VAT bytes " + key)
        root = roots[key] = ET.fromstring(body)
        if row["file"].endswith(".xml.gz"):
            identifier = root.findtext(".//{http://purl.org/dc/elements/1.1/}identifier")
            require(identifier == row["url"].replace("https:", "http:").removesuffix("/data.xml"),
                    "VAT identifier " + key)
        elif NUMBER.fullmatch(key):
            require(key.replace("/", "No.") in words(root).replace(" ", ""), "VAT instrument " + key)
    return roots


def named_amendments(feed):
    rows = feed.findall("{*}entry")
    require(len(rows) == int(feed.findtext("{*}totalResults")) == 65 and feed.findtext("{*}startIndex") == "1",
            "VAT title search coverage")
    titles = {}
    for entry in rows:
        key = entry.findtext("{*}id").removeprefix("http://www.legislation.gov.uk/id/uksi/")
        require(NUMBER.fullmatch(key) and key not in titles, "VAT title entry")
        titles[key] = entry.findtext("{*}title")
    require(titles["1985/886"] == "The Value Added Tax (General) Regulations 1985", "1985 instrument")
    ordered = sorted(titles, key=lambda k: tuple(map(int, k.split("/"))))
    later = {k: titles[k] for k in ordered[ordered.index("1985/886") + 1:]}
    require(len(later) == 31 and all("(Amendment)" in t for t in later.values()), "Named amendments")
    return later


def table(root):
    return [[words(c) for c in r.findall("{*}td")] for r in root.findall(".//{*}tr") if r.find("{*}td") is not None]


def concordance(root, titles):
    rows = table(root.find('.//{*}Schedule[@id="schedule-2"]'))
    revoked = {n.removeprefix("SI "): title for n, title in rows}
    require(len(revoked) == len(rows) == 62 and titles.keys() - revoked.keys() == MISSING
            and {n for n, t in revoked.items() if "(General)" in t} == {"1985/886"} | (titles.keys() - MISSING),
            "Revocations and title search")
    # This table abbreviates 'VATGR' as 'VAT GR' in the block starting at
    # row 81. Blank cells continue the last named set of Regulations.
    appendix = root.find(".//{*}Appendix")
    require("This table is not part of the Regulations" in words(appendix) and
            ["VATGR", "=The Value Added Tax (General) Regulations 1985", "( S.I. 1985/886 )"] in table(appendix),
            "Source key in table of derivations")
    source = None
    links = []
    for new, legislation, old in table(appendix.findall(".//{*}Tabular")[-1]):
        if legislation:
            source = legislation.replace(" ", "")
        if new == "90":
            links.append([source, old])
    require(links == [["VATGR", "23"]], "Derivation of regulation 90")
    return revoked


def changes(roots, titles, revoked):
    records, matches = [], {}
    for key, title in titles.items():
        row = {"instrument": key, "title": title, "in_revocations": key in revoked}
        records.append(row)
        if key in SCANS:
            row["print_reading"] = SCANS[key]
            continue
        root = roots[key]
        body = root.find(".//{*}Body")
        if body is None:
            # Three as-made XHTML files. Include the text of the schedules,
            # notes and footnotes in this supplementary check.
            require(not re.search(r"\b23\b", words(root)), "Check VAT XHTML " + key)
            divisions = root.findall('.//{*}span[@class="LegP1No"]')
        else:
            divisions = [e for e in body.iter() if re.fullmatch(r"regulation-\d+", e.get("id", ""))]
            for provision in divisions:
                count = len(re.findall(r"\b23\b", words(provision)))
                if count:
                    matches[key, provision.get("id")] = count
            for part in root.findall(".//{*}Schedules"):
                require(not re.search(r"\b23\b", words(part)), "Check VAT schedules " + key)
        places = [e.get("id") for e in divisions]
        require(places and places == [f"regulation-{i+1}" for i in range(len(places))], "VAT numbering " + key)
        row["regulations"] = len(places)
    require(matches == {("1989/1132", "regulation-5"): 2, ("1992/3102", "regulation-23"): 1,
                        ("1992/3102", "regulation-28"): 1}, "Recheck references to 23")
    require("forms numbered 1, 4 and 5" in words(roots["1991/2312"])
            and "In regulation 46" in words(regulation(roots["1992/1617"], 3))
            and "In regulation 47(1)" in words(regulation(roots["1992/1617"], 4))
            and "In regulation 65(1)" in words(roots["1992/2868"]), "Omitted instruments")
    return records


def wording(roots):
    change = roots["1989/1132"]
    require("1st August 1989" in words(regulation(change, 1))
            and "Value Added Tax (General) Regulations 1985" in words(regulation(change, 2)), "1989 commencement")
    source = regulation(change, 5)
    require("For regulation 23 of the principal Regulations there shall be substituted" in words(source),
            "1989 substitution")
    block = source.find(".//{*}BlockAmendment")
    require([n.text for n in block.findall(".//{*}Pnumber")] == ["23", "1", "a", "b", "2", "a", "b", "c", "3"],
            "Substituted numbering")
    main, invoice, rate = map(words, block.findall(".//{*}P2"))
    require("separately and successively supplied at the earlier" in main and "payment in respect of" in main
            and "tax invoice relating to the supplies" in main and "regulation 13" in invoice
            and "becomes due or is received" in invoice and "after the change" in rate, "1989 provisions")
    note = words(change.find(".//{*}ExplanatoryNotes"))
    require("new regulation 23 introduces no substantive change" in note, "Explanatory note")
    require("20th October 1995" in words(roots["commencement"]) and
            "Schedule 2 to these Regulations are hereby revoked" in words(roots["revocation"]) and
            "Anything begun" in words(roots["revocation"]) and
            "earlier" in words(roots["successor"]) and "VAT invoice" in words(roots["successor"]),
            "1995 consolidation and saving")
    return {"substitution": [main, invoice, rate], "explanatory_note": note,
            "successor_as_made": words(roots["successor"])}


def correction(roots):
    # The same number occurs twice in a different instrument. Check the
    # enacted words as well as the number of the provision being amended.
    new = roots["1992/3102"]
    require("regulation 37B" in words(regulation(new, 23))
            and "Articles 23 to 27" in words(regulation(new, 28)), "Other references to 23")
    clause = regulation(new, 9)
    require("1st January 1993" in words(regulation(new, 1)) and "For regulation 13" in words(clause)
            and [t.text for t in clause.findall(".//{*}P2/{*}Pnumber")] == list("1234"), "Invoice particulars")
    first = roots["1993/764"]
    attempt = regulation(first, 2)
    require("1st April 1993" in words(regulation(first, 1))
            and "after paragraph (3) of regulation 13" in words(attempt), "First addition")
    number, statement = words(attempt.find(".//{*}BlockAmendment")).split(" ", 1)
    fixed = words(roots["1993/856"])
    require(number == "4" and "correct errors in S.I. 1993/764" in fixed and
            "for the purposes of regulation 2, on 31st March 1993" in fixed and
            "for all other purposes, on 1st April 1993" in fixed and "are hereby revoked" in fixed and
            "after paragraph (4) of regulation 13" in fixed and "(5) " + statement in fixed,
            "Corrected commencement or numbering")
    return {"existing": [1, 2, 3, 4], "revoked_before_start": "1993/764", "new_paragraph": 5,
            "same_words_after_number": statement}


def study():
    receipts = source("manifest")
    roots = capture(receipts)
    titles = named_amendments(roots["title_search"])
    require(titles.keys() == {k for k in receipts if NUMBER.fullmatch(k)}, "VAT capture coverage")
    revoked = concordance(roots["schedules"], titles)
    return {"scope": "The 31 named amending instruments after SI 1985/886 in the official title search. "
                     "No inference about the actual service or payment dates in Rice.",
            "derivation": {"old": "1985/886 reg 23", "new": "1995/2518 reg 90",
                           "source": "Table of derivations, outside the Regulations"},
            "amendments": changes(roots, titles, revoked), "timing": wording(roots), "invoice": correction(roots),
            "receipts": receipts, "other_requests": source("attempts")}


def originals(directory, pages):
    for key, row in source("manifest").items():
        if "copy" not in row:
            continue
        path = directory / row["copy"]
        body = path.read_bytes()
        require(len(body) == row["bytes"] and sha256(body).hexdigest() == row["sha256"], "VAT print " + key)
        if pages:
            import pypdf
            with pypdf.PdfReader(path) as pdf:
                require(len(pdf.pages) == row["pages"], "VAT sheets " + key)
                if key == "printed":
                    text = [re.sub("[^a-z0-9]", "", p.extract_text().lower()) for p in pdf.pages]
                    require("august1989" in text[0] and "forregulation23oftheprincipal" in text[1]
                            and "regulation23introducesnosubstantivechange" in text[2], "1989 printed amendment")
