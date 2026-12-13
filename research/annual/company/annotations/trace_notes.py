"""Compare the commentary, its anchors and the independent hand reading in directions.tsv."""
import argparse
from collections import Counter, defaultdict
import csv
import json
import re

import cap
import display
from documents import BASE, CTA, DATES, DAY, FA, HERE, ID, NEW, delivery, documents, lines, node, one, require, words

MARKS = {"P1", "P2", "P3", "P4", "P5", "P6", "P7", "Part", "Chapter", "Pblock"}
PG = "schedule-2-paragraph-"
SOURCE_KEYS = ("insert", "sch1", "s14", "s15", "lowfilm", "omission", "act", "s31", "s32", "s33", "switch")


def short(address):
    return (address.removeprefix(CTA + "/section/").removeprefix(CTA + "/")
            .replace(FA + "/schedule/2/paragraph/", "Sch2/"))


def provisions(root):
    entries = [(n.get("IdURI").removeprefix(ID), n) for n in root.iter()
               if n.tag in MARKS and n.get("IdURI")]
    require(len(entries) == len(dict(entries)), "Duplicate provision address")
    return dict(entries)


def marks(root):
    """Associate each reference with the innermost numbered provision, then collapse descendants."""
    owners, types = defaultdict(set), defaultdict(Counter)
    parents = {n: p for p in root.iter() for n in p}
    for n in root.iter():
        ref = n.get("Ref") if n.tag == "CommentaryRef" else n.get("CommentaryRef")
        if not ref:
            continue
        p = n
        while p.tag not in MARKS or not p.get("IdURI"):
            if p.tag == "Title" and parents[p].tag == "P1group":
                p = one(parents[p].findall("P1"), "Numbered provision for heading")
                break
            p = parents[p]
        owners[ref].add(p)
        types[ref][n.tag] += 1

    def ancestors(p):
        while p in parents:
            p = parents[p]
            yield p

    return {key: (sorted(short(p.get("IdURI").removeprefix(ID)) for p in items
                         if not items.intersection(ancestors(p))), dict(types[key]))
            for key, items in owners.items()}


def notes(root):
    """Sub-reference ids are scoped to one note. Some ids recur in different notes."""
    primary = one(root.iter("Primary"), "Primary text")
    owners = marks(primary)
    addresses = provisions(primary)
    found = {}
    for n in root.iter("Commentary"):
        key = n.get("id")
        require(key and key not in found and key in owners, "Duplicate or unanchored note")
        refs = list(n.iter("CitationSubRef"))
        main = one((s for s in refs if s.get("Operative") == "true"), "Operative reference")
        cites = {c.get("id"): c.get("URI") for c in n.iter("Citation")}
        require(len(cites) == len(list(n.iter("Citation"))), "Duplicate citation in one note")
        all_links, affected, associated = [], [], []
        for ref in refs:
            uri = ref.get("URI")
            require(uri.startswith(ID), "Non-identifier citation")
            locator = "-".join(uri.removeprefix(ID).split("/")[3:])
            require(locator == (ref.get("SectionRef") or ref.get("StartSectionRef")), "Locator differs")
            if ref.get("CitationRef"):
                parent = cites[ref.get("CitationRef")]
                require(uri.startswith(parent + "/"), "Sub-reference belongs to another instrument")
                if ref is not main:
                    associated.append(uri.removeprefix(ID))
                    if ref.get("UpTo"):
                        associated.append(ref.get("UpTo").removeprefix(ID))
            else:
                require(ref is not main and uri.startswith(root.get("IdURI") + "/"), "Affected side")
                affected.append(uri.removeprefix(ID))
            all_links.append((words(ref), uri, ref.get("UpTo")))
        marked, counts = owners[key]
        found[key] = dict(type=n.get("Type"), source=main.get("URI").removeprefix(ID),
                          marked=marked, markers=counts, affected=affected, associated=associated,
                          absent=[a for a in affected if a not in addresses], note=words(n),
                          checks=all_links)
    require(set(owners) == set(found), "Dangling annotation marker")
    return found


def inventory(d):
    history = {k: notes(d[k]) for k in (*DATES, "current")}
    first = {}
    for day, collection in history.items():
        for key, row in collection.items():
            first.setdefault(key, day)
            if day != "current":
                require(key in history["later"] and all(row[x] == history["later"][key][x]
                        for x in ("type", "source", "note", "checks")), "Claim changed between versions")
    require(history["prior"].keys() < history["assent"].keys() < history["later"].keys(),
            "Earlier commentary missing")
    sources = {}
    for k in SOURCE_KEYS:
        for url, n in provisions(d[k]).items():
            if not re.fullmatch(r"P[1-7]", n.tag):
                continue  # A cross-heading can surround several independently captured sections.
            require(url not in sources, "Duplicate source address: " + url)
            sources[url] = n

    with (HERE / "directions.tsv").open(encoding="utf-8", newline="") as f:
        readings = list(csv.DictReader(f, delimiter="\t"))
    viewed = {}
    for item in readings:
        key = (item["type"], item["source"])
        require(key not in viewed, "Duplicate hand reading")
        viewed[key] = item
    ledger = {}
    for collection in ("later", "current"):
        for key, row in history[collection].items():
            origin = row["source"]
            hand = viewed.pop((row["type"], origin), None)
            require(hand and hand["words_at_source"] in words(sources[origin]), "Source mismatch " + origin)
            require(row["marked"] == sorted(hand["marked_provisions"].split()), "Markers differ " + origin)
            require(all(a in sources for a in row["associated"]), "Missing associated provision " + origin)
            require(key not in ledger, "Duplicate note id across the two receiving texts")
            ledger[key] = {"collection": collection, "first_seen_in_sample": first[key],
                           **{k: v for k, v in row.items() if k != "checks"}}
    require(not viewed, "Unmatched direction")
    counts = {k: dict(Counter(r["type"] for r in rows.values())) for k, rows in history.items()}
    require(counts == {"prior": {"F": 11, "C": 1}, "assent": {"F": 33, "C": 1},
                       "later": {"F": 43, "C": 2}, "current": {"F": 2}}, "Census changed")
    return ledger, counts


def labelled(d, ledger, source, kind="F"):
    key = one((k for k, v in ledger.items() if v["source"] == source and v["type"] == kind), source)
    return node(d[ledger[key]["collection"]], key)


def affected_side(d, ledger):
    rows = [r for r in ledger.values() if r["collection"] == "later" and r["type"] == "F"]
    missing = sorted(a for r in rows for a in r["absent"])
    expected = []
    for section, start, amend, governing in (("1179DJ", 1, 4, 2), ("1179FC", 4, 9, 7)):
        url = CTA + "/section/" + section
        expected.append(url + "/3/a/b")
        # Read the named scope, not the outward links embedded in the amending instruction.
        header = words(node(d["act"], "section-27-" + str(governing)))
        require("Section " + section + " of CTA 2009" in header and
                f"subsections ({amend - 1}) to ({amend + 2})" in header, "Amendment scope")
        change = node(d["act"], f"section-27-{amend}")
        pair = change.findall("./P2para/BlockAmendment/P3")
        require([words(n.find("Pnumber")) for n in pair] == ["a", "b"], "Quoted siblings")
        note = labelled(d, ledger, f"ukpga/2025/8/section/27/{amend}")
        delivery(f"index/clause/{start}.html", "id/" + url + "/3/a/b", url + "/3/a/b", note, missing=True)
        for i, letter in enumerate(("a", "b"), 1):
            anchor = f"section-{section}-3-{letter}"
            for sample in ("assent", "later"):
                received = node(d[sample], f"section-{section}-3").findall("./P2para/P3")
                require(len(received) == 2 and received[i - 1].get("id") == anchor and
                        lines(received[i - 1]) == lines(pair[i - 1]), "Replacement words or hierarchy")
            delivery(f"index/clause/{start + i}.html", "id/" + url + "/3/" + letter, url + "#" + anchor, note)
    require(missing == expected, "Missing local identifiers changed")
    headings = {}
    for i, (section, change) in enumerate((("1179DT", 2), ("1179FL", 4)), 1):
        note = labelled(d, ledger, f"ukpga/2025/8/section/28/{change}/a")
        link = one((n.get("URI") for n in note.iter("CitationSubRef") if not n.get("CitationRef")), section)
        addr = link.removeprefix(ID)
        page = delivery(f"index/comparison/{i}.html", "id/" + addr, addr, note)
        headings[section] = sorted(k for k in page.ids if re.fullmatch("section-1179[A-Z]+", k))
        require("section-" + section in headings[section], "Heading outside returned page")
    return {"notes_by_number_of_affected_links": dict(Counter(len(r["affected"]) for r in rows)),
            "same_marked_and_cited_set": sum(r["marked"] == sorted(map(short, r["affected"])) for r in rows),
            "links": sum(len(r["affected"]) for r in rows), "missing_from_part": missing,
            "heading_page_section_ids": headings}


def c_routes(d, ledger):
    c = labelled(d, ledger, NEW + "/section/32/2", "C")
    f = labelled(d, ledger, NEW + "/section/32/2")
    for n, expected in ((c, CTA + "/section/1179CA/1"), (f, FA + "/schedule/2/paragraph/24A")):
        row = ledger[n.get("id")]
        require(row["affected"] == [expected] and row["associated"] == [NEW + "/section/32/4"],
                "Different receiving or application reference")
    text = one(c.iter("Text"), "C note text")
    plain = " ".join([text.text or ""] + [n.tail or "" for n in text])
    require("by 2009 c. 4, Sch. 2 para. 24A (as inserted by" in plain, "Unlinked parent description")
    ca = f"{CTA}/section/1179CA/{DAY}"
    delivery("index/comment/1.html", ca, ca, c)
    for k in ("march", "ca"):
        require(node(d[k], "section-1179CA-1").get("RestrictStartDate") == "2026-03-18" and
                words(node(d[k], c.get("id"))) == words(c) and
                node(d[k], "section-1179CA-1").find("./Pnumber/CommentaryRef").get("Ref") == c.get("id"),
                "Section and Part notes differ")
    original = one((n for n in d["insert"].iter("P1") if words(n.find("Pnumber")) == "1179CA"),
                   "Original section")
    require(all(lines(original) == lines(node(d[k], "section-1179CA"))
                for k in (*DATES, "march", "ca")), "Underlying section changed")
    require("any expenditure that is not UK expenditure" in words(original)
            and "exceeds 80%" in words(original), "Ordinary calculation")

    # The instruction names one Schedule, its quotation contains a second, nested instruction.
    scope = node(d["s32"], "section-32-1")
    require("Schedule 2 to FA 2024" in words(scope) and
            [x.get("URI") for x in scope.iter("Citation")] ==
            [BASE + FA + "/schedule/2", BASE + FA + "/contents"], "Act amended")
    after = one(node(d["s32"], "section-32-2").iter("Citation"), "Insertion point")
    require(after.get("URI") == BASE + FA + "/schedule/2/paragraph/24", "Paragraph to follow")
    quote = one(node(d["s32"], "section-32-2").findall("./P2para/BlockAmendment/P1group"), "Insertion")
    require(words(quote.find("P1/Pnumber")) == "24A" and len(quote.findall(".//BlockAmendment")) == 1,
            "Nested instructions")
    for k in ("current", "para"):
        amended = one((g for g in d[k].iter("P1group") if g.find("P1").get("id") == PG + "24A"), k)
        require(amended.find("P1").get("IdURI") == ID + FA + "/schedule/2/paragraph/24A" and
                lines(quote) == lines(amended), "Paragraph or heading differs")
    section = words(node(d["current"], PG + "24A-2"))
    require(all(s in section for s in ("Section 1179CA(1) of CTA 2009", "as if for Step 2",
            "before the opt-in period and that is not European expenditure",
            "in the opt-in period or any later accounting period and that is not UK expenditure")),
            "Conditional reading of Step 2")
    require("opt-in period commencing on or after 26 November 2025" in words(node(d["s32"], "section-32-4")),
            "Wrong period for effect")
    other = node(d["other"], "schedule-2")
    numbers = [words(n.find("Pnumber")) for n in other.iter("P1")]
    require("24A" not in numbers and numbers[numbers.index("24") + 1] == "25" and
            "reverse premium" in words(node(other, PG + "24")), "Competing Schedule 2")
    require(CTA + "/schedule/2/paragraph/24A" not in provisions(other), "Competing 24A address")
    require("before the appointed day" in words(node(d["s15"], "section-15-4")) and
            "1st April 2024" in words(node(d["omission"], "regulation-2")), "Date controls")
    require(d["later"].find("./Primary/Body").get("RestrictExtent") == "E+W+S+N.I." and
            node(d["current"], display.PART_ID).get("RestrictExtent") == "E+W+S+N.I." and
            "England and Wales, Scotland and Northern Ireland" in words(node(d["lowfilm"], "regulation-1-2")),
            "Territorial control")

    film = labelled(d, ledger, "uksi/2024/1009/regulation/3", "C")
    require(ledger[film.get("id")]["associated"] == ["uksi/2024/1009/regulation/1/1"] and
            "30th October 2024" in words(node(d["lowfilm"], "regulation-1-1")), "Film commencement")
    require("1179DJA(2) and (5)(b) and (c)" in words(one(d["lowfilm"].iter("SecondaryPreamble"), "Preamble"))
            and "modify the test in subsection (4)(a)" in words(node(d["later"], "section-1179DJA-5-b")),
            "Delegated power")
    enacted = one(node(d["s14"], "section-14-2").iter("P1"), "Original film rule")
    for para in (4, 5):
        given = one((x for x in enacted.iter("P2") if words(x.find("Pnumber")) == str(para)), "DJA")
        require(all(lines(given) == lines(node(d[k], f"section-1179DJA-{para}")) for k in DATES),
                "Film rule or power changed")
    rule = node(d["lowfilm"], "regulation-3")
    for i, letter, role in ((1, "a", "director"), (2, "b", "scriptwriter")):
        test = words(node(rule, f"regulation-3-{i}"))
        require("1179DJA(4)(a)" in test and "lead " + role in test and
                "greater than or equal to" in words(node(rule, "regulation-3-3-" + letter)), "Lead role")


def compare_transitions(d):
    ordered = {k: {n.get("id"): lines(n) for n in d[k].iter("P1")}
               for k in ("switch", "applicable", "current")}
    before, after = ordered["switch"], ordered["current"]
    require(list(before) == [PG + str(i) for i in range(16, 26)] and before == ordered["applicable"],
            "Earlier Part 5 differs")
    require(list(after) == [*list(before)[:-1], PG + "24A", PG + "25"], "Sequence of paragraphs")
    changes = {}
    for key, terms in before.items():
        if terms != after[key]:
            require(len(terms) == len(after[key]), "Different number of text units")
            changes[key] = [(x, y) for x, y in zip(terms, after[key]) if x != y]
    old = "paragraphs 19 to 24 (but not for other corporation tax purposes)."
    require(changes == {PG + "18": [(("Text", old), ("Text", old.replace("24", "24A")))]},
            "Changes outside the insertion and paragraph 18")
    # Match a relief by its name in the chapter and the computation sections in both steps.
    parts = {}
    for part, provision, amount in (("15", "1195", "1200"), ("15A", "1216C", "1216CG"),
                                   ("15B", "1217C", "1217CG")):
        chapter = node(d[part], "part-" + part + "-chapter-3")
        relief = words(chapter.find("Title")).lower()
        require("“" + relief + "”" in words(node(chapter, "section-" + provision + "-2")),
                "Relief not defined in identified chapter")
        node(chapter, "section-" + amount)
        for sub in ("3", "4"):
            require(amount + "(1) or (2)" in words(node(d["current"], PG + "21-" + sub)), "Calculation reference")
        parts[relief] = part
    comparisons = {}
    for label in ("i", "ii", "iii"):
        para = node(d["current"], PG + "21-1-b-" + label)
        match = re.match(r"(.+) under Chapter 3 of Part (\w+) of ", words(para.find("./P4para/Text")))
        require(match, "Missing statutory locator")
        relief, printed = match.groups()
        actual = parts[relief]
        require("Part " + actual + " of CTA 2009" in words(node(d["current"], PG + "18-6-a-" + label)),
                "Existing regime label")
        comparisons[relief] = {"paragraph_21": printed, "identified_part": actual}
    require([k for k, r in comparisons.items() if r["paragraph_21"] != r["identified_part"]]
            == ["video games tax relief"], "Unexpected conflict")
    refs = {}
    for k in ("later", "current", "lowfilm"):
        section = one(d[k].iter("Secondary" if k == "lowfilm" else "Primary"), "Instrument text")
        target = "1179DJA(4)(a)" if k == "lowfilm" else "1179CA(1)"
        parents = {n: p for p in section.iter() for n in p}
        hits = []
        for block in section.findall("Body") + section.findall("Schedules"):
            for n in block.iter("Text"):
                if target in words(n):
                    while n.tag not in MARKS:
                        n = parents[n]
                    hits.append(n.get("id"))
        refs[k] = hits
    return {"chapter_3": comparisons, "explicit_references": refs}


def investigate(d):
    ledger, counts = inventory(d)
    c_routes(d, ledger)
    sections = {k: len(node(d[k], "part-14A").findall(".//P1")) for k in DATES}
    return {"notes_by_collection": counts, "part_14A_sections": sections, "affected_side_F": affected_side(d, ledger),
            "neighbourhood": compare_transitions(d), "calculation": cap.results(),
            "part_5_views": display.compare(d), "ledger": ledger}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="Replace the reviewed output")
    args = parser.parse_args()
    result = investigate(documents())
    data = (json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()
    path = HERE / "findings.json"
    if args.record:
        path.write_bytes(data)
    require(path.read_bytes() == data, "Saved findings differ")
    print("Part 14A by date and Schedule 2 Part 5:", result["notes_by_collection"])
    print("Part 14A F notes:", result["affected_side_F"])


if __name__ == "__main__":
    main()
