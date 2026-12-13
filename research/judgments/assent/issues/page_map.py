"""Map HTML paragraph numbers to the first printed page, without storing court text."""

from __future__ import annotations

from bisect import bisect_right
from contextlib import closing
from hashlib import sha256
from io import BytesIO
from itertools import accumulate
import json
from pathlib import Path
import re
import sys
from unicodedata import normalize

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1]
HEADINGS = HERE.parent / "headings"
CITATION = "[2025] UKSC 10"
FILE = "uksc-2023-0062"
SUFFIXES = ("i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix")
TRIAL = {13: 2018, 241: 2918, 265: 2918, 314: 2918}
STREAM = "f5d29059c76783ebd727883ca8d9405cc52ab896150ebb57f249d5dea4561e19"
ALIGNMENT = "89aae7917f21abb98f43ff56c1707001c60fbc99d102c62a6f36b91d9de27e9b"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), f"Duplicate field in {path.name}")
        return dict(pairs)

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def metadata():
    """Use the same editions and paragraph positions as the two broader studies."""
    sys.path.insert(0, str(HEADINGS))
    try:
        from bylines import load
    finally:
        sys.path.pop(0)
    register, positions = load()
    entry = register[CITATION]
    require(entry == read(HEADINGS / "register.json")[CITATION], "Byline register changed")
    html, = (r for r in read(STUDY / "readings.json")["pages"] if r["citation"] == CITATION)
    article = html["receipt"]
    pdf = read(STUDY / "papers.json")["documents"][CITATION]
    paper = pdf["document"]
    require(article["url"] == entry["url"] and article["file"] == FILE + ".html"
            and paper["file"] == FILE + ".pdf" and article["http"] == paper["http"] == 200,
            "Different UKSC editions")
    paragraphs = positions[entry["url"]]
    require(sorted(paragraphs) == list(range(1, 336)) and paragraphs[42] == 91
            and paragraphs[238] == 382 and paragraphs[239] == 394
            and paragraphs[312] == 495 and paragraphs[313] == 499,
            "Unexpected paragraph map")
    return entry, paragraphs, html, pdf


def compact(text):
    return "".join(c for c in normalize("NFKD", text) if c.isalnum()).casefold()


def originals(html_path, pdf_path, html, pdf, paragraphs):
    """Replay against the two locally held files. This function makes no requests."""
    raw = html_path.read_bytes()
    binary = pdf_path.read_bytes()
    require(sha256(raw).hexdigest() == html["receipt"]["sha256"]
            and sha256(binary).hexdigest() == pdf["document"]["sha256"], "Different originals")
    sys.path.insert(0, str(HEADINGS))
    try:
        from read_html import Structure
    finally:
        sys.path.pop(0)
    from pypdf import PdfReader
    import pypdfium2

    parser = Structure()
    parser.feed(raw.decode("utf-8"))
    parser.close()
    lines = parser.lines
    require(len(lines) == html["blocks"]
            and sha256(" ".join(lines).encode()).hexdigest() == html["sha256"],
            "Different HTML text")
    for n, block in paragraphs.items():
        require(lines[block - 1].startswith(f"{n}."), f"Number of paragraph {n}")
    for suffix, block in zip(SUFFIXES, range(383, 392)):
        require(lines[block - 1].startswith(f"({suffix})"), f"Subdivision 238({suffix})")
    # These occurrences sit in the appellants' quoted written case in [312].
    require(all(lines[i - 1].startswith("42.") for i in (497, 498)), "Quoted 42 labels")
    actual = {}
    trial = re.compile(r"\[2018\] EWHC (\d+) \(Comm\)")
    for i, block in enumerate(lines, 1):
        if "[2019] Bus LR 1166" not in block:
            continue
        for match in trial.finditer(block):
            paragraph = max(n for n, start in paragraphs.items() if start <= i)
            require(paragraph not in actual, "Trial citation pairing")
            actual[paragraph] = int(match[1])
    require(actual == TRIAL, "Check the two reported case numbers")

    blocks = [""] + [compact(line) for line in lines[1:]]
    first = []
    with closing(pypdfium2.PdfDocument(binary)) as doc:
        for i in range(len(doc)):
            with closing(doc[i]) as page, closing(page.get_textpage()) as text:
                first.append(text.get_text_bounded())
    with closing(PdfReader(BytesIO(binary))) as doc:
        second = [page.extract_text() for page in doc.pages]

    def extract(pages):
        require(len(pages) == pdf["reading"]["pages"] == 113, "PDF page count")
        # The cover and counsel list precede the byline. Strip each running folio
        # by its expected physical page number, never all bare numbers.
        return ["", ""] + [
            compact(re.sub(rf"(?m)^\s*Page\s+{i}\s*$", "", page))
            for i, page in enumerate(pages[2:], 3)
        ]

    paper = extract(first)
    require(paper == extract(second), "Different PDF text or page break")
    stream = "".join(blocks)
    require("".join(paper) == stream, "HTML and PDF alphanumeric streams differ")
    return {
        "html_sha256": html["receipt"]["sha256"], "pdf_sha256": pdf["document"]["sha256"],
        "sequence_sha256": sha256(stream.encode()).hexdigest(), "characters": len(stream),
        "block_lengths": list(map(len, blocks)), "page_lengths": list(map(len, paper)),
    }


def mapping(record, entry, paragraphs, html, pdf):
    require(record["html_sha256"] == html["receipt"]["sha256"]
            and record["pdf_sha256"] == pdf["document"]["sha256"], "Stale page evidence")
    blocks, pages = record["block_lengths"], record["page_lengths"]
    require(len(blocks) == html["blocks"] == 529 and len(pages) == pdf["reading"]["pages"] == 113,
            "Incomplete alignment")
    require(all(type(n) is int for n in blocks + pages) and blocks[0] == 0
            and pages[:2] == [0, 0] and min(blocks[1:] + pages[2:]) > 0, "Missing text")
    require(sum(blocks) == sum(pages) == record["characters"] == 236356, "Length mismatch")
    require(record["sequence_sha256"] == STREAM, "Unexpected text digest")
    canonical = json.dumps(record, sort_keys=True, indent=2) + "\n"
    require(sha256(canonical.encode()).hexdigest() == ALIGNMENT, "Unexpected page boundaries")
    starts = [0, *accumulate(blocks)]
    ends = list(accumulate(pages))

    def page(block):
        return 1 + bisect_right(ends, starts[block - 1])

    return {
        "bylines": {r["authors"][0]: page(r["heading"]) for r in entry["bylines"]},
        "paragraphs": {str(n): page(block) for n, block in paragraphs.items()},
        "subdivisions": {f"238({s})": page(b) for s, b in zip(SUFFIXES, range(383, 392))},
    }
