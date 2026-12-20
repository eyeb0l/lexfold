"""Check the actual offline reading edition and the blank TX-01 v3 masters."""
from __future__ import annotations

import argparse
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
DOWNLOADS = HERE.parent / "site/downloads"
LONGER = {"staff/agreement.html": 2, "staff/assessor.html": 3, "staff/operations.html": 2,
          "staff/practice.html": 2, "staff/protocol.html": 3}


class MasterText(HTMLParser):
    """Read the printed content, including list numbers and explicit page starts."""

    def __init__(self, html, agreement):
        super().__init__()
        self.agreement = agreement
        self.pages = []
        self.inside = False
        self.lists = []
        self.feed(html)
        self.close()
        if not self.pages or self.inside or self.lists:
            raise ValueError("Incomplete print master")

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            if self.pages:
                raise ValueError("Multiple main elements")
            self.inside = True
            self.pages.append([])
        if not self.inside:
            return
        if tag == "h2" and (self.agreement or "start" in dict(attrs).get("class", "").split()):
            self.pages.append([])
        if tag in ("ul", "ol"):
            self.lists.append(0 if tag == "ol" else None)
        if tag == "li" and self.lists[-1] is not None:
            self.lists[-1] += 1
            self.pages[-1].append(f"{self.lists[-1]}.")

    def handle_endtag(self, tag):
        if tag == "main":
            self.inside = False
        if self.inside and tag in ("ul", "ol"):
            self.lists.pop()

    def handle_data(self, text):
        if self.inside:
            self.pages[-1].append(text)


def check_text(name, html, printed):
    # The agreement breaks at its second heading and has no printed folios.
    agreement = name == "staff/agreement.html"
    sections = MasterText(html, agreement).pages
    if len(sections) > 1 and not agreement:
        title = PurePosixPath(name).stem.title()
        for i, parts in enumerate(sections, 1):
            parts.insert(0, f"{i} / {len(sections)} TX-01 · Version 3 · {title}")
    for i, (parts, text) in enumerate(zip(sections, printed, strict=True), 1):
        expected = "".join("".join(parts).split())
        actual = "".join(text.split())
        if not expected or actual != expected:
            raise ValueError(f"Printed text differs from {name}, section {i}")


def extract(base, archive, match):
    names = set()
    with ZipFile(DOWNLOADS / archive) as source:
        for name in source.namelist():
            if not re.fullmatch(match, name):
                if name.lower().endswith((".xhtml", ".html")):
                    raise ValueError(f"Unrecognised reading file {name}")
                continue
            if name in names or any(part in ("", ".", "..") for part in name.split("/")):
                raise ValueError(f"Unexpected archive member {name}")
            path = base / PurePosixPath(name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.read(name))
            names.add(name)
    return names


def check_prints(base, masters):
    from pypdf import PdfReader
    import pypdfium2 as pdfium

    for size in ("A4", "Letter"):
        counts = Counter()
        for name in sorted(masters):
            path = (base / size / name).with_suffix(".pdf")
            expected = LONGER.get(name, 1)
            with PdfReader(path) as reader:
                if len(reader.pages) != expected:
                    raise ValueError(f"{size} {name}: expected {expected} pages, got {len(reader.pages)}")
                check_text(name, (base / name).read_text(encoding="utf-8"),
                           [page.extract_text() for page in reader.pages])
            with pdfium.PdfDocument(path) as doc:
                if len(doc) != expected:
                    raise ValueError(f"Readers disagree on pagination of {path}")
                for i, page in enumerate(doc):
                    width, height = page.get_size()
                    text = page.get_textpage()
                    if not text.count_chars():
                        raise ValueError(f"Blank page {name} {size} {i+1}")
                    for pos in range(text.count_chars()):
                        left, bottom, right, top = text.get_charbox(pos)
                        if left < 0 or right > width or bottom < 0 or top > height:
                            raise ValueError(f"Text outside {size} page {i+1} in {name}")
                    text.close()
                    page.close()
            counts[expected] += 1
        print(f"{size} masters by page count {dict(sorted(counts.items()))}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", nargs="?", default="chrome",
                        choices=("chrome", "chromium", "firefox", "webkit"))
    parser.add_argument("--axe", action="store_true", help="scan all documents at normal text size")
    parser.add_argument("--print", dest="paper", action="store_true",
                        help="check both paper sizes with pypdf and pypdfium2 in a Chromium browser")
    args = parser.parse_args()
    if args.paper and args.engine not in ("chrome", "chromium"):
        parser.error("PDF generation requires Chrome or Chromium")
    with tempfile.TemporaryDirectory() as scratch:
        base = Path(scratch)
        book = extract(base, "report.epub", r"EPUB/(?:[\w-]+\.xhtml|book\.css)")
        masters = extract(base, "TX-01-v3-masters.zip", r"(?:reader|staff)/[\w/-]+\.html")
        if "EPUB/book.css" not in book or "EPUB/contents.xhtml" not in book:
            raise ValueError("Missing book stylesheet or contents")
        if len(masters) != 30 or not LONGER.keys() <= masters:
            raise ValueError("Unexpected v3 master list")
        script = ["node", str(HERE / "editions.cjs"), str(base), args.engine]
        if args.axe:
            script.append("--axe")
        if args.paper:
            script.append("--print")
        result = subprocess.run(script)
        if result.returncode:
            return result.returncode
        if args.paper:
            check_prints(base, masters)
    return 0


if __name__ == "__main__":
    sys.exit(main())
