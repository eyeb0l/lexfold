"""Verify the documents behind the independent boundary checks."""

from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import gzip
import json
import re
import subprocess
import zlib

HERE = Path(__file__).resolve().parent
FORMAL = HERE.parents[1] / "formal"
EVIDENCE = HERE / "evidence"
BASELINE = "2025-01-01"
API = "https://www.gov.uk/api/content"

# Each fragment must occur under the heading the published chapter links to.
SECTIONS = {
    ("factsheet", "who-will-this-impact"): [
        "the amount of tax they owed last year was less than £1,000",
        "last year they paid more than 80%",
    ],
    ("factsheet", "what-is-changing"): [
        "From April 2029, taxpayers who make Payments on Account",
        "not yet made any final decisions on how often",
    ],
    ("questions", "current-arrangements-2"): [
        "liabilities over £1,000, who have not paid 80%",
    ],
    ("questions", "potential-changes-to-poa-criteria"): [
        "less than £1,000 or because more than 80%",
        "Question 21",
    ],
    ("response", "reform-of-payments-on-account"): [
        "liabilities over £1,000, who have not already had 80%",
    ],
}


def require(test, message):
    if not test:
        raise ValueError(message)


def unzip(path):
    return gzip.decompress(path.read_bytes())


def digest(raw):
    return sha256(raw).hexdigest()


def one(items, name):
    values = list(items)
    require(len(values) == 1, f"Expected one {name}, got {len(values)}")
    return values[0]


class Headings(HTMLParser):
    """Record prose from one heading to the next, ignoring inline mark-up."""

    def __init__(self, body):
        super().__init__()
        self.sections = {None: []}
        self.current = None
        self.feed(body)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag in {"h2", "h3", "h4"}:
            self.current = dict(attrs).get("id")
            if self.current is not None:
                require(self.current not in self.sections, f"Repeated heading {self.current}")
                self.sections[self.current] = []

    def handle_data(self, data):
        self.sections[self.current].append(data)

    def text(self, anchor):
        return " ".join("".join(self.sections[anchor]).split())


def costings(page):
    # The archived Treasury page uses ordinary CP1252 strings inside TJ arrays.
    # This is a check on one frozen page stream, not a general PDF reader.
    arrays = re.findall(rb"\[(.*)\] TJ", page)
    words = re.findall(rb"\(((?:[^()\\]|\\.)*)\)", b"".join(arrays))
    text = " ".join(b"".join(words).decode("cp1252").split())
    require(
        text.startswith("45 More Timely Payment: Require Income Tax Self Assessment"),
        "Wrong page or measure",
    )
    require(
        text.count(
            "existing POA criteria, namely those with a forecast liability "
            "exceeding £1,000 and with less than 80%"
        )
        == 1,
        "The Treasury wording has changed",
    )


def publishers(manifest, captures):
    documents = {}
    for key in ("supporting", "factsheet", "questions", "response", "sam1010"):
        src = manifest[key]
        doc = json.loads(captures[key])
        require(
            API + doc["base_path"] == src["url"] and doc["title"] == src["title"],
            f"Wrong source for {key}",
        )
        require(doc["first_published_at"][:10] == src["published"], f"Wrong date for {key}")
        documents[key] = doc["details"]
    require(
        manifest["supporting"]["published"]
        == manifest["factsheet"]["published"]
        == manifest["response"]["published"]
        == "2026-10-28",
        "Wrong Budget day",
    )
    attached = one(
        (a for a in documents["supporting"]["attachments"] if a["id"] == "9577859"),
        "Treasury attachment",
    )
    pdf = manifest["costings"]
    require(
        attached["url"] == pdf["url"]
        and attached["file_size"] == pdf["bytes"]
        and attached["number_of_pages"] == pdf["pages"] == 122
        and pdf["page"] == 45,
        "Wrong policy costings PDF",
    )
    costings(captures["costings"])
    essay = (HERE / "essay.md").read_text(encoding="utf-8")
    for key, anchor in SECTIONS:
        text = Headings(documents[key]["body"]).text(anchor)
        for quote in SECTIONS[key, anchor]:
            require(text.count(quote) == 1, f"Missing or repeated passage in {key}#{anchor}")
        expected = manifest[key]["url"].replace("/api/content", "") + "#" + anchor
        require(expected in essay, f"Missing link to {key}#{anchor}")
    for key in ("costings", "sa110_26"):
        pdf = manifest[key]
        require(pdf["url"] + "#page=" + str(pdf["page"]) in essay, f"Missing PDF pin for {key}")
    notes = Headings(documents["sam1010"]["body"]).text(None)
    require("More than 80 per cent" in notes and "odd 1p" in notes, "Wrong SAM1010 passages")


def amendments(row, raw):
    """An Atom entry is a source record. Two entries can report the same effect."""
    feed = ET.fromstring(raw)
    require(feed.findtext("{*}updated") == row["updated"], "Wrong effects edition")
    require(
        feed.findtext("{*}id").split("?")[0] == row["url"].replace("https:", "http:"),
        "Wrong affected instrument",
    )
    entries = feed.findall("{*}entry")
    require(
        feed.findtext("{*}totalPages") == "1"
        and int(feed.findtext("{*}totalResults")) == len(entries) == 3,
        "Incomplete effects feed",
    )
    by_id = {}
    for entry in entries:
        effect = one(entry.iterfind(".//{*}Effect"), "effect per entry")
        require(
            effect.get("AffectedURI") == "http://www.legislation.gov.uk/id/uksi/1996/1654",
            "Wrong destination",
        )
        pair = (
            effect.get("AffectingURI").rsplit("/uksi/", 1)[-1],
            effect.get("AffectingProvisions"),
            effect.get("AffectedProvisions"),
        )
        key = effect.attrib["EffectId"]
        require(by_id.setdefault(key, pair) == pair, "Conflicting records for one effect")
    require(
        len(by_id) == 2
        and set(by_id.values()) == {("1997/2491", "reg.2", "reg.4"), ("2008/838", "reg 2", "reg 3")},
        "Recheck the amendment chain",
    )


def statutory_checks():
    """Check title, temporal scope and eligibility separately from the arithmetic."""

    def extract(key, identifier):
        raw = unzip(FORMAL / "evidence" / f"{key}.xml.gz")
        doc = ET.fromstring(raw)
        n = one((e for e in doc.iter() if e.get("id") == identifier), identifier)
        require(
            n.get("DocumentURI", "").endswith(
                "/" + (BASELINE if identifier.startswith("section-") else "made")
            ),
            f"Wrong version of {identifier}",
        )
        return " ".join(" ".join(n.itertext()).split())

    for key, anchor, phrase in [
        ("original", "regulation-1-2", "1996–97"),
        ("original", "regulation-1-3", "1997–98"),
        ("fraction_change", "regulation-1", "7th November 1997"),
        ("money_change", "regulation-1", "2009-10 and subsequent years"),
        ("gate", "section-59A-1-a", "assessed to income tax under section 9"),
        ("gate", "section-59A-8-b", "under PAYE regulations in subsequent years"),
        ("gate", "section-59A-9", "an officer of the Board so directs"),
        ("cra19", "section-19-3-a", "short-term right to reject"),
        ("cra19", "section-19-4", "under section 15"),
        ("cra19", "section-19-4-b", "final right to reject"),
        ("cra19", "section-19-14", "subsections (3)(b) and (c) and (4)"),
        ("cra20", "section-20-20", "England and Wales and Northern Ireland"),
        ("cra22", "section-22-5", "before something mentioned"),
        ("cra23", "section-23-7", "significant inconvenience"),
        ("cra_start", "article-6-1-a", "before 1st October 2015"),
    ]:
        require(phrase in extract(key, anchor), f"Unexpected text in {key}, {anchor}")
    require(
        "short-term" not in extract("cra19", "section-19-4"), "Reassess the installation-only example"
    )


def workbooks(manifest, captures):
    """Check the two apparently extra inputs against the upstream instructions."""
    official = FORMAL / "evidence"
    originals = json.loads((official / "attachments.json").read_bytes())
    publication = json.loads(unzip(official / "spec2025.json.gz"))["details"]["attachments"]
    for version in ("240", "241"):
        test, main = "test" + version, "main" + version
        for key in (test, main):
            item = one((a for a in publication if a["id"] == manifest[key]["attachment"]), key)
            require(
                item["url"] == manifest[key]["url"] and item["file_size"] == manifest[key]["bytes"],
                f"Wrong publication for {key}",
            )
        require(manifest[test]["sha256"] == originals[test]["sha256"], "Wrong workbook")

        def sheet(name):
            return ET.fromstring(unzip(official / "technical" / f"{test}-{name}.xml.gz"))

        rel = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        tab = one(sheet("workbook").findall(".//{*}sheet[@name='Tax adj (c9)']"), "c9 sheet")
        target = one((r for r in sheet("rels") if r.get("Id") == tab.get(rel)), "relationship")
        require("xl/" + target.get("Target") == manifest[test]["member"], "Wrong c9 sheet")
        adjustment = ET.fromstring(captures[test])
        payments = sheet("payments")
        total = one(payments.findall(".//{*}c[@r='I48']/{*}f"), "I48 formula").text
        fragment = ET.fromstring(
            b'<rows xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
            b'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">' + captures[main] + b"</rows>"
        )
        rows = [["".join(cell.itertext()) for cell in row] for row in fragment]
        for key, label, cell in [("c9.25", "L86", "M86"), ("c9.27", "I92", "J92")]:
            row = one((r for r in rows if r[0] == key), "upstream step " + key)
            require(row[1] == "set to zero", f"{key} is no longer fixed at zero")
            require(total.count("'Tax adj (c9)'!" + cell) == 1, "Missing term in I48")
            require(adjustment.findtext(f".//{{*}}c[@r='{label}']/{{*}}v") == key, "Wrong label")
            src = one(adjustment.findall(f".//{{*}}c[@r='{cell}']"), cell)
            require(src.find("{*}f") is None and src.find("{*}v") is None, f"{cell} is populated")


def compare_live(row, frozen):
    url = row["url"]
    require(
        url.startswith((API + "/", "https://assets.publishing.service.gov.uk/media/")),
        "Unexpected publisher",
    )
    raw = subprocess.check_output(
        [
            "curl",
            "--fail",
            "--silent",
            "--show-error",
            "--max-time",
            "90",
            "--max-filesize",
            "8000000",
            "--retry",
            "2",
            url,
        ]
    )
    require(len(raw) == row["bytes"] and digest(raw) == row["sha256"], f"Publisher changed {url}")
    if row["kind"] == "xml":
        with ZipFile(BytesIO(raw)) as archive:
            raw = archive.read(row["member"])
        require(digest(raw) == row["member_sha256"], f"XML member changed at {url}")
    if row["kind"] != "govuk":
        start = row["offset"]
        raw = raw[start : start + row["length"]]
    if row["kind"] == "pdf":
        raw = zlib.decompress(raw)
    require(raw == frozen, f"Publisher extract changed at {url}")


def check(live=False):
    audit = json.loads((EVIDENCE / "manifest.json").read_bytes())
    require(audit["observed"] == "2026-12-13", "Wrong observation date")
    manifest = audit["sources"]
    require(
        set(manifest)
        == {
            "supporting",
            "factsheet",
            "response",
            "questions",
            "sam1010",
            "test240",
            "test241",
            "main240",
            "main241",
            "costings",
            "sa110_26",
            "affected",
        },
        "Wrong document inventory",
    )
    captures = {}
    for key, row in manifest.items():
        raw = unzip(EVIDENCE / row["file"])
        require(
            len(raw) == row["fragment_bytes"] and digest(raw) == row["fragment_sha256"],
            f"Evidence drift for {key}",
        )
        if row["kind"] in {"govuk", "atom"}:
            require(digest(raw) == row["sha256"], f"Incomplete publication for {key}")
        if row["kind"] == "atom":
            # A rolling feed has its own update date. Check the frozen observation.
            amendments(row, raw)
        elif live:
            compare_live(row, raw)
            print(f"{key}: whole response and retained bytes match", flush=True)
        captures[key] = raw
    publishers(manifest, captures)
    workbooks(manifest, captures)
    statutory_checks()
    return len(captures)
