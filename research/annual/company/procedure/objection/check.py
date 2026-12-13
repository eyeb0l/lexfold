"""Trace the dated company-return directions through eleven UKGWA captures."""
from __future__ import annotations

import argparse
from datetime import datetime
import gzip
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ARCHIVE = "https://webarchive.nationalarchives.gov.uk/ukgwa/"
PUBLICATION = ("https://www.gov.uk/government/publications/directions-under-regulations-3-and-10-of-"
               "the-income-and-corporation-taxes-electronic-communications-regulations-2003-si-2003282")
OLD = ("https://assets.publishing.service.gov.uk/media/6475cb815f7bb7000c7fa156/"
       "Income_and_Corporation_Tax.odt")
NEW = PUBLICATION + "/income-and-corporation-taxes-electronic-communications-direction"
GUIDANCE = "https://www.gov.uk/guidance/support-your-claim-for-creative-industry-tax-reliefs"
TITLE = "Income and Corporation Taxes (Electronic Communications) direction"
FORM = "Support your claim for creative industry tax reliefs"
LINK = ("directions under regulations 3 and 10 of the Income and Corporation Taxes "
        "(Electronic Communications) Regulations 2003 (S.I. 2003/282) made on 8 December 2010")
MANIFEST = "7694df2c7edb7155723ab1e1ba4e2ca6d0884b252d2bc9d2acd16391c3f819c0"


def require(ok, note):
    if not ok:
        raise ValueError(note)


def digest(raw):
    return sha256(raw).hexdigest()


def serial(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def words(s):
    return " ".join(s.split())


class Page(HTMLParser):
    """Keep the text of main and only the two named cross-references or document link."""

    def __init__(self, source):
        super().__init__()
        self.source = source
        self.main = False
        self.skip = []
        self.parts = []
        self.href = None
        self.label = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self.main = True
        if not self.main:
            return
        if tag in {"style", "script", "svg", "noscript"}:
            self.skip.append(tag)
        if tag == "a" and not self.skip:
            require(self.href is None, "Nested link")
            self.href = urljoin(self.source, dict(attrs).get("href") or "")
            self.label = []

    def handle_data(self, data):
        if self.main and not self.skip:
            self.parts.append(data)
            if self.href is not None:
                self.label.append(data)

    def handle_endtag(self, tag):
        if self.skip:
            if self.skip[-1] == tag:
                self.skip.pop()
        elif tag == "a" and self.href is not None:
            title = words("".join(self.label))
            if title in {TITLE, LINK, FORM}:
                self.links.append([title, self.href])
            self.href = None
        elif tag == "main":
            self.main = False

    def extract(self, raw):
        self.feed(raw.decode("utf-8"))
        self.close()
        require(self.parts and not self.main and not self.skip and self.href is None, "Incomplete page")
        return {"text": words(" ".join(self.parts)), "links": self.links}


def extract(source, raw):
    if source != OLD:
        return Page(source).extract(raw)
    with ZipFile(BytesIO(raw)) as archive:
        require(archive.getinfo("content.xml").file_size < 1_000_000, "Unexpected ODT size")
        content = ET.fromstring(archive.read("content.xml"))
    body = content.find("{*}body/{*}text")
    require(body is not None, "Missing ODT text")
    for elem in body.iter():
        name = elem.tag.rsplit("}", 1)[-1]
        if name in {"s", "line-break", "tab"}:
            elem.text = " "
        if name in {"p", "h", "note-citation", "note"}:
            elem.tail = " " + (elem.tail or "")
    return {"text": words("".join(body.itertext())), "links": []}


def check_reading(pages):
    for stamp in ("20250304102459", "20250807112315", "20260806092430"):
        page = pages[stamp]
        require(page["links"] == [[FORM, GUIDANCE], [LINK, PUBLICATION]], "Creative links " + stamp)
        require(LINK + " apply to a Creative Industry amendment" in page["text"], "Scope " + stamp)
        require("CREC081300" not in page["text"], "Manual reference " + stamp)
        phrase = "using, and in accordance with the guidance for, the filing product"
        require((phrase in page["text"]) == stamp.startswith("202503"), "Form guidance " + stamp)
        if not stamp.startswith("202503"):
            require("using the filing product provided by HMRC" in page["text"], "Revised form " + stamp)
    for stamp in ("20250328215443", "20250805210251", "20260602154011", "20260721154321"):
        target = NEW if stamp == "20260721154321" else OLD
        require(pages[stamp]["links"] == [[TITLE, target]], "Document destination " + stamp)
    old = pages["20250305212421"]["text"]
    require(all(s in old for s in (
        "using, and in accordance with the guidance for, the filing product",
        "included as part of the return must be sent as Portable Document Format (PDF) files",
        "The guidance for the filing product provided by HMRC",
        "computations showing the derivation of the entries in the company tax return form "
        "from the accounts must be delivered in iXBRL format",
        "in respect of all specified information included in those accounts and computations",
        "“Specified information” means items within the minimum set of XBRL tags",
        "8th December 2010", "have effect from 4 January 2011",
    )), "Earlier general direction")
    new = pages["20260710202450"]["text"]
    require(all(s in new for s in (
        "Updated 8 July 2026", "10. Revocation The following direction is revoked:",
        "8th December 2010", "11. Commencement These directions have effect from 31 July 2025.",
        "must be prepared in accordance with the format published",
        "The prescription encompasses layout, content and XBRL tagging of the computation",
        "in respect of all information included in those accounts and computations",
    )), "Later general direction")
    require("This requirement is set out in paragraph 5(g)" in pages["20260721154321"]["text"],
            "Update note")
    for text in (old, new):
        require("CT600 XML Schema" in text and "Schematron schema" in text,
                "Electronic return requirements")


def verify(originals=None):
    evidence = HERE / "evidence"
    manifest = (evidence / "manifest.json").read_bytes()
    require(digest(manifest) == MANIFEST, "Changed archive manifest")
    captures = json.loads(manifest)
    pages = {}
    historical = []
    for name, item in captures.items():
        date = datetime.fromisoformat(item["memento"])
        stamp = date.strftime("%Y%m%d%H%M%S")
        source = item["source"]
        require(item["http"] == 200 and item["url"] == f"{ARCHIVE}{stamp}id_/{source}"
                and stamp not in pages, "Memento " + name)
        saved = gzip.decompress((evidence / item["file"]).read_bytes())
        require(digest(saved) == item["sha256"], "Extract changed " + name)
        if originals is not None:
            ext = ".odt" if source == OLD else ".html"
            raw = (originals / (stamp + ext)).read_bytes()
            require(len(raw) == item["bytes"] and digest(raw) == item["response_sha256"],
                    "Capture changed " + name)
            require(serial(extract(source, raw)) == saved, "Projection changed " + name)
        pages[stamp] = json.loads(saved)
        if source == OLD:
            historical.append((item["bytes"], item["response_sha256"], item["sha256"]))
    require(len(pages) == 11 and len(historical) == 3 and len(set(historical)) == 1,
            "Coverage or identity of earlier files")
    check_reading(pages)
    return len(pages)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, help="UKGWA response bodies named by UTC timestamp")
    print(f"Verified {verify(parser.parse_args().originals)} captures of the two routes to filing.")
