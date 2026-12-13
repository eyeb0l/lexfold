"""Recover each paragraph's first page from PDF numbers and positions, then compare."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re

from geometry import candidates, folio, layout, options, page_only, require
import secondary

HERE = Path(__file__).resolve().parent
PAPERS = "3fad63b93c727c2bc0d78603b25620400e4df416b4fbf4bf416c7241996ebd20"
GEOMETRY = "cfca33f919f346efd356d21a889e0b97f49448113f016de706c2a49041835633"
RIVALS = "053edc97ae6c714bd4d8880be38ed7105a4779b41e211f5cba3f1d6e696d9419"
EDITIONS = "8ed63c59023b64b018213200105973d2628023f174ece3f40afa9455b0e572ef"
PINS = "eb57aed45123a4167e5a844f428e4baf22b6e6e8551692a716f522e505b096cc"
YEARS = {2024: 43, 2025: 49, 2026: 38}


def read(path, digest):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == digest, f"Changed input {path.name}")
    return json.loads(lzma.decompress(data) if path.suffix == ".xz" else data)


def frame():
    records = read(HERE.parent.parent / "papers.json", PAPERS)["documents"]
    result = {}
    for year, count in YEARS.items():
        for n in range(1, count + 1):
            cite = f"[{year}] UKSC {n}"
            record = records[cite]
            doc = record["document"]
            require(record["reading"]["citations"] == [cite] and doc["http"] == 200
                    and re.fullmatch(r"uksc-\d{4}-\d{4}\.pdf", doc["file"])
                    and doc["url"].startswith("https://supremecourt.uk/uploads/")
                    and doc["url"].endswith(".pdf") and re.fullmatch("[0-9a-f]{64}", doc["sha256"]),
                    f"Check case identity for {cite}")
            result[cite] = record
    for field in ("sha256", "url", "file"):
        require(len({r["document"][field] for r in result.values()}) == len(result), "Repeated PDF")
    return result


def decision(citation, n, possible, retained, readings, totals):
    page = page_only(retained)
    if len(retained) > 1:
        totals["same_page_rivals_after_layout"] += 1
    if len(possible) > 1:
        code = f"{citation[3:5]}.{citation.split()[-1]}.{n}"
        review = readings.pop(code, [])
        require([r[:3] for r in review] == [[p, x, y] for p, _, x, y, *_ in possible],
                f"Review competing markers for {code}")
        chosen = [marker for marker, r in zip(possible, review) if r[-1] == "paragraph"]
        require(len(chosen) == 1 and chosen[0] in retained, f"Rendered selection disagrees for {code}")
        totals["competing_numbers"] += 1
        if len({m[0] for m in possible}) > 1:
            totals["competing_pages"] += 1
    return page


def locate(data, receipts, readings):
    rows = data["records"]
    require([r["citation"] for r in rows] == list(receipts), "Changed citation order")
    records, counts = [], {}
    readings = readings.copy()
    for row in rows:
        cite = row["citation"]
        receipt = receipts[cite]
        year = cite[1:5]
        totals = counts.setdefault(year, Counter())
        pages = row["pages"]
        require(row["sha256"] == receipt["document"]["sha256"]
                and len(pages) == receipt["reading"]["pages"], f"Wrong PDF for {cite}")
        labels = {p: folio(f) for p, (f, _) in enumerate(pages, 1)}
        offsets = {p - v for p, v in labels.items() if v is not None}
        require(len(offsets) == 1 and next(iter(offsets)) in (0, 1, 2),
                f"Check folio sequence for {cite}")
        raw = candidates(pages)
        aligned = [m for m in raw if layout(m)]
        all_runs = list(options(raw))
        filtered = list(options(aligned))
        require(all_runs and len(all_runs) == len(filtered), f"Layout lost a number in {cite}")
        paragraphs = {}
        for n, (full, kept) in enumerate(zip(all_runs, filtered, strict=True), 1):
            p = decision(cite, n, full, kept, readings, totals)
            printed = labels[p]
            require(printed is not None, f"No printed label for {cite} [{n}]")
            paragraphs[str(n)] = dict(page=p, printed=printed)
            totals[f"offset_{p - printed}"] += 1
        totals.update(judgments=1, pages=len(pages), paragraphs=len(paragraphs),
                      start_pages=len({r["page"] for r in paragraphs.values()}),
                      folios=sum(v is not None for v in labels.values()),
                      markers=len(raw), aligned=len(aligned))
        records.append(dict(citation=cite, pdf=receipt["document"]["url"], paragraphs=paragraphs))
    require(not readings, "Unexpected rendered observations")
    counts["all"] = sum(counts.values(), Counter())
    return dict(geometry_sha256=GEOMETRY, rivals_sha256=RIVALS, counts=counts, records=records)


def compare(result, editions, selected):
    """Do this only after the PDF procedure has made every choice."""
    rows = result["records"]
    for other in (editions, selected):
        require([r["citation"] for r in rows] == [r["citation"] for r in other], "Unpaired citation")
    for row, edition, old in zip(rows, editions, selected, strict=True):
        cite = row["citation"]
        actual = row["paragraphs"]
        require(row["pdf"] == old["pdf"]
                and actual.keys() == {str(i) for i in range(1, len(edition["passages"]) + 1)},
                f"Check numbering in {cite}")
        for n, span in enumerate(edition["passages"], 1):
            require(actual[str(n)]["page"] == span[1], f"Different edition start at {cite} [{n}]")
        for ref in old["pins"]:
            n = ref["number"]
            require(actual[str(n)] == dict(page=ref["page"], printed=ref["printed"]),
                    f"Different selected page at {cite} [{n}]")


def pack(result):
    return (json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n").encode()


def study(originals=None, *, include_supplement=False):
    receipts = frame()
    data = read(HERE / "geometry.json.xz", GEOMETRY)
    if originals is not None:
        from originals import extract
        require(pack(extract(originals, receipts)) == pack(data), "Different PDF geometry")
    result = locate(data, receipts, read(HERE / "rivals.json", RIVALS))
    editions = read(HERE.parent / "editions/observations.json.xz", EDITIONS)
    compare(result, editions, read(HERE.parent / "locations/results.json", PINS)["records"])
    html = secondary.manifest(HERE, read)
    sources = read(HERE / "outside.json.xz", secondary.OUTSIDE)
    divisions = read(HERE / "divisions.json", secondary.DIVISIONS)
    appendix, survey = secondary.survey(sources, data["records"], editions, receipts, html, divisions)
    if originals is not None:
        check = secondary.extract(originals, receipts, html, editions, survey["aligned"][0]["entries"])
        require(pack(check) == pack(sources), "Changed supplementary numbers")
    if include_supplement:
        return dict(results=result, appendix=appendix, sequences=survey)
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, help="Replay on a private folder with editions/ and observed/")
    parser.add_argument("--write", action="store_true", help="Rebuild results after checking all inputs")
    args = parser.parse_args()
    outputs = study(args.originals, include_supplement=True)
    for stem, data in outputs.items():
        output = HERE / f"{stem}.json"
        if args.write:
            output.write_bytes(pack(data))
        require(output.read_bytes() == pack(data), f"Changed finder table {stem}")
    print(json.dumps(outputs["results"]["counts"]["all"], sort_keys=True))
    print(json.dumps(outputs["sequences"]["counts"], sort_keys=True))
