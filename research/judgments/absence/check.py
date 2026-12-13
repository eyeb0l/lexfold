"""Check the outside-both-searches ledger against frozen Court receipts, offline."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
COLUMNS = "citation reading reasons_by paragraphs focus explanation court_html court_pdf".split()
READINGS = ("yes", "uncertain", "none_found")
# All in-period citations, then those outside both searches.
FRAME = {2024: (43, 17), 2025: (49, 28), 2026: (38, 18)}
CUTOFF = date(2026, 12, 1)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def outside(pages):
    """Reconstruct the unit of analysis from all pages, including duplicate copies."""
    unique = {}
    for page in pages:
        citation = page["citation"]
        match = re.fullmatch(r"\[(\d{4})\] UKSC ([1-9]\d*)", citation)
        day = date.fromisoformat(page["handed"])
        require(match and int(match[1]) == day.year, f"{citation} date mismatch")
        key = day.year, int(match[2])
        previous = unique.setdefault(key, page)
        require(page["handed"] == previous["handed"], f"{citation} conflicting dates")
        if day.year in FRAME and day <= CUTOFF:
            # Some matching pages differ in text. Only their inclusion in the
            # other group matters here. Require identical text for this audit.
            require(isinstance(page["matches"], list) and
                    bool(page["matches"]) == bool(previous["matches"]),
                    f"{citation} conflicting selection")
            if not page["matches"]:
                require(page["sha256"] == previous["sha256"], f"{citation} conflicting copies")
    all_counts = Counter()
    selected = {}
    for (year, _), page in sorted(unique.items()):
        if year in FRAME and date.fromisoformat(page["handed"]) <= CUTOFF:
            all_counts[year] += 1
            if page["matches"] == []:
                selected[page["citation"]] = page
    counts = Counter(int(c[1:5]) for c in selected)
    require({y: (all_counts[y], counts[y]) for y in FRAME} == FRAME, "Frame changed")
    return selected


def references(row):
    citation = row["citation"]
    numbers = set()
    previous = 0
    for item in row["paragraphs"].split(", "):
        require(re.fullmatch(r"[1-9]\d*(?:-[1-9]\d*)?", item), f"{citation} bad reference")
        endpoints = [int(n) for n in item.split("-")]
        start, end = endpoints[0], endpoints[-1]
        require(previous < start <= end and (len(endpoints) == 1 or start < end),
                f"{citation} out of order or overlapping references")
        numbers.update(range(start, end + 1))
        previous = end
    require(row["focus"] in {str(n) for n in numbers}, f"{citation} uncited focus")
    return numbers


def verified(folder, receipt):
    path = folder / receipt["file"]
    data = path.read_bytes()
    require(sha256(data).hexdigest() == receipt["sha256"], f"Changed file {path}")
    return data


def check_passages(root, page, document, numbers, focus, pdf_page):
    """Compare paragraph openings in private copies, with a page constraint for the focus."""
    from io import BytesIO
    from pypdf import PdfReader
    from screen import projection

    citation = page["citation"]
    derived, lines = projection(verified(root / "observed", page["receipt"]))
    require(derived == {k: v for k, v in page.items() if k != "receipt"},
            f"{citation} HTML reading changed")
    def compact(s):
        return re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", s).casefold())

    markers = defaultdict(list)
    for line in lines:
        match = re.match(r"^(\d+)\.\s*(.*)", line)
        if match:
            markers[int(match[1])].append(compact(match[2])[:26])
    require(numbers <= markers.keys(), f"{citation} missing paragraphs {numbers - markers.keys()}")
    pdf = PdfReader(BytesIO(verified(root / "editions", document["document"])))
    require(len(pdf.pages) == document["reading"]["pages"], f"{citation} PDF length")
    found = set()
    for index, sheet in enumerate(pdf.pages, 1):
        text = sheet.extract_text()
        for match in re.finditer(r"(?m)^[ \t]*(\d+)\s*\.", text):
            n = int(match[1])
            if n in numbers and (n != focus or index == pdf_page):
                head = compact(text[match.end():match.end() + 90])
                if any(len(s) >= 8 and head.startswith(s) for s in markers[n]):
                    found.add(n)
    require(focus in found, f"{citation} cannot locate paragraph {focus} on PDF page {pdf_page}")
    require(numbers == found, f"{citation} unmatched paragraph openings {numbers - found}")


def check(rows, pages, documents, originals=None):
    selected = outside(pages)
    require([r["citation"] for r in rows] == list(selected),
            "Expected one row per excluded citation in numerical order")
    counts = {year: Counter() for year in FRAME}
    for row in rows:
        citation = row["citation"]
        page = selected[citation]
        document = documents[citation]
        reading = document["reading"]
        require(list(row) == COLUMNS and all(v and v == v.strip() for v in row.values()),
                f"{citation} missing or malformed fields")
        require(row["reading"] in READINGS, f"{citation} unknown reading")
        require(re.fullmatch(r"[A-Za-z, -]+ \([345]/5\)", row["reasons_by"]),
                f"{citation} expected majority attribution")
        require(row["court_html"] == page["receipt"]["url"], f"{citation} HTML source")
        require(reading["citations"] == [citation] and reading["matches"] == [],
                f"{citation} PDF search disagrees")
        address, _, fragment = row["court_pdf"].partition("#page=")
        require(address == document["document"]["url"] and re.fullmatch(r"[1-9]\d*", fragment)
                and int(fragment) <= reading["pages"], f"{citation} PDF source or page")
        numbers = references(row)
        if originals:
            check_passages(originals, page, document, numbers, int(row["focus"]), int(fragment))
        counts[int(citation[1:5])][row["reading"]] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path,
                        help="Local folder containing observed/ and editions/ (requires pypdf)")
    args = parser.parse_args()
    if args.originals:
        sys.path.insert(0, str(HERE.parent))
    pages = json.loads((HERE.parent / "readings.json").read_text(encoding="utf-8"))["pages"]
    documents = json.loads((HERE.parent / "papers.json").read_text(encoding="utf-8"))["documents"]
    with (HERE / "review.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t", strict=True))
    counts = check(rows, pages, documents, args.originals)
    print("year", *READINGS, sep="\t")
    for year, count in counts.items():
        print(year, *(count[r] for r in READINGS), sep="\t")
    print(f"{len(rows)} judgments checked against receipts")
    if args.originals:
        total = sum(len(references(row)) for row in rows)
        print(f"{total} paragraph openings matched across local HTML and PDF copies")


if __name__ == "__main__":
    main()
