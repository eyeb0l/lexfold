"""Follow the markup in Schedule 1. Do not correct the source or infer a legal effect."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from hashlib import sha256
from html.parser import HTMLParser
import argparse
import gzip
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
CHANGES = HERE.parents[1]
SOURCES = HERE.parent / "evidence"
PAGES = HERE / "pages"
DATE = "2026-12-01"
ACT = "ukpga/2015/5/schedule/1/"
ANNUAL = CHANGES.parent / "annual"
sys.path.insert(0, str(CHANGES))
try:
    from compare import DC, LEG, UKM, read_evidence, same_url
finally:
    sys.path.pop(0)
sys.path.insert(0, str(ANNUAL))
try:
    from audit import LINK, NUMBERED, name, number, observations, statistics, words
    from register import require
finally:
    sys.path.pop(0)


def read(path):
    return json.loads(path.read_bytes())


def document(key, folder=SOURCES):
    record = read(folder / "manifest.json")[key]
    root = read_evidence(folder, key, record)
    meta = root.find(UKM + "Metadata")
    require(same_url(meta.findtext(DC + "identifier", ""), key), "Wrong locator " + key)
    require(meta.findtext(DC + "language", "en") == "en", "Wrong language " + key)
    return root


def page(filename):
    record = read(PAGES / "manifest.json")[filename]
    address = "ukpga/2015/5/pdfs/ukpga_20150005_en.pdf" if filename == "printed.pdf" else ACT + filename[:-5]
    require(same_url(record["url"], address), "Unexpected edition URL")
    require(record["http"] == 200 and record["file"] == filename + ".gz", "Unexpected file")
    require(datetime.fromisoformat(record["observed"]).tzinfo is not None, "Missing time zone")
    data = gzip.decompress((PAGES / record["file"]).read_bytes())
    require(sha256(data).hexdigest() == record["sha256"], "Changed edition " + filename)
    return data


def fragment(version):
    """Use the complete schedule without live site scripts, styles or navigation."""
    raw = page(version + ".html").decode("utf-8")
    start = '<div id="viewLegContents"'
    end = '<div class="contentFooter'
    require(raw.count(start) == raw.count(end) == 1, "Check the schedule boundaries")
    return raw[raw.index(start):raw.index(end)]


class Schedule(HTMLParser):
    """Identify each source and destination from the surrounding paragraph marks."""

    def __init__(self, content):
        super().__init__()
        self.number = None
        self.markers = []
        self.ids = defaultdict(list)
        self.current = None
        self.events = []
        self.feed(content)
        self.close()
        require(self.markers == list(range(1, 38)), "Missing or duplicate paragraph mark")
        require(self.current is None, "Incomplete link")

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        require(tag in {"a", "div", "h2", "h3", "h4", "p", "span"}, "Unexpected HTML in extract")
        if key := attrs.get("id"):
            if marker := re.fullmatch(r"schedule-1-paragraph-(\d+)", key):
                self.number = int(marker[1])
                # Some heading paragraphs repeat an ID on nested spans.
                if not self.markers or self.markers[-1] != self.number:
                    self.markers.append(self.number)
            self.ids[key].append(self.number)
        href = attrs.get("href", "")
        if tag == "a" and href.startswith("#"):
            require(self.current is None and self.number, "Unexpected internal link")
            self.current = [self.number, href[1:], attrs.get("title", ""), ""]

    def handle_data(self, data):
        if self.current is not None:
            self.current[-1] += data

    def handle_endtag(self, tag):
        if tag == "a" and self.current is not None:
            self.events.append(self.current)
            self.current = None


def addresses(root):
    """Keep the wrapper paragraph even when all the numbers inside it are identical."""
    places = {}
    by_id = {}
    by_place = defaultdict(list)

    def walk(node, path):
        if name(node) in NUMBERED:
            path = (*path, number(node))
            by_place[path].append(node)
        places[node] = path
        if key := node.get("id"):
            require(key not in by_id, "Duplicate XML anchor " + key)
            by_id[key] = node
        for child in node:
            walk(child, path)

    walk(root, ())
    return places, by_id, by_place


def paths(root):
    """Resolve every InternalLink. Match the printed number path to the suffix of its target."""
    locations, by_id, by_place = addresses(root)
    reports = observations(root)
    rows = []
    for link, report in zip(root.iter(LINK), reports, strict=True):
        ref = link.get("Ref")
        target = by_id[ref]
        origin = locations[link]
        dest = locations[target]
        label = words(link)
        require(re.fullmatch(r"(?:\d+|\(\d+\))(?:\([a-z0-9]+\))*", label), "Unexpected label " + label)
        components = tuple(re.findall(r"[a-z0-9]+", label))
        require(dest[-len(components):] == components, "Number mismatch at " + ref)
        row = dict(ordinal=report["index"], origin="/".join(origin), label=label,
                   anchor=ref, destination="/".join(dest), in_block=report["quoted"],
                   literal="literal" in report)
        # A deliberately narrow comparison. Only the change to the NI Act in
        # paragraphs 10–18 and a link into paragraph 3 trigger this question.
        if 10 <= int(origin[0]) <= 18 and dest[0] == "3":
            candidate = ("12", *dest[1:])
            local = by_place[candidate]
            require(len(local) == 1, "Expected a single NI counterpart " + str(candidate))
            row.update(counterpart="/".join(candidate), counterpart_id=local[0].get("id"),
                       matching_words=words(target) == words(local[0]))
        rows.append(row)
    return rows, statistics(reports)


def measure():
    original = document(ACT + "enacted")
    revised = document(ACT + DATE)
    rows, counts = paths(original)
    html = Schedule(fragment("enacted"))
    for row, (para, ref, title, label) in zip(rows, html.events, strict=True):
        require(para == int(row["origin"].split("/")[0]), "HTML origin differs")
        require(label == row["label"] and ref == row["anchor"], "HTML link differs")
        require(html.ids[ref] == [int(row["destination"].split("/")[0])], "Ambiguous or wrong HTML destination")
        if "counterpart" in row:
            require(title.startswith("Go to 3 SSCBA 1992 "), "Check the HTML link title")
            if row["counterpart_id"]:
                require(html.ids[row["counterpart_id"]] == [12], "NI counterpart missing in HTML")
    later = Schedule(fragment(DATE))
    crossed = [r for r in rows if "counterpart" in r]
    return {
        "edition": ACT + "enacted",
        "comparison": ACT + DATE,
        "annual_checks": counts,
        "agreed_html_links": len(html.events),
        "duplicate_html_ids": [key for key, values in html.ids.items() if len(values)>1],
        "revised_xml_links": len(list(revised.iter(LINK))),
        "revised_html_fragment_links": len(later.events),
        "ni_to_gb": len(crossed),
        "ni_to_gb_in_block": sum(r["in_block"] for r in crossed),
        "matching_words": sum(r["matching_words"] for r in crossed),
        "local_anchor_present": sum(bool(r["counterpart_id"]) for r in crossed),
        "links": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--fragments", action="store_true")
    args = parser.parse_args()
    record = measure()
    output = HERE / "links.json"
    if args.write:
        output.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    else:
        require(record == read(output), "The archived readings no longer match")
    if args.fragments:
        print(json.dumps({k: fragment(k) for k in ("enacted", DATE)}))
    else:
        print(json.dumps({k:v for k,v in record.items() if k != "links"}))


if __name__ == "__main__":
    main()
