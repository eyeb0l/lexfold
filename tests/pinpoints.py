"""Check external fragment links in the built edition against recorded destinations."""
import argparse
from collections import Counter, defaultdict
from functools import cache
import gzip
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urldefrag, urlsplit

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "research/verification/pinpoints"
OBSERVATIONS = STUDY / "observations.json.gz"
RESULTS = STUDY / "results.json"
FALLBACKS = STUDY / "fallbacks.json"
LABELS = STUDY / "labels.json"
ATLAS = STUDY / "atlas.json"
LEG = "https://www.legislation.gov.uk/"
# These two links are the very evidence for the warnings in the reader and notes.
EXHIBITS = {
    LEG + "ukpga/2016/25/contents#pt_1",
    LEG + "ukpga/2018/12/#sec_3__subsec_4",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def serial(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


class Links(HTMLParser):
    """Keep source links distinct from a proposed alternative in the same note."""

    def __init__(self, route, inventory, captions=None, notes=None):
        super().__init__()
        self.route = route
        self.inventory = inventory
        self.divs = []
        self.comparison = self.published = False
        self.captions = captions
        self.caption = None
        self.notes = notes
        self.figure = None

    def handle_starttag(self, tag, attrs):
        if tag not in ("div", "dl", "dd", "a") and not (
            self.notes is not None and self.route.startswith("atlas-") and tag in {"figcaption", "span"}
        ):
            return
        attributes = dict(attrs)
        classes = attributes.get("class", "").split()
        if tag == "figcaption":
            self.figure = ""
        elif tag == "span":
            for label in {"repeal-tag", "duplicate-tag", "former-tag"}.intersection(classes):
                require(self.figure, "An Atlas warning must follow the citation in its caption")
                self.notes[self.figure, label] += 1
        elif tag == "div":
            self.divs.append([attributes.get("id") == "statute", "destination" in classes, 0])
        elif tag == "dl":
            self.comparison = "compare-links" in classes
        elif tag == "dd":
            self.published, self.comparison = self.comparison, False
        elif tag == "a":
            href = attributes.get("href", "")
            original = attributes.get("data-pinpoint")
            candidate = original or href
            if (self.captions is not None and self.route.startswith("atlas-")
                    and candidate.startswith(LEG) and "#" in candidate):
                self.caption = candidate
                self.parts = []
                if self.figure is not None:
                    self.figure = candidate
            if original is not None:
                require(can_substitute(self.route, original) and urldefrag(original).url == href,
                        f"Wrong provision for {original} on {self.route}")
                self.inventory[original][(self.route, "provision")] += 1
                return
            destination = self.divs[-1] if self.divs else None
            if destination and destination[1]:
                destination[2] += 1
            if "#" not in href or not href.lower().startswith(("https://", "http://")):
                return
            # For quotations the first link in each comparison opens the source
            # provision. Only the second reproduces its link. See the templates.
            copy = (
                self.route.startswith("act-") and any(div[0] for div in self.divs)
                or self.route == "annotations" and self.published
                or destination and destination[1] and (
                    self.route == "pointers" or self.route == "quotations" and destination[2] == 2
                )
            )
            role = "publisher" if copy else "editorial"
            self.inventory[href][(self.route, role)] += 1

    def handle_data(self, text):
        if self.caption is not None:
            self.parts.append(text)

    def handle_endtag(self, tag):
        if tag == "figcaption":
            self.figure = None
        if tag == "a" and self.caption is not None:
            value = " ".join("".join(self.parts).split())
            require(self.captions.setdefault(self.caption, value) == value,
                    "Inconsistent Atlas locator " + self.caption)
            self.caption = None
        if tag == "div":
            self.divs.pop()
        if tag == "dd":
            self.published = False


def can_substitute(route, url):
    return (route in {"comparison", "authorities"} or route.startswith("atlas-")) and (
        url.startswith(LEG) and bool(urldefrag(url).fragment))


def provision_id(base):
    """For /series/year/number/provision/.../date, retain provision/... only."""
    return "-".join(urlsplit(base).path.strip("/").split("/")[3:-1])


@cache
def former():
    """Dated pages that show a repeal note in place of the quoted words."""
    folder = STUDY/"reading"
    manifest = json.loads((folder/"evidence/manifest.json").read_bytes())
    checked = json.loads((folder/"results.json").read_bytes())
    require(sha256(serial(manifest)).hexdigest()==checked["manifest"], "Recheck the dated page register")
    pages = {}
    for hit in checked["records"]:
        if hit["match"]=="absent":
            record = manifest[hit["file"]]
            require(hit["notes_on_page"] and hit["past"] and not hit["titles"],"Review the former words")
            pages[record["url"]+"#"+hit["anchor"]] = record["sha256"]
    require(len(pages)==len(checked["absent"]),"Check each former passage")
    return pages


def verified_parent(url, records):
    base, fragment = urldefrag(url)
    parent = provision_id(base)
    # Dots replacing a whole Schedule may leave no marker, even for the
    # provision. The checked excerpt and the visible warning must travel together.
    if url in former():
        return (records[base].get("sha256")==former()[url] and
                "effective" not in records[base] and classify(url,records)=="missing")
    # Some children retain the number of a former rule in their identifier.
    # An exception requires a checked address in the dated XML caption audit.
    return (parent and "effective" not in records[base] and
            records[base].get("provision_id") == parent and (
                unquote(fragment).startswith(parent + "-") or url in json.loads(LABELS.read_bytes())))


def bill_copy(base):
    match = re.fullmatch(r"https://bills\.parliament\.uk/publications/(\d+)/documents/(\d+)", base)
    if match:
        return f"https://bills-api.parliament.uk/api/v1/Publications/{match[1]}/Documents/{match[2]}/Download"


def inventory(site):
    links = defaultdict(Counter)
    captions = {}
    notes = Counter()
    for page in sorted(site.glob("*.html")):
        parser = Links(page.stem, links, captions, notes)
        parser.feed(page.read_text(encoding="utf-8"))
        parser.close()
        require(not parser.divs, f"Unclosed div in {page.name}")
    require(links, f"No external fragments in {site}")
    audit = json.loads(ATLAS.read_bytes())
    labels = json.loads(LABELS.read_bytes())
    require(sha256(serial(labels)).hexdigest() == audit["overrides_sha256"], "Recheck the XML locators")
    for url, label in labels.items():
        require(captions.get(url) == label, "Wrong Atlas locator for " + url)
    require(sha256(serial(captions)).hexdigest() == audit["captions_sha256"],
            "The Atlas locators differ from the dated XML")
    marked = json.loads((STUDY / "repeals.json").read_bytes())
    require(sha256(serial(marked)).hexdigest() == audit["repeals_sha256"], "Recheck the marked titles")
    expected = Counter((url, "repeal-tag") for url in marked)
    expected.update((url, "duplicate-tag") for url in audit["matches"])
    expected.update((url, "former-tag") for url in former())
    require(notes == expected, f"Review the Atlas warnings {expected - notes} / {notes - expected}")
    return links


def classify(url, records):
    base, fragment = urldefrag(url)
    item = records.get(base)
    decoded = unquote(fragment, errors="strict")
    page = re.fullmatch(r"page=([1-9][0-9]*)", decoded)
    if urlsplit(base).path.casefold().endswith(".pdf") or decoded.startswith("page=") or (item and "pages" in item):
        require(page, "Check PDF fragment " + url)
        if not item:
            return "unchecked-pdf"
        n = item.get("pages")
        require(type(n) is int and 0 < int(page[1]) <= n, "PDF page outside document " + url)
        return "reported-pages" if "register" in item else "counted-pages"
    if not item or decoded not in item.get("targets", {}):
        return "unchecked-html"
    status = item["targets"][decoded]
    if "alternative" in item:
        require(bill_copy(base) == item["alternative"] and status == "id",
                "Review corresponding Bill copy " + url)
        return "bill-copy"
    require(status in {"id", "name", "nested", "repeated", "missing"}, "Invalid observation " + url)
    return status


def atlas_links(links, audit):
    """Reconcile the title-match links with the independent XML pass."""
    observed = Counter({url: sum(n for (route, role), n in uses.items() if route.startswith("atlas-"))
                        for url, uses in links.items()})
    expected = Counter()
    for row in json.loads((ROOT / "data/passages.json").read_bytes())["passages"]:
        expected[LEG + row["origin"] + "/2025-01-01#" + row["anchor"]] += 1
    require(expected == +observed, "The Atlas links differ from the measured passages")
    require(sha256(serial(expected)).hexdigest() == audit["inventory_sha256"], "Recheck the Atlas XML")
    return set(expected)


def summary(links, records, fallbacks, audit):
    readings = json.loads((STUDY.parent / "reviews.json").read_bytes())
    totals = Counter()
    roles = defaultdict(Counter)
    issues = []
    by_origin = []
    copies = set()
    used = set()
    atlas = atlas_links(links, audit)
    atlas_duplicates = {}
    for url, uses in sorted(links.items()):
        result = classify(url, records)
        require(result != "unchecked-html" or url not in atlas, "Missing dated Atlas page " + url)
        if url in audit["matches"]:
            xml = audit["matches"][url]
            base, label = urldefrag(url)
            observed = records.get(base, {}).get("repeated", {}).get(unquote(label), [])
            atlas_duplicates[url] = dict(
                xml_occurrences=len(xml), xml_distinct_texts=len({row["text_sha256"] for row in xml}),
                html=result, html_distinct_lines=len({row["text_sha256"] for row in observed}) or None)
        if url in fallbacks:
            require(result == "missing" and urldefrag(url).url == fallbacks[url] and verified_parent(url, records),
                    "Review fallback " + url)
            result = "former" if url in former() else "provision"
            used.add(url)
        totals[result] += 1
        for (route, role), count in sorted(uses.items()):
            require((role == "provision") == (result in {"provision","former"}), f"Rebuild {route}.html for {url}")
            if result=="former":
                require(route.startswith("atlas-"), "A former text needs the Atlas warning")
            roles[role][result] += count
            by_origin.append([route, role, url, count])
            if result == "missing":
                require(url in EXHIBITS and role == "publisher" and route in {"annotations", "act-ukpga-26"},
                        f"Absent external target on {route}.html: {url}")
                copies.add((route, url))
        if result in {"unchecked-pdf", "unchecked-html", "missing", "repeated", "bill-copy"}:
            item = dict(url=url, result=result, pages=sorted({route for route, role in uses}))
            if result == "unchecked-pdf":
                # A source note can help a reader locate the text without
                # establishing the length of this precise file.
                item["readings"] = []
                for row in readings:
                    same = any(e["url"] == url for e in row["evidence"])
                    if same or row["url"] == urldefrag(url).url:
                        item["readings"].append(dict(source=row["url"], outcome=row["outcome"],
                                                     match="link" if same else "document"))
            if result == "bill-copy":
                item["alternative"] = bill_copy(urldefrag(url).url)
            if result == "repeated":
                base, fragment = urldefrag(url)
                details = records[base].get("repeated", {}).get(unquote(fragment))
                if details:
                    item["positions"] = details
            issues.append(item)
    require(used == set(fallbacks), "Unused provision fallbacks")
    require(set(atlas_duplicates) == set(audit["matches"]), "Missing duplicate Atlas reference")
    require(copies == {(p, u) for p in ("annotations", "act-ukpga-26") for u in EXHIBITS},
            "Revisit the two warnings in the reader and annotations")
    bases = defaultdict(set)
    for url in links:
        base, fragment = urldefrag(url)
        bases[base].add(unquote(fragment))
    for base, row in records.items():
        require(base in bases, "Unused observation " + base)
        require(re.fullmatch("[0-9a-f]{64}", row["sha256"]) and row["observed"], "Receipt " + base)
        if "targets" in row:
            require(set(row["targets"]) <= bases[base], "Unused targets " + base)
    return dict(
        destinations=len(links) - len(used), provision_fallbacks=len(used),
        documents=len(bases), observations=len(records),
        distinct=totals, occurrences=roles, review=issues, atlas_duplicates=atlas_duplicates,
        atlas_sha256=sha256(serial(audit)).hexdigest(),
        inventory_sha256=sha256(serial(by_origin)).hexdigest(),
        observations_sha256=sha256(serial(records)).hexdigest(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=ROOT / "site")
    parser.add_argument("--unseen", action="store_true", help="List new external URLs requiring review")
    args = parser.parse_args()
    records = json.loads(gzip.decompress(OBSERVATIONS.read_bytes()))
    links = inventory(args.site)
    if args.unseen:
        open_items = {row["url"] for row in json.loads(RESULTS.read_bytes())["review"]}
        for url in sorted(links):
            if url not in open_items and classify(url, records).startswith("unchecked-"):
                print(url)
        return
    result = summary(links, records, json.loads(FALLBACKS.read_bytes()), json.loads(ATLAS.read_bytes()))
    require(serial(result) == RESULTS.read_bytes(),
            "External citations changed. Review research/verification/pinpoints/README.md.")
    print(result["destinations"], "external fragments across", result["documents"], "documents")
    print(dict(sorted(result["distinct"].items())))


if __name__ == "__main__":
    main()
