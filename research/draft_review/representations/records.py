"""Optional source replay for the selected EIR decisions, from local originals."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
URLS = {
    "warwickshire": "https://ico.org.uk/media2/c0kbv2ra/ic-382353-t9v0.pdf",
    "code": "https://ico.org.uk/media2/aufidefk/environmental_information_regulations_code_of_practice.pdf",
    "lambeth": "https://ico.org.uk/media2/migrated/decision-notices/4021774/ic-115239-n9h0.pdf",
    "rhondda": "https://ico.org.uk/media2/migrated/decision-notices/4030189/ic-279045-d6b3.pdf",
    "manchester": "https://ico.org.uk/media2/migrated/decision-notices/2617910/fer0889890.pdf",
    "hse": "https://ico.org.uk/media2/migrated/decision-notices/4018592/ic-69441-c4s5.pdf",
    "upper": "https://assets.publishing.service.gov.uk/media/6867ecc281dd8f70f5de3b6a/UA-2023-000436-GIA.pdf",
    "durham": "https://ico.org.uk/media2/o24mmpif/ic-360117-m1z3.pdf",
    "energy": "https://ico.org.uk/media2/phgh4zxe/ic-375103-k5n8.pdf",
    "tribunal_record": "https://ico.org.uk/action-weve-taken/decision-notices/2021/09/ic-69441-c4s5/",
    "tribunal": "https://www.gov.uk/administrative-appeals-tribunal-decisions/ohanlon-v-information-commissioner-and-health-and-safety-executive-2025-ukut-066-aac",
    "guide": "https://ico.org.uk/for-organisations/foi/freedom-of-information-and-environmental-information-regulations/internal-reviews-under-the-environmental-information-regulations-eir/",
    "interest": "https://ico.org.uk/for-organisations/foi/freedom-of-information-and-environmental-information-regulations/how-exceptions-and-the-public-interest-test-work-in-the-environmental-information-regulations/",
    "held": "https://ico.org.uk/for-organisations/foi/freedom-of-information-and-environmental-information-regulations/determining-whether-we-hold-environmental-information/",
    "manchester_record": "https://ico.org.uk/action-weve-taken/decision-notices/2020/06/fer0889890/"
}
# One-based PDF pages. Read each page separately. These small anchors help
# detect shifts in the parts of the pages used by the data and commentary.
PAPERS = {
    "warwickshire": ("IC-382353-T9V0", {
        1: ("21 November 2025", "Warwickshire County Council"),
        2: ("not satisfied",),
        3: ("received in Legal", "acknowledged"),
        4: ("provided its internal review response",),
        6: ("UKUT 66(AAC)", "no evidence"),
        7: ("separate responses",),
        8: ("a breach", "11(4)"),
    }),
    "code": ("Code of Practice", {
        20: ("60.Any written reply", "expressing dissatisfaction"),
        21: ("acknowledged", "was received"),
    }),
    "lambeth": ("IC-115239-N9H0", {
        1: ("14 September 2022", "London Borough of Lambeth"),
        3: ("misinterpreted", "provide a list"),
        7: ("rather than a new request",),
    }),
    "rhondda": ("IC-279045-D6B3", {
        1: ("27 June 2024", "Rhondda"),
        4: ("incomplete responses", "full details"),
        11: ("recorded a breach", "11(4)"),
        12: ("neither response",),
    }),
    "manchester": ("FER0889890", {
        1: ("24 June 2020", "Manchester City Council"),
        3: ("clarification",),
        15: ("made representations", "acknowledged", "breached"),
    }),
    "hse": ("IC-69441-C4S5", {
        1: ("28 September 2021", "Health and Safety Executive"),
        2: ("initial submission",),
        3: ("requested an internal review",),
        4: ("fresh response",),
        11: ("breached regulation 11(4)",),
    }),
    "upper": ("UA-2023-000436-GIA", {
        1: ("[2025] UKUT 66 (AAC)",),
        3: ("came to hold", "contravention letters"),
        6: ("Following correspondence",),
        7: ("a fresh response dated",),
        22: ("the date of the reconsideration decision",),
    }),
    "durham": ("IC-360117-M1Z3", {
        1: ("11 September 2025", "Durham County Council"),
        13: ("UKUT 66(AAC)", "did not create or hold", "the same"),
    }),
    "energy": ("IC-375103-K5N8", {
        1: ("12 May 2026", "Department for Energy Security"),
        6: ("O’Hanlon", "has been stayed", "if earlier"),
        7: ("40 working days",),
    }),
}
WEB = {
    "tribunal_record": ("UA-2023-000436-GIA", "appeal allowed in part"),
    "tribunal": ("[2025] UKUT 66 (AAC)", "19 December 2025", "permission to appeal"),
    "guide": ("[2026] EWCA Civ 838", "Or, at the latest", "20 working days"),
    "interest": ("[2026] EWCA Civ 838", "When considering either adverse effects", "20 working days"),
    "held": ("26 August 2026", "overturned the UT’s decision"),
    "manchester_record": ("EA/2020/0225", "appeal withdrawn"),
}
MONTHS = "January February March April May June July August September October November December".split()
# Preserve the extra digit in Rhondda paragraph 10. Do not silently turn that
# passage into a date, or treat the 04 in "2004 February 2005" as a day.
DATE = re.compile(r"\b[1-9]\d? (?:" + "|".join(MONTHS) + r") \d{4,5}\b")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    # None of the source or result files allows duplicate object keys.
    def fields(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), f"Duplicate key in {path.name}")
        return obj
    return json.loads(path.read_bytes(), object_pairs_hook=fields)


class Main(HTMLParser):
    """Text nodes within one main element, with scripts and styles omitted."""
    def __init__(self):
        super().__init__()
        self.seen = self.inside = False
        self.skip = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            require(not self.seen, "More than one main element")
            self.seen = self.inside = True
        if tag in {"script", "style"}:
            self.skip = True

    def handle_endtag(self, tag):
        if tag == "main":
            self.inside = False
        if tag in {"script", "style"}:
            self.skip = False

    def handle_data(self, data):
        if self.inside and not self.skip:
            self.parts.append(data)

    def extract(self, raw):
        self.feed(raw.decode("utf-8"))
        self.close()
        require(self.seen and not self.inside, "Incomplete main element")
        return " ".join(self.parts)


def passage(text, phrases, key):
    normal = " ".join(text.split())
    for phrase in phrases:
        require(phrase in normal, f"Review source passage in {key} at {phrase!r}")
    return {"sha256": digest(normal.encode()), "dates": DATE.findall(normal)}


def inspect(folder, key):
    """Check a local copy without redistributing the full text."""
    filename = key + (".pdf" if key in PAPERS else ".html")
    path = folder / filename
    raw = path.read_bytes()
    result = {"url": URLS[key], "file": filename, "bytes": len(raw), "sha256": digest(raw)}
    if key in PAPERS:
        import pypdf

        doc = pypdf.PdfReader(BytesIO(raw))
        identity, sections = PAPERS[key]
        result["pypdf"] = pypdf.__version__
        result["pages"] = len(doc.pages)
        result["selected"] = {}
        for number, phrases in sections.items():
            if number == 1:
                phrases = (identity, *phrases)
            result["selected"][str(number)] = passage(
                doc.pages[number - 1].extract_text(), phrases, f"{key} p{number}"
            )
    else:
        text = Main().extract(raw)
        result["main"] = passage(text, WEB[key], key)
        if key in {"tribunal", "tribunal_record"}:
            require("EWCA Civ 838" not in text, f"Later appeal reference on {key}")
    return result


def inventory(folder):
    result = {}
    for key in URLS:
        item = inspect(folder, key)
        saved = (folder / item["file"]).stat().st_mtime
        result[key] = dict(saved=datetime.fromtimestamp(saved, timezone.utc).isoformat(timespec="seconds"), **item)
    return result


def check_pdfium(folder, records):
    """Compare the dates extracted with a second, independent PDF reader."""
    import pypdfium2 as pdfium

    checks = 0
    for key in PAPERS:
        record = records[key]
        with pdfium.PdfDocument(folder / record["file"]) as pdf:
            for page, expected in record["selected"].items():
                text = pdf[int(page) - 1].get_textpage().get_text_bounded()
                dates = DATE.findall(" ".join(text.split()))
                require(expected["dates"] == dates, f"PDFium differs on {key} page {page}")
                checks += 1
    return checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path, help="Local files named as in sources.json")
    parser.add_argument("--out", type=Path, help="Save a fresh observation to a new file instead of comparing")
    parser.add_argument("--pdfium", action="store_true", help="Also check PDF dates using pypdfium2")
    options = parser.parse_args()
    data = inventory(options.originals)
    if options.pdfium:
        checked = check_pdfium(options.originals, data)
        print(f"PDFium agreed on the dates on {checked} selected pages.")
    if options.out:
        with options.out.open("x", encoding="utf-8") as fp:
            json.dump(data, fp, indent=2, ensure_ascii=False)
            fp.write("\n")
    else:
        stored = read(HERE / "sources.json")
        require(stored.keys() == URLS.keys(), "Changed source list")
        for name, item in stored.items():
            item.pop("saved")
            data[name].pop("saved")
            require(data[name] == item, "Different source or extraction for " + name)
        print(f"{len(stored)} originals matched all bytes and selected passages.")
