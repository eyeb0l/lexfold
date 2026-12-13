"""Replay the sealed pinpoint register. With private originals also repeat all three extractions."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
WHOLE = HERE.parent
STUDY = WHOLE.parent
SEAL = "8b07d49938773feebaac460e93547143f8ea43d7dd8ef9651e2638416489c934"
OBSERVATIONS = "658c36e5871f85e6b8f616576bacfaf3faeb2eecc8348dd767488e82d6229317"
YEARS = {2024: 43, 2025: 49, 2026: 38}
HOST = "https://supremecourt.uk"
HEX = re.compile("[0-9a-f]{64}")
FRAGMENT = re.compile(r"#(?:neutral-citation-number|(?:hilary|easter|trinity|michaelmas)-term(?:-20\d\d)?)")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Repeated JSON field")
    return result


def load(path, expected=None):
    data = path.read_bytes()
    if expected:
        require(sha256(data).hexdigest() == expected, f"Changed file {path}")
    return json.loads(data, object_pairs_hook=unique)


def canonical(value):
    # Compare as JSON throughout. In Python, True == 1 and 2.0 == 2.
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return sha256(canonical(value)).hexdigest()


def register(name, seals, citations):
    files = seals[name]
    require(files.keys() == {"answers", "manifest", "method"}, "Unexpected inputs")
    root = WHOLE / name
    require(sha256((root / "method.md").read_bytes()).hexdigest() == files["method"], name)
    answers, manifest = (load(root / f"{key}.json", files[key]) for key in ("answers", "manifest"))
    for rows in (answers, manifest):
        require([row["citation"] for row in rows] == citations, f"Wrong citation list in {name}")
    for row in answers:
        pins = row["pin"]
        require(pins == sorted(set(pins)) and all(type(n) is int and n > 0 for n in pins),
                f"Invalid pins in {name}")
        require(type(row["focus"]) is int and row["focus"] in pins, f"Invalid focus in {name}")
        if name.startswith("paper"):
            require(type(row["page"]) is int and row["page"] > 0, f"Invalid page in {name}")
    return answers, manifest


def receipts(web, paper, html, pdf):
    citation = web["citation"]
    for entry, receipt in ((web, html["receipt"]), (paper, pdf["document"])):
        require(receipt["http"] == 200 and HEX.fullmatch(entry["sha256"])
                and all(entry[k] == receipt[k] for k in ("url", "file", "sha256")),
                f"Receipt mismatch for {citation}")
    slug = html["case"].replace("/", "-").lower()
    require(re.fullmatch(r"uksc-\d{4}-\d{4}", slug)
            and web["url"] == f"{HOST}/cases/judgments/{slug}"
            and web["file"] == pdf["case"]["file"] == f"{slug}.html"
            and paper["file"] == f"{slug}.pdf"
            and pdf["case"]["url"] == f"{HOST}/cases/{slug}" and pdf["case"]["http"] == 200
            and paper["url"].startswith(f"{HOST}/uploads/") and paper["url"].endswith(".pdf"),
            f"Different case identifiers for {citation}")
    require(html["citation"] == citation == paper["citation"]
            and pdf["reading"]["citations"] == [citation]
            and html["handed"] == web["handed"] == paper["handed"], f"Wrong edition for {citation}")


def cohort():
    seals = load(WHOLE / "seals.json", SEAL)
    require(sha256((WHOLE / "protocol.md").read_bytes()).hexdigest() == seals["protocol"],
            "Changed protocol")
    rows = load(STUDY / "readings.json")["pages"]
    by_url = {row["receipt"]["url"]: row for row in rows}
    require(len(by_url) == len(rows), "Repeated HTML receipt")
    papers = load(STUDY / "papers.json")["documents"]
    cases = []
    for year, count in YEARS.items():
        citations = [f"[{year}] UKSC {i}" for i in range(1, count + 1)]
        web, html = register(f"web{year}", seals["readings"], citations)
        paper, pdf = register(f"paper{year}", seals["readings"], citations)
        for w, h, p, d in zip(web, html, paper, pdf, strict=True):
            src, doc = by_url[h["url"]], papers[d["citation"]]
            receipts(h, d, src, doc)
            cases.append(dict(web=w, paper=p, html=h, pdf=d, article=src, pages=doc["reading"]["pages"],
                              numbers=sorted(set(w["pin"] + p["pin"]))))
    for side in ("html", "pdf"):
        require(len({c[side]["sha256"] for c in cases}) == len(cases), f"Duplicate {side} original")
    return cases


def serialise(case, observations):
    """Join independent observations to the readings only after resolving each physical location."""
    web, paper = case["web"], case["paper"]
    cite = web["citation"]
    fragment, details, anchors, html, pdfium, pypdf = observations
    require(FRAGMENT.fullmatch(fragment) and details == 2 and anchors == 0,
            f"Review changed Court anchors in {cite}")
    require(canonical(pdfium) == canonical(pypdf), f"PDF readers disagree in {cite}")
    require([v[0] for v in html] == [v[0] for v in pdfium] == case["numbers"],
            f"Incorrect paragraph coverage in {cite}")
    pins = []
    for h, d in zip(html, pdfium, strict=True):
        n, block, opening, witness, blocks = h
        _, page, printed, size, fingerprint, pages = d
        require(all(type(v) is int for v in (n, block, opening, page, printed, size, *blocks, *pages)),
                f"Non-integer location in {cite}")
        require((size, fingerprint) == (opening, witness) and HEX.fullmatch(witness)
                and 20 <= opening <= 192, f"Opening or context mismatch in {cite} [{n}]")
        require(0 < printed <= page and 0 <= page - printed <= 2 and
                all(2 < loc <= case["pages"] for loc in [page, *pages]) and
                all(0 < loc <= case["article"]["blocks"] for loc in [block, *blocks]),
                f"Impossible location in {cite} [{n}]")
        require(block not in blocks and sorted(set(blocks)) == blocks and pages == sorted(pages),
                f"Invalid alternatives in {cite} [{n}]")
        if pins:
            require(block > pins[-1]["block"] and page >= pins[-1]["page"],
                    f"Out of order in {cite} [{n}]")
        by = "both" if n in paper["pin"] and n in web["pin"] else "paper" if n in paper["pin"] else "web"
        pin = dict(number=n, by=by, block=block, fragment=fragment, page=page, printed=printed,
                   opening=opening, witness=witness)
        if blocks:
            pin["other_blocks"] = blocks
        if pages:
            pin["other_pages"] = pages
        pins.append(pin)
    require(len({p["page"] - p["printed"] for p in pins}) == 1, f"Check folios in {cite}")
    # Bind the reduced streams separately, including locations, discarded candidates and witnesses.
    proofs = {
        "html": digest([cite, case["html"]["sha256"], fragment, details, anchors, html]),
        **{name: digest([name, cite, case["pdf"]["sha256"], case["pages"], stream])
           for name, stream in (("pdfium", pdfium), ("pypdf", pypdf))},
    }
    return dict(citation=cite, html=case["html"]["url"], pdf=case["pdf"]["url"], pages=case["pages"],
                paper_focus=paper["focus"], reported_page=paper["page"], web_focus=web["focus"],
                details_ids=details, paragraph_anchors=anchors, proofs=proofs, pins=pins)


def reduced(row):
    """Recover the common witness and both PDF streams from the compact representation."""
    pins = row["pins"]
    require(pins, "Missing pins")
    h = [[p["number"], p["block"], p["opening"], p["witness"], p.get("other_blocks", [])]
         for p in pins]
    d = [[p["number"], p["page"], p["printed"], p["opening"], p["witness"], p.get("other_pages", [])]
         for p in pins]
    return pins[0]["fragment"], row["details_ids"], row["paragraph_anchors"], h, d, d


def project(records):
    errors = []
    pins = [p for row in records for p in row["pins"]]
    use = Counter(pin["by"] for pin in pins)
    offsets = {"all": Counter(), "paper_focus": Counter(), "web_focus": Counter()}
    for row in records:
        by_number = {p["number"]: p for p in row["pins"]}
        for pin in by_number.values():
            offsets["all"][str(pin["page"] - pin["printed"])] += 1
        for key in ("paper_focus", "web_focus"):
            focus = by_number[row[key]]
            offsets[key][str(focus["page"] - focus["printed"])] += 1
        actual = by_number[row["paper_focus"]]["page"]
        if actual != row["reported_page"]:
            errors.append(dict(citation=row["citation"], number=row["paper_focus"],
                               reported_page=row["reported_page"], observed_page=actual))
    require(len({p["witness"] for p in pins}) == len(pins), "Repeated textual witness")
    # The source pass fails closed if it encounters any paragraph anchors.
    anchors = sum(row["paragraph_anchors"] for row in records)
    require(anchors == 0, "Review individual anchor targets before counting web focuses")
    summary = dict(judgments=len(records), readings=2 * len(records),
                   pages=sum(r["pages"] for r in records), occurrences=len(pins) + use["both"],
                   paper_occurrences=len(pins) - use["web"], web_occurrences=len(pins) - use["paper"],
                   distinct=len(pins), shared=use["both"], paper_focus_checked=len(records),
                   paper_focus_verified=len(records) - len(errors), web_focus_checked=len(records),
                   web_focus_anchors=0, paragraph_anchors=anchors,
                   term_links=sum(r["pins"][0]["fragment"] != "#neutral-citation-number" for r in records),
                   citation_links=sum(r["pins"][0]["fragment"] == "#neutral-citation-number" for r in records),
                   repeated_numbers=sum("other_blocks" in p or "other_pages" in p for p in pins),
                   short_openings=sum(p["opening"] < 192 for p in pins), physical_minus_printed=offsets)
    return dict(seals_sha256=SEAL, summary=summary, errors=errors, records=records)


def check(cases, data):
    rows = data["records"]
    require(len(rows) == len(cases), "Incorrect number of judgments")
    replay = project([serialise(case, reduced(row)) for case, row in zip(cases, rows, strict=True)])
    require(canonical(replay) == canonical(data), "Location proofs, reading assignments or totals changed")
    require(digest([row["proofs"] for row in rows]) == OBSERVATIONS, "Changed source observations")
    return replay


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, help="Private root containing observed/ and editions/")
    parser.add_argument("--emit", action="store_true", help="Print a new register from originals to stdout")
    args = parser.parse_args()
    if args.emit and not args.originals:
        parser.error("--emit requires --originals")
    cases = cohort()
    if args.originals:
        from locate import extract

        rebuilt = project([serialise(case, extract(args.originals, case)) for case in cases])
        if args.emit:
            check(cases, rebuilt)
            print(json.dumps(rebuilt, indent=2))
            return
    data = check(cases, load(HERE / "results.json"))
    if args.originals:
        require(canonical(rebuilt) == canonical(data), "Private source replay differs")
    print("Matched originals and register" if args.originals else "Checked reduced register only")
    print(json.dumps(data["summary"], sort_keys=True))
    print("Reader page discrepancies", len(data["errors"]))


if __name__ == "__main__":
    main()
