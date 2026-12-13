"""Reconstruct occurrences, locate them in the reasons and compare every saved edition."""
from __future__ import annotations

from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
import json
import re

from evidence import digest, require, unpack, validate
from grammar import (NEUTRAL, STANDARD_GAPS, SCOTTISH, Neutral, Report,
                     family_id, find_junctions, gap, neutral, report, reports)

# The two headings precede numbered paragraphs and contain their own references.
# In [2026] UKSC 24 the bold material at block 134 is part (a) of paragraph 81.
HEADINGS = {("[2026] UKSC 5", 203): 131, ("[2026] UKSC 25", 283): 125}
DOCKETS = {"2025-30": 4, "2025-43": 5, "2026-8": 2}
# An unusual or incomplete citation is a control for what the test excludes.
# Never substitute a conjectured number in the primary inventory.
ODD = {
    "docket": re.compile(r"(?P<at>UKSC) \d{4}/\d{4}"),
    "report series": re.compile(r"SC \((?P<at>UKSC)\) [0-9]+"),
    "division first": re.compile(r"\[2004\] (?P<at>EWHC) \(Admin\) 2958"),
    "extra volume": re.compile(r"\[2007\] 2 (?P<at>UKHL) 12"),
    "brackets": re.compile(r"\[2017\] (?P<at>EWCA) Civ \[1729\]"),
    "no number": re.compile(r"\[2017\] (?P<at>UKSC);"),
    "broken division": re.compile(r"\[2012\] (?P<at>EWHC) 1444 Admin\)"),
}
MISSED = {
    "2024-1": ("insert", 54, (), ("[1993] PIQR P262",)),
    "2024-2": ("insert", 14, (), ("[1993] 1 Lloyd’s Rep 508",)),
    "2024-29": ("replace", 24, ("[2007]ICR 1006",), ("[2007] ICR 1006",)),
    "2024-33": ("insert", 5, (), ("[1993] 4 All ER 355",)),
}


@dataclass(frozen=True)
class Mark:
    raw: str
    family: str
    status: str
    marker: int
    start: int
    end: int
    n: Neutral | None = None
    r: Report | None = None
    report_start: int | None = None
    report_text: str = ""
    separator: str = ""
    order: str = ""
    joined: bool = False

    @property
    def complete(self):
        return self.status == "pair"

    @property
    def standard(self):
        return self.complete and self.separator in STANDARD_GAPS and not self.joined and (
            self.raw == self.n.label and self.report_text == self.r.label and self.r.series == self.r.variant)

    @property
    def identity(self):
        # The comparison ignores outer spacing and punctuation, never the numbers.
        return (self.status, self.n or self.raw, self.r, self.order)


@dataclass(frozen=True)
class Site:
    key: str
    ordinal: int
    block: int
    pin: str
    opinion: int | None
    writer: str
    page: int | None
    mark: Mark
    through: int | None = None

    @property
    def code(self):
        return f"{self.key}-{self.ordinal:03d}"

    @property
    def n(self):
        return self.mark.n

    @property
    def r(self):
        return self.mark.r


def decode(row):
    part, at, off = unpack(row)
    family = family_id(row[2])

    def new(m, why, **kw):
        return Mark(m[0], family, why, row[0], off+m.start(), off+m.end(), **kw)

    for why, pattern in ODD.items():
        for m in pattern.finditer(part):
            if m.start("at") == at:
                return [new(m, why)]
    m, = [m for m in NEUTRAL.finditer(part) if m.start("family") == at]
    n = neutral(m)
    require(n, "Unrecognised form")
    items = []
    for _, r, _, p, sep, direction in find_junctions(part, at):
        joined = bool(re.match(r"(?:per|the|at)\b", part[p.end():]))
        items.append(new(m, "division omitted, paired" if n.missing else "pair",
                         n=n, r=r, report_text=p[0], report_start=off+p.start(),
                         order=direction, separator=sep, joined=joined))
    if items:
        return items
    for p in SCOTTISH.finditer(part):
        if gap(part, m.end(), p.start()):
            return [new(m, "bare report year", n=n, r=report(p), report_text=p[0],
                        report_start=off+p.start(), order="NR", separator=part[m.end():p.start()])]
    return [new(m, "division omitted" if n.missing else "unpaired", n=n)]


def extract(book):
    projected = {at: form for at, form in book["forms"] + book["sc"]}
    require(len(projected) == len(book["forms"]) + len(book["sc"]), "Competing report locations")
    joins, out = [], []
    for row in book["markers"]:
        hits = decode(row)
        # Keep both sides of an alternating chain in the grammar. If one ever
        # occurs here, review it before assigning one marker ordinal per row.
        require(len(hits) == 1, "Review chain of citations")
        hit, = hits
        if hit.r:
            require(projected.get(hit.report_start) == hit.report_text, "Report-first and marker scans disagree")
            if hit.status != "bare report year":
                joins.append([hit.marker, hit.report_start])
        out.append(hit)
    require(digest(json.dumps(joins)) == book["junction_sha256"], "Full and masked pairs differ")
    return out


def locate(cite, block, by, positions):
    for i, bounds in enumerate(by["bylines"], 1):
        if not bounds["heading"] < block <= bounds["text_end"]:
            continue
        h = HEADINGS.get((cite, block))
        if h:
            require(positions[h] == block+1 and bounds["first"] <= h <= bounds["last"],
                    "Check section heading")
            pin = "heading before " + str(h)
        else:
            numbers = [k for k, v in positions.items() if bounds["first"] <= k <= bounds["last"] and v <= block]
            require(numbers, "No preceding paragraph in this opinion")
            pin = str(max(numbers))
        return pin, i, " / ".join(bounds["authors"])
    role, = [name for start, end, name in by["omitted"] if start <= block <= end]
    return role, None, ""


def html_sites(cite, entry, book, positions, url, key):
    bounds = entry["variants"].get(url, entry)
    sites = []
    for i, mark in enumerate(extract(book), 1):
        block = bisect_right(book["starts"], mark.marker)
        pin, opinion, writer = locate(cite, block, bounds, positions)
        if pin == "front matter":
            require(mark.raw == cite and not mark.r, "Check front matter")
        first = min(mark.start, mark.report_start if mark.r else mark.start)
        last = max(mark.end, mark.report_start + len(mark.report_text) if mark.r else mark.end)
        require(bisect_right(book["starts"], first) == block == bisect_right(book["starts"], last-1),
                "Citation spans HTML blocks")
        sites.append(Site(key, i, block, pin, opinion, writer, None, mark))
    return sites


def match_pdf(sites, pdf, key):
    records = extract(pdf)
    extra = DOCKETS.get(key, 0)
    require(all(m.status == "docket" for m in records[:extra]), "Incorrect PDF opening matter")
    body = iter(records[extra:])
    final = []
    for site in sites:
        if site.pin == "front matter":
            final.append(site)
            continue
        m = next(body)
        require(site.mark.identity == m.identity, f"PDF citation disagrees at {site.code}")
        first = min(m.start, m.report_start if m.r else m.start)
        last = max(m.end, m.report_start + len(m.report_text) if m.r else m.end)
        page = 1 + bisect_right(pdf["starts"], first)
        end = 1 + bisect_right(pdf["starts"], last-1)
        final.append(replace(site, page=page, through=end if end != page else None))
    require(not list(body), "Extra PDF citations")
    return final


def compare_forms(html, pdf, key):
    a, b = [[literal for _, literal in doc["forms"]] for doc in (html, pdf)]
    diff = [(kind, i, tuple(a[i:j]), tuple(b[k:l]))
            for kind, i, j, k, l in SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
            if kind != "equal"]
    require(diff == ([MISSED[key]] if key in MISSED else []), "Report-only differences at " + key)
    return diff


def all_sites(data, refs):
    choices, reg, locations, html, papers = refs
    require(set(data["html"]) == {p["sha256"] for d in html.values() for p in d.values()}
            and set(data["pdf"]) == set(choices), "Missing edition")
    out, editions, discrepancies, forms = [], [], {}, Counter()
    for cite, source in choices.items():
        key = source["key"]
        pdf = data["pdf"][cite]
        r = papers[cite]["reading"]
        validate(pdf, r["pages"]-1, r["characters"]-pdf["cover_length"]-1)
        for order, url in enumerate(source["html"], 1):
            p = html[cite][url]
            doc = validate(data["html"][p["sha256"]], p["blocks"], p["characters"])
            require(doc["sha256"] == p["sha256"], "Edition identity")
            rows = html_sites(cite, reg[cite], doc, locations[url], url, key)
            differences = compare_forms(doc, pdf, key)
            if order == 1:
                primary = rows
                out.extend(match_pdf(rows, pdf, key))
                if differences:
                    discrepancies[key] = differences
                for _, literal in doc["forms"]:
                    (_, f), = list(reports(literal))
                    forms[f.series] += 1
            else:
                require(len(rows) == len(primary), "Different numbers of HTML references")
                for site, other in zip(rows, primary):
                    require((site.pin, site.writer, site.opinion, site.mark.identity) ==
                            (other.pin, other.writer, other.opinion, other.mark.identity),
                            f"Conflicting HTML locations at {site.code}")
            editions.append(dict(citation=cite, order=order, url=url, sha256=p["receipt"]["sha256"],
                                 body=doc["sha256"], markers=len(rows), reports=len(doc["forms"]),
                                 pairs=sum(a.mark.complete for a in rows), pdf=source["pdf"],
                                 pdf_sha256=papers[cite]["document"]["sha256"],
                                 pdf_markers=len(pdf["markers"]), pdf_reports=len(pdf["forms"])))
    return out, editions, discrepancies, forms
