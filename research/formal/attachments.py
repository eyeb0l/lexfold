"""Read HMRC publications as data. Never launch a workbook or execute a macro."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import argparse
import gzip
import json
import re
import subprocess

BASE = Path(__file__).resolve().parent / "evidence"
MEMBERS = BASE / "technical"
# These are the attachment identifiers in the archived GOV.UK content records.
DOCUMENTS = {
    "test240": ("spec2025", "8742214"),
    "test241": ("spec2025", "8742215"),
    "test154": ("spec2026", "9635439"),
    "stage25": ("spec2025", "8742213"),
    "stage26": ("spec2026", "9635438"),
    "mapping26": ("spec2026", "9635437"),
}
SHEETS = {
    "workbook": "xl/workbook.xml",
    "rels": "xl/_rels/workbook.xml.rels",
    "data": "xl/worksheets/sheet2.xml",
    "payments": "xl/worksheets/sheet71.xml",
}
REL_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def unique(items, description):
    values = list(items)
    require(len(values) == 1, f"Expected one {description}, found {len(values)}")
    return values[0]


def attachment(key):
    parent, identifier = DOCUMENTS[key]
    publication = json.loads(gzip.decompress((BASE / f"{parent}.json.gz").read_bytes()))
    return unique((a for a in publication["details"]["attachments"] if a["id"] == identifier),
                  f"{key} attachment")


def members(key):
    return SHEETS if key.startswith("test") else {"document": "content.xml"}


def member_path(key, part):
    return MEMBERS / f"{key}-{part}.xml.gz"


def extract(key, raw):
    """Select only known, unmodified XML members from a primary download."""
    item = attachment(key)
    require(len(raw) == item["file_size"], f"{key}: size changed")
    parts = {}
    with ZipFile(BytesIO(raw)) as archive:
        for part, path in members(key).items():
            entry = unique((e for e in archive.infolist() if e.filename == path), path)
            require(entry.file_size < 20_000_000, f"{key}: oversized member")
            parts[part] = archive.read(entry)
    return parts


def receipt(key, raw, parts):
    item = attachment(key)
    return {
        "publication": DOCUMENTS[key][0],
        "url": item["url"],
        "observed": "2026-12-13",
        "sha256": sha256(raw).hexdigest(),
        "xml": {members(key)[part]: sha256(data).hexdigest() for part, data in parts.items()},
    }


def checked_members(key, record):
    require(record["url"] == attachment(key)["url"], f"{key}: attachment URL mismatch")
    require(record["publication"] == DOCUMENTS[key][0], f"{key}: wrong parent publication")
    require(set(record["xml"]) == set(members(key).values()), f"{key}: missing XML file")
    for part, path in members(key).items():
        data = gzip.decompress(member_path(key, part).read_bytes())
        require(sha256(data).hexdigest() == record["xml"][path], f"{key}: altered {path}")
        yield part, ET.fromstring(data)


def read_workbook(key, xml):
    workbook = xml["workbook"]
    sheets = workbook.find("{*}sheets")

    def locate(name, member):
        sheet = unique((s for s in sheets if s.get("name") == name), name)
        rel = unique((r for r in xml["rels"] if r.get("Id") == sheet.get(REL_ID)), name)
        require("xl/" + rel.get("Target") == SHEETS[member], f"{key}: wrong sheet")
        return sheet.get("state", "visible")

    def cell(sheet, address, field):
        node = unique(xml[sheet].findall(f".//{{*}}c[@r='{address}']"), address)
        return node.findtext("{*}" + field)

    visibility = locate("POAs (c13)", "payments")
    locate("data", "data")
    limit = unique((e for e in workbook.findall(".//{*}definedName")
                    if e.get("name") == "POA_limit"), "limit")
    require(limit.text in {"data!$E$132", "data!$E$133"}, f"{key}: unrecognised limit")
    ref = limit.text.split("!")[1].replace("$", "")
    require(cell("data", ref, "v") == "1000" and cell("data", ref, "f") is None,
            f"{key}: unexpected threshold")
    # The label is a text formula. A cached amount in I71 is not a worked example.
    labels = {c: cell("payments", c, "v") for c in ("H42", "H51", "H71", "E63", "E64")}
    require(labels == {"H42": "c13.11", "H51": "c13.13", "H71": "c13.16",
                       "E63": "if box c13.13 minus c13.11 = 0", "E64": "c13.16 = 0"},
            f"{key}: unexpected labels")
    formulae = {c: cell("payments", c, "f") for c in
                ("E63", "E64", "I42", "I48", "I51", "I61", "I71")}
    expected = {
        "E63": '"if box "&H51&" minus "&H42&" = 0"',
        "E64": 'H71&" = 0"',
        "I51": "IF(I42<POA_limit,0,I48*20%)",
        "I61": "IF(I42<POA_limit,0,TRUNC(I42*50%,2))",
        "I71": "IF(I42<POA_limit,0,IF(I51>I42,0,IF(claim_to_reduce,MIN(I58,I61),I61)))",
    }
    require(all(formulae[c] == f for c, f in expected.items()), f"{key}: changed calculation")
    require(visibility == ("visible" if key == "test241" else "hidden"),
            f"{key}: unexpected sheet visibility")
    return {"workbook": attachment(key)["filename"], "sheet": "POAs (c13)",
            "visibility": visibility, "limit": limit.text, "labels": labels, "formulae": formulae}


def paragraphs(root):
    """Reconstitute significant ODT spaces, ignoring layout and style runs."""
    text = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
    for element in root.iter():
        if element.tag == text + "s":
            element.text = " " * int(element.get(text + "c", "1"))
        elif element.tag in (text + "tab", text + "line-break"):
            element.text = " "
    return [" ".join("".join(e.itertext()).split())
            for e in root.iter() if e.tag in (text + "p", text + "h")]


def read_spec(key, document):
    rows = paragraphs(document)
    if key == "mapping26":
        i = unique((i for i, s in enumerate(rows) if s == "TRF-charge"), "TRF mapping")
        require(rows[i + 1] == "c9.39h", "Unexpected TRF mapping")
        return {"TRF-charge": rows[i + 1]}
    boxes = {}
    for label in ["c13.11", "c13.12", "c13.13"]:
        i = unique((i for i, s in enumerate(rows) if s == label), label)
        boxes[label] = rows[i + 1]
    require(boxes["c13.13"] == "c13.12 x 20%", f"{key}: unexpected fraction")
    limit = unique((s for s in rows if re.fullmatch(
        r"If c13\.11 < 1000 Payments on account for [0-9]{4}-[0-9]{2} = zero,", s)), "cash test")
    require(limit.endswith("2025-26 = zero," if key == "stage25" else "2026-27 = zero,"),
            f"{key}: incorrect period")
    ratio = "If c13.11 < c13.13 set c13.16 to zero"
    require(rows.count(ratio) == 1, f"{key}: unexpected proportion test")
    exclusion = "NRD36" if key == "stage25" else "c9.39h"
    require(boxes["c13.11"].endswith(f"+ {exclusion}) (can be negative)") and
            boxes["c13.12"].endswith("minus " + exclusion), f"{key}: unexpected inputs")
    return {"cash": limit, "fraction": ratio, **boxes}


def check():
    records = json.loads((BASE / "attachments.json").read_text())
    require(set(records) == set(DOCUMENTS), "Incomplete technical observation")
    results = {}
    for key in DOCUMENTS:
        xml = dict(checked_members(key, records[key]))
        results[key] = (read_workbook(key, xml) if key.startswith("test")
                        else read_spec(key, xml["document"]))
    return results


def compare_live():
    """Reacquire each original and compare selected bytes. Never refresh in place."""
    records = json.loads((BASE / "attachments.json").read_text())
    for key in DOCUMENTS:
        item = attachment(key)
        require(item["url"].startswith("https://assets.publishing.service.gov.uk/media/"),
                f"{key}: unexpected publisher")
        raw = subprocess.check_output(["curl", "--fail", "--silent", "--show-error",
                                       "--max-filesize", "10000000", "--max-time", "90",
                                       "--retry", "2", item["url"]])
        parts = extract(key, raw)
        require(receipt(key, raw, parts) == records[key], f"{key}: publisher bytes changed")
        for part, data in parts.items():
            require(gzip.decompress(member_path(key, part).read_bytes()) == data,
                    f"{key}: XML member differs")
        print(f"{key}: publisher file and retained XML members match")
    for record in json.loads((BASE / "page-checks.json").read_text()):
        url = record["url"]
        require(url.startswith(("https://www.legislation.gov.uk/", "https://www.flintshire.gov.uk/",
                                "https://assets.publishing.service.gov.uk/")), "Unexpected PDF host")
        raw = subprocess.check_output(["curl", "--fail", "--silent", "--show-error",
                                       "--max-filesize", "10000000", "--max-time", "90",
                                       "--retry", "2", url])
        require(raw.startswith(b"%PDF") and len(raw) == record["bytes"] and
                sha256(raw).hexdigest() == record["sha256"], f"{url}: changed PDF")
        print(f"{record['label']}: PDF matches recorded digest")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-live", action="store_true")
    args = parser.parse_args()
    print(json.dumps(check(), indent=2, ensure_ascii=False))
    if args.compare_live:
        compare_live()
