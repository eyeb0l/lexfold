"""Extract the dates, anchors and schedule entries used in the sentencing examples."""

from datetime import datetime
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from capture import LOCATORS

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[1]
HOST = "https://www.legislation.gov.uk/"
BASE = "2025-01-01"
SHARED = (
    f"ukpga/2020/17/section/2/{BASE}",
    f"ukpga/2020/9/section/1/{BASE}",
    f"ukpga/2020/9/schedule/1/{BASE}",
)
DRAFT_HASH = "682fe8ae2c0980244d77d69918936c3f4cc09df3d261328d175492da82440dee"
ACT_HASH = "ff6e79cca7e5b5d21c71656b8d95a5ff9953c5cb6655111c3619ada346d459ad"
SHARED_DIGESTS = {
    SHARED[0]: "0f647c137d05f36accebb20df60f7691d6e10268cd09a3c7b3f9c7ea2322ca86",
    SHARED[1]: "3154b622d19762e351317b7968a3b0b8b97a5c2ec04740d96a11f30cd93470d7",
    SHARED[2]: "efa444d65c145c60e695699dc23f41ff1eeee3c6140b05640f6907077a3f2b17",
}
NS = "{http://www.legislation.gov.uk/namespaces/legislation}"
DC = "{http://purl.org/dc/elements/1.1/}"
OLD_DISPOSAL = (
    "An order under section 12(1)(b) of the Powers of Criminal Courts (Sentencing) Act 2000 "
    "(conditional discharge)"
)
NEW_DISPOSAL = "An order for conditional discharge as defined in section 80 of the Sentencing Act 2020."


def require(ok, message):
    if not ok:
        raise ValueError(message)


def one(rows, name):
    rows = list(rows)
    require(len(rows) == 1, f"Expected one {name}, found {len(rows)}")
    return rows[0]


def words(el):
    return " ".join("".join(el.itertext()).split())


def read_evidence(folder, keys, standalone=False):
    manifest = json.loads((folder / "manifest.json").read_text())
    if standalone:
        require(set(keys) == set(manifest), "Unexpected captures")
    for key in keys:
        rec = manifest[key]
        filename = key.replace("/", "-") + ".xml.gz"
        require(
            rec["url"] == HOST + key + "/data.xml"
            and rec["http"] == 200
            and not rec.get("failure")
            and datetime.fromisoformat(rec["observed"]).utcoffset() is not None
            and rec["file"] == filename,
            f"Unverified receipt for {key}",
        )
        if key in SHARED_DIGESTS:
            require(rec["sha256"] == SHARED_DIGESTS[key], f"Shared capture differs: {key}")
        yield key, checked_xml(folder / filename, key, rec["sha256"])


def checked_xml(path, key, digest):
    raw = gzip.decompress(path.read_bytes())
    require(sha256(raw).hexdigest() == digest, f"Capture changed: {key}")
    root = ET.fromstring(raw)
    identifier = one(root.iter(DC + "identifier"), "document identifier")
    host = HOST.replace("https:", "http:")
    instrument = "/".join(key.split("/")[:3])
    require(
        root.tag == NS + "Legislation"
        and root.get("IdURI") == host + "id/" + instrument
        and root.get("DocumentURI") == host + instrument + "/" + key.rsplit("/", 1)[-1]
        and identifier.text == host + key,
        f"Different target returned: {key}",
    )
    return root


def rate(xml):
    """Read table 2 in the substituted schedule. Table 3 has the same amounts."""
    key = one(xml.iter(DC + "identifier"), "table source").text.split(".gov.uk/")[-1]
    locations = {
        "uksi/2019/985/made": ("schedule", "Number", OLD_DISPOSAL),
        "uksi/2020/310/made": ("article-2", "Number", OLD_DISPOSAL),
        "uksi/2022/584/made": ("regulation-2", "Title", NEW_DISPOSAL),
        f"uksi/2012/1696/{BASE}": ("schedule", "Title", NEW_DISPOSAL),
    }
    require(key in locations, "Unrecognised table source")
    anchor, heading, expected = locations[key]
    location = one(xml.iterfind(f".//*[@id='{anchor}']"), "schedule location")
    if key.endswith("/made"):
        block = one(location.iter(NS + "BlockAmendment"), "schedule substitution")
        location = one(block.findall(NS + "Schedule"), "substituted schedule")
    body = one(location.findall(NS + "ScheduleBody"), "schedule body")
    tables = body.findall(NS + "Tabular")
    require(
        [words(one(t.findall(NS + heading), "table title")) for t in tables]
        == ["Table 1", "Table 2", "Table 3"],
        "Wrong schedule table labels",
    )
    table = tables[1]
    headings = one(table.findall("./{*}table/{*}thead/{*}tr"), "column headings")
    rows = table.findall("./{*}table/{*}tbody/{*}tr")
    require(
        [words(cell) for cell in headings] == ["Column 1", "Column 2"]
        and len(rows) == 9 and all(len(row) == 2 for row in rows),
        "Wrong adult table layout",
    )
    cells = one(
        ([words(cell) for cell in row] for row in rows if "conditional discharge" in words(row[0])),
        "discharge entry",
    )
    require(cells[0] == expected and re.fullmatch(r"£[1-9][0-9]*", cells[1]), "Adult disposal or currency")
    return dict(disposal=cells[0], pounds=int(cells[1].removeprefix("£")))


def sources():
    draft = one(
        (
            r
            for r in json.loads((RESEARCH / "institutions/data.json").read_text())[
                "drafts"
            ]
            if r["id"] == "DR-SENT-01"
        ),
        "draft",
    )
    require(
        sha256(draft["text"].encode()).hexdigest() == DRAFT_HASH,
        "Reassess revised draft",
    )
    files = dict(read_evidence(HERE / "evidence", LOCATORS, True))
    files.update(read_evidence(RESEARCH / "changes/evidence", SHARED))
    whole = f"ukpga/2020/17/{BASE}"
    files[whole] = checked_xml(
        RESEARCH.parent / "data/raw/ukpga-2020-17.xml.gz", whole, ACT_HASH
    )
    return project(files)


def project(files):
    """Check the scope of the selected words before projecting the recorded passages."""
    whole = f"ukpga/2020/17/{BASE}"
    pins = {}

    def check(key, anchor, *terms):
        item = one(files[key].iterfind(f".//*[@id='{anchor}']"), key + "#" + anchor)
        require(
            words(one(item.findall(NS + "Pnumber"), "printed number")) == anchor.rsplit("-", 1)[-1],
            f"Printed number differs at {anchor}",
        )
        passage = words(item)
        for text in terms:
            require(text in passage, f"Check {key}#{anchor}: missing {text!r}")
        return passage

    def match(key, anchor, *terms):
        passage = check(key, anchor, *terms)
        pins.setdefault(key, {})[anchor] = sha256(passage.encode()).hexdigest()

    entry, sweep, exceptions = SHARED
    for section in ("2", "42", "43", "416"):
        fragment = f"ukpga/2020/17/section/{section}/{BASE}"
        address = "section-" + section
        require(check(whole, address) == check(fragment, address), "Whole Act and fragment differ at " + address)
    check(entry, "section-2-1", "The Sentencing Code does not apply where")
    check(entry, "section-2-2", "continues on and after that date to have effect")
    check(sweep, "section-1-5", "Subsection (3) is also subject to")
    check(sweep, "section-1-5-a", "Schedule 1 (exceptions)")
    check(sweep, "section-1-7", "have effect subject to subsections (3) to (6)")
    schedule = words(one(files[exceptions].iterfind(".//*[@id='schedule-1']"), "exceptions schedule"))
    require("Nothing in section 1 alters the effect of any of the following" in schedule
            and "2020/310" not in schedule and "(Surcharge) (Amendment) Order 2020" not in schedule,
            "Reassess the two exception routes")
    check(whole, "schedule-24-paragraph-406", "section 42 of the Sentencing Code")
    check(whole, "schedule-24-paragraph-407-3", "In Table 2")
    check(whole, "schedule-24-paragraph-407-3-a", "section 12(1)(b) of the Powers of Criminal Courts")
    check(whole, "schedule-24-paragraph-447", "have effect only where the offender is convicted")
    check(whole, "section-42-3", "insufficient means", "the court must reduce the surcharge accordingly")
    check(whole, "section-42-5-a", "discharges the person absolutely")
    check(whole, "section-80-1", "order for conditional discharge")
    check(whole, "section-80-2-b", "mandatory sentence requirement")
    match(entry, "section-2-1", "convicted of an offence before 1 December 2020")
    match(entry, "section-2-2-a", "for an offence of which the person was convicted")
    match(entry, "section-2-2-b", "in relation to a sentence passed")
    match(
        entry,
        "section-2-3",
        "treat the person as just convicted",
        "does not mean that subsection (2) no longer applies",
    )
    match(sweep, "section-1-2", "on or after the consolidation date")
    match(
        sweep,
        "section-1-3",
        "transition time had instead fallen before the trigger event",
    )
    match(sweep, "section-1-5-b", "regulations made by the Secretary of State")
    match(
        exceptions,
        "schedule-1-paragraph-6",
        "2019/985",
        "so far as it relates to article 2(b)",
    )
    match(whole, "schedule-24-paragraph-406-b", "article 4(1) and (2)")
    match(whole, "schedule-24-paragraph-407-3-a", "section 80 of the Sentencing Code")
    match(
        whole,
        "schedule-24-paragraph-447",
        "on or after 1 December 2020",
        "paragraphs 404 to 407",
    )
    match(f"ukpga/2020/17/section/416/{BASE}", "section-416-1", "1 December 2020")
    match(f"ukpga/2020/17/section/42/{BASE}", "section-42-3", "if necessary to nil")
    match(
        f"ukpga/2020/17/section/43/{BASE}", "section-43-1", "may specify by regulations"
    )
    match(
        f"ukpga/2020/9/section/5/{BASE}",
        "section-5-3",
        "immediately before the consolidation date",
        "convicted on or after that date",
    )
    match("uksi/2020/1236/made", "regulation-2", "section 416(1)", "1st December 2020")
    match(
        "uksi/2020/1236/made",
        "regulation-4-1",
        "subsection (1) of section 2",
        "1 December 2020",
    )
    match(
        "uksi/2020/1081/made",
        "regulation-2",
        "Section 1(3)",
        "does not affect",
        "article 3 of the Criminal Justice Act 2003 (Surcharge) (Amendment) Order 2020",
    )
    match("uksi/2012/1696/made", "article-4-1", "aged over 18")
    current = f"uksi/2012/1696/{BASE}"
    for n, disposal in ((1, "a single disposal"), (2, "more than one disposal")):
        check(current, f"article-4-{n}", disposal + " described in column 1 of table 2",
              "every one of those offences was committed when that individual was aged 18 or over",
              "section 42 of the Sentencing Code")
    match(current, "article-4-1", "table 2", "aged 18 or over")
    match(current, "article-4-2-a", "is the same, that amount")
    match("uksi/2019/985/made", "article-2-a", "over 18", "18 or over")
    figures = []
    for key, kind, reference, day, amount in (
        ("uksi/2019/985/made", "article", "28th June 2019", "2019-06-28", 21),
        ("uksi/2020/310/made", "article", "14th April 2020", "2020-04-14", 22),
        ("uksi/2022/584/made", "regulation", "16th June 2022", "2022-06-16", 26),
    ):
        match(key, kind + "-1", "into force on " + reference)
        match(key, kind + "-2", "Schedule substitute")
        cited, instrument = ("article", "this Order") if kind == "article" else ("Regulation", "these Regulations")
        check(key, kind + "-3", f"The amendments made by {cited} 2 do not apply where, "
              f"after the coming into force of {instrument}, a court deals with a person for—")
        match(key, kind + "-3-a", "a single offence committed before")
        match(key, kind + "-3-b", "at least one of which was committed before")
        row = rate(files[key])
        require(row["pounds"] == amount, f"Wrong table amount for {key}")
        figures.append(dict(key=key, start=day, **row))
    require(rate(files[current])["pounds"] == 26, "Consolidated table differs")
    require(set(pins) == set(files), "Unexamined source")
    return dict(draft_sha256=DRAFT_HASH, selected_provisions=pins, schedules=figures)
