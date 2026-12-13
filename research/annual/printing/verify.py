"""Rebuild the 15-Act comparison offline. Add --pdf to re-read 16 PDFs."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import gzip
from hashlib import sha256
import json
from pathlib import Path

import catalogue
from catalogue import HERE, require
import paper
import readings as r

ANNUAL = HERE.parent
RESULTS = HERE / "results.json"
LOCAL = HERE / "evidence"
CONTROLS = HERE / "controls"
SEALS = {
    LOCAL / "manifest.json": "8270704cb8dfacb17652f1f3d96ae2995663663fcc2d51d30b0b21454489e8ca",
    LOCAL / "pages.json": "5cd979eca02e962b04b654a7bf6dfa7b4658cb52eaf7a43a90341afe723b883c",
    CONTROLS / "manifest.json": "0da37d50bbb356c0743f313606293f8403cc27d1cd4065ad50872acc6acdebcf",
}
XML = {"asp2-text.xml": "asp/2025/2/" + r.DATE, "main41.xml": "asp/2018/9/section/41/" + r.DATE,
       **{f"asp2-{s}.xml": f"asp/2025/2/section/{s}/{r.DATE}" for s in (4, 5, 8)}}
OBSERVED = "2026-12-13"


def read(path):
    raw = path.read_bytes()
    if path in SEALS:
        require(sha256(raw).hexdigest() == SEALS[path], "Check frozen record " + str(path))
    return json.loads(raw)


def saved(stamp):
    date = datetime.fromisoformat(stamp)
    require(date.utcoffset() is not None and date.date().isoformat() == OBSERVED,
            "Observation date or offset changed")


def capture(folder, row, name, url):
    require(row["http"] == 200 and not row.get("failure") and row["file"] == name + ".gz" and
            row["url"] == url, "Receipt mismatch for " + name)
    saved(row["observed"])
    data = gzip.decompress((folder / (name + ".gz")).read_bytes())
    require(sha256(data).hexdigest() == row["sha256"], "Digest mismatch for " + name)
    if name.endswith(".pdf"):
        require(data.startswith(b"%PDF-") and b"%%EOF" in data[-512:], "Incomplete PDF " + name)
    return data


def survey():
    pages = read(catalogue.ARCHIVE)
    require(len(pages) == len(catalogue.SLUGS) == 15, "Incomplete page series")
    inventory = read(ANNUAL / "evidence/manifest.json")
    require({k for k in inventory if k.startswith("asp/2025/")} ==
            {f"asp/2025/{n}/enacted" for n in range(1, 16)}, "Wrong Scottish cohort")
    acts, rows = {}, []
    for n, panel in enumerate(pages, 1):
        saved(panel["saved"])
        row = catalogue.parse(n, panel)
        key = f"asp/2025/{n}/enacted"
        uri = r.SITE + key + "/data.xml"
        receipt = inventory[key]
        raw = capture(ANNUAL / "evidence", receipt, key.replace("/", "-") + ".xml", uri)
        doc = acts[n] = r.edition(raw, key)
        require(r.one(doc.iter(r.DC + "title"), "title").text == row["title"] and
                r.one(doc.findall(".//{*}EnactmentDate"), "date").get("Date") == row["assent"],
                f"Title or assent date mismatch at asp {n}")
        row["xml"] = {"url": uri, "sha256": receipt["sha256"]}
        require((row["notice"] is not None) == (n in paper.NOTICES), "Review the notice coverage")
        if row["notice"]:
            row["notice"]["bill_number"] = f"SP Bill {paper.NOTICES[n][0]}B"
            require(row["assent"] < row["notice"]["posted"] <= r.DATE, "Recheck posting date")
        rows.append(row)
    return rows, acts


def inventory(rows):
    local = read(LOCAL / "manifest.json")
    shared = read(ANNUAL / "bills/manifest.json")
    controls = read(CONTROLS / "manifest.json")
    require(set(local) == set(paper.COVERAGE) - {"04-notice.pdf", "asp2.pdf", "asp12.pdf"},
            "Extra or missing parliamentary record")
    require(set(controls) == set(XML) | {"asp2.pdf", "asp12.pdf"}, "Check statutory controls")
    pdfs, files, xml = {}, [], {}
    for key, (pages, markers) in paper.COVERAGE.items():
        if key.startswith("asp"):
            number = int(key[3:-4])
            uri = r.SITE + f"asp/2025/{number}/pdfs/asp_2025{number:04}_en.pdf"
            folder, receipt, name = CONTROLS, controls[key], key
        else:
            n = int(key[:2])
            uri = rows[n-1]["notice" if "notice" in key else "bill"]["url"]
            if n == 4:
                folder, receipt, name = ANNUAL / "bills", shared["printing.pdf"], "printing.pdf"
            else:
                folder, receipt, name = LOCAL, local[key], key
        pdfs[key] = capture(folder, receipt, name, uri)
        files.append({"url": uri, "sha256": receipt["sha256"], "pages": pages,
                      "pages_to_check": sorted(markers)})
    for name, path in XML.items():
        uri = r.SITE + path + "/data.xml"
        receipt = controls[name]
        raw = capture(CONTROLS, receipt, name, uri)
        xml[name] = r.edition(raw, path)
        files.append({"url": uri, "sha256": receipt["sha256"]})
    return files, xml, pdfs


def assemble(check_pdf=False):
    rows, acts = survey()
    files, xml, pdfs = inventory(rows)
    published = read(ANNUAL / "rendered/manifest.json")
    dated = xml["asp2-text.xml"]
    for n in (4, 5, 8):
        r.parallel(dated, xml[f"asp2-{n}.xml"], n)
    split = {}
    for date, root in (("enacted", acts[2]), (r.DATE, dated)):
        path = f"asp/2025/2/section/8/{date}"
        fname = path.replace("/", "-") + ".html"
        receipt = published[fname]
        raw = capture(ANNUAL / "rendered", receipt, fname, r.SITE + path)
        split[date] = r.social(root, date)
        r.website(raw, split[date])
        files.append({"url": receipt["url"], "sha256": receipt["sha256"]})
    if check_pdf:
        print("Checked printed passages with", paper.replay(pdfs))
    posted = [e["notice"]["posted"] for e in rows if e["notice"]]
    comparisons = r.corrections(acts)
    return {
        "coverage": {"acts": len(acts), "notices": len(posted),
                     "no_notice_link": [e["number"] for e in rows if not e["notice"]],
                     "posted_after_assent": sum(e["notice"] is not None and
                                                e["notice"]["posted"] > e["assent"] for e in rows),
                     "posted_in_2026": sum(day.startswith("2026-") for day in posted),
                     "observed": OBSERVED, "dated_edition": r.DATE},
        "scope": ("The final version panels for the 15 Acts in the 2025 Scottish series. "
                  "Selected comparisons follow the annual survey. A missing link says nothing "
                  "about changes outside the panel or the legal effect of any provision."),
        "register": rows, "additional_sources": files,
        "social_security": {
            "bill": "SP Bill 35B, 3A and 4 on printed pages 7 and 8, then 7(3)(b) on 11",
            "act": "2025 asp 2, 4 and 5 on printed pages 7 and 8, then 8(3)(b) on 11",
            "notice": "Bill page 11 lines 25 and 26 on notice page 1 deal with headings.",
            "printed_reference": "4(2)(b)(i)", "editions": split,
            "unapplied_effects": r.effects(xml["main41.xml"]),
            "reading": ("The relevant insertion is in section 5. The shared target in the "
                        "effects data does not establish commencement or correct the print."),
        },
        "selected_number_checks": dict(Counter(item["number_check"] for item in comparisons)),
        "selected_changes": comparisons,
        "same_words_in_asp12_section_95_1": r.comparison(acts[12]),
        "asp12_section_61_4": r.neighbours(acts[12]),
        "licences": [
            "Contains information licensed under the Scottish Parliament Copyright Licence "
            "(https://www.parliament.scot/about/copyright).",
            "Contains public sector information licensed under the Open Government Licence v3.0 "
            "(https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).",
        ],
    }


def compare(result):
    require(result == read(RESULTS), "Published comparison differs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true")
    parser.add_argument("--record", action="store_true", help="replace reviewed results")
    args = parser.parse_args()
    result = assemble(args.pdf)
    if args.record:
        RESULTS.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        compare(result)
    print(result["coverage"], len(result["selected_changes"]), "selected comparisons")
