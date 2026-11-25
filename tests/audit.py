"""Offline acceptance checks for an already built publication."""

import collections
import gzip
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit, unquote
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from sources import citations

SITE = ROOT / "site"


def read(path):
    return json.loads(path.read_text())


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids = []
        self.links = []
        self.h1 = 0
        self.lang = False
        self.main = False
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag in ("a", "link") and "href" in a:
            self.links.append(a["href"])
        if tag == "script" and "src" in a:
            self.links.append(a["src"])
        if tag == "h1":
            self.h1 += 1
        if tag == "main":
            self.main = True
        if tag == "html":
            self.lang = a.get("lang") == "en-GB"


def check():
    pages = {p.name: Page(p.read_text()) for p in SITE.glob("*.html")}
    failures = []
    linkcount = 0
    for name, page in pages.items():
        if (
            len(page.ids) != len(set(page.ids))
            or page.h1 != 1
            or not page.lang
            or not page.main
        ):
            failures.append((name, "landmarks or duplicate identifiers"))
        for href in page.links:
            parts = urlsplit(href)
            if parts.scheme or parts.netloc:
                continue
            linkcount += 1
            path = unquote(parts.path) or name
            if not (SITE / path).is_file():
                failures.append((name, href, "missing file"))
            if (
                parts.fragment
                and path in pages
                and parts.fragment not in pages[path].ids
            ):
                failures.append((name, href, "missing anchor"))
    assert not failures, failures[:30]
    files = sorted((ROOT / "research").glob("*/data.json"))
    records = [read(p) for p in files]
    items = [
        r for batch in records for kind in ["dossiers", "drafts"] for r in batch[kind]
    ]
    ids = {r["id"] for r in items}
    assert len(items) == len(ids)
    reviewed = [r["id"] for r in read(SITE / "downloads/reviews.json")]
    assert set(reviewed) == ids and len(reviewed) == len(set(reviewed))
    registry = read(ROOT / "data/sources.json")
    expected = citations()
    assert {r["url"]: set(r["usedBy"]) for r in registry} == expected
    assert all(r["id"] + ".html" in pages and r["sources"] for r in items)
    corpus = json.load(gzip.open(ROOT / "data/corpus.json.gz"))
    assert not corpus["missing"]
    summary = read(ROOT / "data/analysis.json")
    assert len(corpus["records"]) == len(summary["summary"])
    for record, stats in zip(corpus["records"], summary["summary"]):
        raw = gzip.decompress(
            (
                ROOT / "data/raw" / (record["id"].replace("/", "-") + ".xml.gz")
            ).read_bytes()
        )
        assert hashlib.sha256(raw).hexdigest() == stats["sha256"] == record["sha256"]
        assert (
            record["id"] == stats["id"]
            and len(record["provisions"]) == stats["provisions"]
        )
        assert sum(e[1] == "SampleTitle" for e in record["edges"]) == stats["named"]
    measured = collections.Counter()
    for e in summary["graph"]:
        if e["inSample"]:
            has_name = "SampleTitle" in e["methods"]
            has_tag = bool(set(e["methods"]) - {"SampleTitle"})
            measured[
                "both"
                if has_name and has_tag
                else "namedOnly"
                if has_name
                else "taggedOnly"
            ] += 1
    assert all(n == measured[k] for k, n in summary["overlap"].items())
    expected_drafts = {d["id"] for batch in records for d in batch["drafts"]}
    for file in ["crosswalks.json", "comparisons.json"]:
        assert set(read(ROOT / "data" / file)) == expected_drafts
    for f in (SITE / "downloads").glob("*.zip"):
        with zipfile.ZipFile(f) as z:
            assert z.testzip() is None
    print(
        f"Passed: {len(pages)} rendered pages, {linkcount} internal links/assets, {len(items)} reviewed records, {len(registry)} source links, {len(corpus['records'])} capture digests, graph counts and archives."
    )


if __name__ == "__main__":
    check()
