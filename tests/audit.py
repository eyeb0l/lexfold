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

if not __debug__:
    raise SystemExit("Release checks require Python assertions. Remove -O or -OO and unset PYTHONOPTIMIZE.")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from sources import citations
from field_sheets import print_kit
import field_revision
import earlier_reader
from propositions import proof_kit
from downloads import ARCHIVES, CREDITS, EVIDENCE, archive_for, archive_credits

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
    later=read(ROOT/"research/draft_review/baselines/results.json")
    assert set(later)=={r["id"] for batch in records for r in batch["drafts"]}
    for name in ("draft-legislation.md","report.md"):
        text=(SITE/"downloads"/name).read_text()
        for key,baseline in later.items():
            section=text.split(" "+key+" · ")[-1].split("Original draft · 1 January 2025",1)[0]
            assert baseline["later"] in section,(name,key,"later law")
            for ref in baseline["later_sources"]:
                assert "]("+ref["url"]+")" in section,(name,key,ref["label"])
    timeline=(SITE/"downloads/Timeline.lean").read_text()
    for name in ("Decisions","Observed"):
        source=(ROOT/f"research/judgments/chronology/{name}.lean").read_text()
        assert source.partition("\n")[2] in timeline,name
    registry = read(ROOT / "data/sources.json")
    expected = citations()
    assert {r["url"]: set(r["usedBy"]) for r in registry} == expected
    assert len({r["id"] for r in registry})==len(registry)
    access=read(ROOT/"docs/source-access.json")["sources"]
    assert len(access)==len(expected) and {r["url"] for r in access}==expected.keys()
    exceptions={r["url"] for r in access if r["status"] not in {
        "accessible","archived-xml-matched","pdf-signature-verified","xml-locator-matched","xml-contents-locator-matched"
    }}
    followups=read(ROOT/"research/verification/reviews.json")
    assert read(SITE/"downloads/source-readings.json")==followups
    covered={r["url"] for r in followups}
    assert exceptions<=covered,sorted(exceptions-covered)
    assert len(followups)==len(covered) and covered<=expected.keys()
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
    folder=SITE/"downloads"
    lines=(folder/"SHA256SUMS").read_text().splitlines()
    hashes={name:digest for digest,name in (line.split("  ",1) for line in lines)}
    assert len(hashes)==len(lines) and set(hashes)=={p.name for p in folder.iterdir() if p.name!="SHA256SUMS"}
    for name,digest in hashes.items():
        with (folder/name).open("rb") as stream:
            assert hashlib.file_digest(stream,"sha256").hexdigest()==digest,name
    for name,source in EVIDENCE.items():
        assert (folder/name).read_bytes()==(ROOT/"research"/source).read_bytes(),name
    # Keep the issued questions reproducible and the submitted answers private.
    reader=read(folder/"earlier-checks.json")["reader"]
    assert hashes[earlier_reader.PACK]==reader["archive_sha256"]
    assert reader["return_sha256"] not in hashes.values()
    # These Companies Act files document an out-of-period response. Keep
    # them in the research archive, never as dated proof in the source list.
    evidence=read(folder/"capacity.json")
    rejected={"research/judgments/management/capacity/evidence/"+evidence["xml"][key]["file"]
              for key in evidence["legislation"]["outside"]}
    assert rejected.isdisjoint(row.get("archive") for row in access)
    members=set()
    generated = {"Lean-studies.zip":proof_kit(), "TX-01-masters.zip":print_kit(),
                 earlier_reader.PACK:earlier_reader.kit(), **field_revision.kits()}
    assert {f.name for f in folder.glob("*.zip")} == set(generated) | set(ARCHIVES)
    assert (folder/"credits.md").read_bytes()==CREDITS.read_bytes()
    for term in ["Scottish Parliament Copyright Licence","28 August 2026","FER0655721",
                 "IC-398998-F5B2","© EAT 2024","NICA 36"]:
        assert all(term in path.read_text() for path in (SITE/"downloads.html", folder/"report.md", CREDITS)),term
    for file,expected_files in generated.items():
        with zipfile.ZipFile(folder/file) as z:
            assert z.namelist()==list(expected_files)
            for name,body in expected_files.items():
                assert (ROOT/name).resolve().is_relative_to(ROOT)
                assert z.read(name)==body,(file,name)
                if file=="Lean-studies.zip" and name!="README.md":
                    assert (folder/name).read_bytes()==body,name
    for file in ARCHIVES:
        with zipfile.ZipFile(folder/file) as z:
            credit="docs/CREDITS.md" if file=="research-materials.zip" else archive_credits(file)
            assert z.read(credit)==CREDITS.read_bytes()
            for name in z.namelist():
                assert name not in members and (ROOT/name).resolve().is_relative_to(ROOT),name
                members.add(name)
                if name==credit:
                    continue
                assert archive_for(name)==file,name
                body=z.read(name)
                assert body==(ROOT/name).read_bytes(),name
                assert hashlib.sha256(body).hexdigest()!=reader["return_sha256"],name
    assert rejected<=members
    assert "research/annual/bills/minutes-page-2-extract.pdf.gz" in members
    assert "research/annual/bills/minutes.pdf.gz" not in members
    for item in read(ROOT/"docs/source-access.json")["sources"]:
        if path:=item.get("archive"):
            assert path in members,path
    print(
        f"Passed: {len(pages)} rendered pages, {linkcount} internal links/assets, {len(items)} reviewed records, {len(registry)} source links, {len(corpus['records'])} capture digests, graph counts and archives."
    )


if __name__ == "__main__":
    check()
