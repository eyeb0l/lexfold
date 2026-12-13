"""Check the recorded print readings, directions and captured whole-Act links."""

from __future__ import annotations

import csv
import json
import re
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

import check
from check import HERE, LEG, Addresses, audit, require, survey

# isort: split
# check loads the annual study and places its shared modules on the path.
from editions import DATES
from pages import PrintedLinks, compact

# These are contextual comparisons added after the scan. None can qualify
# by this route as a discovery under the protocol.
CONTEXT = {
    "asp/2025/13": [508],
    "ukpga/2025/8": [667],
    "ukpga/2025/26": [547, 610, 657, 658, 659],
    "ukpga/2025/33": [410, 411, 412, 414, 421, 422, 423, 425],
    "ukpga/2025/34": [1058, 1059, 1061, 1063, 1064],
}
SEALS = {
    "evidence": "b6dd94124f2e6d802d0576c4202ec0a62958e28f54b611c94acd86d485174062",
    "../whole": "fd60f4e34a1f0ba7c9c6a9dda2de6e11681a81bea2b7e18dfa99034f6126926e",
    "../editions": "744e18fa3bc8d5b70575a83a2576680e2f42400d862abb8176d1fa4128258093",
    "../../partials/evidence": "d84b4e48ebf4cf3e4f1d2cac2fa6216d97137b31e261446761cfa56404e4da15",
    "../../printing/controls": "0da37d50bbb356c0743f313606293f8403cc27d1cd4065ad50872acc6acdebcf",
    "controls": "38d676352e7c115a8d6f544e9240e30552d57d16aa8c64f60a427239fc7d6c63",
}
READINGS = "f395b7f060cd0dcd1932fa7de363111817246dbf439e318e3e6cf26f200146cd"
RENTING = "anaw/2016/1/section/54A/2026-12-01"
STUDENT = "ukpga/1988/50/schedule/1/paragraph/8/2025-01-01"
LAND = "ukpga/1973/26/section/33D/2025-01-01"


def selection(data):
    chosen = {}
    for key, rows in data["documents"].items():
        act = key.removesuffix("/enacted")
        for r in rows:
            if r["group"] == "leaves":
                group = "ordinary"
            elif r["group"] == "fresh" and (r["local"] or r["wider"]):
                group = "primary" if r["kind"] == "named" and r["local"] else "wider"
            else:
                continue
            chosen[(act, r["index"])] = group
    for act, indices in CONTEXT.items():
        for index in indices:
            require((act, index) not in chosen, "Overlapping context")
            chosen[act, index] = "context"
    return chosen


def decisions(selected):
    path = HERE / "readings.tsv"
    require(sha256(path.read_bytes()).hexdigest() == READINGS, "Changed human readings")
    table = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            require(
                row["reading"] in {"local", "recorded", "wrapper", "other", "receiving"}
                and row["reason"]
                and row["pinpoint"],
                "Incomplete decision",
            )
            for i in map(int, row["indices"].split(",")):
                key = row["act"], i
                require(key not in table, "Duplicate reading")
                table[key] = dict(row, pages=[int(p) for p in row["pages"].split(",")])
    require(set(table) == set(selected), "Evidence does not cover the selected occurrences")
    return table


def pdf_url(act):
    kind, year, number = act.split("/")
    return f"{survey.SITE}{act}/pdfs/{kind}_{year}{int(number):04d}_en.pdf"


def files(acts):
    needed = {survey.SITE + act + "/" + day for act in acts for day in DATES} | {pdf_url(a) for a in acts}
    needed.update(survey.SITE + key + "/data.xml" for key in [RENTING, RENTING + "/welsh", STUDENT, LAND])
    documents = {}
    for source, digest in SEALS.items():
        folder = HERE / source
        log = folder / "manifest.json"
        require(sha256(log.read_bytes()).hexdigest() == digest, "Changed manifest " + source)
        records = audit.load_json(log)
        if source in {"evidence", "controls"}:
            require(
                {r["file"] for r in records.values()} == {p.name for p in folder.glob("*.gz")},
                "Unaccounted evidence",
            )
        for r in records.values():
            url = r["url"]
            if url not in needed:
                require(source not in {"evidence", "controls"}, "Unused capture " + url)
                continue
            name = r["file"]
            require(
                Path(name).name == name and name.endswith(".gz") and url not in documents,
                "Unexpected evidence name or repeated location",
            )
            documents[url] = audit.read_bytes(folder, r, url, name)
    require(needed == documents.keys(), "Missing source")
    return documents


def receiver(documents, tree):
    """Check both language versions and the two pre-existing provisions."""

    def get(key, identity):
        root = ET.fromstring(documents[survey.SITE + key + "/data.xml"])
        unit = root.find(".//*[@id='" + identity + "']")
        require(
            unit is not None and unit.get("DocumentURI") == survey.SITE.replace("https:", "http:") + key,
            "Wrong provision " + key,
        )
        return unit

    for suffix, index in [("/welsh", 539), ("", 547)]:
        section = get(RENTING + suffix, "section-54A")
        link = tree.marks[index - 1]
        printed = next(n for n in audit.ancestors(link, tree.parents) if n.tag == LEG + "P1")

        def parts(section):
            return [(audit.number(n), compact(audit.words(n))) for n in section.iter(LEG + "P2")]

        require(len(parts(printed)) == 3 and parts(printed) == parts(section), "Changed s 54A text")
    paragraph = get(STUDENT, "schedule-1-paragraph-8")
    provision = paragraph.find(".//*[@id='schedule-1-paragraph-8-2']")
    require(
        "regulations made by the Secretary of State" in audit.words(provision),
        "Check existing regulation-making words",
    )
    section = get(LAND, "section-33D")
    test = section.find(".//*[@id='section-33D-1-c']")
    definition = section.find(".//*[@id='section-33D-6']")
    require(
        "at the relevant time" in audit.words(test) and "The relevant time is" in audit.words(definition),
        "Check the existing time test and definition",
    )


def view(page, row, host, day):
    # Use the containing amendment's public address. The HTML often omits
    # the identifier on an inserted section even though it prints the text.
    obs = dict(row, source={"id": host})
    link = page.compare(obs, day)
    require(link["status"] in {"plain", "same"}, "Review changed destination")
    if link["status"] == "same":
        require(link["href"] == "#" + row["ref"], "Check unexpected link")
    return {k: v for k, v in link.items() if k in {"source", "href", "status"}}


def check_pdf(raw, items):
    """Require both readers to find the marked words on the stated file pages."""
    from pypdf import PdfReader
    from pypdfium2 import PdfDocument

    def flatten(s):
        return re.sub(r"[\s\u00ad]", "", s)

    printer = PdfReader(BytesIO(raw))
    with PdfDocument(raw) as engine:
        require(len(printer.pages) == len(engine), "PDF lengths differ")
        pages = {}
        for number in sorted({n for r in items for n in r["pages"]}):
            require(1 <= number <= len(engine), "Invalid page")
            page = engine[number - 1]
            try:
                text = page.get_textpage()
                try:
                    pages[number] = (
                        flatten(text.get_text_bounded()),
                        flatten(printer.pages[number - 1].extract_text()),
                    )
                finally:
                    text.close()
            finally:
                page.close()
    for item in items:
        spans = item["pages"]
        line = flatten(item["text"])
        if len(spans) == 1:
            require(all(line in text for text in pages[spans[0]]), "Missing PDF passage " + str(item))
        else:
            require(
                item["act"] == "ukpga/2025/18" and item["index"] == 1010 and spans == [147, 148],
                "Unexpected page break",
            )
            for a, b in zip(pages[147], pages[148], strict=True):
                require(
                    any(line[:i] in a and line[i:] in b for i in range(40, len(line) - 40)),
                    "Check source across the page break",
                )


def read_address(tree, mark, key, reading):
    """Translate a recorded reading into a checkable location.

    This step uses the decisions in readings.tsv. It is separate from the
    selection rule and does not resolve any new occurrences automatically.
    """
    act, index = key
    (recorded,) = tree.ids[mark.get("Ref")]
    if reading == "receiving":
        provision, part = {
            ("ukpga/2025/26", 416): (STUDENT, "2"),
            ("ukpga/2025/34", 1058): (LAND, "1"),
            ("ukpga/2025/34", 1059): (LAND, "1/c"),
        }[key]
        address, date = provision.rsplit("/", 1)
        return {"prior_text": f"{survey.SITE}{address}/{part}/{date}"}
    if reading == "recorded":
        return {"id": recorded.get("id")}

    label = audit.words(mark).strip("()")
    if reading == "other":
        # The two directions expressly modify s 30B(3) as supplied by para 2.
        require(act == "ukpga/2025/33" and index in {413, 414, 424, 425}, "Check other parent")
        (unit,) = tree.ids["schedule-2-paragraph-2"]
        for level, number in enumerate(("30B", "3", label), 1):
            (unit,) = [n for n in unit.iter(LEG + "P" + str(level)) if audit.number(n) == number]
        require(
            tree.owner[unit] is tree.owner[recorded] and unit is not recorded,
            "Review modification of s 30B",
        )
    elif key == ("ukpga/2025/26", 610):
        # (a) and (b) are produced by the list renderer, not Pnumber.
        sequence = next(n for n in audit.ancestors(mark, tree.parents) if n.tag == LEG + "OrderedList")
        require(
            label == "a" and sequence.get("Type") == "alpha" and sequence.get("Start") is None,
            "Check alphabetic list",
        )
        unit, second = sequence.findall(LEG + "ListItem")
        require(second in audit.ancestors(mark, tree.parents), "Check definition")
    else:
        cue = check.read_cue(*tree.text(mark))
        if cue is None:
            # Later marks in the two passages with an introductory word.
            if key == ("ukpga/2025/8", 667):
                cue = ("named", "subsection", label)
            else:
                require(act == "ukpga/2025/34" and index in {1061, 1063, 1064}, "Unrecorded list member")
                cue = ("paragraph", "paragraph", label)
        (unit,) = tree.resolve(mark, cue)[1]
        require(tree.owner[unit] is tree.owner[mark] and unit is not recorded, "Recheck local address")
        require(
            (reading == "wrapper") == (recorded in audit.ancestors(unit, tree.parents)),
            "Check whether the recorded provision contains the local one",
        )
    path = []
    for node in [unit, *audit.ancestors(unit, tree.parents)]:
        if node.tag == check.BLOCK:
            break
        if node.tag in check.LEVELS:
            path.append(audit.number(node))
    path.reverse()
    if unit.tag == LEG + "ListItem":
        path.append(label)
    return {"id": unit.get("id"), "path": path, "equal_words": audit.words(unit) == audit.words(recorded)}


def material(data, pdf=False):
    selected = selection(data)
    table = decisions(selected)
    acts = {act for act, _ in selected}
    docs = files(acts)
    annual = audit.load_json(HERE.parents[1] / "results.json")
    flags = {(r["key"], r["index"]) for r in annual["flags"]}
    first = audit.load_json(HERE.parent / "results.json")
    previous = {(r["act"] + "/enacted", r["index"]) for r in first["rows"]}
    identities = {(act + "/enacted", i) for act, i in selected}
    require(len(previous) == 140 and not identities.intersection(previous | flags), "Review overlap")
    results = []
    for key, _, _, root in audit.collection():
        act = key.removesuffix("/enacted")
        if act not in acts:
            continue
        tree = Addresses(root)
        if act == "ukpga/2025/26":
            receiver(docs, tree)
        original = audit.observations(root)
        positions = {e: i for i, e in enumerate(root.iter(LEG + "Text"), 1)}
        pdfname = pdf_url(act)
        raw = docs[pdfname]
        require(raw.startswith(b"%PDF-"), "Not a PDF")
        items = []
        for index in sorted(i for k, i in selected if k == act):
            decision = table[act, index]
            obs = original[index - 1]
            mark = tree.marks[index - 1]
            parents = list(audit.ancestors(mark, tree.parents))
            host = next(
                n.get("id") for n in parents if n.get("id", "").startswith(("section-", "schedule-"))
            )
            text = next(n for n in parents if n.tag == LEG + "Text")
            require(
                obs["index"] == index
                and obs["ref"] == mark.get("Ref")
                and obs["label"] == audit.words(mark),
                "Occurrence moved",
            )
            items.append(
                {
                    "act": act,
                    "index": index,
                    "group": selected[act, index],
                    "reading": decision["reading"],
                    "read_address": read_address(tree, mark, (act, index), decision["reading"]),
                    "pinpoint": decision["pinpoint"],
                    "pages": decision["pages"],
                    "source": obs["source"]["address"],
                    "host": host,
                    "target": obs["target"]["address"],
                    "ref": obs["ref"],
                    "label": obs["label"],
                    "pdf": pdfname + "#page=" + str(decision["pages"][0]),
                    "text": audit.words(text),
                    "line": positions[text],
                    "links": {},
                }
            )
        if pdf:
            check_pdf(raw, items)
        for day in DATES:
            url = survey.SITE + act + "/" + day
            page = PrintedLinks(docs[url], url)
            for item in items:
                item["links"][day] = view(page, original[item["index"] - 1], item["host"], day)
        results.extend(items)
    require({(r["act"], r["index"]) for r in results} == set(selected), "Missing annual observation")
    tables = {}
    for group in sorted(set(selected.values())):
        rows = [r for r in results if r["group"] == group]
        tables[group] = {
            "marks": len(rows),
            "readings": dict(Counter(r["reading"] for r in rows)),
            "appearances": {day: dict(Counter(r["links"][day]["status"] for r in rows)) for day in DATES},
        }
    return {"tables": tables, "annual_overlap": 0, "earlier_overlap": 0, "rows": results}


def verify(record=False, pdf=False):
    study = material(check.verify(), pdf)
    path = HERE / "comparisons.json"
    if record:
        require(pdf, "Check printed pages before recording the comparisons")
        path.write_text(json.dumps(study, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    require(audit.load_json(path) == study, "Different print or HTML record")
    return study


if __name__ == "__main__":
    args = ArgumentParser(description=__doc__)
    args.add_argument("--record", action="store_true")
    args.add_argument("--pdf", action="store_true")
    opts = args.parse_args()
    print(json.dumps(verify(opts.record, opts.pdf)["tables"], indent=2))
