"""Rebuild proposed dispositions from the two readings and a case-by-case reconciliation."""

from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from datetime import datetime
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
ASSENT = HERE.parent
COURT = ASSENT.parent
sys.path[:0] = [str(ASSENT / name) for name in ("attribution", "headings")]
try:
    import attribute
    import bylines
    from bylines import require
    from read_html import extract
finally:
    del sys.path[:2]

FROZEN = {
    COURT / "readings.json": "944362053930f5179de49d67ea0646a7cf7ef0004116d3b79e3424467e0ec297",
    ASSENT / "protocol.md": "50e5d07102afbca07685af91c2a4c6084da7d6522f297d05e546162b635014fb",
    ASSENT / "headings/register.json": "f161f8a7c11d91f26cca3ce7eaa099352da477d9f0e6639b0abe806f9aa11314",
    ASSENT / "headings/markers.json.xz": "d0fd20dd444cc7e1801b7fbf28beb720e174b46423e57f848937afb23f202ba4",
    ASSENT / "sources.json": "1610d15dce8f609064a5e96c109fbdcc23eb9be1e6a75d6e973c6222432c7c66",
    ASSENT / "blue.json": "7eeff1bad10a6ef324717076480e3e4f28a3425da2f6e77344e23c7f86539a4a",
    ASSENT / "green.json": "7fc7c7903a0b1500745b82d48c56b944b3865fc8e903a54555300266a1305612",
    HERE / "protocol.md": "1a63431c2f272fe4a2673fe3675b383fa6c5848e5d2f10d1391d949fb16fdfee",
    HERE / "readings.json": "257a94764568dda6e24def78610e5ce43b16affa1a838b4ac5786bd2bc3efcd1",
    HERE / "checklist.md": "89194f146abbcb7be6b9951f38bc29abeebf43d331d40e6f341092ae9287864a",
    HERE / "summaries.json": "efa28b0a6cbb0cd5d19697e5b51387528a232038b145c19752482c012d34400e",
    HERE / "receipts.json": "524a97b3c9157f7ac21cb6342a2a6cfcd993ad1d25ee7918f23dfa90a0117c46",
    HERE / "authorities.json": "d3e9fed5ea479fe688f1ff3f8d7311bd58ccbcefea56587c686240b02aedca93",
    HERE / "remaining.md": "1f3537ce7fe8b384e5291dbb14f9497b2cc800f36690403b520a99d698c2180c",
    HERE / "remaining.json": "589b5c96d3c32fb35db157d6481b197f1facfdea1e9554d2a6dc111612455f1a",
    HERE / "bank.json": "77b0633846ee6639af84a2a4be47ab38b9d671ff0b924288be5cc73c308e34fd",
}
RULES = ("all", "express", "authors", "first")
DIRECTIONS = {"allow", "dismiss", "part"}
JOINED = {"conclusion", "general"}
LABELS = {"blue", "green"}


def read(file):
    return json.loads(file.read_bytes())


def materials(originals=None):
    for file, expected in FROZEN.items():
        require(sha256(file.read_bytes()).hexdigest() == expected, f"Changed input {file.name}")
    pages = bylines.sources(read(COURT / "readings.json")["pages"])
    markers = json.loads(lzma.decompress((ASSENT / "headings/markers.json.xz").read_bytes()))
    register, locations = bylines.rebuild(pages, markers)
    require(register == read(ASSENT / "headings/register.json"), "Changed register")
    multi = {c: r for c, r in register.items() if len(r["bylines"]) > 1}
    cases = {row["citation"]: row["source"] for row in read(ASSENT / "sources.json")}
    require(cases == {c: r["url"] for c, r in multi.items()} and len(multi) == 22, "Selected cases")
    expected = {}
    for c in cases:
        require(len({p["sha256"] for p in pages[c].values()}) == 1, "Text differs across editions")
        for u in multi[c]["editions"]:
            expected[u] = markers[u]
    if originals is not None:
        require(extract({c: pages[c] for c in cases}, originals) == expected, "Changed Court HTML")
    readers = {k: read(ASSENT / (k + ".json")) for k in sorted(LABELS)}
    attribute.orders(multi, list(readers.values()))
    readings = {k: {(a["citation"], a["order"]): a for a in rows} for k, rows in readers.items()}
    return multi, locations, readings


def check_pins(pins, register, locations, by=None):
    """Require a real numbered paragraph in every edition and, optionally, the stated voice."""
    require(pins and all(type(n) is int for n in pins) and sorted(set(pins)) == pins, "Pin list")
    for n in pins:
        owners = [i for i, row in enumerate(register["bylines"], 1)
                  if row["first"] <= n <= row["last"] and n not in row["gaps"]]
        require(len(owners) == 1 and (by is None or owners == [by]), f"Wrong author for paragraph {n}")
        for url in register["editions"]:
            headings = register["variants"].get(url, register)["bylines"]
            bounds = headings[owners[0] - 1]
            require(bounds["first_block"] <= locations[url].get(n, 0) <= bounds["last_block"],
                    f"Wrong location for paragraph {n}")


def count(panel, views, answers, rule="all"):
    """An express direction is a property of a byline. Headings add named joiners."""
    require(rule in RULES, "Unknown method")
    require(panel and len(set(panel)) == len(panel), "Malformed panel")
    positions = {}
    for i, (op, answer) in enumerate(zip(views, answers, strict=True)):
        if (rule == "first" and i) or (rule == "express" and op["mode"] != "express"):
            continue
        if answer == "open":
            continue
        for name in op["authors"] + ([] if rule == "authors" else op["agree"]):
            require(name in panel, "Unknown panel member")
            require(positions.setdefault(name, answer) == answer, "Incompatible answers for the same judge")
    return dict(Counter(positions.get(name, "open") for name in panel))


def winner(tally):
    return next((d for d, n in tally.items() if d in DIRECTIONS and n * 2 > sum(tally.values())), "open")


def byline_reads(row, register, locations, readers):
    key, views, heads = row["citation"], row["views"], register["bylines"]
    require(len(views) == len(heads), "Byline count")
    require(set(readers) == LABELS, "Both earlier readings required")
    classes, checked = [], []
    for order, (v, h) in enumerate(zip(views, heads, strict=True), 1):
        require(v["authors"] == h["authors"] and not h["qualified"] and not h["court"], "Writer mismatch")
        require(len(v["votes"]) == len(row["files"]) and set(v["votes"]) <= DIRECTIONS,
                "Directions missing or unknown")
        require(v["mode"] in JOINED | {"express"} and v["note"].strip(), "Missing basis")
        check_pins(v["pins"], register, locations, order)
        for link in v.get("links", []):
            require(type(link["order"]) is int and 1 <= link["order"] <= len(heads)
                    and link["order"] != order and link["reason"].strip(), "Unclear cross-reference")
            require(set(link["via"]) <= set(v["pins"]), "Cross-reference anchor")
            check_pins(link["via"], register, locations, order)
            check_pins(link["there"], register, locations, link["order"])
        if v["mode"] in JOINED:
            require(any(views[l["order"]-1]["votes"] == v["votes"]
                        and views[l["order"]-1]["mode"] == "express" for l in v.get("links", [])),
                    "No express proposal behind the joinder")
        direction = v["votes"][0] if len(set(v["votes"])) == 1 else "mixed"
        classes.append(direction)
        selections = {}
        for label, answers in readers.items():
            answer = answers[key, order]
            require(answer["result"] == direction and answer["authors"] == v["authors"]
                    and answer["basis"] == ("joined" if v["mode"] in JOINED else "express"),
                    "Coarse reading differs")
            for k in ("pins", "support"):
                check_pins(answer[k], register, locations)
            require(set(answer["pins"]) & set(v["pins"]), "Revisit evidence for this result")
            selections[label] = {k: answer[k] for k in ("pins", "support")}
        checked.append(dict(order=order, **v, agree=h["agree"], readers=selections))
    for op, group in zip(checked, attribute.classify(register, classes), strict=True):
        op["earlier_group"] = group
    return checked


def issue_votes(questions, register, locations, views):
    results = []
    for issue in questions:
        positions = issue["positions"]
        require(len(positions) == len(views) and issue["question"].strip(), "Incomplete question")
        for i, v in enumerate(positions, 1):
            check_pins(v["pins"], register, locations, i)
            require(v["answer"].strip() and v["answer"] != "open" and
                    set(v["pins"]) <= set(views[i-1]["pins"]), "Issue evidence")
        tally = count(register["panel"], views, [v["answer"] for v in positions])
        results.append(dict(**issue, counts=tally))
    return results


def case_files(files, register, locations, views):
    out = []
    for n, (file, url) in enumerate(zip(files, register["editions"], strict=True)):
        slug = url.split("/")[-1]
        require(slug.upper().replace("-", "/") == file["id"], "Case ID order")
        check_pins(file["pins"], register, locations)
        require(file["name"].strip() and file["appellant"].strip(), "Missing case name")
        answers = [r["votes"][n] for r in views]
        tallies = {rule: count(register["panel"], views, answers, rule) for rule in RULES}
        result = winner(tallies["all"])
        require(result != "open" and "open" not in tallies["all"], "Check support")
        out.append(dict(**file, url=url, listing=url.replace("/judgments/", "/"), result=result,
                        counts=tallies["all"], tests={k: tallies[k] for k in RULES[1:]}))
    return out


def challenge(cases, records, *, remainder=False):
    """Compare the editorial transcription of 'Judgment' in selected press summaries."""
    selected = {c["citation"] for c in cases if len(c["files"]) > 1 or c["overlap"]
                or any(v["mode"] in JOINED for v in c["views"])}
    selected.update(("[2026] UKSC 24", "[2024] UKSC 19"))
    if remainder:
        selected = {c["citation"] for c in cases} - selected
    summaries = {r["citation"]: r for r in records}
    require(set(summaries) == selected and len(records) == len(selected), "Summary coverage")
    split, conflicts = Counter(), []
    for c in cases:
        if c["citation"] not in selected:
            continue
        record = summaries[c["citation"]]
        require(record["url"] == c["url"].replace("/judgments/", "/press-summary/"), "Press summary URL")
        files = {f["id"]: f for f in c["files"]}
        for answer in record["observations"]:
            style = answer["evidence"]
            require(style in ("named judges", "unanimous", "numerical majority", "conflicting names"),
                    "Summary evidence type")
            require(answer["ids"], "Empty observation")
            for file_id in answer["ids"]:
                require(file_id in files, "Unmatched case in summary")
                file = files.pop(file_id)
                require(file["result"] == answer["direction"], "Recheck summary result")
                if style == "conflicting names":
                    require(answer["support"] is None, "Do not infer a division from conflicting names")
                    conflicts.append(file_id)
                    continue
                unanimous = len(file["counts"]) == 1
                require(type(answer["support"]) is int and file["counts"][file["result"]] == answer["support"]
                        and (style == "named judges" or (style == "unanimous") == unanimous),
                        "Recheck summary result")
            split[style] += 1
        require(not files and record["note"].strip(), "Summary missing a case")
    require(conflicts == (["UKSC/2023/0101"] if remainder else []), "Recheck disputed division")
    total = sum(len(c["files"]) for c in cases if c["citation"] in selected)
    return dict(judgments=len(selected), case_ids=total, statements=sum(split.values()), evidence=dict(split),
                matching_divisions=total - len(conflicts), unresolved=conflicts)


def tallies(files, rule):
    votes = [f["counts"] if rule == "all" else f["tests"][rule] for f in files]
    return dict(results=dict(Counter(map(winner, votes))),
                unanimous=sum(len(v) == 1 and "open" not in v for v in votes),
                unassigned=sum(v.get("open", 0) for v in votes),
                changed_majority=sum(winner(v) not in (f["result"], "open")
                                     for v, f in zip(votes, files, strict=True)))


def overview(cases):
    files = [f for c in cases for f in c["files"]]
    opinions = [v for c in cases for v in c["views"]]
    all_pins = []
    cross_refs = Counter()
    divisions = Counter()
    for file in files:
        votes = file["counts"][file["result"]]
        divisions[f"{votes}-{sum(file['counts'].values()) - votes}"] += 1
    for case in cases:
        pins = {n for f in case["files"] for n in f["pins"]}
        for v in case["views"]:
            pins.update(v["pins"])
            for link in v.get("links", []):
                pins.update(link["there"])
            for label, entry in v["readers"].items():
                pins.update(entry["pins"])
                pins.update(entry["support"])
                cross_refs[label] += any(not v["first"] <= p <= v["last"] for p in entry["pins"])
        all_pins.append((len(pins), len(case["files"])))
    return dict(
        judgments=len(cases), case_ids=len(files), opinions=len(opinions),
        panel_places=sum(len(c["panel"]) for c in cases),
        memberships=sum(len(v["authors"]) + len(v["agree"]) for v in opinions),
        panel_places_by_id=sum(len(c["panel"]) * len(c["files"]) for c in cases),
        proposals=sum(len(v["votes"]) for v in opinions),
        overlap_judgments=sum(bool(c["overlap"]) for c in cases),
        overlap_judges=sum(len(c["overlap"]) for c in cases),
        case_groups_with_different_votes=sum(any(len(set(v["votes"])) > 1 for v in c["views"]) for c in cases),
        voting_direction=dict(Counter(v["mode"] for v in opinions)),
        earlier_groups=dict(Counter(v["earlier_group"] for v in opinions)),
        unanimous_all_files=sum(all(len(f["counts"]) == 1 for f in c["files"]) for c in cases),
        members_beyond_first=sum(f["counts"][f["result"]] > f["tests"]["first"].get(f["result"], 0)
                                 for f in files),
        panel_divisions=dict(divisions),
        readings=dict(
            same_result_and_basis=len(opinions),
            same_pins=sum(v["readers"]["blue"]["pins"] == v["readers"]["green"]["pins"] for v in opinions),
            overlapping_pins=sum(bool(set(v["readers"]["blue"]["pins"]) & set(v["readers"]["green"]["pins"])
                                      & set(v["pins"])) for v in opinions),
            same_support=sum(v["readers"]["blue"]["support"] == v["readers"]["green"]["support"]
                             for v in opinions),
            same_both_lists=sum(v["readers"]["blue"] == v["readers"]["green"] for v in opinions),
            pins_in_other_opinions=dict(cross_refs),
        ),
        issues=sum(len(c["issues"]) for c in cases),
        judgments_with_issues=sum(bool(c["issues"]) for c in cases),
        distinct_paragraphs=sum(n for n, _ in all_pins),
        paragraphs_across_editions=sum(n * e for n, e in all_pins),
        methods={k: tallies(files, k) for k in RULES},
    )


def rebuild(rows, registry, locations, readers, summaries):
    require(len(rows) == len(registry) and {c["citation"] for c in rows} == set(registry), "Check case coverage")
    cases = []
    for row in rows:
        registered = registry[row["citation"]]
        views = byline_reads(row, registered, locations, readers)
        for view, header in zip(views, registered["bylines"], strict=True):
            view.update(first=header["first"], last=header["last"])
        files = case_files(row["files"], registered, locations, views)
        questions = issue_votes(row.get("issues", []), registered, locations, views)
        require(row["title"].strip() and row["compare"].strip(), "Check reconciliation")
        cases.append(dict(citation=row["citation"], title=row["title"], url=registered["url"],
                          panel=registered["panel"], overlap=registered["repeated"], files=files,
                          views=views, issues=questions, comparison=row["compare"]))
    overview_data = overview(cases)
    overview_data["press_summaries"] = challenge(cases, summaries)
    return dict(summary=overview_data, judgments=cases, press=summaries)


def normalise(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s).replace("\xad", ""))


def compare_page(primary, second, check):
    """No blanket hyphen substitution. Check both the offset and the two code points."""
    a, b = normalise(primary), normalise(second)
    require(a and sha256(a.encode()).hexdigest() == check["sha256"], "Changed primary extraction")
    require(len(a) == len(b), "Decoders disagree on page length")
    diff = [i for i, (x, y) in enumerate(zip(a, b, strict=True)) if x != y]
    require(diff == check.get("hyphens", []) and all((a[i], b[i]) == ("-", "\x02") for i in diff),
            "Unexpected decoder difference")


def read_pdf(path, receipt, record, inspect=None):
    """Additional local replay only. The default tests use no third-party packages."""
    raw = path.read_bytes()
    require(len(raw) == receipt["bytes"] and sha256(raw).hexdigest() == receipt["sha256"], "Changed PDF")
    import pypdf
    import pypdfium2

    with closing(pypdf.PdfReader(path)) as first, closing(pypdfium2.PdfDocument(path)) as second:
        require(len(first.pages) == len(second) == record["pages"], "PDF page count")
        for number, check in record["checks"].items():
            i = int(number) - 1
            with closing(second[i]) as page, closing(page.get_textpage()) as text:
                primary, other = first.pages[i].extract_text(), text.get_text_bounded()
                compare_page(primary, other, check)
                if inspect is not None:
                    for version in (primary, other):
                        inspect(int(number), normalise(version))


def bank_paragraph(page, panel):
    """Read only the three sentences under Judgment on page 2 of this particular summary."""
    section = page.partition("ReasonsfortheJudgment")[0].rpartition("Judgment")[-1]
    sentences = section.split(".")
    require(len(sentences) == 4 and not sentences[-1], "Check the three sentences")
    outcome, lead, dissent, _ = sentences
    require("byamajority" in outcome and "dismisses" in outcome and "leading" in lead
            and "agree" in lead and "dissenting" in dissent, "Check the summary language")
    names = {normalise(n): n for n in panel}
    scan = re.compile("|".join(map(re.escape, names)))
    supporters = [names[n] for n in scan.findall(lead)]
    others = [names[n] for n in scan.findall(dissent)]
    require(supporters and others, "No names found")
    return dict(lead=supporters[0], agree=supporters[1:], dissent=others, direction="dismiss")


def bank(data, cases, press, path=None):
    """Retain conflicting assignments. Only the judicial text supplies our vote count."""
    decision = next(c for c in cases if c["citation"] == data["citation"])
    summary = next(c for c in press if c["citation"] == data["citation"])
    file, = decision["files"]
    leading, separate = decision["views"]
    printed = data["as_printed"]
    supporters = [printed["lead"]] + printed["agree"]
    overlap = set(supporters) & set(printed["dissent"])
    require(overlap == {"Lord Briggs"} and set(supporters) == set(decision["panel"])
            and printed["dissent"] == separate["authors"], "Check the double assignment")
    require([n for n in supporters if n not in overlap] == leading["authors"] + leading["agree"]
            and data["press"] == summary["url"] and printed["direction"] == file["result"]
            and summary["observations"][0]["support"] is None, "Printed and judicial rosters")
    require(data["pins"] == [122, 123, 124, 145] and set(data["pins"][:2]) <= set(leading["pins"])
            and set(data["pins"][2:]) <= set(separate["pins"]), "Bank paragraph evidence")
    domestic = decision["issues"][0]["counts"]
    require(file["counts"] == {"dismiss": 4, "allow": 1} and domestic == {"Yes": 5}, "Bank positions")
    receipt = data["receipt"]
    require(receipt["file"] == "rbc-summary.pdf" and receipt["http"] == 200
            and receipt["url"].startswith("https://supremecourt.uk/uploads/uksc_2023_0101_press_summary_")
            and receipt["bytes"] > 0 and re.fullmatch("[0-9a-f]{64}", receipt["sha256"])
            and set(data["pdf"]["checks"]) == {"1", "2", "3", "4"}, "Bank PDF receipt")

    def inspect(number, text):
        if number == 2:
            require(bank_paragraph(text, decision["panel"]) == printed, "Printed roster differs")

    if path is not None:
        read_pdf(path / receipt["file"], receipt, data["pdf"], inspect)
    return dict(citation=data["citation"], html=data["press"], pdf=receipt["url"] + "#page=2",
                as_printed=printed, conflict=sorted(overlap), pins=data["pins"], judgment=file["url"],
                counts=file["counts"], domestic=domestic)


def authority(data, receipts, registry, locations, path=None):
    """The earlier judgments are outside the sample. Both share one Supreme Court case number."""
    case, pdfs = data["earlier_case"], data["pdfs"]
    axa = registry[data["linked_to"]]
    require(axa["url"].endswith("/uksc-2025-0005")
            and data["previous_listing"] == "https://supremecourt.uk/cases/uksc-2016-0228",
            "Authority case number")
    expected = {"axa-summary.pdf": data["linked_to"], "fii-2020.pdf": case["citation"],
                "fii-2020-summary.pdf": case["citation"], "fii-2021.pdf": "[2021] UKSC 31"}
    require(set(receipts) == set(pdfs) and {k: p["citation"] for k, p in pdfs.items()} == expected,
            "Separate judgments and summaries")
    require(case["citation"] == "[2020] UKSC 47" and case["issue"] == "28", "Earlier issue")
    pages = 0
    differences = []
    for name, record in pdfs.items():
        receipt = receipts[name]
        kind = "press_summary" if "summary" in name else "judgment"
        number = "2025_0005" if name.startswith("axa") else "2016_0228"
        require(receipt["file"] == name and receipt["http"] == 200 and receipt["bytes"] > 0
                and datetime.fromisoformat(receipt["observed"]).tzinfo is not None
                and re.fullmatch("[0-9a-f]{64}", receipt["sha256"])
                and receipt["url"].startswith(f"https://supremecourt.uk/uploads/uksc_{number}_{kind}_")
                and receipt["url"].endswith(".pdf"), "PDF receipt")
        for p, check in record["checks"].items():
            require(1 <= int(p) <= record["pages"] and re.fullmatch("[0-9a-f]{64}", check["sha256"]),
                    "Invalid PDF page record")
            pages += 1
            if "hyphens" in check:
                differences.append([name, int(p), check["hyphens"]])
        if path is not None:
            read_pdf(path / name, receipt, record)
    require(pages == 24 and differences == [["fii-2020.pdf", 83, [1100]], ["fii-2020.pdf", 84, [1591]],
                                            ["fii-2021.pdf", 35, [641]]], "Decoder checks")

    def anchor(name, numbers):
        require(numbers and all(str(p) in pdfs[name]["checks"] for p in numbers), "Unchecked PDF pinpoint")

    require([(p["press_page"], p["earlier"]) for p in data["scope"]] ==
            [(3, "fii-2021.pdf"), (4, "fii-2020.pdf")], "Reversed authorities")
    for point in data["scope"]:
        check_pins(point["axa"], axa, locations)
        anchor("axa-summary.pdf", [point["press_page"]])
        require(point["finding"].strip() and point["references"], "Missing comparison")
        for ref in point["references"]:
            anchor(point["earlier"], ref["pages"])
    for op in case["views"]:
        anchor("fii-2020.pdf", [op["heading_page"]])
    check = case["check"]
    anchor(check["source"], check["pages"])
    counts = {issue: count(case["panel"], case["views"], [v[issue] for v in case["views"]])
              for issue in ("proposal", "applies", "adoption")}
    require(counts == {"proposal": {"allow": check["allow"]}, "applies": {"yes": check["yes"], "no": check["no"]},
                       "adoption": {"preferred": check["preferred"], "conditional": check["conditional"]}},
            "Earlier summary comparison")
    return dict(linked_to=data["linked_to"], previous_listing=data["previous_listing"], scope=data["scope"],
                counts=counts, evidence={n: r["url"] for n, r in receipts.items()}, pages=pages,
                differences=differences)


def check_product(result, write=False):
    output = HERE / "results.json"
    rendered = (json.dumps(result, indent=2, ensure_ascii=False) + "\n").encode()
    if write:
        output.write_bytes(rendered)
    require(output.read_bytes() == rendered, "Reconstructed data differ from results.json")


def verify(originals=None, authorities=None, write=False):
    registry, locations, readers = materials(originals)
    result = rebuild(read(HERE / "readings.json"), registry, locations, readers, read(HERE / "summaries.json"))
    remaining = read(HERE / "remaining.json")
    result["summary"]["remaining_summaries"] = challenge(result["judgments"], remaining, remainder=True)
    result["remaining_press"] = remaining
    result["bank"] = bank(read(HERE / "bank.json"), result["judgments"], remaining, authorities)
    result["authority"] = authority(read(HERE / "authorities.json"), read(HERE / "receipts.json"),
                                    registry, locations, authorities)
    check_product(result, write)
    return result


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Replace only derived results.json")
    parser.add_argument("--originals", type=Path, help="Directory containing the original Court HTML")
    parser.add_argument("--authorities", type=Path, help="Directory containing the five supplementary PDFs")
    args = parser.parse_args()
    result = verify(**vars(args))
    s = result["summary"]
    print(f'{s["judgments"]} judgments, {s["opinions"]} opinions, {s["case_ids"]} case numbers, '
          f'{s["proposals"]} proposals, {s["issues"]} questions')
    first, later = s["press_summaries"], s["remaining_summaries"]
    print(f'{first["judgments"]} initial summaries and {later["judgments"]} further summaries, '
          f'{first["matching_divisions"] + later["matching_divisions"]} matching divisions, '
          f'{len(later["unresolved"])} with conflicting names')
    if args.originals:
        print(f'{s["case_ids"]} original HTML editions match')
    if args.authorities:
        a = result["authority"]
        print("Both PDF decoders reproduce the conflicting names in Royal Bank of Canada")
        print(f'{len(a["evidence"])} further original PDFs match, {a["pages"]} pages compared, '
              f'{len(a["differences"])} pages with recorded hyphen differences')


if __name__ == "__main__":
    main()
