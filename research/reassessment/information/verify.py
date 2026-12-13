"""Replay the review comparison and the share-class example from local records."""

import gzip
import hashlib
import json
from datetime import date
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ANNUAL = HERE.parents[1] / "longitudinal" / "evidence"
T = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
O = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def capture(folder, record):
    path = folder / record["file"]
    data = gzip.decompress(path.read_bytes())
    check(hashlib.sha256(data).hexdigest() == record["sha256"], f"Changed capture {path}")
    return data


def reviews(notes):
    annual = json.loads((ANNUAL / "manifest.json").read_text())["annual"]["workbook"]
    check(annual["url"] in {s["url"] for s in notes["INF-03"]["sources"]}, "Wrong workbook")
    root = ET.fromstring(capture(ANNUAL, annual))
    sheet = root.find(f".//{T}table[@{T}name='14_IRs']")
    rows = sheet.findall(f".//{T}table-row")
    check(all(row.get(T + "number-rows-repeated", "1") == "1" for row in rows[:24]),
          "Repeated rows before the two departments")

    def read(number, name):
        cells = rows[number - 1].findall(T + "table-cell")
        check("".join(cells[0].itertext()) == name, f"Unexpected body in row {number}")
        check(all(c.get(T + "number-columns-repeated", "1") == "1" for c in cells[:6]),
              f"Repeated column in row {number}")
        total, known, full, partial, overturned = (int(c.attrib[O + "value"]) for c in cells[1:6])
        check(full + partial + overturned == known <= total, f"Review counts for {name}")
        return total, known, partial + overturned

    h, hk, hr = read(24, "Home Office")
    w, wk, wr = read(20, "Department for Work and Pensions")
    check((h, hk, hr, w, wk, wr) == (622, 374, 72, 471, 464, 151), "Changed departmental counts")
    print(f"Known outcomes   {hr}/{hk} ({hr/hk:.1%}) and {wr}/{wk} ({wr/wk:.1%})")
    print(f"Unknown outcomes   {h-hk} ({(h-hk)/h:.1%}) and {w-wk} ({(w-wk)/w:.1%})")
    maximum = Fraction(wr + w - wk, w)
    first = next(i for i in range(h - hk + 1) if Fraction(hr + i, h) > maximum)
    check(first == 137 and Fraction(hr + first - 1, h) < maximum, "Crossover changed")
    print(f"If all {w-wk} reverse at Work and Pensions   {maximum} ({float(maximum):.2%})")
    for i in (first - 1, first):
        print(f"If {i} reverse at the Home Office   {hr+i}/{h} ({(hr+i)/h:.2%})")


def audit():
    key = "ukpga/2006/46/section/476/2026-12-01"
    record = json.loads((HERE / "manifest.json").read_text())[key]
    root = ET.fromstring(capture(HERE, record))
    section = root.find(".//*[@id='section-476']")
    check(section.get("DocumentURI") == "http://www.legislation.gov.uk/" + key, "Wrong section")
    rule = " ".join(" ".join(section.find(".//*[@id='section-476-2-a']").itertext()).split())
    check("10% in nominal value" in rule and "or any class of it" in rule, "Share test changed")
    guides = json.loads((HERE / "guidance.json").read_text())
    guide = json.loads(capture(HERE, guides["govuk-audit.json.gz"]))
    passage = guide["details"]["body"].split('id="if-shareholders-ask-for-an-audit">')[1].split("<h2")[0]
    check("at least 10% of shares (by number or value)" in passage and "class" not in passage,
          "Short guidance changed")
    help_text = capture(HERE, guides["webfiling-exclusions.html.gz"]).decode()
    check("10% of any class of shares" in " ".join(help_text.split()), "Filing help changed")
    shares = {"A": 900, "B": 100}
    holding = 10
    check(Fraction(holding, sum(shares.values())) == Fraction(1, 100), "Whole company")
    for name, issued in shares.items():
        meets = holding * 10 >= issued
        check(meets == (name == "B"), f"Class {name} comparison")
        print(f"Ten {name} shares   {holding/issued:.2%} of that class, threshold met = {meets}")


if __name__ == "__main__":
    notes = json.loads((HERE.parent / "information.json").read_text())
    reviews(notes)
    audit()
    possession = date(2025, 4, 17)
    days = [(date(2025, 5, d) - possession).days for d in (17, 22)]
    check(days == [30, 35], "Elapsed calendar days in DRN-5816600")
    print(f"Calendar days since possession in DRN-5816600   {days[0]} and {days[1]}")
