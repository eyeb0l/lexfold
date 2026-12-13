"""Compare the labels and supplied addresses of amendment notes, offline."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urljoin
from xml.etree import ElementTree as ET


HERE = Path(__file__).resolve().parent
DATA = HERE.parents[3] / "data"
DISPLAY = HERE.parent / "display"
FOLDERS = {"initial": HERE.parents[1] / "pinpoints" / "reading" / "evidence",
           "additional": DISPLAY / "evidence"}
PLAN = "58603a10d9188c705a6233a0cc6567aae62ad2ff688eed870b9f57f05203ed43"
INTERVALS = "de1fd8d4a56181dea6fd23f3078b91783349ac14077f065cf52aaf5423269f7b"
PAGES = "7036a153258500038ea597c3e9b467d4f2b3a4afd3b3e5d9276b7de5054fcf22"
DAY = "2025-01-01"
FIRST = "ukpga/1971/77"
TARGET = "ukpga/2022/36"
SITE = "http://www.legislation.gov.uk/"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
XHTML = "{http://www.w3.org/1999/xhtml}"
ACT = re.compile(r"https?://www\.legislation\.gov\.uk/id/(ukpga/([0-9]{4})/([1-9][0-9]*))")
NUMBER = r"[1-9][0-9]{0,2}[A-Z]{0,2}"
SUB = rf"(?:{NUMBER}|[a-z]{{1,2}}|[ivx]{{3,4}})"
SUFFIX = rf"(?:\s*\(\s*({SUB})\s*\))?"
LABEL = {
    "paragraph": re.compile(rf"(?i:sch)\.?\s*({NUMBER})\s*(?i:para)\.?\s*({NUMBER}){SUFFIX}"),
    "section": re.compile(rf"(?i:s)\.?\s*({NUMBER}){SUFFIX}"),
}
ADDRESS = {
    "paragraph": re.compile(rf"schedule/({NUMBER})/paragraph/({NUMBER})(?:/({SUB}))?"),
    "section": re.compile(rf"section/({NUMBER})(?:/({SUB}))?"),
}
RANGE = r"(?:[-‐‑‒–—−]|\bto\b)"
RANGE_LEFT = re.compile(rf"(?:[0-9][A-Z]*|\))\s*{RANGE}\s*$", re.I)
RANGE_RIGHT = re.compile(rf"^\s*{RANGE}\s*(?:\(?[0-9]|\([a-z]|s(?:ch)?\.?\s*[0-9]|para\.?\s*[0-9])", re.I)
CONTINUATION = re.compile(rf"^\s*(?:,\s*|(?:and|or)\s+)?\({SUB}\)")
RANGE_KEYS = {"UpTo", "StartSectionRef", "EndSectionRef"}
# A locator for the examples alone. Keep the entire printed subject, including ranges.
SUBJECT = re.compile(
    r"^(?:Words? in )?((?:[Ss]\. |Sch\. [0-9]+[A-Z]* para\. )[0-9]+[A-Z]*(?:\([a-zA-Z0-9]+\)|-)*) "
    r"(?:inserted|substituted|omitted)\b"
)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def sealed(path, expected, compressed=False):
    raw = path.read_bytes()
    if compressed:
        raw = gzip.decompress(raw)
    check(digest(raw) == expected, f"Changed input {path}")
    return raw


def words(node):
    return " ".join("".join(node.itertext()).split())


def label(text):
    for family, regex in LABEL.items():
        hit = regex.fullmatch(text)
        if hit:
            return family, hit.groups()
    return None


def render(family, parts):
    main = f"Sch. {parts[0]} para. {parts[1]}" if family == "paragraph" else f"s. {parts[0]}"
    return main + (f"({parts[-1]})" if parts[-1] else "")


def spans(note):
    """Locate adjacent text even when a range crosses the edge of a formatting tag."""
    offsets = {}
    chunks = []

    def visit(node, start):
        chunks.append(node.text or "")
        end = start + len(chunks[-1])
        for child in node:
            end = visit(child, end)
            chunks.append(child.tail or "")
            end += len(chunks[-1])
        if node.tag == LEG + "CitationSubRef":
            offsets[node] = (start, end)
        return end

    visit(note, 0)
    return "".join(chunks), offsets


@dataclass(frozen=True)
class Point:
    note: str
    index: int
    printed: str
    uri: str
    target: str
    family: str
    normal: str
    encoded: str
    operative: bool

    @property
    def agrees(self):
        return self.normal == self.encoded


def point(ref, index, note_id, citations, before, after):
    """Return a single exclusion reason or a complete, equally deep comparison."""
    if RANGE_KEYS.intersection(ref.attrib) or ref.get("Type", "").lower() == "range":
        return "range_markup"
    printed = words(ref)
    parsed = label(printed)
    if not parsed:
        return "outside_label_grammar"
    family, parts = parsed
    if RANGE_LEFT.search(before) or RANGE_RIGHT.search(after) or CONTINUATION.search(after):
        return "split_range_or_continuation"
    parents = citations.get(ref.get("CitationRef"), [])
    if len(parents) != 1:
        return "unresolved_citation"
    parent, = parents
    act = ACT.fullmatch(parent.get("URI", ""))
    if not act:
        return "outside_ukpga"
    target, year, number = act.groups()
    if (parent.get("Class"), parent.get("Year"), parent.get("Number")) != (
            "UnitedKingdomPublicGeneralAct", year, number):
        return "citation_metadata"
    uri = ref.get("URI", "")
    prefix = ACT.match(uri)
    if not prefix or prefix[1] != target or not uri[prefix.end():].startswith("/"):
        return "different_or_missing_act"
    path = uri[prefix.end() + 1:]
    encoded = ADDRESS[family].fullmatch(path)
    if not encoded:
        return "outside_address_grammar"
    if bool(encoded.groups()[-1]) != bool(parts[-1]):
        return "unequal_depth"
    return Point(note_id, index, printed, uri, target, family, render(family, parts),
                 render(family, encoded.groups()), ref.get("Operative") == "true")


def read_note(note):
    citations = defaultdict(list)
    for citation in note.iter(LEG + "Citation"):
        if citation.get("id"):
            citations[citation.get("id")].append(citation)
    text, positions = spans(note)
    for index, ref in enumerate(note.iter(LEG + "CitationSubRef"), 1):
        start, end = positions[ref]
        yield point(ref, index, note.get("id"), citations, text[:start], text[end:])


def read_xml(raw, key):
    root = ET.fromstring(raw)
    check(root.tag == LEG + "Legislation" and root.get("DocumentURI") == SITE + key + "/" + DAY
          and root.get("IdURI") == SITE + "id/" + key, f"Wrong XML identity for {key}")
    notes = list(root.iter(LEG + "Commentary"))
    by_id = {note.get("id"): note for note in notes}
    check(None not in by_id and "" not in by_id and len(by_id) == len(notes),
          f"Missing or duplicate note identifier in {key}")
    counts = Counter()
    exclusions = Counter()
    points = []
    for note in notes:
        if note.get("Type") != "F":
            continue
        counts["notes"] += 1
        for result in read_note(note):
            counts["subreferences"] += 1
            if isinstance(result, Point):
                points.append(result)
            else:
                exclusions[result] += 1
    check(len(points) + sum(exclusions.values()) == counts["subreferences"], "Incomplete partition")
    return by_id, points, counts, exclusions


def groups(points):
    """Group only within one host. Two labels in one note do not suffice."""
    index = defaultdict(list)
    for p in points:
        index[p.uri].append(p)
    return index


def score(points):
    buckets = groups(points)
    count = Counter(references=len(points), disagree=sum(not p.agrees for p in points),
                    notes=len({p.note for p in points}), addresses=len(buckets),
                    shared=0, repeated_agreement=0, mixed=0, qualifying_addresses=0, largest=0)
    for group in buckets.values():
        if len({p.note for p in group}) < 2:
            continue
        count["shared"] += 1
        labels = {p.normal for p in group}
        if len(labels) == 1:
            count["repeated_agreement"] += int(group[0].agrees)
            continue
        count["mixed"] += 1
        if any(p.agrees for p in group):
            count["qualifying_addresses"] += 1
            count["largest"] = max(count["largest"], len(labels))
    return count


def variants(points):
    for family in LABEL:
        all_refs = [p for p in points if p.family == family]
        flagged = [p for p in all_refs if p.operative]
        yield family, flagged
        yield family + "_except_2022_36", [p for p in flagged if p.target != TARGET]
        yield family + "_all_flags", all_refs


def xml_inventory(data):
    source = json.loads(sealed(HERE.parent / "results.json", INTERVALS))
    names = [key for line in (data / "sample.txt").read_text().splitlines()
             if line.strip() and not line.startswith("#") for key in line.split()[1:]]
    hashes = source["sha256_xml"]
    files = {key: data / "raw" / (key.replace("/", "-") + ".xml.gz") for key in names}
    check(source["cutoff"] == DAY and len(names) == len(hashes) == 61 and files.keys() == hashes.keys()
          and set(files.values()) == set((data / "raw").glob("*.xml.gz")), "Incomplete XML inventory")
    for key in [FIRST, *sorted(files.keys() - {FIRST})]:
        yield key, files[key], hashes[key]


def page_inventory(folders):
    """The pinned parent report fixes each requested URL, file, group and manifest digest."""
    source = json.loads(sealed(DISPLAY / "results.json", PAGES))
    manifests = {group: json.loads(sealed(folder / "manifest.json", source["sha256"][group]))
                 for group, folder in folders.items()}
    records = source["records"]
    check(source["cutoff"] == DAY and source["sha256"]["interval_report"] == INTERVALS
          and len({r["url"] for r in records}) == len(records) == 842, "Incomplete page inventory")
    pages = defaultdict(list)
    for row in records:
        group, key, url = row["group"], row["receipt"], row["url"]
        receipt = manifests[group][key]
        check(row["response"] == "verified" and receipt["http"] == 200 and receipt["url"] == url
              and url.endswith("/" + DAY) and receipt["file"] == key + ".gz", f"Wrong receipt {key}")
        pages[row["instrument"]].append((row, receipt, folders[group] / receipt["file"]))
    return pages


def marked(node, kind):
    return [tag for tag in node.iter() if kind in tag.get("class", "").split()]


def items(raw, row, receipt):
    root = ET.fromstring(raw)
    head = root.find(XHTML + "head")
    url = row["url"]
    check(root.tag == XHTML + "html" and head is not None and any(
        el.get("rel") == "alternate" and
        urljoin(receipt.get("effective", url), el.get("href", "")) == url + "/data.xml"
        for el in head.findall(XHTML + "link")), "Wrong dated page " + url)
    snippets = [n for n in root.iter() if n.get("id") == "viewLegSnippet"]
    check(len(snippets) == 1, "No unique legislative snippet " + url)
    snippet, = snippets
    texts = marked(snippet, "LegCommentaryText")
    notes = marked(snippet, "LegCommentaryItem")
    check(len(texts) == row["html"]["note_count"] and
          [t for note in notes for t in marked(note, "LegCommentaryText")] == texts,
          "Missing note text " + url)
    for note in notes:
        types = marked(note, "LegCommentaryType")
        check(len(types) == 1 and note.get("id", "").startswith("commentary-"), "Missing note ID")
        if re.fullmatch(r"F[0-9]+", words(types[0])):
            yield note.get("id").removeprefix("commentary-"), note


def relative(uri):
    for base in (SITE, SITE.replace("http:", "https:")):
        if uri.startswith(base):
            return "/" + uri[len(base):]
    return uri


def compare_links(xml, html):
    """Keep one entry per anchor with all inline segments, preserving order and duplicates."""
    xml_links = [(words(tag), relative(tag.get("URI", ""))) for tag in xml.iter()
                 if tag.tag in {LEG + "Citation", LEG + "CitationSubRef"}]
    html_links = [(words(a), relative(a.get("href", "")))
                  for text in marked(html, "LegCommentaryText")
                  for a in text.iter(XHTML + "a") if "LegCitation" in a.get("class", "").split()]
    check(xml_links == html_links, "Changed order, label or address at " + xml.get("id"))
    return len(xml_links)


def compare_pages(pages, notes, points):
    visits = defaultdict(list)
    hits = Counter()
    for row, receipt, path in pages:
        hits["pages"] += 1
        raw = sealed(path, receipt["sha256"], True)
        cases = list(items(raw, row, receipt))
        hits["pages_with_F"] += int(bool(cases))
        for identifier, html in cases:
            if identifier in notes:
                kind = "exact"
                key = identifier
            else:
                # The two dual-extent pages add a suffix. Keep this check separate.
                kind = "suffix"
                key = re.sub(r"E\+Wv[0-9]+$", "", identifier)
                check(key in notes and words(notes[key]) ==
                      " ".join(words(n) for n in marked(html, "LegCommentaryText")),
                      "Unmatched HTML note " + identifier)
            xml = notes[key]
            check(xml.get("Type") == "F", "Wrong note type " + identifier)
            hits[kind + "_appearances"] += 1
            hits[kind + "_links"] += compare_links(xml, html)
            visits[key].append(row["url"])
    hits["unique_F"] = len(visits)
    for p in points:
        if p.note in visits and p.operative:
            hits[p.family + "_references"] += 1
            hits[p.family + "_disagree"] += int(not p.agrees)
    return hits, visits


def evidence(p, visits, notes):
    note = notes[p.note]
    node = list(note.iter(LEG + "CitationSubRef"))[p.index - 1]
    subject = SUBJECT.match(words(note))
    return {"note": p.note, "position": p.index, "printed": p.printed, "normal": p.normal,
            "subject": subject[1] if subject else None, "section_ref": node.get("SectionRef"),
            "pages": visits.get(p.note, [])}


def witnesses(points, visits, notes):
    """Keep all disagreement groups and one ordinary reuse for comparison."""
    result = []
    control = False
    for uri, group in sorted(groups(points).items()):
        agrees = all(p.agrees for p in group)
        if agrees:
            if control or group[0].family != "paragraph" or len({p.note for p in group}) != 2:
                continue
            control = True
        result.append({
            "uri": uri, "encoded": group[0].encoded, "control": agrees,
            "references": [evidence(p, visits, notes)
                           for p in sorted(group, key=lambda p: (p.normal, p.note, p.index))],
        })
    return result


def study(key, raw, pages):
    notes, points, counts, exclusions = read_xml(raw, key)
    html, visits = compare_pages(pages, notes, points)
    results = {variant: score(rows) for variant, rows in variants(points)}
    result = {
        "source": f"https://www.legislation.gov.uk/{key}/{DAY}/data.xml",
        "notes": counts["notes"], "subreferences": counts["subreferences"],
        "excluded": exclusions, "scores": results, "html": html,
        "examples": witnesses([p for p in points if p.operative], visits, notes),
    }
    if key == "ukpga/2003/1":
        # Extra control. Include both neighbours of the apparent exchange.
        series = [dict(evidence(p, visits, notes), uri=p.uri) for p in points if p.operative
                  and p.target == "ukpga/2017/10" and p.normal.startswith("Sch. 2 para. 19(")]
        result["section_114"] = sorted(series, key=lambda row: row["subject"])
    return result


def combined(hosts):
    summary = {"hosts": len(hosts), "notes": 0, "subreferences": 0, "html": Counter(),
               "excluded": Counter(), "scores": defaultdict(Counter)}
    for row in hosts.values():
        for field in ("notes", "subreferences"):
            summary[field] += row[field]
        for field in ("html", "excluded"):
            summary[field].update(row[field])
        for variant, values in row["scores"].items():
            total = summary["scores"][variant]
            peak = max(total["largest"], values["largest"])
            total.update(values)
            total["largest"] = peak
            for field in ("references", "shared", "qualifying_addresses"):
                total["hosts_with_" + field] += int(values[field] > 0)
            total["hosts_with_two_notes"] += int(values["notes"] >= 2)
    return summary


def check_finance(hosts, raw):
    """Post hoc. Compare the one shared disagreement whose amending Act is in the archive."""
    host, target = "ukpga/2000/8", "ukpga/2012/21"
    base = SITE + "id/" + target + "/schedule/9/paragraph/30"
    available = [(key, g) for key, row in hosts.items() for g in row["examples"]
                 if len({r["normal"] for r in g["references"]}) > 1
                 and ACT.match(g["uri"])[1] in hosts]
    check(len(available) == 1 and available[0][0] == host and available[0][1]["uri"] == base + "/2",
          "Revisit the separate amending text")
    group = available[0][1]
    root = ET.fromstring(raw)
    paragraphs = [n for n in root.iter(LEG + "P1") if n.get("IdURI") == base]
    check(root.get("DocumentURI") == SITE + target + "/" + DAY and len(paragraphs) == 1,
          "Wrong amending Act or paragraph")
    parts = paragraphs[0].findall(LEG + "P1para/" + LEG + "P2")

    def opening(number):
        nodes = [n for n in parts if n.get("IdURI") == base + "/" + number]
        check(len(nodes) == 1 and words(nodes[0].find(LEG + "Pnumber")) == number,
              "Missing or misnumbered subparagraph")
        return words(nodes[0].find(LEG + "P2para/" + LEG + "Text"))

    check(opening("1").startswith("Section 391 "), "Wrong section")
    checks = []
    for number, wording in (("2", "For subsection "), ("3", "In subsections ")):
        text = opening(number)
        check(text.startswith(wording), "Review the subsection list")
        subsections = re.findall(r"\(([0-9A-Z]+)\)", text)
        label_text = f"Sch. 9 para. 30({number})"
        matching = [r for r in group["references"] if r["normal"] == label_text]
        subjects = [re.match(r"[Ss]\. 391\(([0-9A-Z]+)\)", r["subject"]) for r in matching]
        check(all(subjects) and Counter(s[1] for s in subjects) == Counter(subsections),
              "The printed references and amended subsections differ")
        checks.append({"printed": label_text, "id_uri": base + "/" + number,
                       "subsections": subsections, "notes": [r["note"] for r in matching]})
    check(sum(len(r["notes"]) for r in checks) == len(group["references"]), "Unassigned note")
    return {"source": hosts[target]["source"], "host": host, "section": "391",
            "supplied": group["uri"], "comparisons": checks}


def report():
    sealed(HERE / "protocol.md", PLAN)
    check((HERE / "protocol.sha256").read_text() == PLAN + "  protocol.md\n", "Changed plan digest")
    pages = page_inventory(FOLDERS)
    hosts = {}
    inventory = list(xml_inventory(DATA))
    for key, path, sha in inventory:
        hosts[key] = study(key, sealed(path, sha, True), pages.pop(key, []))
    check(not pages, "Page missing from XML inventory")
    other = combined({key: row for key, row in hosts.items() if key != FIRST})
    finance = next(sealed(path, sha, True) for k, path, sha in inventory if k == "ukpga/2012/21")
    return {
        "cutoff": DAY, "sha256": {"plan": PLAN, "intervals": INTERVALS, "display": PAGES},
        "initial_host": FIRST, "other_hosts": other, "instruments": hosts,
        "prediction_met": other["scores"]["paragraph"]["hosts_with_qualifying_addresses"] > 0,
        "further_check": check_finance(hosts, finance),
    }


def serial(result):
    return (json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="replace the checked report")
    mode.add_argument("--inspect", metavar="HOST", help="print eligible XML references as JSON lines")
    args = parser.parse_args()
    if args.inspect:
        for key, path, sha in xml_inventory(DATA):
            if key == args.inspect:
                for point_record in read_xml(sealed(path, sha, True), key)[1]:
                    print(json.dumps(vars(point_record), ensure_ascii=False))
                return
        parser.error("Unknown host")
    result = report()
    path = HERE / "results.json"
    if args.write:
        path.write_bytes(serial(result))
    else:
        check(serial(result) == path.read_bytes(), "The note comparison changed")
    print(json.dumps(result["other_hosts"]["scores"]["paragraph"], sort_keys=True))


if __name__ == "__main__":
    main()
