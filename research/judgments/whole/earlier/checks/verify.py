"""Check the 20 December comparisons, with optional private copies and reader return."""
from argparse import ArgumentParser
from collections import Counter
from datetime import datetime
import gzip
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from collate import (DIRECTIONS, HERE, LINES, QUOTATIONS, collate, fingerprint, load, quotations,
                     require, unique)
from witnesses import PAIRS, overlaps
import vat

WHOLE = HERE.parent.parent
ROOT = WHOLE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import earlier_reader
import earlier_return

DATE = "2026-12-20"
FIRST = "bbf2ace5a5a0b6a8c776651b2e95e0bc5897e8319d94367a2c4c5fe0a7c836dd"
PREVIOUS = "572ae3fd7d96d50699667f6c54303d8683ae827bc3700f4dfdaf329d6735b219"
# The receipts describe observations. Preserve them even when text can be found elsewhere.
SOURCES = "cb361e86ea7cd850dd4270552e8419478feb9b9e15c024829e69f7965d8899c1"
COMPARISONS = "a82cff14c0bec2f50d4cf37ebf999a6aaae6e2ca01ea95e7082ca33ec2ddba64"
STATUTES = "92b13779ab9ca16287fcb233dae2832d1d5abc834510d62208a2763c3212fb0d"
RECEIPT = "e12e62dcef0a9dfd275309e65f88480d6f156e14eadd0b030cda6fe094f5f2bf"
ASSIGNED = {"oak-4": ("2024-2", "prior"), "ash-12": ("2026-33", "none known")}
COVERAGE = {
    "indexed": {"ash-1"}, "order": {"oak-8"}, "opening": {"ash-4", "ash-13"},
    "locator": {"ash-5", "elm-16", "oak-14"}, "collated": set(DIRECTIONS),
}


def frozen(path, digest):
    require(sha256(path.read_bytes()).hexdigest() == digest, "Changed evidence " + path.name)
    return load(path)


def paragraphs(spec):
    numbers = []
    for span in spec.split(","):
        ends = span.split("–")
        require(len(ends) < 3 and all(re.fullmatch("[1-9][0-9]*", x) for x in ends)
                and int(ends[0]) <= int(ends[-1]), "Check range " + span)
        numbers.extend(range(int(ends[0]), int(ends[-1]) + 1))
    require(numbers == sorted(set(numbers)), "Repeated or unordered paragraphs")
    return [str(n) for n in numbers]


def check_receipts(sources, previous):
    for key, s in sources.items():
        kind = s["kind"]
        require(s["bytes"] > 0 and re.fullmatch("[0-9a-f]{64}", s["sha256"]), key + " digest")
        if kind == "indexed":
            require(s["date"] == DATE and s["retrieval"] in ("web", "Exa") and s["detail"]
                    and "http" not in s and "url" not in s
                    and sources[s["publisher_copy"]]["kind"] == "failed", key + " indexed only")
            continue
        url = urlsplit(s["url"])
        seen = datetime.fromisoformat(s["observed"])
        require(url.scheme == "https" and url.hostname and seen.tzinfo
                and seen.date().isoformat() == DATE, key + " access")
        if kind == "failed":
            require(s["http"] in (403, 404), key + " failed request")
            continue
        require(s["http"] == 200 and kind in {"court", "index", "transcription", "guidance",
                                              "locator", "preview", "commentary", "legislation",
                                              "draft"}, key + " type")
        if kind == "index":
            require(s["catalogue"].startswith("https://archive.org/metadata/")
                    and re.fullmatch("[0-9a-f]{40}", s["catalogue_sha1"])
                    and all(int(p) + 6 == i <= s["pages"] for p, i in s["printed_to_sheet"].items()),
                    key + " annual index sheets")
        if key in previous:
            old = previous[key]
            require(old["url"] == s["url"] and old["kind"] == kind
                    and s["same_bytes_as_15_december"] == (s["sha256"] == old["sha256"]),
                    key + " relationship to 15 December")
            if kind == "court":
                require(s["same_bytes_as_15_december"], key + " court edition")
                for p, page in s.get("starts", {}).items():
                    require(old["starts"].get(p, page) == page, key + " earlier page")
        starts = s.get("starts", {})
        require(all(0 < page <= s["pages"] for page in starts.values())
                and list(starts.values()) == sorted(starts.values()), key + " page order")


def check_later(originals, selected, sources):
    papers = {r["citation"]: r for year in (2024, 2025, 2026)
              for r in load(WHOLE / f"paper{year}/manifest.json")}
    finder = {r["citation"]: r for r in load(WHOLE / "finder/results.json")["records"]}
    for key in selected:
        r = originals[key]
        src, paper, edition = sources[r["key"]], papers[r["citation"]], finder[r["citation"]]
        require(src["kind"] == "court" and src["sha256"] == paper["sha256"]
                and r["pdf"] == src["url"] == paper["url"] == edition["pdf"], key + " edition")
        require(r["pdf_pages"].items() <= src["starts"].items()
                and all(edition["paragraphs"][p]["page"] == n for p, n in src["starts"].items()),
                key + " later address")


def check_questions(d, previous, sources):
    require(set(d["assignment"]) == d["readings"].keys() == ASSIGNED.keys()
            and len(d["assignment"]) == 2, "Assignment")
    # Repeat the issued checker’s formula from the digest, without needing a private return.
    kit = earlier_reader.kit()
    material = [sha256(kit[name]).hexdigest() for name in earlier_return.MATERIAL]
    message = json.dumps([material, sorted(d["assignment"]), d["return_sha256"]]).encode("ascii")
    require(sha256(message).hexdigest() == d["receipt"] == RECEIPT, "Question pack or receipt")
    require(re.fullmatch("[a-f0-9]{64}", d["archive_sha256"]), "Question archive")
    rows = []
    for key, (later, exposure) in ASSIGNED.items():
        old, note = previous[key], d["readings"][key]
        new = note["fresh"]
        require(set(new) == {"finding", "exposure", "limits", "reason"} and all(new.values())
                and new["finding"] == "applied" and new["exposure"] == exposure,
                key + " saved reader finding or exposure")
        roles = set()
        linked = set()
        for name, spec, role, explanation in note["steps"]:
            require(sources[name]["kind"] == "court" and role and explanation
                    and set(paragraphs(spec)) <= sources[name]["starts"].keys(),
                    key + " uncited reasoning step")
            roles.add(role)
            linked.add(name)
        require({"choice", "proposition", "application", "order", "later"} <= roles
                and linked == {key, later} | ({"2017-35"} if key == "oak-4" else set())
                and note["assessment"], key + " incomplete decision path")
        labels = (["aside", "contested", "applied"] if key == "oak-4" else ["applied", "applied", "no"])
        require([item[1] for item in note["distinctions"]] == labels
                and all(question and reason for question, _, reason in note["distinctions"]),
                key + " keep the questions separate")
        rows.append(dict(id=key, question=old["question"], first=old["first"]["finding"],
                         follow_up=old["review"]["finding"], later_account=old["later"]["attributed"],
                         **note))
    return rows


def check_return(path, decision, rows):
    if path.resolve().is_relative_to(ROOT):
        raise ValueError("Keep private returns outside the publication tree")
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == decision["return_sha256"], "Changed private return")
    answers = earlier_reader.compare(raw, decision["assignment"], decision["receipt"])
    expected = [(r["id"], r["first"], r["follow_up"], r["fresh"]["finding"],
                 r["fresh"]["exposure"], r["later_account"]) for r in rows]
    require(sorted(answers) == sorted(expected), "Saved return differs from comparison")


def check_edits(left, right, changes):
    for side in (left, right):
        require(side["tokens"] > 0 and re.fullmatch("[a-f0-9]{64}", side["sha256"]), "Fingerprint")
    require(bool(changes) == (left["sha256"] != right["sha256"]), "Changed quotation")
    a = b = 0
    for op, i, j, s, t in changes:
        require(op in {"insert", "delete", "replace"} and a <= i <= j <= left["tokens"]
                and b <= s <= t <= right["tokens"] and i-a == s-b and (i < j or s < t)
                and (op == "insert") == (i == j) and (op == "delete") == (s == t),
                "Invalid edit offsets")
        a, b = j, t
    require(left["tokens"] - a == right["tokens"] - b, "Unaccounted tail")


def check_edition(root, key):
    url = "http://www.legislation.gov.uk/" + key
    day = key.rsplit("/", 1)[1]
    require(root.findtext(".//{http://purl.org/dc/elements/1.1/}identifier") == url
            and root.attrib["RestrictStartDate"] <= day < root.attrib["RestrictEndDate"],
            "Wrong dated edition " + key)


def check_statutes():
    directory = HERE / "statutes"
    manifest = frozen(directory / "manifest.json", STATUTES)
    dates = ("1993-03-24", "1999-07-15", "2000-05-23", "2024-02-23", "2026-02-25")
    # Compare the grounds for applying with the two powers and one example
    # of an order. The date attributed to Priory Garage is a search lead only.
    passages = {"8-1": "twelve years", "8-2": "a shorter period", "9-1": "six years",
                "238-2": "at an undervalue", "239-2": "given a preference",
                "238-3": "not entered into that transaction", "239-3": "not given that preference",
                "241-1-a": "to be vested in the company"}
    texts = {}
    receipts = {}
    for key, row in manifest.items():
        raw = gzip.decompress((directory / row["file"]).read_bytes())
        require(sha256(raw).hexdigest() == row["sha256"] and len(raw) == row["bytes"]
                and row["url"] == "https://www.legislation.gov.uk/" + key + "/data.xml"
                and row["http"] == 200, "Legislation receipt " + key)
        root = ET.fromstring(raw)
        check_edition(root, key)
        start, end = root.attrib["RestrictStartDate"], root.attrib["RestrictEndDate"]
        # A direct request for s 238 on the issue date failed. Check both
        # the date on the available copy and the event we are using it for.
        when = "1999-07-15" if key == "ukpga/1986/45/section/238/1999-09-01" else key.split("/")[-1]
        require(start <= when < end, "Missing event coverage " + key)
        receipts[key] = dict(**row, start=start, end=end, compared_at=when)
        for number, phrase in passages.items():
            section = number.split("-")[0]
            statute = "ukpga/1980/58/" if section in ("8", "9") else "ukpga/1986/45/"
            if not key.startswith(statute + "section/" + section + "/"):
                continue
            nodes = root.findall(f'.//*[@id="section-{number}"]')
            require(len(nodes) == 1, "Section number " + number)
            text = " ".join(" ".join(nodes[0].itertext()).split())
            require(phrase in text and (section not in ("238", "239") or
                    ("may apply to the court" if number.endswith("-2") else "make such order as it thinks fit")
                    in text), "Application and power " + number)
            texts.setdefault(number, {})[when] = fingerprint(text)
    for number in passages:
        expected = dates[:3] if number.split("-")[0] in ("8", "9") else dates
        require(set(texts[number]) == set(expected)
                and all(texts[number][day] == texts[number][dates[0]] for day in expected),
                "Comparison of selected passages " + number)
    return dict(question="oak-14", receipts=receipts, passages=texts)


def check_comparisons(data, sources, searches, primary):
    table = data["passages"]
    require(set(table) == {"ash-1", *DIRECTIONS} and set(table["ash-1"]) == set(paragraphs("1–16")),
            "Coverage of the two indexed renderings")
    require({p for p, (a, b) in table["ash-1"].items() if a != b} == {"4", "9", "10"},
            "Preserve the gaps in Mooyer")
    for key in DIRECTIONS:
        if key == "oak-15":
            wanted = {p: ["index-batch"] for p in (*paragraphs("1–21"), "order")}
        else:
            wanted = {}
            for witness, refs in LINES[key].items():
                for block in refs:
                    wanted.setdefault(str(block), []).append(witness)
        require(wanted == {n: r["witnesses"] for n, r in table[key].items()}, key + " witnesses")
        require(sources[key]["kind"] == "transcription" and all(
            sources[w]["kind"] == "indexed" and w in searches[key]["evidence"]
            and sources[w]["publisher_copy"] in searches[key]["evidence"]
            for witnesses in wanted.values() for w in witnesses), key + " source of comparison")
    require(len(data["quotations"]) == len(QUOTATIONS), "Quotation count")
    for item, (name, first, last, _, key, n) in zip(data["quotations"], QUOTATIONS, strict=True):
        block = table[key][str(n)]
        require((item["later"], item["sheets"], item["earlier"], item["block"]) ==
                (name, [first, last], key, n) and last <= sources[name]["pages"]
                and sources[name]["kind"] == "court", "Wrong quotation")
        check_edits(block, item, item["changes"])
    require(len(data["later_passages"]) == len(PAIRS), "Later passage count")
    for row, (case, left, right, _, _) in zip(data["later_passages"], PAIRS, strict=True):
        require(row["question"] == case, "Wrong earlier case")
        for side, (key, n) in (("left", left), ("right", right)):
            item = row[side]
            require((item["source"], item["paragraph"]) == (key, n)
                    and (key in searches[case]["evidence"] or key == primary[case]["key"]),
                    "Different later passage")
            if key != "pri-hk-alt":
                require(sources[key]["kind"] == "court" and {str(n), str(n+1)}
                        <= sources[key]["starts"].keys(), "Missing quotation boundary")
            else:
                require(sources[key]["kind"] == "transcription", "Hong Kong transcript")
        check_edits(row["left"], row["right"], row["changes"])


def build(searches, decision, sources, comparisons):
    first = frozen(HERE.parent / "results.json", FIRST)
    review = frozen(HERE.parent / "review/results.json", PREVIOUS)
    originals = {r["prompt"]["id"]: r for r in first["records"]}
    previous = {r["id"]: r for r in review["records"]}
    gaps = {key for key, row in previous.items() if "outstanding" in row}
    require(searches.keys() == gaps | set(DIRECTIONS)
            and not gaps & set(DIRECTIONS) and len(gaps) == 7, "Preserve the seven gaps")
    check_receipts(sources, review["sources"])
    selected = searches.keys() | ASSIGNED.keys()
    check_later(originals, selected, sources)
    fresh = check_questions(decision, previous, sources)
    used = {*ASSIGNED, "2017-35", *(originals[key]["key"] for key in selected)}
    checks = []
    for key, entry in searches.items():
        old = previous[key]
        require(set(entry) == {"status", "target", "evidence", "checked", "reading", "later", "next"}
                and all(entry.values()) and key in COVERAGE.get(entry["status"], ()), key + " evidence class")
        evidence = entry["evidence"]
        require(len(set(evidence)) == len(evidence) and not used.intersection(evidence)
                and set(evidence) <= sources.keys(), key + " evidence links")
        used.update(evidence)
        checks.append(dict(id=key, question=old["question"], **entry,
                           later_key=old["later"]["key"], earlier_finding=(
                               "unseen" if key in gaps else old["review"]["finding"])))
    require(used == sources.keys(), "Unlinked receipt")
    check_comparisons(comparisons, sources, searches, originals)
    summary = dict(first_unseen=review["summary"]["first_unseen"],
                   previously_recovered=review["summary"]["reasons_recovered"],
                   additional_complete_reasons=0, still_unverified=len(gaps),
                   evidence=Counter(r["status"] for r in checks), fresh_readings=len(fresh),
                   later_passages=len(comparisons["later_passages"]))
    require(summary["previously_recovered"] + len(gaps) == summary["first_unseen"], "Recovery count")
    return dict(date=DATE, first_sha256=FIRST, follow_up_sha256=PREVIOUS,
                summary=summary, checks=checks, reader={**decision, "readings": fresh},
                fields="See checks/README.md. Earlier findings are the 15 December position. "
                       "Each later account is separate. Physical sheets start at one. Indexed "
                       "renderings are extracts. Only the private replay checks the submitted labels.",
                comparisons=comparisons, sources=sources, statutes=check_statutes(), vat=vat.study())


def check_pages(directory, sources, read, comparisons):
    import pypdf
    for name, src in sources.items():
        if "pages" not in src:
            continue
        with pypdf.PdfReader(directory / name) as pdf:
            require(len(pdf.pages) == src["pages"], name + " page count")
            pages = {i: pdf.pages[i-1].extract_text() for i in set(src.get("starts", {}).values())}
        for p, page in src.get("starts", {}).items():
            marker = r"\[" + p + r"\]" if name == "ash-12" else p + r"\.\s"
            require(re.search(r"^\s*" + marker, pages[page], re.M), f"{name} [{p}] on sheet {page}")
    require(quotations(directory, read) == comparisons["quotations"], "Check quotation comparison")
    require(overlaps(directory, sources) == comparisons["later_passages"], "Check later passages")


def check_copies(directory, sources, comparisons, pages=False):
    for key, s in sources.items():
        body = (directory / key).read_bytes()
        require(len(body) == s["bytes"] and sha256(body).hexdigest() == s["sha256"], key + " copy")
        if "catalogue_sha1" in s:
            require(sha1(body).hexdigest() == s["catalogue_sha1"], key + " catalogue")
    def read(name):
        return (directory / name).read_text(encoding="utf-8")
    require(collate(read) == comparisons["passages"], "Different transcript passages")
    if pages:
        check_pages(directory, sources, read, comparisons)


def inputs():
    return (load(HERE / "searches.json"), load(HERE / "decisions.json"),
            frozen(HERE / "sources.json", SOURCES), frozen(HERE / "comparisons.json", COMPARISONS))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--copies", type=Path, help="Raw files named by receipt key, without suffix")
    parser.add_argument("--pages", action="store_true", help="Also extract PDF text with pypdf")
    parser.add_argument("--reading", type=Path, help="Check the saved private return outside the project")
    parser.add_argument("--pack", type=Path, help="Check the issued question archive")
    args = parser.parse_args()
    if args.pages and not args.copies:
        parser.error("--pages requires --copies")
    result = build(*inputs())
    reader = result["reader"]
    if args.pack:
        require(sha256(args.pack.read_bytes()).hexdigest() == reader["archive_sha256"], "Issued archive")
    if args.reading:
        check_return(args.reading, reader, reader["readings"])
    if args.copies:
        check_copies(args.copies, result["sources"], result["comparisons"], args.pages)
        vat.originals(args.copies, args.pages)
    target = HERE / "results.json"
    if args.write:
        target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        require(result == load(target), "Stale comparison")
    print(result["summary"])


if __name__ == "__main__":
    main()
