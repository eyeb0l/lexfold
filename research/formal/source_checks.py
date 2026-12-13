"""Check the source passages used for the two hand-written formal models."""
from hashlib import sha256
from html.parser import HTMLParser
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
import gzip
import json
import re

import attachments
from attachments import BASE, require, unique

# (capture, locator, label, excerpt). Deliberately small, inspectable passages.
# CLML identifiers are local anchors, not necessarily HTML fragment names.
TAX = [
    ("gate", "section-59A-1-c", "Taxes Management Act 1970, s 59A(1)(c)",
     "the amount of the excess (the relevant amount) is not less than"),
    ("gate", "section-59A-1-d", "Taxes Management Act 1970, s 59A(1)(d)",
     "is not less than such proportion"),
    ("original", "regulation-3", "SI 1996/1654, reg 3 as made", "the amount of £500"),
    ("original", "regulation-4", "SI 1996/1654, reg 4 as made", "the proportion of one to four"),
    ("fraction_change", "regulation-2", "SI 1997/2491, reg 2",
     "for the word “four” there shall be substituted the word “five”"),
    ("money_change", "regulation-2", "SI 2008/838, reg 2",
     "for “£500” substitute “£1,000”"),
    ("money_change", "regulation-2", "SI 2008/838, reg 2, parenthesis",
     "prescribes the assessed amount"),
    ("sam", "details.body", "HMRC, SAM121490", "80 per cent or more"),
    ("salf", "details.body", "HMRC, SALF303", "more than 80%"),
    ("spec2025", "test241/labels/E63", "HMRC test workbook 2.4.1, POAs (c13), E63",
     "if box c13.13 minus c13.11 = 0"),
    ("spec2025", "test241/labels/E64", "HMRC test workbook 2.4.1, POAs (c13), E64",
     "c13.16 = 0"),
    ("spec2025", "test241/formulae/I71", "HMRC test workbook 2.4.1, POAs (c13), I71",
     "IF(I51>I42,0,IF(claim_to_reduce,MIN(I58,I61),I61))"),
    ("spec2025", "stage25/fraction", "HMRC Stage 13 for 2024–25, c13.16",
     "If c13.11 < c13.13 set c13.16 to zero"),
    ("spec2026", "stage26/fraction", "HMRC Stage 13 for 2025–26, c13.16",
     "If c13.11 < c13.13 set c13.16 to zero"),
    ("trf", "schedule-10-paragraph-9-6", "Finance Act 2025, Sch 10 para 9(6), later law",
     "does not apply in relation to amounts of TRF charge"),
]

REPAIR = [
    ("cra22", "section-22-6", "Consumer Rights Act 2015, s 22(6)", "stops running"),
    ("cra22", "section-22-7-a", "Consumer Rights Act 2015, s 22(7)(a)",
     "7 days after the waiting period ends"),
    ("cra22", "section-22-7-b", "Consumer Rights Act 2015, s 22(7)(b)",
     "extended by the waiting period"),
    ("cra22", "section-22-8-a", "Consumer Rights Act 2015, s 22(8)(a)", "begins with the day"),
    ("cra22", "section-22-8-b", "Consumer Rights Act 2015, s 22(8)(b)", "ends with the day"),
    ("cra19", "section-19-3-a", "Consumer Rights Act 2015, s 19(3)(a)",
     "the short-term right to reject"),
    ("cra20", "section-20-6", "Consumer Rights Act 2015, s 20(6)",
     "clear enough to be understood by the trader"),
    ("cra23", "section-23-6", "Consumer Rights Act 2015, s 23(6)",
     "unless giving the trader that time would cause significant inconvenience"),
    ("cra_start", "article-6-1-a", "SI 2015/1630, art 6(1)(a)",
     "any contract entered into before 1st October 2015"),
]


class Visible(HTMLParser):
    def __init__(self):
        super().__init__()
        self.words = []

    def handle_data(self, text):
        self.words.append(text)


def read_capture(record):
    url = record["url"]
    raw = gzip.decompress((BASE / record["file"]).read_bytes())
    require(sha256(raw).hexdigest() == record["sha256"], f"Changed capture: {url}")
    require(record["observed"] == "2026-12-13", f"Unexpected observation date: {url}")
    if url.endswith("/data.xml"):
        root = ET.fromstring(raw)
        canonical = url.removesuffix("/data.xml").replace("https:", "http:")
        # For a section request, the root describes the whole instrument.
        require(any(node.get("DocumentURI") == canonical for node in root.iter()),
                f"Wrong provision or version: {url}")
        require(root.get("IdURI") == "http://www.legislation.gov.uk/id/" +
                "/".join(urlsplit(url).path.strip("/").split("/")[:3]), f"Wrong instrument: {url}")
        return root
    document = json.loads(raw)
    require("https://www.gov.uk/api/content" + document["base_path"] == url,
            f"Wrong GOV.UK publication: {url}")
    return document


def clml(document, anchor):
    element = unique((e for e in document.iter() if e.get("id") == anchor), anchor)
    require(element.get("DocumentURI", "").startswith("http://www.legislation.gov.uk/"),
            f"Unidentified location: {anchor}")
    return " ".join(" ".join(element.itertext()).split())


def amendments(captures):
    """Replay exactly two substitutions against their stated target paragraphs."""
    original = captures["original"]
    require("section 59A of the Taxes Management Act 1970" in clml(original, "regulation-2"),
            "Unexpected enabling reference")
    require("7th November 1997" in clml(captures["fraction_change"], "regulation-1"),
            "Unexpected date of fraction amendment")
    require("2009-10 and subsequent years of assessment" in
            clml(captures["money_change"], "regulation-1"), "Unexpected cash amendment period")
    output = {}
    for instrument, reg, pattern, expected in [
        ("fraction_change", 4, r"for the word “([^”]+)” there shall be substituted the word “([^”]+)”",
         "is the proportion of one to five."),
        ("money_change", 3, r"for “([^”]+)” substitute “([^”]+)”",
         "is the amount of £1,000."),
    ]:
        provision = clml(original, f"regulation-{reg}")
        instruction = clml(captures[instrument], "regulation-2")
        require(f"In regulation {reg} of the Income Tax (Payments on Account) Regulations 1996"
                in instruction, f"{instrument}: wrong destination")
        old, new = unique(re.findall(pattern, instruction), "substitution in " + instrument)
        require(provision.count(old) == 1, f"{instrument}: ambiguous target")
        changed = provision.replace(old, new)
        require(changed.endswith(expected), f"{instrument}: different resulting value")
        output[f"regulation-{reg}"] = {"from": old, "to": new}
    return output


def check():
    manifest = json.loads((BASE / "manifest.json").read_text())
    require(set(manifest) == {row[0] for row in TAX + REPAIR}, "Capture inventory mismatch")
    captures = {k: read_capture(v) for k, v in manifest.items()}
    technical = attachments.check()
    require("1st October 2015" in clml(captures["cra_start"], "article-3") and
            "sections 1 to 47" in clml(captures["cra_start"], "article-3-a"),
            "Consumer Rights Act commencement mismatch")
    require("do not conform to the contract" in clml(captures["cra22"], "section-22-7"),
            "Consumer Rights Act condition mismatch")

    def passage(key, anchor, label, excerpt):
        record = manifest[key]
        doc = captures[key]
        if key.startswith("spec"):
            member, *keys = anchor.split("/")
            require(attachments.DOCUMENTS[member][0] == key, "Wrong attachment edition")
            text = technical[member]
            for field in keys:
                text = text[field]
            url = "https://www.gov.uk" + doc["base_path"]
        elif anchor == "details.body":
            parser = Visible()
            parser.feed(doc["details"]["body"])
            text = " ".join(" ".join(parser.words).split())
            url = "https://www.gov.uk" + doc["base_path"]
        else:
            text = clml(doc, anchor)
            url = record["url"].removesuffix("/data.xml")
        require(text.count(excerpt) == 1, f"Ambiguous or missing excerpt: {label}")
        return dict(label=label, url=url, anchor=anchor, excerpt=excerpt, capture=key)

    return {"tax": [passage(*row) for row in TAX],
            "repair": [passage(*row) for row in REPAIR],
            "changes": amendments(captures),
            "technical": technical}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2, ensure_ascii=False))
