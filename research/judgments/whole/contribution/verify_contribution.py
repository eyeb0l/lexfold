"""Reconcile the Act pages, both directions, other Court copies and the demonstration."""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import witnesses as w
from witnesses import HERE, load, canonical, require

ALTERNATE = "ee56a223d75b884a36492fb1e469a816c583c6b5e575e535fa8c2263730967f1"
OBSERVATIONS = "4aa5cd6d53026b30da77f57a8f4e066eb5d416cb4db90a8f75e899c0831bd71b"
SOURCES = "de18faa846414b5f1321e768fb3b690cc409b973a8cf606f0867c5218d7cf5a4"
PLAN = "a7800a1294d4fd91c7655721351bcd6f8da76c429605162cbf8e677ff5c5f88c"
FINDER = "d7816726be883ea5ede066210ab1ed3a5752d3865ea5e5e12f56e9967f6766ed"
MODEL = "0765f014d5f74fba91a0d1693a14dd2e1a3b51a9b0ebf3b32d340c498ca09a27"
READINGS = "d11c98fa4d51bdec07a60dbec5f9ee624e4b3fad1bb697849b5e54e468242f34"
PINS = [162, 209, 218, 222, 225, 226, 228, 231, 232, 233, 236, 237, 238, 249,
        251, 252, 254, 255, 256, 258, 259, 260, 261, 262, 263, 264, 265, 266]


def page_controls(manifest, sources, docs, observations):
    used = set()
    for entry in sources.values():
        if "receipt" in entry:
            name = entry["receipt"]
            require(name not in used and entry["url"] == manifest[name]["url"], "Record mismatch")
            used.add(name)
    require(used == manifest.keys(), "Missing source")
    text = w.subsection(docs["4.html"], "section-10-4")
    require((len(text), w.seal(text)) == w.LIMBS["1980"], "Different consolidation")
    stem = "4ifinanycasenotwithinsubsection3above"
    old = "bifinanycasenotfallingwithintheprecedingparagraph"
    require(text.startswith(stem), "Opening")
    candidate = old + text[len(stem):]
    require((len(candidate), w.seal(candidate)) == w.LIMBS["1978"], "Changed operative text")
    require("inbonafidesettlementorcompromise" in w.subsection(docs["5.html"], "section-1-4"),
            "Missing compromise condition")
    scans = observations["scans"]["passages"]
    layers = observations["text_layer"]
    require(scans.keys() == layers.keys() == w.CUTS.keys(), "Lost comparison")
    results = {}
    for k, (source, page, key, box) in w.CUTS.items():
        record = scans[k]
        require(canonical([record[i] for i in ("file", "page", "era", "box")]) ==
                canonical([source, page, key, box]), "Incorrect page or jurisdiction")
        require(set(record["readings"]) == {"3", "4", "5"}, "Missing scan")
        success = []
        for scale, r in record["readings"].items():
            match = (r["length"], r["sha256"]) == w.LIMBS[key]
            require(match == (not r["changes"]), "Missing difference")
            if match:
                success.append(int(scale))
        layer = layers[k]
        matches = ((layer.get("length"), layer.get("sha256")) == w.LIMBS[key])
        require(layer["letter_match"] is matches and success, "No supporting reading")
        results[k] = dict(file=source, page=page, length=w.LIMBS[key][0], sha256=w.LIMBS[key][1],
                          embedded="absent" if not layer["page_letters"] else
                          "matches" if matches else "differs", scales=success)
    return dict(pages=results, shared_suffix=len(text)-len(stem),
                matches=sum(len(r["scales"]) for r in results.values()))


def cross_references(rows, observations, sources, case, book):
    require(case["pdf"]["handed"] == "2025-05-21"
            and book["pdf"] == sources["pdf"]["url"] == case["pdf"]["url"]
            and case["html"]["url"] == sources["case"]["url"]
            and observations["pdf_sha256"] == case["pdf"]["sha256"]
            and observations["other_sha256"] == w.OLD_PDF, "Different case or copy")
    require(observations["references"] == 2 and [c[0] for c in observations["changed"]] == [2, 25, 32, 34],
            "Edition differences")
    copies = observations["pages"]
    require(set(copies) == {"current", "other"} and copies["current"] == copies["other"]
            and copies["other"]["references"] == 2, "Different passage in the other PDF")
    first, second = (rows[f"25.21.264.{i}"] for i in (1, 2))
    details = {k: first[k] for k in ("block", "pages", "code", "targets", "address", "direction")}
    require(details == {k: second[k] for k in details} and details["targets"] == [228]
            and details["pages"] == [77] * 2 and details["direction"] == "above"
            and "pdf" not in first and "pdf" not in second, "Different references")
    require(first["reading"][:2] == ["found", []]
            and second["reading"][:2] == second["challenge"][:2] == ["miss", [249]],
            "Recheck the source readings")
    # Which version the sentence is comparing is an editorial premise, separate from matching it.
    web = observations["html"]
    paper = copies["current"]["matches"]
    require(not web["1978"] and not paper["1978"], "Recheck the 1978 formulation")
    pins = {str(n): book["paragraphs"][str(n)] for n in PINS}
    require(pins["264"]["page"] == details["pages"][0], "Source page")
    table = []
    for i, (era, passage, page) in enumerate([("1980", "228", "66"), ("1963", "249", "73")], 1):
        require(list(web[era]) == [passage] and list(paper[era]) == [page], "Wrong full passage")
        require(pins[passage]["page"] + 1 == int(page), "Check the page on which the limb appears")
        table.append(dict(id=f"25.21.264.{i}", target=228, sought=era,
                          full_match=int(passage), pdf_page=int(page)))
    hits = {target: sum(row["full_match"] == target for row in table) for target in (228, 249)}
    require(hits == {228: 1, 249: 1}, "One target would serve both readings")
    return dict(directions=table, starts=pins, alternatives={str(k): n for k, n in hits.items()})


def demonstration(rows):
    data = {}
    for row in rows:
        key = row["id"]
        require(key not in data and type(row["admission"]) is bool, "Example identifier")
        first = {}
        for event in row["events"]:
            kind, day = event["kind"], event["day"]
            require(kind in ("payment", "agreement", "note", "offer") and type(day) is int and day >= 0,
                    "Unclassified input")
            first[kind] = min(day, first.get(kind, day))
        agreed, paid = first.get("agreement"), first.get("payment")
        both = [n for n in (agreed, paid) if n is not None]
        expected = [agreed if row["admission"] else None, agreed, paid, min(both, default=None)]
        require(canonical(expected) == canonical([row[k] for k in (
            "earlier", "later", "payment_only", "judicial")]), "Date mismatch")
        data[key] = expected
    require(data["admitted"] == [3, 3, 7, 3] and data["reserved"] == [None, 3, 7, 3]
            and data["payment-only"] == [None, None, 3, 3]
            and data["payment-delayed"] == [None, None, 7, 7]
            and data["payment-first"] == [7, 7, 3, 3], "Public examples changed")
    return data


def report(pdf=False, ocr=False, private=None, extra=None):
    require(sha256((HERE/"plan.md").read_bytes()).hexdigest() == PLAN, "Study plan changed")
    s = load(HERE/"sources.json", SOURCES)
    obs = load(HERE/"observations.json", OBSERVATIONS)
    other, = load(HERE / "other-copy.json", ALTERNATE).values()
    require(other["sha256"] == w.OLD_PDF and other["http"] == 200
            and other["url"] == other["effective"] == s["otherPdf"]["url"], "Alternate PDF receipt")
    manifest, bodies = w.packet(HERE/"statutes")
    cases = load(HERE.parent/"finder/results.json", FINDER)["records"]
    book, = (x for x in cases if x["citation"] == w.CITE)
    case, = (x for x in w.cohort() if x["html"]["citation"] == w.CITE)
    readings = load(HERE.parent/"follow/results.json", READINGS)["rows"]
    examples = load(HERE/"model/results.json", MODEL)["examples"]
    if pdf:
        require(w.embedded(bodies) == obs["text_layer"], "Different PDF text")
    if ocr:
        require(w.scans(bodies) == obs["scans"], "Different page rendering or recognition")
    if private is not None:
        require(w.court(private, extra, bodies) == obs["court"], "Different Court copies")
    return dict(citation=w.CITE, sha256=dict(plan=PLAN, sources=SOURCES, observations=OBSERVATIONS, alternate=ALTERNATE,
                                  manifest=w.MANIFEST,
                            finder=FINDER, readings=READINGS, model=MODEL),
                print_comparison=page_controls(manifest, s, bodies, obs),
                court=cross_references(readings, obs["court"], s, case, book),
                columns=["earlier", "later", "payment_only", "judicial"], dates=demonstration(examples))


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--pdf", action="store_true", help="Re-read the embedded text of the Act PDFs")
    p.add_argument("--ocr", action="store_true", help="Repeat 12 recognitions with the recorded tools")
    p.add_argument("--originals", type=Path, help="Directory of private Court editions")
    p.add_argument("--alternate", type=Path, help="Court PDF also carrying the double direction")
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    if bool(a.originals) != bool(a.alternate):
        p.error("Supply both original locations")
    data = report(a.pdf, a.ocr, a.originals, a.alternate)
    file = HERE / "results.json"
    result = (json.dumps(data, indent=2) + "\n").encode()
    if a.write:
        file.write_bytes(result)
    require(file.read_bytes() == result, "Check published outputs")
    print("Both directions checked against the retained record and", len(data["dates"]), "examples.")
    print("Re-extracted", dict(embedded=a.pdf, OCR=a.ocr, Court=bool(a.originals)))


if __name__ == "__main__":
    main()
