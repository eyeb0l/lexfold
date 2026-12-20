"""Compare the directions in one decision across 23 language editions."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re
from urllib.parse import urldefrag

from project import HERE, SWISS, WORK, PARAGRAPHS, extract, require

BASE = "https://publications.europa.eu/resource/"
DOC = BASE + "cellar/"
LANGS = "BUL CES DAN DEU ELL ENG EST FIN FRA HRV HUN ITA LAV LIT MLT NLD POL POR RON SLK SLV SPA SWE".split()
LATER = {"FAZ": ("61998CJ0446", "ENG", "5d5243b3-e0c4-401e-b37a-cf50d7f52d2b", 19, {16: 9, 17: 9, 21: 10}),
         "CG": ("62020CJ0709", "ENG", "448fb2d9-e54e-11eb-a1a5-01aa75ed71a1", 19, {62: 13, 88: 17}),
         "FAUST-ENG": ("61981CJ0052", "ENG", "15553183-7da5-4e56-9e7d-7d886b97084e", 18, {25: 17, 26: 17, 27: 17}),
         "FAUST-DEU": ("61981CJ0052", "DEU", "15553183-7da5-4e56-9e7d-7d886b97084e", 18, {25: 17, 26: 17, 27: 17})}
EARLIER = {"24.5.67.1": ("[29]", "[25]", "miss", {"ENG": (29, 25), "FRA": (29, 25)}),
           "25.37.65.1": ("[21]", "[16] and [17]", "found", {"FAZ": (21, 16, 17)}),
           "26.15.155.1": ("[88]", "[62]", "found", {"CG": (88, 62)})}
CASES = ["EU:C:1976:8", "EU:C:1982:369", "EU:C:1998:94", "EU:C:1998:95"]
FAUST = CASES[1]
POSITIONS = {25: 65, 26: None, 29: 25, 30: 26, 32: 26}
PRINTED = {25: [], 26: [[14], [25], [56], [76]], 29: [[25, 27], [56], [76]],
           30: [[25], [56, 58], [76, 77]], 32: []}
TITLES = {"ENG": "Swiss International Air Lines · English", "FRA": "Swiss International Air Lines · French",
          "SWE": "Swiss International Air Lines · Swedish", "FAZ": "Fazenda Pública · English",
          "CG": "CG · English", "FAUST-ENG": "Faust v Commission · English",
          "FAUST-DEU": "Faust v Commission · German"}


def read(path):
    return json.loads(path.read_bytes())


def valid_hash(token):
    return re.fullmatch("[0-9a-f]{64}", token)


def check_sources(manifest):
    require(manifest["work"]["url"] == DOC + WORK + "/rdf/object/full", "Work address")
    docs = [manifest["work"]]
    require(set(manifest["reports"]) == set(LANGS) | set(LATER), "Language coverage")
    for key, entry in manifest["reports"].items():
        code, language, identity = (SWISS, key, WORK) if key in LANGS else LATER[key][:3]
        require(entry["language"] == language and entry["work"] == code, "Edition identity")
        pdf = entry["pdf"]["url"]
        prefix = DOC + identity + "."
        require(pdf.startswith(prefix) and re.fullmatch(r"[0-9]{4}\.[0-9]{2}/DOC_1", pdf[len(prefix):])
                and entry["metadata"]["url"] == pdf.removesuffix("DOC_1")+"rdf/object/full", "PDF item and catalogue")
        docs.extend([entry["pdf"], entry["metadata"]])
        if key in LANGS:
            x = entry["xhtml"]
            require(x["requested"] == BASE+"celex/"+SWISS+"."+language+".xhtml" and
                    x["location"].replace("http:", "https:") == x["url"] and x["url"].endswith("/DOC_1") and
                    x["url"].rsplit(".", 1)[0] == pdf.rsplit(".", 1)[0], "Different language items")
            docs.append(x)
    for field in ("url", "file", "sha256"):
        require(len({row[field] for row in docs}) == len(docs), "Reused response " + field)
    require(all(row["http"] == 200 and valid_hash(row["sha256"]) and row["bytes"] > 0
                and Path(row["file"]).name == row["file"] and
                datetime.fromisoformat(row["observed"]).date().isoformat() == "2026-12-15" for row in docs),
            "Check receipt")
    return len(docs)


def links_for(point, web, lang):
    result = []
    for case, pins in zip(web["cases"], web["pins"], strict=True):
        for number in pins:
            if lang == "POR" or (lang == "HUN" and point == 29 and case == FAUST) or (
                    lang == "SLV" and point == 30 and case == CASES[2]):
                continue
            result.append([case, number])
    return result


def compare_language(lang, row):
    require(set(row["pdf"]) == set(row["xhtml"]) == set(map(str, PARAGRAPHS)), "Paragraph inventory")
    linked = 0
    for point in PARAGRAPHS:
        printed, web = row["pdf"][str(point)], row["xhtml"][str(point)]
        require(1 <= printed["page"] <= row["pages"] and valid_hash(printed["text_sha256"])
                and valid_hash(web["text_sha256"]), "Paragraph positions")
        require(all(printed[k] == web[k] for k in ("first", "cases", "pins")), "Parallel formats " + lang)
        require(web["first"] == POSITIONS[point], "First figure in " + lang)
        require(web["cases"] == (CASES if point == 26 else CASES[1:] if point in (29, 30) else []),
                "Authorities in order")
        reference = [[26], [56, 58], [76, 77]] if lang == "SWE" and point == 30 else PRINTED[point]
        require(web["pins"] == reference, f"Printed authority pinpoints in {lang} [{point}]")
        require(web["links"] == links_for(point, web, lang), f"Numbered links in {lang} [{point}]")
        linked += len(web["links"])
    return {"first": {n: r["first"] for n, r in row["xhtml"].items() if n != "26"},
            "faust_in_30": row["xhtml"]["30"]["pins"][0][0], "linked": linked,
            "printed": sum(len(p) for r in row["xhtml"].values() for p in r["pins"]),
            "pages": {n: r["page"] for n, r in row["pdf"].items()}}


def reader_links(earlier, manifest, facts):
    """Verify the original observations and add separate links to the official report."""
    links = {}
    for key, (speaker, destination, outcome, codes) in EARLIER.items():
        first = earlier[key]
        require((first["from"], first["to"], first["status"]) == (speaker, destination, outcome), "Earlier finding")
        prior = [url for url, _, _ in first["sources"] if "#page=" in url]
        require(len(prior) == len(codes), "Earlier PDF set")
        links[key] = []
        for initial, (lang, numbers) in zip(prior, codes.items(), strict=True):
            pdf = manifest["reports"][lang]["pdf"]["url"]
            pages = facts["reports"][lang]["pdf"]
            locations = {str(n): pages[str(n)]["page"] for n in numbers}
            require(int(urldefrag(initial).fragment.removeprefix("page=")) in locations.values() and
                    initial.startswith("https://eur-lex.europa.eu/"), "Printed and earlier page reference")
            for page in sorted(set(locations.values())):
                pins = ", ".join("["+n+"]" for n, p in locations.items() if p == page)
                links[key].append({"original": initial, "label": TITLES[lang]+f" · {pins} on PDF page {page}",
                                   "url": pdf+f"#page={page}"})
    return links


def analyse(manifest, facts, earlier):
    receipts = check_sources(manifest)
    require(facts["languages"] == LANGS and set(facts["reports"]) == set(LANGS) | set(LATER), "Language inventory")
    languages = {lang: compare_language(lang, facts["reports"][lang]) for lang in LANGS}
    for key, (_, _, _, pages, pins) in LATER.items():
        row = facts["reports"][key]
        require(row["pages"] == pages and {int(n): v["page"] for n, v in row["pdf"].items()} == pins
                and all(valid_hash(v["text_sha256"]) for v in row["pdf"].values()), "Control pages " + key)
    changes = [k for k, v in languages.items() if v["faust_in_30"] != 25]
    require(changes == ["SWE"], "Different external reference")
    summaries = {n: dict(sorted(Counter(r["pages"][str(n)] for r in languages.values()).items())) for n in PARAGRAPHS}
    return {"observed": "2026-12-15", "receipts": receipts, "case": SWISS, "languages": languages,
            "paragraph_pages": {str(n): {str(k): v for k, v in s.items()} for n, s in summaries.items()},
            "faust_other_than_25": changes, "language_versions": len(languages),
            "printed": sum(v["printed"] for v in languages.values()), "linked": sum(v["linked"] for v in languages.values()),
            "direction_register": reader_links(earlier, manifest, facts),
            "scope": "Numerical comparison of one decision. No inference of linguistic equivalence or official correction. "
                     "Link counts cover external paragraph numbers in [26], [29] and [30] only.",
            "evidence": manifest, "positions": facts["reports"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--copies", type=Path, help="files named by the receipts")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    manifest, facts = read(HERE/"receipts.json"), read(HERE/"fields.json")
    if args.copies:
        require(extract(args.copies, manifest) == facts, "Different extraction")
    result = analyse(manifest, facts, read(HERE.parent/"whose/results.json")["rows"])
    path = HERE/"results.json"
    if args.write:
        require(args.copies, "Regeneration needs source files")
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")
    require(result == read(path), "Stale comparison")
    print(f"{result['language_versions']} language editions, {result['linked']}/{result['printed']} external numbers "
          f"linked, [30] points to Faust [26] in {', '.join(result['faust_other_than_25'])} alone" +
          (f", {result['receipts']} official responses replayed" if args.copies else " (projections)"))


if __name__ == "__main__":
    main()
