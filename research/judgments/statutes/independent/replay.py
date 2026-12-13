"""Compare two PDF readers on the same Court files and paragraph references."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER.parent))
from locate import CPR, HERE, digest, pages, pdf_text, require, search
from projection import LOOKUP, TITLES, compact, paragraphs, read
from screen import norm

RESULTS = FOLDER / "results.json"
RESULTS_SHA256 = "e109dfa665f42852aad099961cb7fbcf0f4a29c5fc2c04fbaa6fbbb6d5bda755"
PYPDF = "6.16.1"


def clean(text):
    # Match paper.pdf_text's two transformations before normalising whitespace.
    text = re.sub(r"(?m)^\s*Page\s+\d+\s*$", " ", text)
    return norm(re.sub(r"(?<=\w)-[ \t]*\r?\n[ \t]*(?=[a-z])", "", text))


def openings(lines, pins, key):
    found = []
    for number in sorted(pins, key=int):
        pin = pins[number]
        page = lines[pin["page"] - 1]
        matches = re.finditer(r"(?<![\w.])" + number + r"\.\s*", page)
        heads = [digest(compact(page[m.end():m.end()+100])[:24]) for m in matches]
        hits = [head for head in heads if head == pin["prefix"]]
        require(len(hits) == 1, f"{key} paragraph {number} has {len(hits)} matches on its page")
        found.append([int(number), pin["page"], hits[0]])
    return found


def vector(hits):
    return [[m["target"], m["first"], m["last"]] for m in hits]


def extract(lines, primary):
    row = {"sha256": digest(" ".join(lines)), "titles": vector(search(lines, TITLES, LOOKUP))}
    if primary:
        row["procedure"] = vector(search(lines, CPR))
    return row


def scan(folder, paper, pins, key):
    import pypdf

    path = pages(folder, paper["document"])
    first = pdf_text(path)
    with pypdf.PdfReader(path) as book:
        second = [clean(page.extract_text()) for page in book.pages]
    require(len(first) == len(second), f"{key} page count differs")
    primary = key.startswith("2025-")
    checks = openings(second, pins, key)
    require(checks == openings(first, pins, key), f"{key} paragraph openings differ")
    return {"pdf_sha256": paper["document"]["sha256"], "pages": len(first),
            "pdfium": extract(first, primary), "pypdf": extract(second, primary), "pins": checks}


def validate(key, row, paper, pins, original):
    require(row["pdf_sha256"] == paper["document"]["sha256"] and
            row["pages"] == paper["reading"]["pages"], f"{key} PDF identity differs")
    require(row["pins"] == [[int(n), pins[n]["page"], pins[n]["prefix"]]
                            for n in sorted(pins, key=int)], f"{key} paragraph evidence differs")
    require(row["pdfium"]["sha256"] == paper["reading"]["sha256"] == original["digest"],
            f"{key} PDFium reading changed")
    fields = {"titles": set(LOOKUP.values())}
    if key.startswith("2025-"):
        fields["procedure"] = {"cpr", "civil procedure rules"}
    for engine in ("pdfium", "pypdf"):
        record = row[engine]
        require(set(record) == {"sha256", *fields} and re.fullmatch("[0-9a-f]{64}", record["sha256"]),
                f"{key} incomplete {engine} record")
        for field, options in fields.items():
            hits = record[field]
            require(isinstance(hits, list) and all(t in options and 1 <= a <= b <= row["pages"]
                                                 for t, a, b in hits), f"{key} invalid {field}")
            if engine == "pdfium":
                require(hits == vector(original[field]), f"{key} baseline {field} changed")


def summary(rows, baseline):
    result = {"judgments": len(rows), "pages": sum(row["pages"] for row in rows.values()),
              "pin_judgments": sum(bool(row["pins"]) for row in rows.values()),
              "pin_pages": sum(len({p for _, p, _ in row["pins"]}) for row in rows.values()),
              "pin_count": sum(len(row["pins"]) for row in rows.values())}
    html = [(key, m["target"]) for key, docs in baseline.items() for m in docs["html"][0]["titles"]]
    result["html"] = {"mentions": len(html), "pairs": len(set(html))}
    differences = []
    for reader, other in (("pdfium", "pypdf"), ("pypdf", "pdfium")):
        joined, separate, procedure = [], [], []
        for key, row in rows.items():
            for target, first, last in row[reader]["titles"]:
                joined.append((key, target))
                if first == last:
                    separate.append((key, target))
            if key.startswith("2025-"):
                procedure.extend([key] * len(row[reader]["procedure"]))
            for field in ("titles", "procedure") if key.startswith("2025-") else ("titles",):
                extra = Counter(map(tuple, row[reader][field])) - Counter(map(tuple, row[other][field]))
                for target, first, last in extra.elements():
                    differences.append([reader, key, field, target, first, last])
        result[reader] = {"mentions": len(joined), "pairs": len(set(joined)),
                          "pairs_shared_with_html": len(set(joined) & set(html)),
                          "within_page_mentions": len(separate), "within_page_pairs": len(set(separate)),
                          "procedure_mentions": len(procedure), "procedure_judgments": len(set(procedure))}
    result["extra_occurrences"] = sorted(differences)
    return result


def check(folder=None, save=False):
    require(not save or folder is not None, "Rebuilding requires private PDF files")
    papers = json.loads((HERE.parent / "papers.json").read_text())
    baseline = json.loads((HERE / "matches.json").read_text())
    pins = read()["pins"]
    require(len(baseline) == 130 and set(pins) <= set(baseline) and
            {key: set(map(int, v)) for key, v in pins.items()} == paragraphs(), "Study frame changed")
    versions = {"pypdf": PYPDF, "pypdfium2": papers["version"], "pdfium": papers["engine"]}
    if folder is not None:
        import pypdf
        import pypdfium2 as pdfium

        require(versions == {"pypdf": pypdf.__version__, "pypdfium2": str(pdfium.PYPDFIUM_INFO),
                             "pdfium": str(pdfium.PDFIUM_INFO)}, "Reader versions differ")
    if not save:
        data = RESULTS.read_bytes()
        require(sha256(data).hexdigest() == RESULTS_SHA256, "Published PDF comparison has changed")
        saved = json.loads(data)
        require(set(saved["documents"]) == set(baseline), "Missing or extra judgment")
    rows = {}
    for key, docs in baseline.items():
        year, number = key.split("-")
        paper = papers["documents"][f"[{year}] UKSC {number}"]
        refs = pins.get(key, {})
        row = scan(folder, paper, refs, key) if folder is not None else saved["documents"][key]
        validate(key, row, paper, refs, docs["pdf"])
        if not save:
            require(row == saved["documents"][key], f"{key} private extraction differs")
        rows[key] = row
    report = {"versions": versions, "summary": summary(rows, baseline), "documents": rows}
    if save:
        RESULTS.write_text(json.dumps(report, separators=(",", ":")) + "\n")
    else:
        require(report == saved, "Reader versions or comparison totals differ")
    return report["summary"]


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="directory of the Court PDFs listed in papers.json")
    parser.add_argument("--save", action="store_true", help="replace results.json from the private files")
    args = parser.parse_args()
    print(json.dumps(check(args.pdf, args.save), indent=2))
