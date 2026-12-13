"""Offline check for the seven legislative sources in essay.md. Python 3.11+."""
from __future__ import annotations

from datetime import date
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

EVIDENCE = Path(__file__).resolve().parents[1] / "reassessment/institutions/evidence"
BASE = "www.legislation.gov.uk/ukpga/"
DAYS = ("2026-03-22", "2026-07-14", "2026-12-01")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def one(node, path):
    found = node.findall(path)
    require(len(found) == 1, f"Expected one element at {path}")
    return found[0]


def source(register, act, section, edition):
    tail = f"{act}/section/{section}/{edition}"
    row = register["ukpga/" + tail]
    require(row["url"] == f"https://{BASE}{tail}/data.xml" and row["http"] == 200,
            f"Unexpected receipt for {tail}")
    name = "ukpga-" + tail.replace("/", "-") + ".xml.gz"
    require(row["file"] == name, f"Wrong file for {tail}")
    raw = gzip.decompress((EVIDENCE / name).read_bytes())
    require(sha256(raw).hexdigest() == row["sha256"], f"Digest mismatch for {tail}")
    doc = ET.fromstring(raw)
    require(one(doc, ".//{*}identifier").text == f"http://{BASE}{tail}", f"Wrong edition for {tail}")
    return doc


def part(doc, key):
    return one(doc, f'.//*[@id="section-{key}"]')


def text(node):
    return " ".join(" ".join(node.itertext()).split())


def words(node):
    # XML can split, for instance, the letters and parentheses in a cross-reference.
    return re.findall(r"\w+|[^\w\s]", text(node))


def contains(doc, key, phrase):
    require(phrase in text(part(doc, key)), f"Missing wording at {key}")


def check():
    register = json.loads((EVIDENCE / "manifest.json").read_text(encoding="utf-8"))
    act = source(register, "2026/2", "1", "enacted")
    commencement = source(register, "2026/2", "49", "enacted")
    assent = date(2026, 1, 22)
    for doc in (act, commencement):
        require(one(doc, ".//{*}EnactmentDate").get("Date") == assent.isoformat(), "Assent date")
    clause = words(part(commencement, "49-4"))
    require(clause[:5] == ["4", "Sections", "1", ",", "2"], "Commencement list")
    contains(commencement, "49-4", "two months beginning with the day on which this Act is passed")
    require(assent.replace(month=assent.month + 2).isoformat() == DAYS[0], "March boundary")
    inserted = words(one(part(act, "1-3"), ".//{*}P1"))
    require(inserted[0] == "277A", "Wrong insertion")

    for day in DAYS:
        code = source(register, "2020/17", "277A", day)
        require(words(part(code, "277A")) == inserted, f"Different words or punctuation on {day}")
        contains(code, "277A-1-a", "aged 21 or over when convicted")
        contains(code, "277A-1-b", "on or after the day on which section 1")
        contains(code, "277A-1-c", "not more than 12 months")
        contains(code, "277A-1-d", "available in relation to that sentence (see section 277)")
        contains(code, "277A-2", "The court must make a suspended sentence order")
        contains(code, "277A-2", "exceptional circumstances")
        contains(code, "277A-2-a", "one or more offences associated with it) or the offender")
        contains(code, "277A-2-b", "justify not making the order")
        contains(code, "277A-3-d", "two or more sentences imposed on the same occasion")
        contains(code, "277A-3-d-ii", "sentences are to be served consecutively")
        contains(code, "277A-3-d-ii", "in aggregate more than 12 months")
        contains(code, "277A-3-f", "while the offender was subject to a supervision order")
        contains(code, "277A-3-g", "a breach by the offender")
        contains(code, "277A-3-g-i", "an order of a court")
        contains(code, "277A-8", "a community order")
        contains(code, "277A-7", "in a case where this section does not apply")

    available = source(register, "2020/17", "277", DAYS[1])
    special = source(register, "2020/17", "278", DAYS[1])
    contains(available, "277-2A", "is not available")
    contains(available, "277-2A-a", "section 2 of the Sentencing Act 2026")
    contains(available, "277-2A-b", "on or after that day, subsection (3) or (3A) applies")
    contains(available, "277-3A-a", "sentence under section 278")
    contains(available, "277-3A-b", "any other offence for which a sentence is imposed on the same occasion")
    contains(available, "277-3B-b", "on or after that day, the maximum term is 3 years")
    contains(special, "278-1-a", "listed in Schedule 13")
    group = one(special, './/{*}P1[@id="section-278"]/..')
    require("Required special custodial sentence" in text(one(group, "./{*}Title")), "Section 278 title")
    print("Seven CLML receipts checked. Section 277A agrees with the enacted insertion on", *DAYS)


if __name__ == "__main__":
    check()
