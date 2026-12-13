"""Re-extract primary-source checks from local files. Optional --fetch needs a new directory."""

import argparse
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import time
import unicodedata
from urllib.parse import urlsplit


HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / "evidence"
DOCUMENTS = EVIDENCE / "documents.json"
OBSERVATIONS = EVIDENCE / "passages.json"
OFFICIAL = {
    "supremecourt.uk",
    "cdn.websitebuilder.service.justice.gov.uk",
    "www.niassembly.gov.uk",
    "aims.niassembly.gov.uk",
    "www.health-ni.gov.uk",
}
PAGES = {
    "cheshire": (1, 20, 21, 22, 23, 24, 25, 37, 38, 42),
    "lawcentre": (1, 11, 12),
    "consultation": (1, 79),
    "committee": (1, 108, 109),
    "code": (1, 11, 12, 13),
    "reference": (
        1,
        3,
        4,
        7,
        8,
        9,
        10,
        15,
        16,
        19,
        20,
        21,
        22,
        27,
        35,
        65,
        66,
        67,
        68,
        69,
        70,
        71,
        72,
        73,
        74,
        75,
        76,
        79,
    ),
}
HTML = ("evidence", "answer")
OVER = re.compile(r"\boverrul(?:e[ds]?|ing)\b", re.IGNORECASE)


def require(check, message):
    if not check:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def normal(text):
    return " ".join(unicodedata.normalize("NFC", text).replace("\x02", "").split())


def digest(text):
    return sha256(normal(text).encode()).hexdigest()


def validate_receipts(receipts):
    require(set(receipts) == set(PAGES) | set(HTML), "Wrong set of public documents")
    for key, row in receipts.items():
        target = urlsplit(row["url"])
        ext = ".html" if key in HTML else ".pdf"
        require(
            target.scheme == "https"
            and target.netloc in OFFICIAL
            and not target.fragment
            and row["file"] == key + ext
            and row["http"] == 200
            and re.fullmatch(r"[a-f0-9]{64}", row["sha256"])
            and re.fullmatch(r"2026-12-13T\d\d:\d\d:\d\d\+00:00", row["observed"]),
            f"Invalid receipt for {key}",
        )


def fetch(folder, receipts):
    folder.mkdir(parents=True)
    for row in receipts.values():
        time.sleep(2)
        target = folder / row["file"]
        response = subprocess.run(
            [
                "curl",
                "--proto",
                "=https",
                "--silent",
                "--show-error",
                "--compressed",
                "--max-time",
                "80",
                "--user-agent",
                "LexfoldResearch/1.0 (UK law and NI legislative history, citation verification)",
                "--output",
                str(target),
                "--write-out",
                "%{http_code}",
                row["url"],
            ],
            text=True,
            capture_output=True,
            check=True,
        )
        require(
            response.stdout == "200", f"{row['url']} returned HTTP {response.stdout}"
        )
        print("Read", row["file"])


class Visible(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "title"}:
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style", "title"}:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def contents(path):
    parser = Visible()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    return normal(" ".join(parser.parts))


def found(text, start, end, *, first=0):
    left = text.index(start, first)
    right = text.index(end, left + len(start))
    return text[left:right].strip()


def html_record(folder):
    hearing = contents(folder / "evidence.html")
    answer = contents(folder / "answer.html")
    require(
        "Ms Lisa Trueman" in hearing and "Mr Sean McParland" in hearing,
        "Unexpected committee witnesses",
    )
    # Anchor on speech rather than an unstable page wrapper or ASP.NET state.
    pro = found(hearing, "The Law Centre believes", "The benefits arising")
    con = found(hearing, "The Department would not want", "On clause 276")
    require(
        "continuous or complete" in pro and "15 July" in pro and "7.22" in pro,
        "Check the oral revision of the Law Centre proposal",
    )
    require(
        "primary legislation" in con and "case law" in con,
        "Check the Department's objection",
    )
    require("47787/22-27" in answer and "23/06/2026" in answer, "Wrong Assembly answer")
    estimate = found(answer, "prior to the UKSC hearing", "case numbers.")
    require(
        "October 2025" in estimate
        and "20%" in estimate
        and "800" in estimate
        and "further work" in estimate,
        "Estimate and qualification must travel together",
    )
    return {
        "evidence": {"proposal_sha256": digest(pro), "response_sha256": digest(con)},
        "answer": {"estimate_and_caution_sha256": digest(estimate)},
    }


def source_pages(folder, key, pdfium):
    pages = {}
    with pdfium.PdfDocument(folder / (key + ".pdf")) as doc:
        wanted = range(1, len(doc) + 1) if key == "reference" else PAGES[key]
        for number in wanted:
            page = doc[number - 1]
            text = page.get_textpage()
            try:
                raw = text.get_text_bounded().replace("\r", "")
                pages[number] = re.sub(r"(?m)^\s*Page\s+\d+\s*$", "", raw).strip()
            finally:
                text.close()
                page.close()
    return pages


def overrules(pages):
    """Locate the five words afresh without trusting the cross-court record."""
    paragraph = None
    results = []
    for page, raw in pages.items():
        for line in raw.splitlines():
            # This is document-specific. A preceding number in quoted material
            # can be a false marker. Each of the five attributions was checked.
            number = re.match(r"^(\d+)\.\s+", line)
            if number:
                paragraph = int(number[1])
            for hit in OVER.finditer(line):
                results.append(
                    {
                        "paragraph": paragraph,
                        "page": page,
                        "word": hit.group().casefold(),
                    }
                )
    require(
        [row["paragraph"] for row in results] == [53, 74, 187, 205, 207],
        "Review the five matching paragraphs in the court PDF",
    )
    return results


def code_readings(code, draft):
    """Compare the two lists without retaining their text."""
    findings = []
    for name, pages, span, number, following in (
        ("2019 code", code, (11, 12, 13), "2.13.", "2.14."),
        ("2026 annex", draft, (73, 74, 75, 76), "2.16", "2.17"),
    ):
        text = normal(" ".join(pages[n] for n in span))
        questions = found(text, "2.6", "2.7")
        listing = found(text, number, following)
        listing = listing[len(number) :].split("Situations where")[0].strip()
        items = re.split(r" (?:a|b|c|d)\. ", listing)
        require(len(items) == 5, "Check all four items and introductory words")
        findings.append(
            {
                "document": name,
                "location": number.rstrip("."),
                "questions_at_2_6": questions.count("?"),
                "text_sha256": digest(listing),
                "casefolded_sha256": digest(listing.casefold()),
                "items_casefolded_sha256": [digest(s.casefold()) for s in items[1:]],
            }
        )
    return findings


def audit(folder):
    import pypdfium2 as pdfium

    require(str(pdfium.PYPDFIUM_INFO) == "5.7.1", "Use pypdfium2 5.7.1")
    published = read(DOCUMENTS)
    validate_receipts(published)
    for key, receipt in published.items():
        doc = folder / receipt["file"]
        if sha256(doc.read_bytes()).hexdigest() != receipt["sha256"]:
            label = "HTML wrapper or text" if key in HTML else "PDF"
            print(f"Changed {label} at {key}. Comparing the selected passages.")
    sources = {key: source_pages(folder, key, pdfium) for key in PAGES}
    for key, citation in (
        ("cheshire", "[2014] UKSC 19"),
        ("reference", "[2026] UKSC 16"),
    ):
        require(citation in normal(sources[key][1]), f"Wrong cover at {key}")
    return {
        "extractor": str(pdfium.PYPDFIUM_INFO),
        "engine": str(pdfium.PDFIUM_INFO),
        "pdf_pages_sha256": {
            key: {str(page): digest(data[page]) for page in PAGES[key]}
            for key, data in sources.items()
        },
        "html": html_record(folder),
        "matches": overrules(sources["reference"]),
        "codes": code_readings(sources["code"], sources["reference"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory", type=Path, help="A private directory outside the repository"
    )
    parser.add_argument(
        "--fetch", action="store_true", help="Fetch eight documents to a new directory"
    )
    opts = parser.parse_args()
    folder = opts.directory.resolve()
    if folder.is_relative_to(HERE.parents[1]):
        parser.error("Keep the underlying documents outside the repository")
    if opts.fetch:
        receipts = read(DOCUMENTS)
        validate_receipts(receipts)
        fetch(folder, receipts)
    require(
        audit(folder) == read(OBSERVATIONS), "Source pages or extraction have changed"
    )
    print("Selected pages, HTML passages, five word matches and two code lists agree")


if __name__ == "__main__":
    main()
