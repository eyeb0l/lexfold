"""Check the PDF citation register offline, optionally against both PDF readers."""
from __future__ import annotations

from argparse import ArgumentParser
from bisect import bisect_left
from collections import Counter
from contextlib import closing
from csv import DictReader
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1]

STANDARD = re.compile(r"\[(\d{4})\] UKSC ([1-9]\d*)")
OTHER = {
    "report": re.compile(r"(?:\[\d{4}\]|\d{4}) SC \(UKSC\) \d+"),
    "case-number": re.compile(r"UKSC \d{4}/\d{4}"),
    "unnumbered": re.compile(r"\[\d{4}\] UKSC"),
}
# Search for the court token independently. An unexplained token stops the replay.
COURT = re.compile(r"UKSC|(?<![a-z])U\s*K\s*S\s*C(?![a-z])", re.I)
WINDOW = re.compile(
    r"\[\s*\d{4}\s*\]\s*U\s*K\s*S\s*C\s*\d+\b"
    r"|\[\d{4}\]\s+UKSC(?=;)"
    r"|(?:\[\d{4}\]|\d{4})\s+SC\s*\(UKSC\)\s*\d+\b"
    r"|UKSC\s+\d{4}/\d{4}\b"
)
FOLIO = re.compile(r"(?im)^[ \t]*Page[ \t]+\d+[ \t]*$")
COVER = re.compile(r"(?m)^[ \t]*JUDGMENT\s+GIVEN\s+ON\b")
PARA = re.compile(r"(?m)^[ \t]*([1-9]\d{0,2})\.\s")
FIELDS = "source ordinal target page pin marker identity authors role note".split()
IDENTITIES = {"match", "appeal", "linked", "reversed", "ship-cargo", "spelling"}
ROLES = {"rule", "example", "background", "submission", "history", "distinction"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    data = {}
    for key, value in pairs:
        require(key not in data, f"Repeated key {key}")
        data[key] = value
    return data


def load(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def manifest():
    """Bind each case to its edition without depending on the parent study's prose."""
    cases = load(STUDY / "results.json")["records"]
    papers = load(STUDY / "papers.json")["documents"]
    documents = {}
    for case in cases:
        key, citation = case["key"], case["citation"]
        match = STANDARD.fullmatch(citation)
        require(match and "-".join(match.groups()) == key, f"Unexpected key {key}")
        require(key not in documents, f"Repeated case {key}")
        paper = papers[citation]
        doc = paper["document"]
        require(doc["url"] == case["pdf"] and doc["http"] == 200, f"Edition mismatch for {key}")
        require(Path(doc["file"]).name == doc["file"], f"Invalid filename for {key}")
        documents[key] = {
            "citation": citation, "handed": case["handed"], "short": case["short"],
            "url": doc["url"], "file": doc["file"], "sha256": doc["sha256"],
            "pages": paper["reading"]["pages"],
        }
    # The archive also holds three later judgments outside the parent study.
    require(len(documents) == 130, "Unexpected cohort")
    return documents


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def has_name(text, fragment):
    # Permit line wrapping, punctuation and artificial word breaks. The outer
    # boundaries matter for initials such as N3, which could match 'section 3'.
    letters = re.findall(r"[a-z0-9]", fragment.lower())
    pattern = r"(?<![a-z0-9])" + r"[^a-z0-9]*".join(letters) + r"(?![a-z0-9])"
    return bool(letters and re.search(pattern, text, re.I))


def scan(key, pages, reviews=()):
    """Keep only physical pages, paragraph locations and citation-sized strings."""
    pages = [p.replace("\r\n", "\n").replace("\r", "\n") for p in pages]
    headings = [n for n, p in enumerate(pages, 1) if COVER.search(p)]
    require(headings == [1], f"Check cover positions in {key}")
    # A paragraph may start at the very top of a page with no printed folio.
    text = "\n\f\n".join(FOLIO.sub("", page) for page in pages)
    breaks = [m.start() for m in re.finditer("\f", text)]
    positions = []
    for p in PARA.finditer(text):
        if int(p[1]) == len(positions) + 1:
            positions.append(p.start())
    # Follow the consecutive sequence. A line beginning "475." in one set of
    # reasons is a law report page, and quoted paragraphs can restart at 1.
    windows = list(WINDOW.finditer(text))
    recognised = [m.start() + COURT.search(m[0]).start() for m in windows]
    observed = [m.start() for m in COURT.finditer(text)]
    require(recognised == observed, f"Unclassified UKSC text in {key}")
    tokens, names = [], {}
    for m in windows:
        page = 1 + bisect_left(breaks, m.start())
        number = bisect_left(positions, m.start())
        pin = str(number) if number else ""
        if key == "2026-24" and page >= 66:
            require("ANNEX: KEY CASES" in " ".join(text[:m.start()].split()), "Check annex")
            pin = "annex"
        if key == "2026-25" and page == 49 and number == 124:
            require("El-Khouri" in text[positions[123]:m.start()], "Check heading")
            pin = "heading before 125"
        # Preserve line breaks and the physical boundary in a split citation.
        token = re.sub(r"[ \t\n]*(\f|\n)[ \t\n]*", r"\1", m[0])
        token = re.sub(r"[ \t]+", " ", token)
        tokens.append([page, pin, token])
        if page > 1 and key_from_token(token, loose=True):
            names[len(names) + 1] = text[positions[number-1]:m.start()] if number else ""
    for row in reviews:
        near = names[int(row["ordinal"])]
        require(has_name(near, row["marker"]), f"Check citing name in {key} at {row['pin']}")
    return tokens


def key_from_token(token, *, loose=False):
    printed = " ".join(token.split())
    if loose:
        printed = re.sub(r"U\s*K\s*S\s*C", "UKSC", printed)
        printed = re.sub(r"\[\s*(\d{4})\s*\]", r"[\1]", printed)
    match = STANDARD.fullmatch(printed)
    if match:
        return "-".join(match.groups())
    return None


def project(documents, tokens):
    """Classify PDFium tokens, preserving every occurrence in reading order."""
    require(set(documents) == set(tokens), "Incomplete token register")
    mentions, alternatives = {}, {}
    for source, doc in documents.items():
        stream = tokens[source]
        require(stream and stream[0] == [1, "", doc["citation"]], f"Check cover of {source}")
        found = mentions[source] = []
        previous = 1
        for page, pin, token in stream[1:]:
            require(type(page) is int and 1 < page <= doc["pages"] and page >= previous,
                    f"Invalid page in {source}")
            previous = page
            require(token.count("\f") <= 1 and page + token.count("\f") <= doc["pages"],
                    f"Invalid page span in {source}")
            target = key_from_token(token)
            if target:
                require(re.fullmatch(r"[1-9]\d*|annex|heading before 125", pin),
                        f"Missing location in {source}")
                entry = {"target": target, "page": page, "pin": pin}
                if "\f" in token:
                    entry["end_page"] = page + 1
                found.append(entry)
            else:
                printed = " ".join(token.split())
                kinds = [kind for kind, pattern in OTHER.items() if pattern.fullmatch(printed)]
                require(len(kinds) == 1, f"Unexpected form in {source} on p {page}")
                alternatives.setdefault(source, []).append(
                    {"kind": kinds[0], "page": page, "pin": pin, "printed": printed}
                )
    return mentions, alternatives


def read_reviews():
    with (HERE / "reviews.tsv").open(encoding="utf-8", newline="") as handle:
        rows = DictReader(handle, delimiter="\t")
        require(rows.fieldnames == FIELDS, "Unexpected review columns")
        return list(rows)


def verify_reviews(mentions, rows):
    expected = [
        (source, str(i), item["target"], str(item["page"]), item["pin"])
        for source, items in mentions.items()
        for i, item in enumerate(items, 1) if item["target"] in mentions
    ]
    locations = []
    for row in rows:
        require(set(row) == set(FIELDS) and all(row.values()), "Incomplete review")
        require(row["identity"] in IDENTITIES and row["role"] in ROLES, "Unknown review category")
        locations.append(tuple(row[col] for col in FIELDS[:5]))
    require(locations == expected, "Review sites disagree with PDF register")
    return expected


def reader_differences(first, second):
    """Accept only spacing changes at the same location, naming each one."""
    require(set(first) == set(second), "Reader coverage differs")
    differences = []
    for source, left in first.items():
        right = second[source]
        require(len(left) == len(right), f"Reader counts differ in {source}")
        for index, (a, b) in enumerate(zip(left, right), 1):
            if a == b:
                continue
            require(a[:2] == b[:2] and a[2].count("\f") == b[2].count("\f")
                    and "".join(a[2].split()) == "".join(b[2].split()),
                    f"Reader disagreement in {source} at token {index}")
            differences.append([source, index, b[2]])
    return differences


def extract(documents, reviews, readers):
    """Reconstruct the two token streams from the same private PDFs."""
    streams = ({}, {})
    for key, document in documents.items():
        sites = [r for r in reviews if r["source"] == key]
        cited = [r for r in reviews if r["target"] == key]
        for stream, pages in zip(streams, readers(key, document), strict=True):
            require(len(pages) == document["pages"], f"Unexpected page count in {key}")
            for row in cited:
                require(has_name(pages[0], row["marker"]), f"Check target cover of {key}")
            stream[key] = scan(key, pages, sites)
    return {
        "manifest_sha256": digest(documents),
        "reviews_sha256": digest(reviews),
        "pdfium": streams[0],
        "pypdf_differences": reader_differences(*streams),
    }


def read_pair(folder, document):
    raw = (folder / document["file"]).read_bytes()
    require(sha256(raw).hexdigest() == document["sha256"], f"Wrong edition of {document['citation']}")
    import pypdfium2
    from pypdf import PdfReader

    pages = []
    with closing(pypdfium2.PdfDocument(raw)) as pdf:
        for i in range(len(pdf)):
            with closing(pdf[i]) as page, closing(page.get_textpage()) as text:
                pages.append(text.get_text_bounded())
    yield pages
    with closing(PdfReader(BytesIO(raw))) as pdf:
        yield [page.extract_text() for page in pdf.pages]


def verify(originals=None):
    documents = manifest()
    reviews = read_reviews()
    receipt = load(HERE / "receipts.json")
    require(receipt["manifest_sha256"] == digest(documents), "Parent edition manifest changed")
    require(receipt["reviews_sha256"] == digest(reviews), "Review sheet changed")
    first = receipt["pdfium"]
    second = {key: list(values) for key, values in first.items()}
    for source, index, replacement in receipt["pypdf_differences"]:
        page, pin, _ = first[source][index - 1]
        second[source][index - 1] = [page, pin, replacement]
    require(reader_differences(first, second) == receipt["pypdf_differences"],
            "Inconsistent pypdf difference list")
    mentions, alternatives = project(documents, first)
    require(mentions == load(HERE / "mentions.json"), "Numbered occurrences changed")
    require(alternatives == load(HERE / "alternatives.json"), "Other UKSC forms changed")
    sites = verify_reviews(mentions, reviews)
    if originals is not None:
        replay = extract(documents, reviews, lambda _, doc: read_pair(originals, doc))
        require(receipt == replay, "Originals disagree with receipts")
    pairs = {(s, target) for s, _, target, _, _ in sites}
    return {
        "judgments": len(documents),
        "pages": sum(d["pages"] for d in documents.values()),
        "numbered": sum(map(len, mentions.values())),
        "other": dict(Counter(x["kind"] for group in alternatives.values() for x in group)),
        "reviewed": len(sites),
        "pairs": len(pairs),
        "citing": len({s for s, _ in pairs}),
        "originals": originals is not None,
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, help="private directory of the original Court PDFs")
    args = parser.parse_args()
    print(json.dumps(verify(args.originals), sort_keys=True))
