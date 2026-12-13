"""Offline checks for Immigration Act 1971 s 25(2A). No requests or source rewrites."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import itertools
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
RAW = HERE.parents[2] / "data/raw"
SECTION = "http://www.legislation.gov.uk/ukpga/1971/77/section/25"
MARK = "key-be8a28a90e8d1c44482f8413c5dfb16f"
TARGET = "section-25-2A"
DATE = "2025-01-01"
RAW_HASHES = {
    "ukpga-1971-77": "2492fe19b20ab271fdcb42c5b4de3276fbc56f1228a7a05cafa42016259a5b6f",
    "ukpga-1981-61": "1fa2f7e84534a99dd17ca3216410dc1bf8598f5bbf505c3c95025876115c6d26",
}
# Ordered by printed page, including the definition spanning pages 12 and 13.
CONTROLS = {
    4: ("a b b", 3), 23: ("a b c", 11), 27: ("a b c", 12), 29: ("i ii iii", 12),
    31: ("a b c", 14), 32: ("i ii iii", 14), 35: ("a b c", 16), 36: ("a b c", 16),
}


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_captures():
    bodies, receipts = {}, {}
    for folder in ("evidence", "control", "edition", "print", "redirect", "context"):
        root = HERE / folder
        for name, receipt in json.loads((root / "manifest.json").read_text()).items():
            key = f"{folder}/{name}"
            receipts[key] = receipt
            if receipt["http"] == 200:
                body = gzip.decompress((root / receipt["file"]).read_bytes())
                require(digest(body) == receipt["sha256"], f"{key} body changed")
                bodies[key] = body
    return bodies, receipts


def corpus(name):
    body = gzip.decompress((RAW / f"{name}.xml.gz").read_bytes())
    require(digest(body) == RAW_HASHES[name], f"{name} is a different edition")
    root = ET.fromstring(body)
    require(root.findtext(".//{*}identifier") == "http://www.legislation.gov.uk/"
            + name.replace("-", "/") + "/" + DATE, f"{name} date")
    return root


def text(element):
    return " ".join("".join(element.itertext()).split())


def unique(root, ident):
    nodes = root.findall(f".//*[@id='{ident}']")
    require(len(nodes) == 1, f"{ident} has {len(nodes)} matches")
    return nodes[0]


def numbered(nodes):
    return [(text(item.find("{*}Pnumber")), text(item.find("{*}P3para"))) for item in nodes]


def definition(root):
    return unique(root, TARGET).findall("./{*}P2para/{*}P3")


def compare_definition(nodes, original, date):
    require(numbered(nodes) == original, f"{date} labels, order or text differ")
    for label, item in zip("abb", nodes):
        require(item.get("id") == f"{TARGET}-{label}", f"{date} anchor")
        require(item.get("DocumentURI") == f"{SECTION}/2A/{label}/{date}", f"{date} dated URI")
        require(item.get("IdURI") == SECTION.replace("/ukpga", "/id/ukpga") + "/2A/" + label,
                f"{date} identifier")
        for part in ("Pnumber", "P3para"):
            require(item.find(f"./{{*}}{part}//*[@CommentaryRef='{MARK}']") is not None,
                    f"{date} amendment reference in {part}")


def check_controls(made, original):
    """Find the three sibling limbs in each block, preserving explicit or generated labels."""
    definitions = [n for n in made.findall(".//{*}P1")
                   if "national of the United Kingdom” means" in text(n) and "Gibraltar" in text(n)]
    require([n.get("id") for n in definitions] == [f"regulation-{n}" for n in CONTROLS],
            "unexpected set of parallel definitions")
    findings = []
    for number, block in zip(CONTROLS, definitions):
        candidates = []
        for group in block.iter():
            if len(group) < 3:
                continue
            items = list(group)[-3:]
            if not all("British" in text(n) for n in items) or "Gibraltar" not in text(items[2]):
                continue
            if group.get("Type") == "alpha":
                require(group.get("Decoration") == "parens" and len(group) == 3, "list shape")
                candidates.append((list("abc"), [text(n) for n in items], "alpha"))
            elif all(n.find("{*}Pnumber") is not None for n in items):
                labels = [text(n.find("{*}Pnumber")) for n in items]
                candidates.append((labels, [text(n[-1]) for n in items], "explicit"))
        require(len(candidates) == 1, f"regulation {number} candidate count {len(candidates)}")
        labels, words, encoding = candidates[0]
        expected, page = CONTROLS[number]
        require(" ".join(labels) == expected, f"regulation {number} labelling")
        for (_, clause), compare in zip(original, words):
            require(re.sub("[;,]", "", clause).rstrip(".") == re.sub("[;,]", "", compare).rstrip("."),
                    f"regulation {number} category")
        findings.append({"regulation": number, "labels": labels, "encoding": encoding, "page": page})
    return findings


def check_amendments(made, later, excerpt):
    omission = text(unique(later, "regulation-48-2"))
    require("provisions are omitted" in omission and "regulation 4(3)(b)" in omission
            and "4(3)(d)" not in omission, "outer omission")
    require("immediately before" in text(unique(later, "regulation-1-2-a")), "timing")
    require("neither" in text(unique(made, "regulation-4-3-b")), "superseded substitution")
    replacement = text(unique(later, "regulation-5-3-a"))
    require(replacement == text(unique(excerpt, "regulation-5-3-a"))
            and "both places" in replacement and "a national of the United Kingdom" in replacement,
            "operative substitution")


def check_xml_link(data, date, label, original):
    root = ET.fromstring(data)
    ident = root.findtext(".//{*}identifier")
    following = root.findall(".//{*}link[@rel='next']")
    require(ident == f"{SECTION}/2A/{label}/{date}", "fragment identity")
    require([n.get("href") for n in following] == [f"{SECTION}/2A/b/{date}"], "next target")
    paragraphs = root.findall(".//{*}P3")
    require(numbered(paragraphs) == [original[0 if label == "a" else 1]], "narrow selection")
    require(paragraphs[0].get("DocumentURI") == ident, "paragraph URI")
    return {"identifier": ident, "next": following[0].get("href"), "text": text(paragraphs[0][-1])}


def check_html(bodies, receipts, original):
    whole = bodies["edition/section.html"]
    page = ET.fromstring(whole)
    for name, suffix in (("1", "-b"), ("2", "")):
        key = f"redirect/{name}.html"
        receipt = receipts[key]
        require([r["http"] for r in receipt["chain"]] == [303, 200], "redirect status")
        require(receipt["effective"] == receipts["edition/section.html"]["url"] + "#" + TARGET + suffix
                and bodies[key] == whole, "HTML destination")
    unique(page, TARGET)
    rows = [text(parent) for parent in page.iter() if any(n.get("id") == TARGET + "-b" for n in parent)]
    require(rows == ["(b)" + original[1][1], "(b)" + original[2][1] + "]"], "HTML passages")
    resource = ET.fromstring(bodies["evidence/resources.html"])
    pdfs = [n.get("href") for n in resource.iter() if ".pdf" in n.get("href", "").lower()]
    require(pdfs == [f"/uksi/2019/745/pdfs/{file}_20190745_en.pdf" for file in ("uksi", "uksiem")],
            "resources PDF links")
    return {"second_level_b_anchors": len(rows), "subsection_anchors": 1, "resource_links": pdfs}


def counterexamples():
    """Only the definition. Inputs are completed limbs, not raw nationality facts."""
    names = ("citizen", "subject_and_abode", "territories_and_gibraltar")
    losses = {"first_b_only": [], "last_b_only": []}
    for bits in itertools.product((False, True), repeat=3):
        if any(bits):
            for policy, kept in (("first_b_only", bits[:2]), ("last_b_only", bits[::2])):
                if not any(kept):
                    losses[policy].append([n for n, b in zip(names, bits) if b])
    return losses


def check_context(bodies, immigration, nationality):
    # Compare the individual dated extracts with the independently captured whole Acts.
    for part, source, ident in (
        ("deeming", immigration, "section-2-2"), ("naturalise", nationality, "section-18-1"),
        ("obtain", nationality, "section-5"), ("part-four", nationality, "part-IV"),
    ):
        snapshot = ET.fromstring(bodies[f"context/{part}.xml"])
        require(text(unique(snapshot, ident)) == text(unique(source, ident)), f"{part} mismatch")
    require("section 5(2) and section 25" in text(unique(immigration, "section-2-2")), "s 2 exception")
    require("if an application is made" in text(unique(nationality, "section-5"))
            and "British Subjects" in text(unique(nationality, "part-IV")), "nationality controls")
    early = ET.fromstring(bodies["context/early.xml"])
    for source in (early, nationality):
        clause = text(unique(source, "section-18-1"))
        require("naturalisation as a British overseas territories citizen" in clause
                and "may, if he thinks fit" in clause, "discretionary route")
    old = ET.fromstring(bodies["context/citizen.xml"])
    require("immediately before the commencement" in text(unique(old, "section-3-1"))
            and "Sovereign Base Areas" in text(unique(old, "section-3-2")), "2002 acquisition")


def analyse(bodies, receipts):
    made = ET.fromstring(bodies["evidence/made.xml"])
    original = numbered(unique(made, "regulation-4-3-d").findall(".//{*}P2/{*}P2para/{*}P3"))
    require([label for label, _ in original] == list("abb"), "made labels")
    check_amendments(made, ET.fromstring(bodies["evidence/instrument20.xml"]),
                     ET.fromstring(bodies["evidence/later.xml"]))
    immigration = corpus("ukpga-1971-77")
    nationality = corpus("ukpga-1981-61")
    check_context(bodies, immigration, nationality)
    before = ET.fromstring(bodies["evidence/before.xml"])
    require(before.find(f".//*[@id='{TARGET}']") is None and
            text(unique(before, "section-25-1")).count("a citizen of the European Union") == 2, "before")
    sections = {"2020-12-31": ET.fromstring(bodies["evidence/start.xml"]), DATE: immigration,
                "2026-12-01": ET.fromstring(bodies["evidence/current.xml"])}
    for date, root in sections.items():
        compare_definition(definition(root), original, date)
        require(text(unique(root, "section-25-1")).count("a national of the United Kingdom") == 2,
                f"{date} section 25(1)")
    compare_definition(definition(ET.fromstring(bodies["control/parent.xml"])), original, DATE)
    links = [check_xml_link(bodies[key], date, letter, original) for key, date, letter in (
        ("control/other.xml", DATE, "a"), ("evidence/part.xml", DATE, "b"),
        ("control/later-part.xml", "2026-12-01", "b"))]
    absent = receipts["control/absent.xml"]
    require(absent["http"] == 404 and absent["url"].endswith("/2A/c/2025-01-01/data.xml"), "c control")
    return {
        "whole_act_sha256": RAW_HASHES, "matching_section_dates": list(sections),
        "words_and_labels": original, "controls": check_controls(made, original),
        "narrow_xml": links, "hypothetical_c_http": absent["http"],
        "html": check_html(bodies, receipts, original), "lost_combinations": counterexamples(),
    }


def pdf_text(data, pages):
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    return {page: "".join(reader.pages[page - 1].extract_text().split()) for page in pages}


def check_prints(bodies, original):
    markers = re.compile(r"\(([a-z]{1,3})\)(aBritishcitizen|apersonwhoisaBritish(?:subject|overseas))")
    expected = []
    for reg, (labels, page) in CONTROLS.items():
        for index, (label, (_, clause)) in enumerate(zip(labels.split(), original)):
            printed_on = 13 if reg == 29 and index > 0 else page
            expected.append((printed_on, label, "".join(clause.split()).rstrip(";.,").replace(";", "")))
    for key, note in (("print/draft.pdf", "(d)"), ("evidence/instrument.pdf", "(c)")):
        pages = pdf_text(bodies[key], [3, 11, 12, 13, 14, 16])
        found = [(page, m.group(1), content[m.end(1) + 1:])
                 for page, content in pages.items() for m in markers.finditer(content)]
        require(len(found) == len(expected), f"{key} number of printed clauses")
        for (page, label, content), (want_page, want_label, want_clause) in zip(found, expected):
            require((page, label) == (want_page, want_label), f"{key} label on page {page}")
            content = re.sub(r"1981\([a-z]\)", "1981", content).replace(";", "").replace(",", "")
            require(content.startswith(want_clause), f"{key} text on page {page}")
        literal = "".join(f"({letter}){clause}" for letter, clause in original)
        literal = "".join(literal.split()).replace("1981", "1981" + note)
        require(literal in pages[3], f"{key} exact wording including conjunction on page 3")


    later = pdf_text(bodies["context/omits.pdf"], [7, 9, 29])
    require("regulations47,48and49whichcomeintoforceimmediatelybefore" in later[7]
            and "inbothplacesitoccurs,for“acitizenoftheEuropeanUnion”substitute“anationaloftheUnitedKingdom”" in later[9]
            and "(b)regulation4(3)(b)(amendmentoftheImmigrationAct1971)" in later[29], "2020 print")
    commencement = pdf_text(bodies["context/citizen-start.pdf"], [1])[1]
    require("comeintoforceon21stMay2002:(a)sections3to5" in commencement, "2002 order")


def check_judgments(directory):
    # Check the court's single sentence, without redistributing either approved judgment.
    receipts = json.loads((HERE / "appeal.json").read_text())
    sentences = []
    for name, receipt in receipts["files"].items():
        data = (directory / name).read_bytes()
        require(len(data) == receipt["bytes"] and digest(data) == receipt["sha256"], f"{name} bytes")
        page = receipts["pdf_page"]
        content = pdf_text(data, [page])[page]
        start = content.index("Section25(2A)defines")
        sentence = content[start:content.index(".", start)]
        require("primarily" in sentence and "BritishcitizenbyvirtueofPart4" in sentence and
                "Britishsubject" not in sentence and "Gibraltar" not in sentence, f"{name} paraphrase")
        sentences.append(sentence)
    require(len(sentences) == 2 and len(set(sentences)) == 1, "judgment versions differ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="compare both parliamentary prints, using pypdf")
    parser.add_argument("--judgments", type=Path, help="local folder containing the PDFs in appeal.json")
    parser.add_argument("--show", action="store_true", help="print the computed result instead of comparing it")
    args = parser.parse_args()
    bodies, receipts = read_captures()
    result = analyse(bodies, receipts)
    if args.pdf:
        check_prints(bodies, result["words_and_labels"])
    if args.judgments:
        check_judgments(args.judgments)
    encoded = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.show:
        print(encoded, end="")
    else:
        require(encoded == (HERE / "results.json").read_text(), "unexpected evidence, inspect --show")
        print(f"XML, HTML and {len(bodies)} stored response hashes match results.json.")
        if args.pdf:
            print("Draft and made prints match all eight lists. The 2002 and 2020 prints also match.")
        if args.judgments:
            print("Both approved judgments agree on the summary in paragraph 34.")


if __name__ == "__main__":
    main()
