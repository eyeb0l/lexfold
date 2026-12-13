"""Check the dated XML, the two court editions and the published search receipts."""

from __future__ import annotations

import gzip
import json
import sys
from hashlib import sha256
from itertools import pairwise
from xml.etree import ElementTree as ET

from capture_clml import ACT, DATES, HERE, KEYS

JUDGMENTS = HERE.parent / "judgments"
CITATION = "[2025] UKSC 7"
HOST = "https://www.legislation.gov.uk/"
SCHEDULE = "schedule-6-paragraph-"
CLML = "{http://www.legislation.gov.uk/namespaces/legislation}"
DC = "{http://purl.org/dc/elements/1.1/}"
POINTS = {
    "1-1": "period of ten years ending on the date of the application",
    "1-2-a": "six months",
    "1-2-b": "on the day before his eviction",
    "1-2-c": "not pursuant to a judgment",
    "1-3": "a defendant in proceedings",
    "1-4": "need not have been registered throughout",
    "2-1-a": "the proprietor",
    "3-1": "may require",
    "4": "not required",
    "5-1": "if any",
    "5-2-a": "equity by estoppel",
    "5-3": "some other reason",
    "5-4-a": "adjacent",
    "5-4-b": "not been determined",
    "5-4-c": "or any predecessor in title",
    "5-4-d": "more than one year",
    "5-5": "the day before the date",
    "6-1": "further application",
    "11-1": "but for section 96",
    "11-2-a": "predecessor in title",
    "11-2-b": "comes between, and is continuous with",
    "12": "subject to a trust",
    "13-1": "sixty years",
}
SECTIONS = {
    "60": {"section-60-1": "general boundary", "section-60-2": "exact line"},
    "96": {"section-96-1": "other than a chargee"},
    "98": {
        "section-98-1-a": "day immediately preceding",
        "section-98-1-b": "had he made such an application on that day",
    },
}
# Inclusive one-based block numbers in the frozen HTML projection.
PASSAGES = {
    "2–3": (4, 10),
    "6": (13, 13),
    "7–8": (15, 16),
    "13–15": (26, 28),
    "18–20": (31, 33),
    "24–29": (52, 57),
    "30–36": (58, 64),
    "37–38": (65, 68),
    "39–41": (70, 72),
    "45": (78, 78),
}


def court_readers():
    sys.path.insert(0, str(JUDGMENTS))
    try:
        import masks
        import paper
        import screen

        return masks, paper, screen
    finally:
        sys.path.pop(0)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def extract(raw, key, expected):
    require(sha256(raw).hexdigest() == expected, f"Changed receipt for {key}")
    root = ET.fromstring(raw)
    locator = root.findtext(f".//{DC}identifier", "")
    require(
        root.tag == CLML + "Legislation"
        and root.get("RestrictExtent") == "E+W"
        and root.findtext(f".//{DC}title") == "Land Registration Act 2002"
        and locator.replace("http:", "https:") == HOST + key,
        f"Wrong XML for {key}",
    )
    if "/schedule/" in key:
        points = {SCHEDULE + name: pattern for name, pattern in POINTS.items()}
    else:
        points = SECTIONS[key.split("/")[-2]]
    result = {}
    for anchor, phrase in points.items():
        nodes = root.findall(f".//*[@id='{anchor}']")
        require(len(nodes) == 1, f"Missing or duplicate {key}#{anchor}")
        text = " ".join("".join(n.itertext()) for n in nodes[0].iter(CLML + "Text"))
        text = " ".join(text.split())
        require(phrase in text, f"Recheck {key}#{anchor}")
        result[anchor] = text
    return result


def statutes(folder=HERE / "evidence"):
    manifest = read(folder / "manifest.json")
    require(set(manifest) == set(KEYS), "Changed CLML coverage")
    documents = {}
    for key, receipt in manifest.items():
        filename = key.replace("/", "-") + ".xml.gz"
        require(
            receipt["url"] == HOST + key + "/data.xml"
            and receipt["file"] == filename
            and receipt["http"] == 200
            and "failure" not in receipt,
            f"Invalid receipt for {key}",
        )
        raw = gzip.decompress((folder / filename).read_bytes())
        documents[key] = extract(raw, key, receipt["sha256"])
    versions = [documents[f"{ACT}/schedule/6/{d}"] for d in DATES]
    changed = {k for k in versions[0] if len({v[k] for v in versions}) > 1}
    require(changed == {SCHEDULE + "1-1"}, "Reassess cross-date comparison")
    require(
        versions[0][SCHEDULE + "1-1"].startswith("Subject to paragraph 16,")
        and versions[1] == versions[2] == versions[3],
        "Unexpected version pattern",
    )
    clause = versions[2][SCHEDULE + "5-4-c"]
    return {
        "captures": manifest,
        "comparison_dates": list(DATES),
        "changed_among_checked_paragraphs": sorted(changed),
        "clause_sha256": digest(clause),
        "provisions_at_judgment": {
            key: digest(words)
            for src, provisions in documents.items()
            if src.endswith("/2025-02-26")
            for key, words in provisions.items()
        },
    }, clause


def editions():
    rows = [r for r in read(JUDGMENTS / "readings.json")["pages"] if r["citation"] == CITATION]
    require(len(rows) == 1, "Expected one court HTML edition")
    html = rows[0]
    pdf = read(JUDGMENTS / "papers.json")["documents"][CITATION]
    require(
        html["handed"] == "2025-02-26"
        and html["case"] == "UKSC/2024/0044"
        and pdf["reading"]["citations"] == [CITATION],
        "Case identity changed",
    )
    mask_reader, _, _ = court_readers()
    masks = mask_reader.read_index()
    for record in (html, pdf["reading"]):
        require(
            mask_reader.sequence(masks[record["sha256"]]) == record["matches"] == [],
            "Screen result changed",
        )
    return html, pdf, masks


def checked_edition(html_path, pdf_path, clause):
    """Recreate the compact receipt from private court files, without copying reasons."""
    html, pdf, masks = editions()
    raw = html_path.read_bytes()
    require(
        sha256(raw).hexdigest() == html["receipt"]["sha256"]
        and sha256(pdf_path.read_bytes()).hexdigest() == pdf["document"]["sha256"],
        "Different court edition",
    )
    mask_reader, paper, screen = court_readers()
    actual, blocks = screen.projection(raw)
    require(
        actual == {k: v for k, v in html.items() if k != "receipt"}
        and paper.scan(pdf_path) == pdf["reading"],
        "Court projection changed",
    )
    pages = paper.pdf_text(pdf_path)
    for rec, text in ((html, " ".join(blocks)), (pdf["reading"], " ".join(pages))):
        require(mask_reader.safe(text) == masks[rec["sha256"]], "Search projection differs")
    reasons = " ".join(blocks[1:])
    require(reasons == " ".join(pages[2:]), "HTML and PDF reasons differ")
    require(blocks[6] == "(c) " + clause, "Paragraph 2(c) differs from the XML")
    passages = {}
    for label, (start, end) in PASSAGES.items():
        first, *last = label.split("–")
        require(
            blocks[start - 1].startswith(first + ". ")
            and (
                not last or any(line.startswith(last[0] + ". ") for line in blocks[start - 1 : end])
            ),
            f"Check [{label}]",
        )
        passages[label] = digest(" ".join(blocks[start - 1 : end]))
    return {
        "citation": CITATION,
        "case": html["case"],
        "judgment": html["handed"],
        "html": html["receipt"],
        "pdf": pdf["document"],
        "html_projection_sha256": html["sha256"],
        "pdf_projection_sha256": pdf["reading"]["sha256"],
        "common_reasons_sha256": digest(reasons),
        "common_reasons_characters": len(reasons),
        "paragraphs_sha256": passages,
        "statutory_quotation_sha256": digest(clause),
        "matches": {"html": [], "pdf": []},
    }


def sources(html_path=None, pdf_path=None):
    law, clause = statutes()
    court = read(HERE / "court.json")
    html, pdf, _ = editions()
    require(
        court["html"] == html["receipt"]
        and court["pdf"] == pdf["document"]
        and court["citation"] == CITATION
        and court["case"] == html["case"]
        and court["judgment"] == html["handed"]
        and court["statutory_quotation_sha256"] == law["clause_sha256"]
        and court["html_projection_sha256"] == html["sha256"]
        and court["pdf_projection_sha256"] == pdf["reading"]["sha256"]
        and set(court["paragraphs_sha256"]) == set(PASSAGES)
        and court["matches"] == {"html": [], "pdf": []},
        "Receipt mismatch",
    )
    if html_path or pdf_path:
        require(html_path and pdf_path, "Supply both court editions")
        require(
            court == checked_edition(html_path, pdf_path, clause),
            "Court passage or cross-edition check differs",
        )
    return {"legislation": law, "judgment": court}


def tribunal_passages(path):
    """Lands Chamber PDF. Retain no original reasons or personal details."""
    _, paper, _ = court_readers()
    pages = paper.pdf_text(path)
    require(
        len(pages) == 9 and "[2024] UKUT 57 (LC)" in pages[0] and "LC-2023-716" in pages[0],
        "Unexpected tribunal document",
    )
    sections = {
        "14–18": pages[4].split("14. The judge", 1)[1].split("19. So far", 1)[0],
        "35–38": pages[7].split("35. Whilst", 1)[1],
        "39–41": pages[8].split("39. As", 1)[1].split("Upper Tribunal Judge", 1)[0],
    }
    require(
        "Zarb v Parry" in sections["14–18"]
        and "new evidence" in sections["35–38"]
        and "no evidence that he saw" in sections["39–41"],
        "Check tribunal passages",
    )
    # Include the opening words, ending just before the next paragraph or signature.
    starts = {"14–18": "14. The judge", "35–38": "35. Whilst", "39–41": "39. As"}
    return {k: digest((starts[k] + v).strip()) for k, v in sections.items()}


def guide_sections(path):
    """Hash just the two identified sections, excluding changing page furniture."""
    import re
    from html import unescape

    source = path.read_text(encoding="utf-8")
    headings = [
        "objecting-to-the-squatters-application",
        "giving-counter-notice-to-the-registrar-in-response-to-notice",
        "the-3-conditions-in-paragraph-5-of-schedule-6",
    ]
    anchors = [f'<h2 id="{name}">' for name in headings]
    require(all(source.count(h) == 1 for h in anchors), "Changed practice guide headings")
    sections = {}
    for i, (a, b) in enumerate(pairwise(anchors), 6):
        body = source.split(a, 1)[1].split(b, 1)[0]
        plain = " ".join(unescape(re.sub(r"<[^>]*>", " ", body)).split())
        require(plain.startswith(f"{i}. "), "Changed practice guide numbering")
        sections[str(i)] = digest(plain)
    return sections


def references(tribunal=None, guide=None):
    refs = read(HERE / "references.json")
    if tribunal:
        entry = refs["lands_chamber"]
        require(
            sha256(tribunal.read_bytes()).hexdigest() == entry["sha256"]
            and tribunal_passages(tribunal) == entry["paragraphs_sha256"],
            "Different tribunal edition",
        )
    if guide:
        require(
            guide_sections(guide) == refs["practice_guide"]["sections_sha256"],
            "Practice guide sections changed",
        )
    return refs
