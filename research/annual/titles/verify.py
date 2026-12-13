"""Replay the title screens offline, using only the annual feeds and as-enacted CLML."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import gzip
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
import sys
import unicodedata
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from register import FRAME, LEG, SITE, registers, require

YEAR = r"(?:1[0-9]{3}|20[0-9]{2})"
DATES = re.compile(rf"\b{YEAR}\b")
ENDING = re.compile(rf"\bAct(?: \(Northern Ireland\))? ({YEAR})\b")
# Exclude lead-ins seen in the collection, such as "In Schedule A1 to the".
INITIAL = r"(?!(?:Act|Application|Estimates?|In|Part|Scheduled?|Section|The|[IVX]+)\b)[A-Z][A-Za-z’'.-]*"
WORD = r"[A-Z][A-Za-z0-9’'.-]*"
GROUP = r"\([A-Za-z0-9’'., -]{1,90}\)"
CONNECTOR = r"and|of|the|in|for|to|on|with|from|at|as|or|etc\.?"
# Allow an embedded year before a parenthesised name, as in the 2015 (Extension) Act.
PREFIX = re.compile(
    rf"(?<![\w’']){INITIAL}(?:,? (?:{WORD}|{GROUP}|{YEAR}(?= \([A-Z]))|, and| (?:{CONNECTOR}))*,? $"
)
SECTION = re.compile(r"\b[Ss]ection ([0-9]+[A-Z]*)(?:\([0-9A-Za-z]+\))* of (?:the )?$")
WIDER = re.compile(SECTION.pattern.removesuffix("$") + "(" + PREFIX.pattern.removesuffix("$")
                   + ")(" + YEAR + r")\b")


@dataclass(frozen=True)
class Mention:
    act: str
    unit: str
    ordinal: int
    block: bool
    name: str
    year: str
    section: str

    def pin(self):
        return [self.act, self.unit, self.ordinal, self.block]


@dataclass
class Reading:
    texts: int = 0
    endings: int = 0
    mentions: list[Mention] = field(default_factory=list)
    wider: list[Mention] = field(default_factory=list)
    finance: list = field(default_factory=list)
    slip: dict = field(default_factory=dict)
    years: dict = field(default_factory=dict)
    opening: dict = field(default_factory=dict)
    amendments: dict = field(default_factory=lambda: defaultdict(list))
    outside: dict = field(default_factory=lambda: defaultdict(set))


def read(root, act):
    """Count Text once. Keep the enclosing Act's address inside a quotation."""
    result = Reading()

    def walk(node, unit="", block=False, amend=None, container=""):
        if node.tag == LEG + "Schedule" and not block:
            container = node.get("id", "schedule")
        if node.tag == LEG + "P1" and node.get("DocumentURI") and not block:
            unit = node.attrib["id"]
            require(unit not in result.years, "Duplicate provision in " + act)
            result.years[unit] = set()
            if act.startswith("asc/"):
                para = node.find(LEG + "P1para")
                require(para is not None and len(para) > 0, "Missing Welsh provision body")
                result.opening[unit] = para[0].tag.removeprefix(LEG)
        if node.tag in (LEG + "BlockAmendment", LEG + "BlockExtract"):
            block = True
        if node.tag == LEG + "BlockAmendment" and amend is None:
            amend = []
            result.amendments[unit].append(amend)
        if node.tag == LEG + "Text":
            require(node.find(".//" + LEG + "Text") is None, "Nested Text")
            result.texts += 1
            text = " ".join(unicodedata.normalize("NFKC", "".join(node.itertext())).split())
            years = result.years[unit] if unit else result.outside[container]
            years.update(DATES.findall(text))
            for match in WIDER.finditer(text):
                if not ENDING.search(match[0]):
                    result.wider.append(Mention(act, unit or container, result.texts, block,
                                                match[2].rstrip(), match[3], match[1]))
            if act == "ukpga/2025/8" and unit == "section-37":
                for link in node.iter(LEG + "InternalLink"):
                    if "".join(link.itertext()) == "section 845E":
                        result.finance.append([result.texts, link.get("Ref"), text.split(",")[0]])
            for ending in ENDING.finditer(text):
                result.endings += 1
                before = text[:ending.start()]
                title = PREFIX.search(before)
                if not title:
                    continue
                name = title[0] + ending[0][:-5]
                sec = SECTION.search(before[:title.start()])
                result.mentions.append(Mention(act, unit or container, result.texts, block, name,
                                               ending[1], sec[1] if sec else ""))
                if amend is not None:
                    amend.append(name + " " + ending[1])
            return
        for child in node:
            walk(child, unit, block, amend, container)

    primary = root.find(LEG + "Primary")
    require(primary is not None and primary.find(LEG + "Body") is not None, "Missing body " + act)
    for child in primary:
        if child.tag in (LEG + "Body", LEG + "Schedules"):
            walk(child)
    for _, ref, _ in result.finance:
        targets = list(primary.iterfind(f".//*[@id='{ref}']"))
        require(len(targets) == 1 and targets[0].findtext(LEG + "Pnumber") == "845E",
                "Recheck the destination in Finance Act 2025 s 37")
    return result


def check_slip(key, root):
    """The two correction slips were read manually. Verify their files and loci."""
    number = key.split("/")[2]
    folder = HERE / "slips"
    log = json.loads((folder / "manifest.json").read_text())
    item = log[f"asc-{number}.pdf"]
    slip, = root.findall(".//{*}CorrectionSlip")
    require(item["url"] == slip.get("URI").replace("http:", "https:") and item["http"] == 200
            and item["file"] == f"asc-{number}.pdf.gz", "Wrong correction slip")
    data = gzip.decompress((folder / item["file"]).read_bytes())
    require(data.startswith(b"%PDF-") and sha256(data).hexdigest() == item["sha256"],
            "Changed correction slip")
    if number == "1":
        locus = root.find('.//*[@id="section-24-3"]')
        labels = [" ".join("".join(t.itertext()).split()).split(",")[0] for t in locus.iter(LEG + "Text")]
    else:
        labels = [root.find('.//*[@id="schedule-3"]').findtext(LEG + "Reference")]
    return dict(date=slip.get("Date"), sha256=item["sha256"], xml=labels,
                listed_bytes=int(slip.get("Size")), observed_bytes=len(data))


def source(key, manifest):
    item = manifest[key]
    require(item["http"] == 200 and item["url"] == SITE + key + "/data.xml"
            and item["file"] == key.replace("/", "-") + ".xml.gz", "Capture mismatch " + key)
    raw = gzip.decompress((HERE.parent / "evidence" / item["file"]).read_bytes())
    require(sha256(raw).hexdigest() == item["sha256"], "Changed bytes " + key)
    root = ET.fromstring(raw)
    require(root.get("DocumentURI") == SITE.replace("https:", "http:") + key, "Wrong text " + key)
    act = key.split("/enacted")[0]
    reading = read(root, act)
    if act in ("asc/2025/1", "asc/2025/3"):
        reading.slip = check_slip(key, root)
    return reading


def one_edit(a, b):
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) < len(b):
        a, b = b, a
    return len(a) == len(b) + 1 and any(a[:i] + a[i + 1:] == b for i in range(len(a)))


def buckets(rows, key):
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    return groups


def multiple(groups):
    return {key: rows for key, rows in sorted(groups.items()) if len({r.year for r in rows}) > 1}


def screens(rows):
    names = buckets(rows, lambda r: r.name)
    families = multiple(names)
    within = multiple(buckets(rows, lambda r: (r.name, r.act)))
    numbered = [r for r in rows if r.section]
    sections = multiple(buckets(numbered, lambda r: (r.name, r.section)))
    inside = multiple(buckets(numbered, lambda r: (r.name, r.section, r.act)))
    same_year = buckets(rows, lambda r: r.year)
    near = []
    trials = 0
    for year, mentions in sorted(same_year.items()):
        by_name = buckets(mentions, lambda r: r.name)
        for a, b in combinations(sorted(by_name), 2):
            trials += 1
            if one_edit(a, b):
                near.append(dict(year=year, names={n: [r.pin() for r in by_name[n]] for n in (a, b)}))
    counts = dict(mentions=len(rows), names=len(names), name_years=len({(r.name, r.year) for r in rows}),
                  multiple_years=len(families), within_one_act=len({n for n, act in within}),
                  name_act_pairs=len(within), immediate_sections=len(numbered),
                  distinct_name_sections=len({(r.name, r.section) for r in numbered}),
                  multiple_year_sections=len(sections), multiple_year_section_act_groups=len(inside),
                  same_year_pairs=trials, one_edit=len(near))
    return dict(counts=counts,
                different_years={n: dict(years=dict(sorted(Counter(r.year for r in rr).items())),
                                         together=[act for name, act in within if name == n])
                                 for n, rr in families.items()},
                same_section=[dict(name=n, section=s, years={y: [r.pin() for r in rr if r.year == y]
                                                             for y in sorted({r.year for r in rr})})
                              for (n, s), rr in sections.items()],
                one_edit=near)


def annual_names(feeds, english):
    available = {key.split("/")[1] for key in feeds}
    index = {t for feed in feeds.values() for act in feed for t in act["titles"]}
    out = {}
    for year in sorted(available):
        rows = [r for r in english if r.year == year]
        titles = buckets(rows, lambda r: r.name + " " + r.year)
        out[year] = dict(mentions=len(rows), names=len(titles),
                         unmatched={t: [r.pin() for r in rr] for t, rr in titles.items() if t not in index})
    self_names = {(r.act, r.name + " " + r.year) for r in english}
    out["self_title_misses"] = [a["id"] for key in FRAME for a in feeds[key]
                                if (a["id"], a["titles"][0]) not in self_names]
    return out


def wider_check(english):
    rows = [m for r in english.values() for m in r.wider]
    names = buckets(rows, lambda r: r.name + " " + r.year)
    initials = {t: len(group) for t, group in names.items() if group[0].name.isupper()}
    return dict(occurrences=len(rows), names=len(names), initials=initials,
                others={t: [m.pin() for m in group] for t, group in names.items() if t not in initials},
                finance_845E=english["ukpga/2025/8"].finance)


def bilingual(en, cy):
    units = sorted(en.years.keys() | cy.years.keys())
    unpaired = sorted(en.years.keys() ^ cy.years.keys())
    differences = {u: [sorted(en.years[u]), sorted(cy.years[u])] for u in units
                   if u not in unpaired and en.years[u] != cy.years[u]}
    openings = {u: [en.opening[u], cy.opening[u]] for u in units
                if u not in unpaired and en.opening[u] != cy.opening[u]}
    not_aligned = {}
    mismatch = []
    counts = Counter()
    for unit in sorted(en.amendments.keys() | cy.amendments.keys()):
        a, b = en.amendments[unit], cy.amendments[unit]
        if not unit or len(a) != len(b):
            not_aligned[unit] = [len(a), len(b)]
            continue
        for i, (left, right) in enumerate(zip(a, b), 1):
            counts["pairs"] += 1
            if left and right:
                counts["both"] += 1
                if left != right:
                    mismatch.append(dict(unit=unit, block=i, english=left, welsh=right))
            elif left or right:
                counts["english_only" if left else "welsh_only"] += 1
    with_years = sum(bool(en.years.get(u) or cy.years.get(u)) for u in units)
    return dict(units=len(units), unpaired=unpaired, with_years=with_years,
                different_years=differences, different_openings=openings,
                outside_units=[{k: sorted(v) for k, v in r.outside.items()} for r in (en, cy)],
                blocks=dict(counts), unpaired_blocks=not_aligned, different_titles=mismatch,
                welsh_texts=cy.texts, welsh_english_endings=cy.endings, welsh_recovered=len(cy.mentions))


def results():
    feeds = registers()
    manifest = json.loads((HERE.parent / "evidence" / "manifest.json").read_text())
    frame = [a["id"] for key in FRAME for a in feeds[key]]
    english = {act: source(act + "/enacted", manifest) for act in frame}
    welsh = {a["id"]: source(a["id"] + "/enacted/welsh", manifest) for a in feeds["asc/2025"]}
    rows = [m for r in english.values() for m in r.mentions]
    full = screens(rows)
    reduced = screens([m for m in rows if not m.block])
    return dict(english_acts=len(english), english_texts=sum(r.texts for r in english.values()),
                english_endings=sum(r.endings for r in english.values()),
                pin_fields=["act", "unit", "text_ordinal", "in_block"],
                **full, without_blocks=dict(counts=reduced["counts"],
                                            same_section=reduced["same_section"], one_edit=reduced["one_edit"]),
                feed_checks=annual_names(feeds, rows), wider=wider_check(english),
                slips={act: [english[act].slip, cy.slip] for act, cy in welsh.items() if cy.slip},
                bilingual={act: bilingual(english[act], cy) for act, cy in welsh.items()})


def check(save=False):
    report = results()
    evidence = HERE / "results.json"
    rendered = json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if save:
        evidence.write_text(rendered, encoding="utf-8")
    require(evidence.read_text(encoding="utf-8") == rendered, "Short title results changed")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true", help="Replace the derived report after review")
    print(check(parser.parse_args().save)["counts"])
