"""Compare the offline readings with the archived as-enacted XHTML, without a browser."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
DISPLAY = HERE.parent
SITE = HERE.parents[3] / "site"
PUBLISHER = "https://www.legislation.gov.uk/"
XHTML = "{http://www.w3.org/1999/xhtml}"
TABLE = set("table caption colgroup col thead tbody tfoot tr th td".split())
HEADINGS = {f"h{i}" for i in range(1, 7)}
BLOCK = TABLE | HEADINGS | {"div", "p", "ul", "li"}
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
NUMBER = re.compile(r"Leg\w*(?:No|Title|HeadingRef|ArticleRef)")
SELECTOR = re.compile(
    r"#viewLegSnippet > (h[1-6]):nth-of-type\(([1-9]\d*)\) > span\.(\w+):nth-child\(([1-9]\d*)\)"
)
# These descriptions were checked against the six archived GIFs. Five original
# alt attributes simply say "Formula".
ALT = {
    "ukpga_20250008_en_001": "A divided by B",
    "ukpga_20250026_en_001": "(R divided by D) multiplied by 30.42",
    "ukpga_20250026_en_002": "(D divided by T) multiplied by R",
    "ukpga_20250028_en_001": "1 divided by N",
    "ukpga_20250028_en_002": "1 divided by N",
    "ukpga_20250036_en_001": "H multiplied by (D1 divided by D2)",
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def page_name(key):
    match = re.fullmatch(r"([a-z]+)/2025/([1-9]\d*)/enacted(/welsh)?", key)
    need(match, f"Unrecognised edition {key}")
    return f"act-{match[1]}-{match[2]}{'-cy' if match[3] else ''}.html"


def source_panel(raw):
    tree = ET.fromstring(raw)
    panels = tree.findall(".//*[@id='viewLegSnippet']")
    need(tree.tag == XHTML + "html" and len(panels) == 1, "Expected one XHTML legislation panel")
    panel = panels[0]
    for node in panel.iter():
        node.tag = node.tag.removeprefix(XHTML)
    crests = [n for n in panel if "crest" in n.get("class", "").split()]
    need(len(crests) == 1 and crests[0].tag == "p", "Expected one crest")
    for node in list(panel.iter()):
        if node is crests[0] or node.tag in {"script", "nav"}:
            # Drop the contents but retain any following mixed text.
            tail = node.tail
            node.clear()
            node.tail = tail
    return panel


class Reading(HTMLParser):
    """Read the actual HTML serialisation. Reject ambiguous markup and ID collisions."""

    def __init__(self):
        super().__init__()
        self.builder = ET.TreeBuilder()
        self.stack = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        values = {name: value or "" for name, value in attrs}
        need(len(values) == len(attrs), f"Duplicate attribute on {tag}")
        need(tag != "base" and not (tag == "a" and values.get("name")), "Base URL or named anchor")
        if "id" in values:
            name = values["id"]
            need(name and name not in self.ids and not re.search(r"\s", name), f"Empty or duplicate id {name!r}")
            self.ids.add(name)
        self.builder.start(tag, values)
        self.stack.append(tag)
        if tag in VOID:
            self.handle_endtag(tag)

    def handle_startendtag(self, tag, attrs):
        need(tag in VOID or "svg" in self.stack, f"Self-closing HTML {tag}")
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        need(self.stack and self.stack[-1] == tag, f"Mismatched end tag {tag}")
        self.stack.pop()
        self.builder.end(tag)

    def handle_data(self, data):
        if self.stack:
            self.builder.data(data)

    def panel(self, raw, language):
        self.feed(raw.decode("utf-8"))
        self.close()
        need(not self.stack, "Unclosed elements")
        tree = self.builder.close()
        panel = tree.find(".//*[@id='statute']")
        need(panel is not None, "Missing #statute")
        self.outward = {n.get("id"):n for n in tree.iter() if n.get("id","").startswith("note-out-")}
        self.notes = {n.get("id") for n in tree.iter() if n.get("id") in {"repeated-note", "restored-note"}
                      and "".join(n.itertext()).strip()}
        for link in tree.iter("a"):
            href = link.get("href", "")
            if href.startswith("#heading-"):
                need(href[1:] in self.ids, f"No heading for {href}")
        parents = {child: parent for parent in tree.iter() for child in parent}
        ancestors = []
        node = panel
        while node is not None:
            ancestors.append(node)
            node = parents.get(node)
        lang = next((a.get("lang") for a in ancestors if "lang" in a.attrib), "")
        need(lang.lower().split("-")[0] == language, f"Reading language {lang!r}, expected {language}")
        need(all(n.get("lang", language).lower().split("-")[0] == language for n in panel.iter()),
             "Language override inside the reading")
        for node in [*ancestors[1:], *panel.iter()]:
            style = re.sub(r"\s+", "", node.get("style", "").lower())
            need(node.tag not in {"script", "style", "template", "nav", "noscript", "iframe", "picture", "source"}
                 and "hidden" not in node.attrib and "inert" not in node.attrib
                 and node.get("aria-hidden", "").lower() != "true"
                 and "display:none" not in style and "visibility:hidden" not in style,
                 f"Hidden or unexpected element in reading: {node.tag} {node.get('id', '')}")
        return panel


class Positions:
    """Count Unicode characters in document order and retain mixed-content word breaks."""

    def __init__(self, panel):
        self.bounds = {}
        self.block_edges = set()
        self.label_edges = set()
        pieces = []
        pos = 0

        def append(text):
            nonlocal pos
            if text:
                pieces.append(text)
                pos += len("".join(text.split()))

        def visit(node):
            start = pos
            append(node.text)
            for child in node:
                visit(child)
                append(child.tail)
            self.bounds[node] = start, pos
            if node.tag in BLOCK:
                self.block_edges.update((start, pos))
            if any(NUMBER.match(c) for c in node.get("class", "").split()):
                self.label_edges.update((start, pos))

        visit(panel)
        runs = " ".join("".join(pieces).split())
        self.text = runs.replace(" ", "")
        self.gaps = {m.start() - i for i, m in enumerate(re.finditer(" ", runs))}

    def compare(self, local):
        if self.text != local.text:
            i = first_difference(self.text, local.text)
            raise ValueError(f"Text at {i}: {self.text[i:i+32]!r} became {local.text[i:i+32]!r}")
        layout = self.block_edges & local.block_edges
        for label, changed in (("Removed", self.gaps - local.gaps - layout),
                               ("Added", local.gaps - self.gaps - layout - self.label_edges)):
            if changed:
                i = min(changed)
                raise ValueError(f"{label} space at {i}: {self.text[max(0, i-25):i]}|{self.text[i:i+25]}")


def first_difference(left, right):
    return next((i for i, (a, b) in enumerate(zip(left, right)) if a != b), min(len(left), len(right)))


def same(label, expected, actual):
    if expected != actual:
        i = first_difference(expected, actual)
        raise ValueError(f"{label} item {i+1}: {expected[i:i+1]!r} became {actual[i:i+1]!r}")


def labels(node):
    return tuple(c for c in node.get("class", "").split() if NUMBER.match(c) or c == "LegAmendQuote")


def supply_roles(source):
    """Project only the authorised headings from the archived cell IDs."""
    promoted = 0
    for table in source.iter("table"):
        header = list(table.iter("th"))
        need(len(header) == 8 and header[0].get("rowspan") == "2"
             and header[-1].get("colspan") == "4", "Unexpected Supply header")
        ids = [cell.attrib["id"] for cell in header]
        rows = list(table.iter("tr"))
        need([len(row) for row in rows[:3]] == [4, 3, 1], "Wrong Supply layout")
        for row in rows[3:]:
            need(all(c.tag == "td" and c.get("id") and "headers" not in c.attrib for c in row),
                 "Unexpected source cell in Supply grid")
            if len(row) == 1:
                need(row is rows[-1] and row[0].get("colspan") == "4", "Unexpected note")
                row[0].set("headers", ids[7])
                continue
            need(len(row) == 4 and all("colspan" not in c.attrib for c in row), "Wrong estimate width")
            promoted += 1
            row[0].tag = "th"
            row[0].set("scope", "row")
            row[0].set("headers", ids[0] + " " + ids[7])
            for i in (1, 2, 3):
                row[i].set("headers", " ".join((ids[i], ids[i+3], ids[7], row[0].attrib["id"])))
    return promoted


def structure(panel, positions):
    groups = defaultdict(list)
    for node in panel.iter():
        extent = positions.bounds[node]
        if node.tag in TABLE:
            attrs = tuple(node.get(a) for a in ("rowspan", "colspan", "span", "scope", "headers"))
            children = tuple(child.tag for child in node if child.tag in TABLE)
            groups["Table"].append((node.tag, extent, attrs, children))
        markers = labels(node)
        if markers:
            groups["Number, title or quotation"].append((markers, extent))
        if (node.tag in HEADINGS or node.tag == "p") and extent[0] != extent[1]:
            # The year and chapter (LegNo) may be a paragraph in the reading.
            kind = "paragraph" if node.tag == "p" or "LegNo" in markers else "heading"
            groups["Paragraph or heading"].append((kind, extent))
        if node.tag in {"sup", "sub", "strong", "em", "li", "ul"}:
            groups["List or inline emphasis"].append((node.tag, extent))
    return groups


def recover(panel, rows):
    """Read the published selectors, independently of the class ordinals."""
    headings = defaultdict(list)
    for node in panel:
        headings[node.tag].append(node)
    recovered = {}
    for row in rows:
        match = SELECTOR.fullmatch(row["number_css"])
        need(row["status"] == "located" and match, f"Unresolved selector for {row['ref']}")
        tag, nth, cls, index = match.groups()
        heading = headings[tag][int(nth) - 1]
        number = heading[int(index) - 1]
        need(number.tag == "span" and cls in number.get("class", "").split()
             and " ".join("".join(number.itertext()).split()) == row["number_text"]
             and not number.get("id") and number not in recovered, f"Wrong printed number for {row['ref']}")
        recovered[number] = row["ref"]
    return recovered


def destinations(panel, positions, recovered):
    result = {}
    ordinals = Counter()
    for node in panel.iter():
        markers = labels(node)
        extent = positions.bounds[node]
        if markers:
            # Repeated nested numbers can have identical text, offsets and classes.
            ordinals[markers, extent] += 1
        name = recovered.get(node, node.get("id"))
        if name and node is not panel:
            result.setdefault(name, (extent, markers, ordinals[markers, extent]))
    return result


def formula_archive():
    folder = DISPLAY / "formulae"
    result = {}
    for name, record in read_json(folder / "manifest.json").items():
        url = record["url"]
        stem = url.rsplit("/", 1)[-1]
        need(url.startswith(PUBLISHER) and stem in ALT and name == stem + ".image"
             and record["file"] == name + ".gz" and record["http"] == 200, f"Bad formula receipt {name}")
        data = gzip.decompress((folder / record["file"]).read_bytes())
        need(data.startswith(b"GIF89a") and sha256(data).hexdigest() == record["sha256"], f"Bad GIF {name}")
        result[url] = (record["sha256"], ALT[stem])
    need(len(result) == len(ALT), "Incomplete formula archive")
    return result


def references(panel, positions, archive, *, url=None, site=None):
    """Return the ordered extent and destination of every link, including formula previews."""
    links, internal, images = [], [], []
    for anchor in panel.iter("a"):
        href = anchor.get("href")
        if href is None:
            continue
        need(href and not anchor.findall(".//a"), f"Empty or nested link {href!r}")
        extent = positions.bounds[anchor]
        image = anchor.find(".//img")
        if image is not None:
            src = image.get("src", "")
            need(href == src and "srcset" not in image.attrib, "Formula preview and resource differ")
            origin = urljoin(url, src) if url else anchor.get("data-source")
            need(origin in archive, f"Unknown formula {origin}")
            if site is not None:
                need(re.fullmatch(r"[\w./-]+\.gif", src) and not src.startswith("/")
                     and (site / src).resolve().is_relative_to(site.resolve()), f"Non-local formula {src}")
                digest, alt = archive[origin]
                need(sha256((site / src).read_bytes()).hexdigest() == digest, f"Wrong formula bytes {src}")
                need(image.get("alt") == alt, f"Wrong formula description {src}")
            images.append(origin)
            links.append(("formula", extent, positions.bounds[image], origin))
        elif href.startswith("#"):
            internal.append(href[1:])
            name = f"ref-{len(internal)}"
            need(href != "#" and (url or anchor.get("id") == name), f"Incorrect reference source {name}")
            links.append(("fragment", extent, href))
        else:
            address = urljoin(url, href) if url else href
            need(address.startswith("https://"), f"Missing absolute HTTPS URL {address}")
            # One archived address in c. 22 consists of a relative, space-bearing title.
            # Its URL-encoded spelling has the same destination.
            links.append(("external", extent, address.replace(" ", "%20")))
    need(len(images) == len(list(panel.iter("img"))), "Unlinked or extra image")
    return links, Counter(internal), images


def notices(panel, locations, rows, found, notes):
    """Derive each address warning from the occurrences in the archived panel."""
    printed = {n.get("id"): n.get("data-restored") for n in panel.iter() if "data-restored" in n.attrib}
    need(printed == {row["ref"]: row["number"] for row in rows}, "Incorrect restored number label")
    for a in panel.iter("a"):
        href = a.get("href", "")
        if not href.startswith("#"):
            continue
        places = locations.get(href[1:], [])
        warning = "restored" if not places else "repeated" if len(places) > 1 else None
        count = str(len(set(places))) if warning == "repeated" else None
        need(a.get("data-address") == warning and a.get("data-positions") == count,
             f"Incorrect address notice at {a.get('id')}, expected {warning} and {count} positions")
        if warning:
            note = warning + "-note"
            need(note in notes and note in a.get("aria-describedby", "").split(),
                 f"Missing description for {a.get('id')}")
        if "data-origin" in a.attrib:
            need(a.get("data-origin") in found, f"Unresolved origin at {a.get('id')}")


def outward_place(key, source):
    """Reconstruct the displayed source from the survey's provision URL."""
    book, language = key.split("/enacted")
    prefix, suffix = PUBLISHER + book + "/", "/enacted" + language
    need(source.startswith(prefix) and source.endswith(suffix), f"Wrong outward source edition {source}")
    path = source[len(prefix):-len(suffix)]
    if "crossheading/" in path:
        return "Heading · " + path.split("/")[-1].replace("-", " ")
    labels = []
    for group in re.split(r"/(?=(?:paragraph|part|chapter)/)", path):
        unit, *numbers = group.split("/")
        name = unit if unit in {"section", "paragraph"} else unit.capitalize()
        if numbers:
            name += " " + numbers[0] + "".join(f"({n})" for n in numbers[1:])
        labels.append(name)
    return ", ".join(labels)


def outward_links(panel):
    return [a for a in panel.iter("a") if a.get("href") and not a.get("href").startswith("#")
            and a.find(".//img") is None]


def outward_notes(source, panel, reader, warnings, key, survey):
    """Validate each outward link and any warning against the same survey occurrence."""
    match = {row["index"]: row for row in warnings}
    need(len(match) == len(warnings), "Repeated outward warning")
    found = set()
    outside = outward_links(panel)
    names = {f"out-{i}" for i in range(1, len(outside) + 1)}
    need(len(outside) == len(survey) and names == {n for n in reader.ids if n.startswith("out-")},
         "Incomplete or extra outward positions")
    for i, (original, link, entry) in enumerate(zip(outward_links(source), outside, survey, strict=True), 1):
        name = f"out-{i}"
        need(link.get("id") == name and entry["index"] == i and original.get("href") == entry["href"]
             and " ".join("".join(link.itertext()).split()) == entry.get("shown", entry["label"])
             and link.get("href") == urljoin(PUBLISHER + key, entry["href"]).replace(" ", "%20")
             and link.get("data-from") == outward_place(key, entry["source"]),
             f"Wrong outward reference {name}")
        if i not in match:
            need("warning" not in entry and link.get("title") == original.get("title")
                 and not {"data-reading", "data-study", "aria-describedby",
                          "data-address", "data-positions"}.intersection(link.attrib),
                 f"Unexpected outward warning at {i}")
            continue
        row = match[i]
        note = reader.outward.get("note-" + name)
        study = "annotations.html#" + row["code"]
        need(entry.get("warning") == row["code"] and entry["source"] == row["provision"]
             and link.get("data-study") == study
             and row["key"] == key and link.get("data-reading") == "outward"
             and " ".join("".join(link.itertext()).split()) == row["label"]
             and link.get("href") == urljoin(PUBLISHER + key, row["href"]).replace(" ", "%20")
             and link.get("title") == row["reason"], f"Wrong outward occurrence {name}")
        need(note is not None and link.get("aria-describedby") == note.get("id")
             and note.findtext("p") == row["reason"]
             and [a.get("href") for a in note.iter("a")] == ["#" + name, row["suggested"], study],
             f"Wrong outward note {name}")
        found.add(name)
    need(len(found) == len(match) and {"note-" + n for n in found} == reader.outward.keys()
         and found == {n.get("id") for n in panel.iter() if n.get("data-reading") == "outward"},
         "Incomplete outward notices")
    return names


def compare(key, raw, rows, archive, *, reading=None, site=None, warnings=(), survey=()):
    source = source_panel(raw)
    positions = Positions(source)
    links, pointers, images = references(source, positions, archive, url=PUBLISHER + key)
    locations = defaultdict(list)
    for node in source.iter():
        if node is not source and node.get("id"):
            locations[node.get("id")].append(positions.bounds[node])
    recovered = recover(source, rows)
    expected = destinations(source, positions, recovered)
    missing = pointers.keys() - locations.keys()
    repeated = {name for name in pointers if len(locations.get(name, [])) > 1}
    need(len(rows) == len(missing) and set(recovered.values()) == missing
         and all(pointers[r["ref"]] == r["pointers"] for r in rows), "Recovery does not cover missing IDs")
    tags = Counter(n.tag for n in source.iter())
    stats = Counter(
        characters=len(positions.text), retained_ids=len(locations),
        duplicate_occurrences=sum(len(v) - 1 for v in locations.values()),
        internal=pointers.total(), targets=len(pointers), restored=len(rows),
        pointers_to_restored=sum(pointers[k] for k in missing), formulae=len(images),
        repeated_targets=len(repeated), pointers_to_repeated=sum(pointers[k] for k in repeated),
        pointers_to_separate_positions=sum(pointers[k] for k in repeated if len(set(locations[k])) > 1),
        external=len(links) - pointers.total() - len(images), tables=tags["table"], rows=tags["tr"],
        header_cells=tags["th"], data_cells=tags["td"],
    )
    if reading is None:
        return stats, images
    need(site is not None, "Need a site directory to check images")
    reader = Reading()
    panel = reader.panel(reading, "cy" if key.endswith("/welsh") else "en")
    local = Positions(panel)
    positions.compare(local)
    actual, fragments, _ = references(panel, local, archive, site=site)
    same("Link", links, actual)
    found = destinations(panel, local, {})
    need(not fragments.keys() - found.keys(), f"Unresolved destinations {sorted(fragments.keys() - found.keys())}")
    for name, extent in expected.items():
        need(found.get(name) == extent, f"ID {name} expected {extent}, found {found.get(name)}")
    same("ID order", list(expected), [name for name in found if name in expected])
    extras = found.keys() - expected.keys() - {f"ref-{i}" for i in range(1, pointers.total() + 1)}
    extras -= outward_notes(source, panel, reader, warnings, key, survey)
    stats["outward_warnings"] = len(warnings)
    for i, heading in enumerate((n for n in panel if n.tag in HEADINGS), 1):
        if heading.get("id") == f"heading-{i}":
            extras.discard(heading.get("id"))
    need(not extras, f"Unexpected reading IDs {sorted(extras)[:5]}")
    notices(panel, locations, rows, found, reader.notes)
    estimates = {"ukpga/2025/6/enacted": 281, "ukpga/2025/19/enacted": 291}
    if key in estimates:
        need(supply_roles(source) == estimates[key], "Unexpected number of Supply row labels")
    left, right = structure(source, positions), structure(panel, local)
    for label in sorted(left.keys() | right.keys()):
        same(label, left[label], right[label])
    stats.update(added_spaces=len(local.gaps - positions.gaps), removed_spaces=len(positions.gaps - local.gaps))
    return stats, images


def run(site):
    # Reuse the capture inventory, without importing the reading generator.
    sys.path.insert(0, str(DISPLAY))
    from assets import documents

    localisation = read_json(DISPLAY / "localise/results.json")
    need(len(localisation["rows"]) == 515, "Recheck the localisation set")
    rows = defaultdict(list)
    for row in localisation["rows"]:
        rows[row["key"]].append(row)
    archive = formula_archive()
    warnings = defaultdict(list)
    for row in read_json(DISPLAY / "outward/notes.json"):
        warnings[row["key"]].append(row)
    need(sum(map(len, warnings.values())) == 30, "Recheck the outward readings")
    surveyed = json.loads(gzip.decompress((DISPLAY / "outward/survey.json.gz").read_bytes()))
    survey = {d["key"]: d for d in surveyed}
    need(len(survey) == len(surveyed) == 73, "Recheck outward survey editions")
    records, errors = {}, []
    totals, formulae = Counter(), Counter()
    for url, _, receipt, raw in documents():
        key = urlsplit(url).path.lstrip("/")
        need(url == PUBLISHER + key and localisation["documents"][key]["html_sha256"] == receipt["sha256"],
             f"Source mismatch {key}")
        name = page_name(key)
        need(name not in records, f"Duplicate reading name {name}")
        need(key in survey and survey[key]["page"] == receipt["sha256"], f"Wrong outward survey for {key}")
        try:
            data = (site / name).read_bytes() if site is not None else None
            counts, images = compare(key, raw, rows[key], archive, reading=data, site=site,
                                     warnings=warnings.pop(key, []), survey=survey[key]["rows"])
            totals.update(counts)
            formulae.update(images)
            records[name] = dict(source=url, source_sha256=receipt["sha256"], **counts)
            if data is not None:
                records[name]["reading_sha256"] = sha256(data).hexdigest()
        except (OSError, ValueError, IndexError, ET.ParseError) as error:
            errors.append(f"{name}: {error}")
    need(not errors, "\n".join(errors))
    need(len(records) == 73 and len(localisation["documents"]) == 73, "Incomplete set of readings")
    if site is not None:
        extra = {p.name for p in site.glob("act-*.html")} - records.keys()
        need(not extra, f"Unexpected readings {sorted(extra)}")
        need(totals["outward_warnings"] == 30, "Recheck outward warnings")
    need(formulae == Counter(archive.keys()), "Not all six archived formulae occur once")
    need(not warnings, "Outward notices for unknown texts")
    need(totals["internal"] == 19976 and totals["restored"] == 515 and totals["pointers_to_restored"] == 2040
         and totals["external"] == 6040 and totals["tables"] == 315, "Recheck the archived scope")
    return {"summary": {"pages": len(records), **totals}, "readings": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=SITE)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--sources-only", action="store_true", help="Inventory the archive without comparing readings")
    mode.add_argument("--write", action="store_true", help="Record hashes and counts after a successful comparison")
    mode.add_argument("--check", action="store_true", help="Also compare the result with the saved report")
    args = parser.parse_args()
    result = run(None if args.sources_only else args.site)
    report = HERE / "results.json"
    if args.write:
        report.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.check:
        need(result == read_json(report), "Hashes or counts differ from the recorded audit")
    print("Archive only" if args.sources_only else "Readings compared", json.dumps(result["summary"], sort_keys=True))
