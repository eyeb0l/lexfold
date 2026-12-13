"""Adverse and favourable examples, checked against separate editions and other Acts."""
from __future__ import annotations

from collections import Counter, defaultdict
from html.parser import HTMLParser
import gzip
import json
import re

from destinations import compact
from sources import HERE, HTTP, LEG, SITE, ET, captured, digest, number, read, require, single, words


RENT = "ukpga/2025/26/enacted"
DATA = "ukpga/2025/18/enacted"
LAND = "asp/2025/15/enacted"
FINANCE = "ukpga/2025/8/enacted"
BORDER = "ukpga/2025/31/enacted"
EMPLOYMENT = "ukpga/2025/36/enacted"
ELECTIONS = "asp/2025/4/enacted"
ACTS = {RENT, DATA, LAND, FINANCE, BORDER, EMPLOYMENT, ELECTIONS}
AKN = "{http://docs.oasis-open.org/legaldocml/ns/akn/3.0}"


def provision(root, identifier):
    return words(single(root, identifier))


def edition(folder, name, act, section, date):
    path = f"{act}/section/{section}/{date}"
    doc = ET.fromstring(captured(folder, name + ".xml", SITE + path + "/data.xml"))
    node = single(doc, "section-" + section)
    require(node.tag == LEG + "P1" and node.get("DocumentURI") == HTTP + path, "Wrong section or date")
    return doc


class Delivery(HTMLParser):
    """Match each tested anchor at the actual neighbouring subsection or paragraph id."""
    def __init__(self, folder, name, path):
        super().__init__()
        self.ids, self.links, self.link = [], [], None
        self.feed(captured(folder, name + ".html", SITE + path).decode())
        self.close()

    def handle_starttag(self, tag, attrs):
        info = dict(attrs)
        if "id" in info:
            self.ids.append(info["id"])
        if tag == "a" and info.get("href"):
            self.link = [self.ids[-1] if self.ids else None, info["href"], ""]

    def handle_data(self, data):
        if self.link:
            self.link[2] += data

    def handle_endtag(self, tag):
        if tag == "a" and self.link:
            self.links.append(tuple(self.link))
            self.link = None

    def check(self, origin, href, label):
        require(self.links.count((origin, href, label)) == 1, "Check single-section HTML at " + origin)


def delivered():
    skinny = {
        ELECTIONS: Delivery("controls", "3", "asp/2025/4/section/18/enacted"),
        EMPLOYMENT: Delivery("controls", "4", "ukpga/2025/36/section/76/enacted"),
        RENT: Delivery("controls", "5", "ukpga/2025/26/section/134/enacted"),
        LAND: Delivery("../../rendered", "asp-2025-15-section-21-enacted", "asp/2025/15/section/21/enacted"),
        DATA: Delivery("notices", "5", "ukpga/2025/18/section/124/enacted"),
    }
    for key, section, other in [(ELECTIONS, 18, 12), (EMPLOYMENT, 76, 58)]:
        first = "section-" + str(section) + "-1"
        skinny[key].check(first, "/" + key.replace("/enacted", f"/section/{other}/2/enacted"), "(2)")
        skinny[key].check(first, f"#section-{section}-3", "(3)")
    skinny[RENT].check("section-134-3", "#section-134-5", "subsection (5)")
    skinny[RENT].check("section-134-3", "#p16057", "(ab)")
    skinny[RENT].check("section-134-4", "#section-134-5", "subsections (5)")
    for part, label, path in [("a", "paragraph 3", "schedule/2/paragraph/3"),
                              ("a", "(3)", "schedule/2/paragraph/3/3"),
                              ("a", "(b)", "section/14/3/b"),
                              ("b", "paragraph 6", "schedule/2/paragraph/6")]:
        skinny[LAND].check("section-21-4-" + part, "/asp/2025/15/" + path + "/enacted", label)
    for part in ("p14691", "section-124-6-a", "section-124-6-b", "section-124-7-a", "section-124-7-b"):
        skinny[DATA].check(part, "#p14691", "(6A)")
    before = "ukpga/2004/34/section/212A/2025-10-26"
    skinny[before] = Delivery("delivery", "1", before)
    return skinny


def full_page(key, views):
    name = key.replace("/", "-") + ".html"
    roots = ("../../display/evidence", "../../blocks/whole", "../../blocks/limits/evidence")
    directory, = [f for f in roots if (HERE / f / (name + ".gz")).is_file()]
    body = captured(directory, name, SITE + key)
    require(digest(body) == views[key]["page"], "Another edition in the alignment")
    return body.decode()


def landmarks(rows, views):
    """Check the actual fragment names and the single position of repeated wrappers."""
    grouped = defaultdict(set)
    for row in rows:
        grouped[row["edition"]].update([row["source"], *row["members"]])
    totals = Counter()
    for key, names in grouped.items():
        html = full_page(key, views)
        found = Counter(re.findall(r'\bid="([^"]+)"', html))
        for name in names:
            if found[name] == 1:
                totals["once"] += 1
            else:
                marker = 'id="' + name + '"'
                require(found[name] == 2 and marker + '><span class="LegP1No" ' + marker in html,
                        f"Check the reading position at {key}#{name}")
                totals["nested_twice"] += 1
    return dict(totals)


def local_checks(views, previous, directions, chapters, inline):
    """Reconstruct the public warning set independently of its prose."""
    adverse = {}
    for d in directions:
        for e in d["endpoints"]:
            if e.get("correct") is False:
                adverse[d["edition"], e["index"]] = SITE + d["edition"] + "#" + e["expected"]
    require(len(adverse) == 6 and sum(key in previous for key in adverse) == 4, "Endpoint controls")
    current = {k: v for k, v in adverse.items() if k not in previous}
    for c in chapters:
        for m in c["members"]:
            if m["lead"]["kind"] == "local":
                require(c["act"] == "ukpga/2004/34" and c["section"] == "212A"
                        and m["lead"]["number"] == "(5)", "Check first internal mark")
                current[c["edition"], m["lead"]["index"]] = SITE + "ukpga/2004/34/section/212A/2025-10-26#section-212A-5-b"
    suggested = {DATA: "section-124-6-a", LAND: "section-21-6", RENT: "section-134-2"}
    for c in inline:
        if c.get("finding") != "alternative" or c["earlier"]:
            continue
        key = c["edition"]
        target = suggested[key]
        require(target in [a["provision"] for a in c["alternatives"]], "Alternative is absent")
        current[key, c["index"]] = SITE + key + "#" + target
    warnings = json.loads(read("local.json"))
    require(len(warnings) == len(current) == 9 and not current.keys() & previous.keys(), "New warnings")
    pages = delivered()
    full = {}
    for w in warnings:
        key, i = w["key"], w["index"]
        row = views[key]["rows"][i - 1]
        family, _, chapter, _ = key.split("/")
        require(w["case"] == "scope" and w["kind"] == "context" and w["code"] == f"scope-{family}-{chapter}-{i}"
                and w["source"] == SITE + key and w["provision"] == row["source_page"]
                and w["label"] == row["label"] and w["href"] == "#" + row["ref"]
                and row["positions"] == 1 and w["suggested"] == current.pop((key, i)), "Public record " + w["code"])
        if key not in full:
            full[key] = full_page(key, views)
        html = full[key]
        start = html.index('id="' + row["landmark"] + '"')
        segment = html[start:html.index("</p>", start)]
        literal = re.escape(w["href"])
        require(len(re.findall('<a href="' + literal + '"[^>]*>' + re.escape(w["label"]) + '</a>', segment)) == 1,
                "Full Act delivery " + w["code"])
        marker = 'id="' + row["ref"] + '"'
        require(html.count(marker) == row["ids"], "Count HTML ids")
        if row["ids"] != 1:
            # The nested spans carry the same id at the same text position.
            require(key == LAND and i in (336, 339) and row["ids"] == 2
                    and marker + '><span class="LegP1No" ' + marker in html, "Multiple landmarks")
        page, fragment = w["suggested"].removeprefix(SITE).split("#")
        require(pages[page].ids.count(fragment) == 1, "Check suggested HTML landmark")
    return warnings


def routes(roots):
    require("In section 15(1)" in provision(roots[ELECTIONS], "section-12-2")
            and "In section 16 (" in provision(roots[ELECTIONS], "section-18-2")
            and "section 16(1A)" in provision(roots[ELECTIONS], "section-18-3"), "Disqualification")
    require("136A" in provision(roots[EMPLOYMENT], "section-58-2")
            and "236A" in provision(roots[EMPLOYMENT], "section-76-2")
            and "236A(8)" in provision(roots[EMPLOYMENT], "section-76-3"), "Industrial action")
    require("as if made under paragraph 3A" in provision(roots[RENT], "section-62-3")
            and "it is a defence" in provision(roots[RENT], "section-105-3"), "Different third subsections")
    require("After subsection (6) (as inserted by subsection (7))" in provision(roots[BORDER], "section-21-8")
            and [number(n) for n in single(roots[BORDER], "section-21-7").iter(LEG + "P2")] == ["7", "6"],
            "A correct internal link in an instruction")


def new_paragraphs(act):
    added = single(act, "section-21-6")
    require("Agricultural Holdings (Scotland) Act 2003" in provision(act, "section-21-1")
            and "In section 91 (orders and regulations)" in provision(act, "section-21-4")
            and "Schedule 2" in words(added), "Check the recipient of the Schedule")
    def child(unit, tag, label):
        result, = (node for node in unit.iter(LEG + tag) if number(node) == label)
        return result
    three = child(added, "P1", "3")
    six = child(added, "P1", "6")
    first = child(child(three, "P2", "3"), "P3", "b")
    second = child(six, "P2", "5")
    require("period specified by the Scottish Ministers by regulations" in words(first)
            and "Scottish Ministers may by regulations amend" in words(second)
            and not any(x.get("id") for x in [three, six, first, second]), "Inserted Schedule 2")
    unrelated = single(act, "schedule-2-paragraph-3-3")
    rent = single(act, "schedule-2-paragraph-6")
    require("diversification" in words(unrelated) and not list(unrelated.iter(LEG + "P3"))
            and "rent payable" in words(rent) and not list(rent.iter(LEG + "P2")), "Host Schedule 2")


def notice_records():
    """Read the list that carries the section number into each replacement."""
    before, after = {}, {}
    for i, section in enumerate(("110", "113"), 1):
        before[section] = edition("notices", str(i), "ukpga/2023/50", section, "enacted")
        after[section] = edition("notices", str(i + 2), "ukpga/2023/50", section, "2026-12-01")
    order = {}
    for section, unit, replaced, new, origins in [
        ("110", "7", "undersubsection(4),(5)or(6)", "undersubsection(4),(5),(6)or(6A)", ["(6)(b)"]),
        ("113", "2", "section109(3),(4)or(5),110(4),(5)or(6),111(2)",
         "section109(3),(4),(5)or(6A),110(4),(5),(6)or(6A),111(2)", ["(7)(a)", "(7)(b)"]),
    ]:
        address = f"section-{section}-{unit}"
        previous = compact(provision(before[section], address))
        now = single(after[section], address)
        require(previous.count(replaced) == 1 and compact(words(now)).count(new) == 1, "Check " + address)
        notes = [provision(after[section], e.get("CommentaryRef")) for e in now.iter(LEG + "Substitution")
                 if "(6A)" in words(e)]
        require(len(notes) == len(origins)
                and all(f"124{part}" in v and "30.9.2025" in v and "2025/982" in v
                        for part, v in zip(origins, notes)), "Substitution notes")
        order[address] = notes
    require("senior manager" in provision(after["110"], "section-110-6A"), "Receiving offence")
    return order


def inherited_numbers():
    controls = {}
    for i, (s, sub) in enumerate([("17", "8"), ("21", "7"), ("22C", "5")], 1):
        sec = edition("anchors", str(i), "ukpga/2007/27", s, "2025-12-01")
        value = provision(sec, f"section-{s}-{sub}")
        require(value.count("section 16(2) and (4)(b)") == 1, "Existing limits")
        controls[s] = "section 16(2) and (4)(b)"
    for i, (s, subsection, labels) in enumerate([("809N", "4", ["7-c"]), ("809O", "5", "2345")], 4):
        sec = edition("anchors", str(i), "ukpga/2007/3", s, "2025-03-19")
        for label in labels:
            value = provision(sec, f"section-{s}-{label}")
            require(f"section 809L({subsection})" in value and value.count("(b) or (c)") == 1,
                    "Existing provision in " + label)
        controls[s] = "section 809L(" + subsection + ")"
    return controls


def housing(act):
    """Compare both possible receiving passages, including their annotated substitutions."""
    chapter = single(act, "part-4-chapter-3")
    require(single(chapter, "section-134") is single(act, "section-134")
            and "same extent as the provision amended" in provision(act, "section-144-4")
            and "period of two months" in provision(act, "section-145-5")
            and "Chapter 3 of Part 4" in provision(act, "section-145-5-d")
            and "[27th October 2025]" == words(act.find(".//" + LEG + "DateOfEnactment")), "Extent and start")
    old = "of those Parts in relation to any premises"
    text = "provision mentioned in paragraphs (a) to (ab) in relation to premises or qualifying residential premises (as the case may be)"
    results, variants = {}, []
    for section, label, first, capture in [("212A", "5", 2, "1"), ("237", "1", 5, "2")]:
        before = edition("controls", capture, "ukpga/2004/34", section, "2025-10-26")
        after = edition("inforce", section, "ukpga/2004/34", section, "2025-12-27")
        for doc in (before, after):
            owner, = [n for n in doc.iter(LEG + "P1group") if single_group(n, section)]
            require(owner.get("RestrictExtent") == "E+W", "Receiving extent")
        if section == "212A":
            require("local housing authority in England" in provision(before, "section-212A-1"), "Check application")
        prefix = "section-" + section + "-" + label
        for doc, labels in [(before, ["a", "b"]), (after, ["a", "aa", "ab", "b"])]:
            require([number(n) for n in single(doc, prefix).iter(LEG + "P3")] == labels, "Receiving list order")
        for i in (first, first + 1):
            require(f"In subsection ({label})" in provision(act, f"section-134-{i}"), "Subsection of recipient")
        source = single(act, f"section-134-{first}")
        quotation, = [q for q in source.iter(LEG + "P3") if number(q) == "ab"]
        require(quotation.get("id") == (None if first == 2 else "p16057"), "Original landmark")
        given = compact(words(quotation))
        variants.append(given)
        applied = single(after, prefix + "-ab")
        require(given.endswith("2025.") and given[:-1] + ",or" == compact(words(applied)),
                "Inserting (ab) before the conjunction")
        refs = {x.get("CommentaryRef") for x in applied.iter(LEG + "Addition")}
        insert, = [provision(after, ref) for ref in refs if f"134({first})" in provision(after, ref)]
        incoming = single(after, prefix + "-b")
        sub, = incoming.iter(LEG + "Substitution")
        substitution = provision(after, sub.get("CommentaryRef"))
        require(old in provision(before, prefix + "-b") and words(sub) == text
                and f"134({first + 1})" in substitution
                and all("27.12.2025" in n and "145(5)(d)" in n for n in [insert, substitution]),
                "Which instruction changes (b)?")
        line = single(act, f"section-134-{first+1}")
        ending = "”." if first == 2 else "."
        require(words(line).endswith(f'for “{old}” substitute “{text}' + ending)
                and len(list(line.iter(LEG + "InlineAmendment"))) == (first == 2), "Check quotation boundary")
        results[section] = dict(subsection=label, notes=[insert, substitution], closes=first == 2,
                                paragraph=quotation.get("id"))
    require(variants[0] != variants[1], "The two (ab) clauses are distinguishable")
    return results


def single_group(node, section):
    return any(n.get("id") == "section-" + section for n in node.findall(LEG + "P1"))


def homelessness(act, inserted):
    """One quoted direction has its numbered siblings in the receiving section."""
    before = edition("receiving", "before", "ukpga/2002/7", "7", "2025-10-26")
    after = edition("receiving", "after", "ukpga/2002/7", "7", "2026-12-01")
    observed, = inserted
    host = single(act, observed["host"])
    require(observed["edition"] == RENT and observed["host"] == "schedule-2-paragraph-58-a"
            and [number(n) for n in host.iter(LEG + "P2")] == ["1"], "Quotation lacks siblings")
    old = single(after, "section-7-1")
    new = single(after, "section-7-1n1")
    require(provision(before, "section-7-1") == words(old)
            and "Subsections (6) to (8)" in words(old)
            and compact(words(new)) == "1" + compact(observed["text"])
            and new.get("RestrictExtent") == "E", "Different versions of (1)")
    repeal = list(old.iter(LEG + "Repeal"))
    addition = list(new.iter(LEG + "Addition"))
    ref, = {n.get("CommentaryRef") for n in repeal + addition}
    note = provision(after, ref)
    require(repeal and addition and all(n.get("RetainText") == "true" for n in repeal)
            and "1.5.2026 for specified purposes" in note and "Sch. 2 para. 58(a)" in note
            and "2026/421, reg. 2(c)" in note, "Conditional substitution")
    siblings = ["section-7-" + str(j) for j in range(3, 6)]
    require(all(compact(provision(before, k)) == compact(provision(after, k)) for k in siblings),
            "Changed receiving sibling")
    return dict(quotation=observed, applied=new.get("id"), retained=old.get("id"), note=note, siblings=siblings)


def bills(roots, originals=None):
    """Use extracted passages offline. Optionally compare them to the complete source XML."""
    bundle = json.loads(read("bills/manifest.json"))
    shared = json.loads(gzip.decompress(read("../../safeguards/parliament.json.gz")))["receipts"]
    result = []
    for name, entry in bundle.items():
        row, clip = entry["receipt"], entry["extract"]
        require(row == shared[row["url"]] and row["file"] == name and row["http"] == 200, "Bill receipt")
        body = gzip.decompress((HERE / "bills" / clip["file"]).read_bytes())
        section = ET.fromstring(body)
        eid = clip["eId"]
        require(section.tag == AKN + "section" and section.get("eId") == eid
                and digest(body) == clip["sha256"], "Housing Bill extract")
        if originals is not None:
            raw = (originals / name).read_bytes()
            require(digest(raw) == row["sha256"] and len(raw) == row["bytes"], "Check complete Bill")
            node = single(ET.fromstring(raw), eid, "eId")
            node.tail = None
            require(ET.tostring(node) == ET.tostring(section), "Different extracted clause")
        def subsection(n):
            return single(section, f"{eid}__subsec_{n}", "eId")
        for i in [3, 6]:
            expected = provision(roots[RENT], f"section-134-{i}").removeprefix(str(i) + " ")
            require(words(subsection(i)) == f"({i}) " + expected, "Different Bill text")
        fifth = eid + "__subsec_5"
        links = [(words(n), n.get("href")) for n in subsection(3).iter(AKN + "ref")]
        require(links == [("subsection (5)", "#" + fifth), ("(ab)", "#" + fifth + "__qstr__para_ab")],
                "Check original Bill addresses")
        for i in (2, 5):
            paragraph = single(section, f"{eid}__subsec_{i}__qstr__para_ab", "eId")
            require(words(paragraph).startswith("(ab) for " + ("a " if i == 2 else "any ")), "Bill (ab)")
        result.append(dict(url=row["url"], eId=eid, references=links))
    receipt = json.loads(read("../parliament/manifest.json"))["5901077.xml"]
    key = "sched_9__para_5"
    clip = receipt["extracts"][key]
    body = gzip.decompress((HERE / "../parliament" / clip["file"]).read_bytes())
    finance = ET.fromstring(body)
    require(digest(body) == clip["sha256"] and finance.get("eId") == key and receipt["http"] == 200,
            "Finance Bill extract")
    change = single(finance, key + "__subpara_2", "eId")
    text = provision(roots[FINANCE], "schedule-9-paragraph-5-2").removeprefix("2 ")
    links = [(words(n), n.get("href")) for n in change.iter(AKN + "ref")]
    require(words(change) == "(2) " + text and "sub-paragraphs to (3) to (8)" in text
            and links == [("Section 809L", SITE + "ukpga/2007/3#sec_809L"),
                          ("(3)", "#" + key + "__subpara_3"), ("(8)", "#" + key + "__subpara_8")],
            "Check the extra word and numbered links")
    result.append(dict(url=receipt["url"], eId=key, references=links))
    return result


def comparison(edition, root, directions, sections):
    """Reconcile both Finance Act ranges with the earlier paired observations."""
    film = json.loads(read("../../display/outward/film.json"))
    require(film["key"] == edition["key"] == FINANCE and film["xml"] == edition["xml"]
            and film["page"] == edition["page"], "Film edition")
    governing = [d for d in directions if d["edition"] == FINANCE and d["host"] == "section-27"]
    for rule, record in zip(governing, film["governing"], strict=True):
        local = [e["href"][1:] for e in rule["endpoints"]]
        require((rule["first"], rule["last"], rule["text"], rule["section"], local) ==
                (record["first"], record["last"], record["instruction"], record["section"], record["local"]),
                "Finance Act direction")
    units = {int(m["position"]): m for s in sections
             if s["edition"] == FINANCE and s["source"].startswith("section-27-") for m in s["members"]}
    labels = []
    for pair in film["pairs"]:
        marks = []
        for side in ("film", "game"):
            prior = pair[side]
            position = prior["subsection"]
            unit = units[position]
            element = single(root, unit["address"]).find(LEG + "P2para")
            require(prior["complete"] == words(element) and prior["instruction"] == unit["opening"],
                    "Comparison of the whole instruction")
            for old, mark in zip(prior["links"], unit["links"], strict=True):
                require(all(old[k] == mark[k] for k in ("href", "index", "label"))
                        and mark["agrees"] == (side == "game"), "Same destination, different assignments")
            marks.append([(r["label"], r["href"]) for r in unit["links"]])
        require(marks[0] == marks[1] and pair["film"]["instruction"] == pair["game"]["instruction"]
                and (pair["film"]["complete"] == pair["game"]["complete"]) == pair["same_body"], "Paired text")
        labels.extend(marks[0])
    require(len(labels) == 8 and sum(r["same_body"] for r in film["pairs"]) == 2, "Paired controls")
    outside = edition["rows"][71]
    require(outside["index"] == 72 and outside["label"] == "subsection (8)"
            and outside["href"] == SITE + "ukpga/2024/12/section/15"
            and "In section 15 of the F(No.2)A 2024" in provision(root, "section-27-13")
            and 13 not in units, "Do not extend the last range to all later subsections")
    return dict(equal_openings=4, equal_bodies=2, paired_marks=8, outside_range=outside)
