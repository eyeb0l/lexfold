"""Test selected CLML observations. These are inspected examples, not a rate."""
from __future__ import annotations

import re
from xml.etree import ElementTree as ET

from catalogue import Links, require

SITE = "https://www.legislation.gov.uk/"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
DC = "{http://purl.org/dc/elements/1.1/}"
DATE = "2026-12-01"
SPLIT = [("section 4", "section-4"), ("(2)", "section-4-2"),
         ("(b)", "section-5-2-b"), ("(i)", "section-5-2-b-i")]


def one(items, where):
    hits = list(items)
    require(len(hits) == 1, f"Expected one {where}, found {len(hits)}")
    return hits[0]


def edition(raw, path):
    doc = ET.fromstring(raw)
    uri = SITE.replace("https:", "http:") + path
    require(doc.tag == LEG+"Legislation" and one(doc.iter(DC+"identifier"), path).text == uri,
            f"Wrong edition for {path}")
    return doc


def words(node):
    return " ".join("".join(node.itertext()).split())


def by_id(root, address):
    return one(root.findall(f'.//*[@id="{address}"]'), address)


def number(node):
    # A commencement note can precede the digit inside Pnumber.
    return words(one(node.findall(LEG+"Pnumber"), "provision number"))


def fragments(root, node):
    rows = []
    for link in node.iter(LEG+"InternalLink"):
        ident = link.attrib["Ref"]
        dest = by_id(root, ident)
        for attr in ("IdURI", "DocumentURI"):
            require(dest.get(attr) == link.get(attr), "Destination and link disagree on " + attr)
        rows.append({"label": words(link), "target": ident, "number": number(dest)})
    return rows


def exact(rows, expected):
    require([(r["label"], r["target"]) for r in rows] == expected, "Link sequence changed")
    for row in rows:
        require(row["number"] == row["target"].split("-")[-1], "Wrong number at destination")


def social(root, version):
    source = by_id(root, "section-8-3-b")
    require("in subsection (4)(b)(i) (as modified by section 4(2)(b)(i)), after “40” insert “or 49B”."
            in words(source), "Printed address or instruction changed")
    rows = fragments(root, source)
    exact(rows, SPLIT)
    links = list(source.iter(LEG+"InternalLink"))
    for row, link in zip(rows, links):
        suffix = row["target"].replace("-", "/")
        address = f"asp/2025/2/{suffix}"
        require(link.get("DocumentURI") == f"http://www.legislation.gov.uk/{address}/{version}" and
                link.get("IdURI") == "http://www.legislation.gov.uk/id/" + address,
                "Wrong date or section in social security link")
        row["href"] = f"/{address}/{version}"
    late = by_id(by_id(root, "section-4"), "section-4-2")
    require("carer’s assistance regulations" in words(late) and
            not late.findall("./{*}P2para/{*}P3") and
            not root.findall('.//*[@id="section-4-2-b"]'), "Re-examine the literal path in section 4")
    change = by_id(by_id(root, "section-5"), "section-5-2")
    branch = by_id(change, "section-5-2-b")
    insertion = by_id(branch, "section-5-2-b-i")
    require("in subsection (4)(b)" in words(branch) and
            "In section 41" in words(change) and
            "In section 41" in words(by_id(root, "section-8-3")) and
            "at the beginning of sub-paragraph (i)" in words(insertion) and
            "in accordance with section 40" in words(insertion), "Missing dependency")
    require("by regulations appoint" in words(by_id(root, "section-27-2")),
            "Recheck commencement provision")
    return rows


def parallel(root, single, section):
    address = f"section-{section}"
    a, b = by_id(root, address), by_id(single, address)
    require(words(a) == words(b) and fragments(root, a) == fragments(root, b),
            "Inconsistent section reading at " + address)


def website(raw, rows):
    # A single provision in the returned static HTML, not a browser simulation.
    start = 'id="section-8-3-b"'
    text = raw.decode("utf-8")
    require(text.count(start) == 1, "Missing or repeated (3)(b)")
    line = text.split(start, 1)[1].split("</p>", 1)[0]
    require("as modified by" in line and Links(line).rows == [(r["href"], r["label"]) for r in rows],
            "HTML and XML differ")


def effects(root):
    first = by_id(root, "section-41-4-b-i")
    second = by_id(root, "section-41-4-b-ii")
    require("40" not in words(first) and "section 40" in words(second), "Check displayed wording of s 41")
    pending = [e for e in root.iter("{http://www.legislation.gov.uk/namespaces/metadata}UnappliedEffect")
               if e.get("AffectedProvisions") == "s. 41(4)(b)(i)"]
    result = []
    for e in pending:
        require(e.get("AffectedURI") == "http://www.legislation.gov.uk/id/asp/2018/9" and
                e.get("AffectingURI") == "http://www.legislation.gov.uk/id/asp/2025/2" and
                e.get("Type") == "words inserted", "Different instrument or effect")
        result.append({k: e.attrib[k] for k in
                       ("Row", "AffectingProvisions", "AffectedProvisions", "Type", "EffectId")})
    require([(r["Row"], r["AffectingProvisions"]) for r in result] ==
            [("20", "s. 5(2)(b)(i)"), ("56", "s. 8(3)(b)")], "Expected both insertions")
    return result


# Notice p., Bill reference, printed Bill p. and line, Act location, revised
# wording in the Act, and destination of the selected linked fragment, if any.
CHANGES = (
    (3, 1, "38", 24, 21, "section-41-5", "subsection (4)(a)", "(a)", "section-41-4-a"),
    (4, 1, "2ZB", 3, 35, "section-4-2-c-i", "(2)(b)(iii) or (iv)", "(iii)", "section-4-2-b-iv"),
    (4, 1, "2ZC", 4, 29, "section-5-2-c-i", "(2)(b)(ii)", "(ii)", "section-5-2-b-i"),
    (8, 1, "8", 5, 35, "section-7-4", "subsection (6) of that section", "subsection (6)", "section-28-6"),
    (8, 1, "8", 6, 35, "section-7-10-b", "consultation under subsection (9)", "subsection (9)", "section-7-9"),
    (11, 1, "7", 3, 23, "section-7-1-b", "(see subsection (2))", None, None),
    (11, 1, "14", 10, 35, "section-16-11", "under subsection (8)(b)", "(b)", "section-16-8-b"),
    (11, 2, "Schedule 1", 34, 19, "schedule-1-paragraph-2-1-c", "paragraph 8(1)(a)", "(a)", "schedule-1-paragraph-8-1-a"),
    (12, 2, "60A", 70, 21, "section-96-9", "section 94(2)(a)(i)", None, None),
)


def corrections(acts):
    records = []
    for act, pdf, clause, page, line, address, phrase, mark, dest in CHANGES:
        root = acts[act]
        node = by_id(root, address)
        require(phrase in words(node), "Changed wording at " + address)
        links = fragments(root, node)
        result = "unlinked"
        if mark:
            row = one((r for r in links if r["label"] == mark), mark)
            require(row["target"] == dest and row["number"] == dest.split("-")[-1],
                    "Different target at " + address)
            label_number = re.fullmatch(r"(?:subsection )?\(([a-z0-9]+)\)", mark)[1]
            result = "agrees" if label_number == row["number"] else "differs"
        elif act == 11:
            require(not links, "Consultation reference now linked")
        else:
            exact(links, [("subsection (8)", "section-96-8")])
        records.append({"act": act, "notice_pdf_page": pdf, "bill_location": clause,
                        "bill_printed_page": page, "bill_line": line, "source": address,
                        "wording": phrase, "selected_label": mark, "destination": dest,
                        "number_check": result,
                        "all_source_links": links})
    return records


def comparison(root):
    same = by_id(root, "section-95-1")
    require("section 94(2)(a)(i)" in words(same) and
            "evidence by a commissioner" in words(by_id(root, "section-94-2-a-i")), "Commissioner")
    sequence = fragments(root, same)
    exact(sequence, [("section 94", "section-94"), ("(2)", "section-94-2"),
                     ("(a)", "section-94-2-a"), ("(i)", "section-94-2-a-i")])
    return sequence


def neighbours(root):
    # Inserted 22G and its subdivisions lack identifiers. Resolve them in their
    # parent by the printed numbers before looking at the two links.
    host = by_id(root, "section-61-4")
    sections = list(host.iter(LEG+"P1"))
    require([number(s) for s in sections] == ["22F", "22G"], "Check inserted sections")
    f, g = sections
    def part(n):
        return one((s for s in g.findall("./{*}P1para/{*}P2") if number(s) == n), "22G(" + n + ")")
    local = one((s for s in part("6").findall("./{*}P2para/{*}P3") if number(s) == "b"), "22G(6)(b)")
    require("may not act as the supporter" in words(local) and
            "Subsection (6)(b) does not preclude" in words(part("7")), "Local meaning changed")
    links = fragments(root, part("7"))
    require([(r["label"], r["target"]) for r in links[:2]] ==
            [("Subsection (6)", "p04729"), ("(b)", "p04738")], "Recheck the neighbouring provision")
    nine = by_id(f, "p04729")
    screen = by_id(nine, "p04738")
    require(number(nine) == "9" and number(screen) == "b" and "use of a screen" in words(screen),
            "Wrong section, number or wording at the neighbouring destination")
    return {"printed": "22G(7) refers to (6)(b)", "local": "22G(6)(b), supporter",
            "destination": "22F(9)(b), screen", "links": links[:2]}
