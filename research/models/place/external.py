"""Receipts for non-CLML controls. Fresh collection is optional and never in place."""

import argparse
import gzip
import json
import re
import subprocess
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments import require

HERE = Path(__file__).resolve().parent
GUIDANCE = ("/government/publications/tenant-fees-act-amended-by-the-renters-rights-act-2025/"
            "tenant-fees-act-2019-statutory-guidance-for-enforcement-authorities")
PARLIAMENT = "https://publications.parliament.uk/pa/ld199697/ldjudgmt/jd970206/"
ASSETS = "https://assets.publishing.service.gov.uk/media/"
PDFS = {
    "young": {
        "title": "Young v Ascend Estates Ltd, FTT BIR/00CN/HTC/2021/0001",
        "url": ASSETS + "60474bd78fa8f577bf0744d4/B12_0QY_BIR_00CN_HTC_2021_0001.pdf",
        "pin": "Reasons 2, 9, 20, 23 and 28–29. Dates, summary wording and result.",
        "marks": {"1": ["BIR/00CN/HTC/2021/0001"], "2": ["15th day after"],
                  "3": ["23rd December 2020 was day one"], "5": ["6th January 2021"],
                  "6": ["required to be repaid by Ascend"]},
    },
    "tds": {
        "title": "TDS Custodial Scheme Rules, first edition, effective 1 April 2016",
        "url": ("https://custodial.tenancydepositscheme.com/public/support/"
                "tds-custodial-scheme-rules.pdf"),
        "pin": "Rules 5.13–5.14. A historical example of operating a single deposit account.",
        "marks": {"1": ["Effective 1 April 2016"],
                  "9": ["5.13 Only one deposit", "5.14 Each time an instalment is added",
                        "within 30 days of receipt"]},
    },
    "historic": {
        "title": "Historic England Annual Report and Accounts 2023–24, HC 197",
        "url": ASSETS + "66aa4957fc8e12ac3edb08a0/Historic_England_ARA_2023-24_Web_Accessible.pdf",
        "pin": "Directors’ Report, printed p 44. Identity of the Commission.",
        "marks": {"43": [("Historic England is the common name of the Historic Buildings "
                        "and Monuments Commission for England")]},
    },
}
ENFORCEMENT = {
    "title": "Tenant Fees Act 2019: statutory guidance for enforcement authorities",
    "url": "https://www.gov.uk" + GUIDANCE + "#holding-deposit-to-reserve-a-property",
    "content_api": "https://www.gov.uk/api/content" + GUIDANCE,
    "content_id": "87fc618c-14b6-4e1d-a50e-c8c29c095d81",
    "updated": "2026-11-12T13:57:34+00:00",
    "pin": "Holding deposit to reserve a property",
    "marker": "15 days after the landlord or letting agent receives the holding deposit",
}
READING = {
    "title": "Shimizu (UK) Ltd v Westminster City Council [1997] 1 WLR 168 (HL)",
    "url": PARLIAMENT + "shimiz03.htm",
    "context_url": PARLIAMENT + "shimiz01.htm",
    "pin": ("Lord Hope of Craighead, paragraph beginning ‘It is important to notice also’. "
            "For the compensation issue and distinct reasoning see Lord Cooke on the first page."),
    "passage": ("assumes that listed building consent for the execution of the works "
                "has already been granted"),
    "read": "2026-12-13",
    "method": ("Editorial reading of Parliament’s published text. No document hash or "
               "automated transcript verification is claimed for this item."),
}


def digest(data):
    return sha256(data).hexdigest()


def read_pdf(path, spec):
    import pypdf

    require(pypdf.__version__ == "6.4.0", "Use pypdf 6.4.0 to reproduce the page digests")
    reader = pypdf.PdfReader(path)
    pages = {}
    for key, needles in spec["marks"].items():
        page = " ".join(reader.pages[int(key) - 1].extract_text().split())
        require(all(phrase in page for phrase in needles), f"Missing passage on page {key}")
        pages[key] = digest(page.encode("utf-8"))
    return {"sha256": digest(path.read_bytes()), "pages": len(reader.pages),
            "page_text_sha256": pages, "extractor": "pypdf 6.4.0"}


def read_guidance(data):
    doc = json.loads(data.decode("utf-8"))
    require(doc["content_id"] == ENFORCEMENT["content_id"] and doc["base_path"] == GUIDANCE and
            doc["title"] == ENFORCEMENT["title"], "Wrong guidance")
    body = doc["details"]["body"]
    section = body.split('id="holding-deposit-to-reserve-a-property">', 1)[1].split("<h", 1)[0]
    plain = " ".join(re.sub("<[^>]*>", " ", section).split())
    require(ENFORCEMENT["marker"] in plain, "Guidance passage has changed")
    return {"updated": doc["public_updated_at"], "body_sha256": digest(body.encode("utf-8")),
            "section_text_sha256": digest(plain.encode("utf-8"))}


def capture(paths):
    rows = {}
    for key, spec in {**PDFS, "guidance": ENFORCEMENT}.items():
        path = paths[key]
        observed = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
        hashes = read_guidance(path.read_bytes()) if key == "guidance" else read_pdf(path, spec)
        rows[key] = {**spec, **hashes, "observed": observed.isoformat(timespec="seconds")}
    return rows


def check():
    rows = json.loads((HERE / "evidence" / "external.json").read_text(encoding="utf-8"))
    require(set(rows) == {*PDFS, "guidance"}, "Unexpected external controls")
    for key, spec in {**PDFS, "guidance": ENFORCEMENT}.items():
        row = rows[key]
        require(all(row[field] == value for field, value in spec.items()), "Changed external pin")
        require(row["observed"].startswith("2026-12-13T"), "Unexpected observation")
        if key in PDFS:
            require(row["extractor"] == "pypdf 6.4.0", "Unexpected PDF extractor")
            require(set(row["page_text_sha256"]) == set(spec["marks"]), "Missing page digest")
            hashes = [row["sha256"], *row["page_text_sha256"].values()]
        else:
            raw = gzip.decompress((HERE / "evidence/guidance.json.gz").read_bytes())
            require(all(row[k] == v for k, v in read_guidance(raw).items()),
                    "The archived guidance and recorded passage differ")
            hashes = [row["body_sha256"], row["section_text_sha256"]]
        require(all(re.fullmatch("[0-9a-f]{64}", h) for h in hashes), "Malformed receipt")
    return {"hashed_documents": len(rows), "editorial_reading": READING}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New JSON file for an independent live check")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new file")
    with TemporaryDirectory() as scratch:
        paths = {}
        for key, spec in {**PDFS, "guidance": ENFORCEMENT}.items():
            paths[key] = Path(scratch) / key
            url = spec.get("content_api", spec["url"])
            subprocess.run(["curl", "--fail", "--show-error", "--silent", "--location",
                            "--max-redirs", "3", "--max-time", "60", "--proto", "=https",
                            "--output", str(paths[key]), url], check=True)
        fresh = capture(paths)
    with args.output.open("x", encoding="utf-8") as out:
        out.write(json.dumps(fresh, ensure_ascii=False, indent=2) + "\n")
    old = json.loads((HERE / "evidence" / "external.json").read_text(encoding="utf-8"))
    for key in old:
        old[key].pop("observed")
        fresh[key].pop("observed")
    require(fresh == old, "A fresh source differs. Inspect the new receipts before using it.")


if __name__ == "__main__":
    main()
