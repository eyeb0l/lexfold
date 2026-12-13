"""Identify the releases and reconstruct the matched request and outcome counts."""

from __future__ import annotations

import csv
from dataclasses import astuple, dataclass
from datetime import datetime
from fractions import Fraction
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from capture import (
    DATA,
    FIELDS,
    GOV,
    HERE,
    LABELS,
    QUARTERS,
    SERIES,
    TNA,
    read_csv,
    require,
    unique,
)

ARCHIVE = "National Archives"
OLD = "Department for Levelling Up, Housing and Communities"
NEW = "Ministry of Housing, Communities and Local Government"
ORIGINAL = "4e5bca14b399d2e8b612bf4b198036dea427434422b552e6660602c34ba62e96"
PARENT = "Body included in monitoring by parent department"


def canonical(body):
    return NEW if body == OLD else body


def integer(value):
    # The earliest CSV serialises counts as decimals, e.g. 52.0.
    require(
        re.fullmatch(r"(0|[1-9][0-9]*)(?:\.0+)?", value), f"Unexpected count {value!r}"
    )
    return int(value.split(".")[0])


@dataclass(frozen=True)
class Counts:
    """The count columns from worksheets 1, 3 and 5, including the two audit repeats."""

    received: int
    processed: int
    held: int
    pending: int
    eir: int
    eligible: int
    met: int
    extended: int
    late: int
    denominator: int
    advice: int
    absent: int
    resolvable: int
    full: int
    partial: int
    withheld: int
    unanswered: int

    @property
    def timely(self):
        return self.met + self.extended

    @property
    def rate(self):
        return Fraction(self.timely, self.eligible)

    def check(self, key):
        require(
            self.received == self.processed + self.pending + self.held
            and self.eir <= self.received
            and self.eligible == self.received - self.held
            and self.eligible == self.timely + self.late == self.denominator
            and self.eligible == self.advice + self.absent + self.resolvable
            and self.resolvable
            == self.full + self.partial + self.withheld + self.unanswered
            and self.unanswered == self.pending,
            f"Counts disagree for {key}",
        )
        require(
            self.met <= self.processed, f"Check the extra closing assumption for {key}"
        )


def total(rows):
    return Counts(*map(sum, zip(*(astuple(r) for r in rows), strict=True)))


def extract(raw, periods):
    selected = {q: {} for q in periods}
    for row in read_csv(raw):
        q, body = row[:2]
        if q not in selected:
            continue
        key = canonical(body)
        require(
            key and key not in selected[q], f"Duplicate or empty body name: {q} {body}"
        )
        counts = Counts(*map(integer, row[2:11] + row[13:21]))
        counts.check((q, body))
        require(
            q.isdigit() or counts.eligible > 0,
            f"Zero quarterly denominator: {q} {body}",
        )
        selected[q][key] = (body, counts)
    require(all(selected.values()), "Missing period")
    return selected


def plain(node):
    return " ".join("".join(node.itertext()).split())


def tables(raw):
    doc = ET.fromstring(raw)
    result = {}
    for t in doc.findall(".//{*}table"):
        label = t.attrib["{urn:oasis:names:tc:opendocument:xmlns:table:1.0}name"]
        require(label not in result, f"Duplicate worksheet {label}")
        result[label] = t
    return result


def cells(table):
    value = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}value"
    for row in table.iterfind(".//{*}table-row"):
        yield [cell.get(value) or plain(cell) for cell in row]


def check_workbook(raw, quarter, observed):
    """Check every body and published aggregate against the release's workbook."""
    book = tables(raw)
    notes = dict(
        (r[0], r[1]) for r in cells(book["Notes"]) if len(r) > 1 and r[0].isdecimal()
    )
    require(
        "30-day deadline" in notes["6"] and "National Archives" in notes["6"],
        f"Check archival timing basis in {quarter}",
    )
    month = unique(re.findall(r"during (\w+ \d{4})", notes["1"]), "return month")
    expected = {name: astuple(c) for name, c in observed.values()}
    expected["All monitored bodies"] = astuple(total(c for _, c in observed.values()))
    for sheet, lo, hi in (
        ("1_Status_table", 0, 5),
        ("3_Timeliness", 5, 9),
        ("5_Outcomes_table", 9, 17),
    ):
        retrieved = {}
        for row in cells(book[sheet]):
            if len(row) < 2 or not row[1].isdigit():
                continue
            key = re.sub(r"\s*\[note[^\]]*\]", "", row[0], flags=re.I).strip()
            if key in ("Departments of State", "Other monitored bodies"):
                continue
            require(key not in retrieved, f"Duplicate {key} on {sheet}")
            retrieved[key] = tuple(map(integer, row[1 : 1 + hi - lo]))
        require(
            retrieved == {k: v[lo:hi] for k, v in expected.items()},
            f"Workbook differs from CSV: {quarter}, {sheet}",
        )
    return month


def parent_lists(raw):
    table = ET.fromstring(raw)
    links = set()
    parent = None
    for row in table.findall(".//tbody/tr"):
        name, role = map(plain, row)
        if role == "Department of State":
            parent = canonical(re.sub(r" \(\w+\)$", "", name))
        elif role == PARENT:
            require(
                parent and (parent, name) not in links, "Check parent/agency mapping"
            )
            links.add((parent, name))
        else:
            require(
                role
                in {
                    "Other monitored body",
                    "Body monitored separately from parent department",
                    "Unmonitored body",
                },
                f"Unexpected scope label {role}",
            )
    require(links, "No agencies found")
    return links


def movements(bindings):
    changes = []
    for early, late in zip(QUARTERS, QUARTERS[1:]):
        before, after = bindings[early], bindings[late]
        for parent, name in sorted(before ^ after):
            changes.append(
                dict(
                    quarter=late,
                    parent=parent,
                    body=name,
                    listed=(parent, name) in after,
                )
            )
    return changes


def read_file(item):
    name = item["file"]
    require(Path(name).name == name and name.endswith(".gz"), "Invalid evidence name")
    raw = gzip.decompress((DATA / name).read_bytes())
    require(sha256(raw).hexdigest() == item["sha256"], f"Changed archive member {name}")
    require(
        datetime.fromisoformat(item["observed"]).tzinfo is not None,
        "Missing timestamp zone",
    )
    return raw


def publication(rec, quarter=None):
    name = LABELS[quarter] if quarter else "annual-2025"
    path = SERIES + name
    entry = rec["publication"]
    info = json.loads(read_file(entry))
    require(
        rec["page"] == GOV + path
        and entry["url"] == GOV + "/api/content" + path
        and entry["raw_sha256"] == entry["sha256"]
        and info["base_path"] == path
        and info["first_published_at"][:10] == rec["published"]
        and info["public_updated_at"][:10] == rec["updated"],
        f"Check release {path}",
    )
    attachments = info["details"]["attachments"]
    for kind in ("workbook", "data") if quarter else ("workbook",):
        url = rec[kind]["url"]
        asset = unique((a for a in attachments if a["url"] == url), url)
        require(asset["file_size"] == rec[kind]["raw_bytes"], "Check attachment size")
    if quarter:
        require(
            any(
                a["url"].startswith(path + "/")
                and GOV + "/api/content" + a["url"] == rec["scope"]["url"]
                for a in attachments
            ),
            "Unmatched bulletin",
        )


def annual_change(entry, annual):
    publication(entry)
    rows = cells(tables(read_file(entry["workbook"]))["Full_Revisions"])
    changed = {
        r[2]: (integer(r[5]), integer(r[6]))
        for r in rows
        if len(r) >= 7 and r[3] == "HM Land Registry" and r[4] == "Total"
    }
    old, new = changed["Requests where 20-day deadline met"]
    before, after = changed["Requests with a late response (i.e. deadline missed)"]
    counts = annual["2025"]["HM Land Registry"][1]
    require(
        new == counts.met and after == counts.late and new - old == before - after,
        "Recheck the revised annual totals",
    )
    return dict(
        body="HM Land Registry", year=2025, met=[old, new], late=[before, after]
    )


def own_series(entry, panel):
    require(entry["url"] == TNA, "Check the external table address")
    tables = ET.fromstring(read_file(entry))
    parsed = []
    for table, title in zip(
        tables,
        (
            "Requests received (2025)",
            "Percentage meeting deadline or with permitted extension (2025)",
        ),
        strict=True,
    ):
        require(plain(table.find("caption")) == title, "Check type table year and unit")
        header = list(map(plain, table.find(".//thead/tr")))
        require(
            header
            == [
                "Request type",
                "January–March",
                "April–June",
                "July–September",
                "October-December",
            ],
            "Changed quarter order at The National Archives",
        )
        rows = {
            plain(row[0]): list(map(plain, row[1:]))
            for row in table.findall(".//tbody/tr")
        }
        keys = (
            "MOD service records",
            "Other archival records",
            "Corporate requests",
            "All requests",
        )
        require(tuple(rows) == keys, "Unexpected type breakdown")
        parsed.append(rows)
    result = []
    for i in range(4):
        q = f"Q{i + 1} 2025"
        values = {
            k: dict(
                received=integer(parsed[0][k][i]),
                percent=integer(parsed[1][k][i].removesuffix("%")),
            )
            for k in keys
        }
        n = values["All requests"]["received"]
        require(
            sum(values[k]["received"] for k in keys[:-1]) == n
            and all(v["percent"] <= 100 for v in values.values()),
            "Check TNA rows",
        )
        result.append(
            dict(
                quarter=q,
                types=values,
                difference_from_cabinet_office=n - panel[q][ARCHIVE].received,
            )
        )
    return result


def historical_check(release, panel):
    require(release["data"]["raw_sha256"] == ORIGINAL, "Check original CSV version")
    path = HERE.parent / "information/evidence/foi-timeliness.csv"
    with path.open(newline="") as handle:
        rows = list(csv.reader(handle))
    require(
        rows[0]
        == ["quarter", "body", "received", "eligible", "met", "extension", "late"],
        "Check the original projection",
    )
    values = [(q, canonical(k), *map(integer, v)) for q, k, *v in rows[1:]]
    expected = [
        (q, k, z.received, z.eligible, z.met, z.extended, z.late)
        for q in ("Q3 2023", "Q3 2024")
        for k, z in panel[q].items()
    ]
    require(sorted(values) == sorted(expected), "Original extract differs")
    return len(expected)


def reconstruct():
    receipts = json.loads((DATA / "manifest.json").read_text())
    releases = receipts["quarterly"]
    require(tuple(releases) == QUARTERS, "Check release sequence")
    names = set()
    final = releases[QUARTERS[-1]]["data"]
    require(final["raw_sha256"] == final["sha256"], "The last CSV must be complete")
    latest = extract(read_file(final), (*QUARTERS, "2024", "2025"))
    panel = {q: {k: v for k, (_, v) in latest[q].items()} for q in QUARTERS}
    first = set(panel[QUARTERS[0]])
    require(
        len(first) == 39
        and ARCHIVE in first
        and all(set(x) == first for x in panel.values()),
        "Review entry, exit or a changed body identifier",
    )
    aliases = []
    differences = []
    bindings = {}
    dates = {}
    comparisons = 0
    offsets = tuple(FIELDS[2:11] + FIELDS[13:21])
    for i, q in enumerate(QUARTERS):
        entry = releases[q]
        publication(entry, q)
        vintage = extract(read_file(entry["data"]), QUARTERS[: i + 1])
        for period, observed in vintage.items():
            require(set(observed) == first, f"Missing body in {q}, {period}")
            for body, (label, values) in observed.items():
                comparisons += 1
                current, counts = latest[period][body]
                if current != label:
                    aliases.append(
                        dict(
                            release=q,
                            period=period,
                            source_name=label,
                            latest_name=current,
                        )
                    )
                if counts != values:
                    altered = {
                        k: [v, w]
                        for k, v, w in zip(
                            offsets, astuple(values), astuple(counts), strict=True
                        )
                        if v != w
                    }
                    differences.append(
                        dict(release=q, period=period, body=body, changes=altered)
                    )
        dates[q] = {
            "publication": entry["published"],
            "returns": check_workbook(read_file(entry["workbook"]), q, vintage[q]),
            "url": entry["page"],
        }
        bindings[q] = parent_lists(read_file(entry["scope"]))
        names.update(label for label, _ in latest[q].values())
    audit = dict(
        original_rows=historical_check(releases["Q3 2024"], panel),
        raw_labels=len(names),
        matched_bodies=len(first),
        release_rows=comparisons,
        fields_per_row=len(offsets),
        reused_labels=aliases,
        count_differences=differences,
        scope_changes=movements(bindings),
        dates=dates,
        archive_types=own_series(receipts["types"], panel),
        annual_correction=annual_change(receipts["annual"], latest),
    )
    annual = {y: [v for _, v in latest[y].values()] for y in ("2024", "2025")}
    return panel, annual, audit
