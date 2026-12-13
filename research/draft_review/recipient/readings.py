"""Recheck selected passages against local files. No downloader or text cache."""

import hashlib
import html
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
MOJ = "https://www.justice.gov.uk/courts/procedure-rules/civil/rules/"
# Index only the paragraphs and table cells needed, from the named heading.
# The numbers on the left are positions within the contemporary HTML page,
# not citations to the law. The labels on the right survive in the register.
PAGES = {
    "part02": {"2.8": {1: "2.8(1)–(5)"}},
    "part06": {
        "6.2": {1: "6.2(a)", 2: "6.2(b)"},
        "6.3": {2: "6.3(1)(a)", 4: "6.3(1)(c)"},
        "6.5": {6: "6.5(3)", 8: "6.5(3)(b)", 12: "6.5 note"},
        "6.14": {0: "6.14"},
        "6.15": {6: "6.15(4)", 8: "6.15(4)(b)"},
        "6.20": {2: "6.20(1)(a)", 4: "6.20(1)(c)"},
        "6.22": {1: "6.22(1)", 2: "6.22(2)", 3: "6.22(2)(a)", 4: "6.22(2)(b)", 5: "6.22(3)"},
        "6.26": {0: "6.26", 13: "6.26 row 6", 14: "6.26 date"},
        "6.27": {0: "6.27"},
    },
    "part06/pd_part06a": {
        "6.1": {0: "PD 6A 6.1", 1: "PD 6A 6.2", 2: "PD 6A 6.2(1)", 3: "PD 6A 6.2(2)"},
    },
    "part07": {"7.5": {6: "7.5(1) delivery", 7: "7.5(1) step", 8: "7.5(1) personal", 9: "7.5(1) personal step"}},
    "part10": {"10.3": {1: "10.3(1)", 2: "10.3(1)(a)", 3: "10.3(1)(b)"}},
    "part12": {"12.3": {1: "12.3(1)", 2: "12.3(1)(a)", 3: "12.3(1)(b)"}},
    "part13": {
        "13.2": {0: "13.2", 1: "13.2(a)"},
        "13.3": {1: "13.3(1)", 2: "13.3(1)(a)", 6: "13.3(2)"},
    },
    "part-81-applications-and-proceedings-in-relation-to-contempt-of-court": {
        "5": {1: "81.5(1)", 2: "81.5(2)", 3: "81.5(2)(a)", 4: "81.5(2)(b)", 5: "81.5(2)(c)"},
    },
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(body):
    return hashlib.sha256(body).hexdigest()


def read(name):
    return json.loads((HERE / name).read_text("utf-8"))


def plain(markup):
    return " ".join(html.unescape(re.sub("<[^>]*>", " ", markup)).split())


def extract(markup, anchor, names):
    headings = re.split(r"(?=<h[23]\b)", markup)
    found = [s for s in headings if f'id="{anchor}"' in s.split("\n", 1)[0]]
    require(len(found) == 1, "Missing or ambiguous heading " + anchor)
    cells = re.findall(r"<(p|td|th)\b[^>]*>(.*?)</\1>", found[0], flags=re.DOTALL)
    require(max(names) < len(cells), "Incomplete extract at " + anchor)
    return {name: plain(cells[i][1]) for i, name in names.items()}


def ministry(directory):
    pages = {}
    for path, anchors in PAGES.items():
        raw = (directory / (path.split("/")[-1] + ".html")).read_bytes()
        parts = {key: extract(raw.decode("utf-8"), key, labels)
                 for key, labels in anchors.items()}
        pages[MOJ + path] = dict(bytes=len(raw), sha256=digest(raw), sections=parts)
    return pages


def fingerprint(text):
    # Presentation-insensitive. This intentionally cannot test punctuation.
    letters = re.sub("[^a-z0-9]", "", text.lower())
    return [len(letters), digest(letters.encode("ascii"))]


def check_paragraphs(folder):
    expected = read("judgments.json")
    count = 0
    for case, record in expected.items():
        for n, value in record["paragraphs"].items():
            file = folder / f"{case}-{n}.txt"
            require(value == fingerprint(file.read_text("utf-8")), "Recheck " + file.name)
            count += 1
    return count


def check_pdfs(folder):
    transcripts = read("pdfs.json")["transcripts"]
    for key, record in transcripts.items():
        path = folder / (key + ".pdf")
        raw = path.read_bytes()
        require(raw.startswith(b"%PDF-") and len(raw) == record["bytes"]
                and digest(raw) == record["sha256"], "Recheck " + path.name)
    return len(transcripts)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ministry", type=Path, help="eight saved Ministry pages")
    parser.add_argument("--paragraphs", type=Path, help="selected judgment paragraphs as text")
    parser.add_argument("--pdfs", type=Path, help="saved FBN and Privinvest judgments")
    args = parser.parse_args()
    if not any((args.ministry, args.paragraphs, args.pdfs)):
        parser.error("Supply local copies using --ministry, --paragraphs or --pdfs")
    if args.ministry:
        require(ministry(args.ministry) == read("ministry.json")["pages"],
                "Ministry pages differ from those read in December")
        print("Eight Ministry pages and their extracts matched.")
    if args.paragraphs:
        print(check_paragraphs(args.paragraphs), "judgment paragraphs matched.")
    if args.pdfs:
        print(check_pdfs(args.pdfs), "PDFs matched.")
