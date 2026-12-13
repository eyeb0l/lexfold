"""Read the changes table and trace the delivery provisions used in the study."""
from __future__ import annotations

import argparse
from collections import Counter
from io import BytesIO
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from guidance import load
from observed import act, check, digest, legal, manifest, pdf_compare, serial, source, text, unique

OUT = HERE / "comparison.json"
AREA = "procedure/electronic/evidence"
DELIVERY = "procedure/delivery"
PROCEDURE = "procedure/evidence"
TRANSITIONS = "procedure/transitions"
BASE = "uksi/2003/282/"
TITLE = "The Income and Corporation Taxes (Electronic Communications) Regulations 2003"
AMENDERS = {
    "2005-3338": 1, "2009-3218": 7, "2010-2942": 1,
    "2014-489": 15, "2023-221": 2, "2023-813": 7,
    "2024-950": 4, "2025-172": 6, "2026-804": 1,
}
OTHER = {
    "2013 c. 2": ("repeal", "ukpga/2013/2/schedule/1/part/10/enacted", 1),
    "2022 c. 3": ("windfall", "ukpga/2022/3/schedule/10/paragraph/31/enacted", 1),
    "2022 No. 1321": ("windfall-end", "uksi/2022/1321/made", 1),
    "2023 No. 912": ("pensions23", "uksi/2023/912/regulation/43/made", 1),
    "2025 No. 419": ("pensions25", "uksi/2025/419/regulation/16/made", 1),
}
FA98 = "ukpga/1998/36/"
S18 = FA98 + "schedule/18/"
WA = "paragraph 83WA of Schedule 18 to the Finance Act 1998"
R_AND_D = "regulation 2(3)(b) of the Research and Development (Chapter 2 Relief) Regulations 2024"
INSTEAD = "section 1112J(4)(b) of CTA 2009"


def ref(name, path):
    return act(AREA, name + ".xml", path + "/data.xml")


def changed_once(value, old, new):
    check(value.count(old) == 1, "Need one occurrence of " + old)
    return value.replace(old, new)


def number(node, label):
    nodes = [v for v in node.iter() if v is not node and v.find("{*}Pnumber") is not None
             and text(v.find("{*}Pnumber")) == label]
    check(len(nodes) == 1, "Check inserted label " + label)
    return nodes[0]


def reg(root, label):
    return unique(root, "regulation-" + label)


def para(root, label):
    return unique(root, "schedule-paragraph-" + label)


def first(node):
    return legal(node)[0]


def instrument(file):
    return ref(file, "uksi/" + file.replace("-", "/") + "/made")


def inputs():
    docs = {file: instrument(file) for file in AMENDERS}
    docs["2003-282"] = act(DELIVERY, "3.xml", BASE + "made/data.xml")
    docs["2024-320"] = act(PROCEDURE, "made.xml", "uksi/2024/320/made/data.xml")
    docs["2025 c. 8"] = act("../evidence", "ukpga/2025/8/enacted", "ukpga/2025/8/enacted/data.xml")
    for key, (name, address, _) in OTHER.items():
        docs[key] = ref(name, address)
    return docs


def change_table(docs):
    page = act(AREA, "changes.html", "changes/affected/uksi/2003/282?results-count=100")
    targets = {k.replace("-", " No. "): n for k, n in AMENDERS.items()}
    targets.update({"2024 No. 320": 5, "2025 c. 8": 2})
    targets.update({k: n for k, (_, _, n) in OTHER.items()})
    rows = []
    for row in page.findall(".//{*}tbody/{*}tr"):
        title, which, location, action, author, edition, instruction, done, note = map(text, row)
        check(title == TITLE and which == "2003 No. 282" and done == "Not yet" and not note,
              "Recheck changes table scope, application status or qualifications")
        key = edition if edition in OTHER else edition.replace(" No. ", "-")
        address = docs[key].findtext(".//{*}identifier")
        check(address and address.startswith("http://www.legislation.gov.uk/"), "Missing amending instrument")
        rows.append(dict(location=location, action=action, source=edition, provision=instruction,
                         address=address.replace("http:", "https:"), applied=done))
    check(Counter(r["source"] for r in rows) == targets and len(rows) == 56,
          "Affecting provisions on the publisher’s page have changed")
    check(len({(r["location"],r["source"],r["provision"],r["action"]) for r in rows}) == len(rows),
          "Indistinguishable change rows")
    return rows


def dates_without_consolidation():
    missing = []
    for folder, name, loc in [
        (DELIVERY, "1.xml", "2025-03-20"),
        (DELIVERY, "2.xml", "2026-12-01"),
        (TRANSITIONS, "files.xml", "regulation/3/2025-03-20"),
        (TRANSITIONS, "forms.xml", "regulation/10/2025-03-20"),
    ]:
        row = manifest(folder)[name]
        check(row["url"] == "https://www.legislation.gov.uk/" + BASE + loc + "/data.xml"
              and row["http"] == 404 and not row.get("file"), "Changed availability")
        missing.append(row["url"])
    return missing


def separate_applications(docs):
    # Distinguish three applications or modifications from the sequential text.
    check("Lloyd’s Underwriters" in text(reg(docs["2005-3338"], "15")), "Earlier (iia)")
    check("the words “30 or”" in text(docs["2013 c. 2"]), "Earlier (iii)")
    check("effect as if" in text(unique(docs["2022 c. 3"], "schedule-10-paragraph-31-2")),
          "Context-specific public interest business protection tax")
    old = ref("windfall-life", "ukpga/2022/3/schedule/10/paragraph/43/enacted")
    check("28 January 2023" in first(unique(old, "schedule-10-paragraph-43-1-b"))
          and "30 April 2024" in text(reg(docs["2022 No. 1321"], "2-2")), "Special measures date")
    for key, label in [("2023 No. 912", "43"), ("2025 No. 419", "16-2")]:
        check("as if" in text(reg(docs[key], label)), "Pensions application")
    check("creditors’ voluntary winding up" in text(reg(docs["2010-2942"], "2")), "Separate exceptions")
    check("in paragraph (vii)" in text(reg(docs["2023-221"], "2")), "Earlier list member")
    check("in paragraph (1)" in text(reg(docs["2026-804"], "4-2")), "2026 change to Board communications")


def trace_scope(docs):
    """Keep the as-printed conjunction separate from the operation inferred from the next SI."""
    base = docs["2003-282"]
    r2 = reg(base, "2-1-a")
    check("authorised or required by or under" in first(r2), "Scope of the opening words")
    iv = first(reg(r2, "2-1-a-iv"))
    check(iv == "Schedule 18 to the Finance Act 1998; and", "Original broad scope")
    instruction = first(para(docs["2009-3218"], "3"))
    match = re.fullmatch(r'In regulation 2\(1\)\(a\)\(iv\), after “1998” insert “(.+)”\.', instruction)
    check(match and "mandatory e-filing" in match[1], "2009 gloss on (iv)")
    iv = changed_once(iv, "1998", "1998 " + match[1])
    update = first(reg(docs["2014-489"], "4-c"))
    check(update == 'in paragraph (iv) for “; and” substitute “,”;', "2014 punctuation")
    iv = changed_once(iv, "; and", ",")
    in_2023 = reg(docs["2023-813"], "4-2-c")
    viii = first(number(in_2023, "viii"))
    ix = first(number(in_2023, "ix"))
    check(viii.endswith(", or") and ix == "paragraph 83EA(1) of Schedule 18 to the Finance Act 1998; and",
          "Location of 2023 conjunctions")
    in_2024 = reg(docs["2024-320"], "3-2")
    a, b, c, add = legal(in_2024)[1:]
    check((a, b, c) == ('after paragraph (1) (a) (viii), omit “or”;',
                          'after paragraph (1) (a) (ix), substitute “and” for “or;” and',
                          'after paragraph (1) (a) (ix), insert—'), "2024 connector instructions")
    marked = [text(z) for z in reg(in_2024, "3-2-b").findall(".//{*}InlineAmendment")]
    check(marked == ["“and”"], "Position of the amendment markup in (ix)")
    check("or;" not in ix and first(number(in_2024, "x")) == add
          and add == WA.replace("83WA", "83WA(1)") + "; and", "Mismatch in the list")
    september = reg(docs["2024-950"], "4-2")
    check(legal(september)[1:3] == ['after paragraph (ix), omit “or”;',
                                   'after paragraph (x), for “; and” substitute “, or'],
          "The later instruction assumes an or")
    # Literal text check only. Avoid treating a bad target as a silent instruction to rewrite it.
    check("or" not in ix.split(), "Unexpected literal target in (ix)")
    xi = first(number(september, "xi"))
    check(xi == R_AND_D + "; and", "Previous NI reference")
    march = reg(docs["2025-172"], "4")
    check(legal(march)[1:3] == ['after paragraph (x), omit “or”;',
                               'after paragraph (xi), for “; and” substitute “, or'], "2025 connector instructions")
    xii = first(number(march, "xii"))
    check(xii.endswith("except in relation to value added tax;"), "Last inserted item")
    changed = unique(docs["2025 c. 8"], "section-29-8-a")
    check("(xi)" in text(changed) and R_AND_D in text(changed) and INSTEAD in text(changed),
          "Section 29(8)(a) changes (xi)")
    return dict(stem=first(r2), broad=iv, old_neighbours=[viii, ix], insert=add,
                direction=b, marked=marked, later=legal(september)[1], added_in_2025=xii)


def mandatory(docs):
    """Replay the content of regulation 3(2A). Show the break before the last sentence."""
    start = number(para(docs["2009-3218"], "7"), "2A")
    opening, timing, exception = legal(start)
    check(exception == "It does not apply to an amendment to such a company tax return.",
          "2009 exclusion of amendments")
    rd = reg(docs["2023-813"], "4-3")
    _, extend, omit, delete, append, amendments = legal(rd)
    match = re.fullmatch('after “company tax return”, in the first place that expression occurs, insert “(.+)”,', extend)
    check(match and omit == 'in the second sentence omit “only”,' and delete == "omit the final sentence, and"
          and append == "at the end insert—", "2023 instructions")
    first_line = changed_once(opening, "company tax return", "company tax return" + match[1])
    timing = changed_once(timing, " only", "")
    old, last = amendments.split(". ")
    old += "."
    check(old.startswith("This paragraph also applies to an amendment made on or after 8 August 2023")
          and last == "It does not apply to any other amendment to a company tax return.",
          "Third and fourth sentences before the creative amendment")
    _, addition, where, sentence = legal(reg(docs["2024-320"], "3-3"))
    check(addition == 'after “paragraph 83EA”, insert “, or paragraph 83WA”; and'
          and where == 'after the third sentence insert –' and "on or after 1 April 2024" in sentence
          and sentence.endswith("Parts 14A to 15E of the Corporation Tax Act 2009"),
          "Insertion about creative amendments")
    first_line = changed_once(first_line, "paragraph 83EA", "paragraph 83EA, or paragraph 83WA")
    check(WA + "," in first_line, "Creative addition to mandatory filing")
    instruction = reg(docs["2024-950"], "4-3-a")
    change, *items = legal(instruction)
    check(change.endswith('for the words from “a company” to “1998,” substitute “—')
          and items == ["a company tax return,", "associated R&D information, or", "information provided under " + WA + ";"]
          and [text(n) for n in instruction.findall(".//{*}BlockAmendment//{*}Pnumber")] == list("abc"),
          "Replacement of the lead items")
    start, end = first_line.index("a company"), first_line.index("1998,") + 5
    check(first_line.count("a company") == first_line.count("1998,") == 1 and start < end,
          "Extent of the October substitution")
    remainder = first_line[end:].strip()
    check(remainder == "and in doing so need only satisfy the second to fourth of those conditions.",
          "Which delivery conditions survive?")
    rd_def = number(reg(docs["2024-950"], "4-3-b"), "2AA")
    outgoing = first(number(rd_def, "c"))
    ni = unique(docs["2025 c. 8"], "section-29-8-b")
    check("3(2AA)(c)" in text(ni) and R_AND_D in text(ni) and INSTEAD in text(ni)
          and "on or after 30 October 2024" in text(unique(docs["2025 c. 8"], "section-29-9")),
          "Effective date of replacement reference to R&D relief")
    return dict(added_in_april=first_line, replaced=first_line[start:end],
                lead=first_line[:start].strip() + "—", items=items, ending=remainder,
                following=[timing, old, sentence, last], final_R_and_D_item=changed_once(outgoing, R_AND_D, INSTEAD))

def authority():
    table = ref("table", "ukpga/1999/16/section/132/2025-03-20")
    force = ref("mandatory", "ukpga/2002/23/section/135/2025-03-20")
    for parent, loc in [(table, "132-5"), (force, "135-4")]:
        check("specific or general direction" in text(unique(parent, "section-" + loc)), "Power to make directions")
    check("requiring the use of electronic communications" in first(unique(force, "section-135-1"))
          and "standards of accuracy and completeness" in text(unique(force, "section-135-6")), "Filing power")
    transfer = ref("transfer", "ukpga/2005/11/section/5/2025-03-20")
    check("Commissioners of Inland Revenue" in text(unique(transfer, "section-5-2")), "Transfer of functions")
    together = ref("integrated", FA98 + "section/117/2025-03-20")
    check("as if that Schedule were contained in that Act" in first(unique(together, "section-117-2")),
          "Construction of Schedule 18 with the Management Act")
    returns = ref("returns", S18 + "paragraph/3/2025-03-20")
    changes = ref("amendments", S18 + "paragraph/15/2025-03-20")
    check("by notice require a company to deliver a return" in first(unique(returns, "schedule-18-paragraph-3-1"))
          and "amend its company tax return by notice" in first(unique(changes, "schedule-18-paragraph-15-1")),
          "Separate return and amendment")
    start = ref("start", "ukpga/2024/3/section/7/enacted")
    check("Schedule 6 amends Schedule 18" in first(unique(start, "section-7")), "Schedule 6")
    power = ref("power", "ukpga/2024/3/schedule/6/enacted")
    check("on or after 1 April 2024" in first(unique(power, "schedule-6-paragraph-3-2")), "83WA start")
    as_enacted = number(unique(power, "schedule-6-paragraph-3-1"), "83WA")
    baseline = divisions(as_enacted)
    check("may by regulations specify" in baseline[0] and "time by which" in baseline[2]
          and "invalidity" in baseline[3], "Scope of 83WA")
    readings = {}
    for day, where, folder, name in [
        ("2024-12-31", "part/9D", TRANSITIONS, "fees.xml"),
        ("2025-03-19", "part/9D", "timing/retry", "claims.xml"),
        ("2025-03-20", "part/9D", "timing/evidence", "claims.xml"),
        ("2025-03-20", "paragraph/83WA", DELIVERY, "7.xml"),
        ("2026-12-01", "part/9D", "timing/evidence", "claims-later.xml"),
    ]:
        edition = act(folder, name, S18 + where + "/" + day + "/data.xml")
        clause = unique(edition, "schedule-18-paragraph-83WA")
        check(divisions(clause) == baseline, "New content in 83WA at " + day)
        readings[manifest(folder)[name]["url"]] = "stem and (a)–(c)"
    parallel = ref("companion", S18 + "paragraph/83EA/2025-03-20")
    check("invalid unless" in first(unique(parallel, "schedule-18-paragraph-83EA-1"))
          and "may by regulations specify" in first(unique(parallel, "schedule-18-paragraph-83EA-2")),
          "Contrast the numbered R&D provision")
    return dict(enacted=baseline, readings=readings)


def divisions(node):
    labels = [text(z) for z in node.findall(".//{*}Pnumber")]
    check(labels == ["83WA", "a", "b", "c"], "Unexpected numbering in 83WA")
    lines = legal(node)
    check(len(lines) == 4, "Extra or missing text in 83WA")
    return lines


def conditions(docs):
    base = docs["2003-282"]
    early = docs["2009-3218"]
    revision = docs["2025-172"]
    check("11th March 2025" in first(reg(revision, "1")), "Date of revised treatment")
    check("1st April 2024" in first(reg(docs["2024-320"], "1"))
          and "on or after that date" in text(reg(docs["2024-950"], "1"))
          and "2nd October 2024" in text(reg(docs["2024-950"], "1")), "2024 changes")
    rules = []
    for i, term in enumerate(["first", "second", "third", "fourth"], 3):
        clause = legal(reg(base, "3-" + str(i)))
        check(clause[0].startswith(f"The {term} condition"), "Condition order")
        rules.append(clause)
    check(len(rules[1]) == 4 and "approved method" in "".join(rules[1])
          and "manner in which the information is presented" in rules[2][1]
          and "specific direction" in rules[3][0] and "direction" in first(reg(base, "3-7")), "Condition content")
    change = first(para(early, "8"))
    check("In regulation 3(5)" in change and "Inline XBRL" in change, "Additional examples of form")
    rules[2][0] = changed_once(rules[2][0], "Regulations.", "Regulations" + re.findall("“([^”]+)”", change)[1] + ".")
    check("3(8)" in first(para(early, "11")) and "disregard the return" in text(number(para(early, "9"), "9"))
          and "omit paragraphs (8) and (9)" in first(reg(revision, "5-b")), "Displaced rule on non-compliance")
    scope, deemed = (number(reg(revision, "5-a"), n) for n in ["7A", "7B"])
    check("paragraph (2) or (2A)" in text(scope) and "undermine the purpose" in text(deemed)
          and "reasonable attempt" in text(deemed) and "3(7B)" in first(reg(revision, "6")), "Deemed compliance")
    check("Management Act" in first(reg(base, "5-1")) and "any specific or general direction" in text(reg(base, "5-1"))
          and "Finance Act 2007" in text(reg(docs["2014-489"], "7-b")), "Manner and form")
    check("unless it is accepted by the system" in first(reg(base, "5-4"))
          and "unless the contrary is proved" in text(reg(base, "9-3")), "Acceptance and presumption of time")
    check("conclusively presumed" in first(reg(base, "10-2")) and "if necessary" in first(para(early, "12")),
          "Consequences of using unapproved means")
    accuracy = number(para(early, "13"), "3")
    check(first(accuracy).startswith("A company tax return delivered under regulation 3(2A)")
          and "standards of accuracy and completeness" in text(accuracy), "Return standards")
    return dict(conditions=rules, exceptions=legal(deemed), standards=legal(accuracy))


def directions(guidance):
    def clause(key, date):
        paragraph = guidance[key]
        check("These directions have effect from " + date + "." in paragraph
              and "additional information under " + WA in paragraph
              and "8 December 2010" in paragraph and "Creative Industry amendment" in paragraph
              and "Where permitted by HMRC" in paragraph and "3(7) and 10(3)" in paragraph,
              "Direction scope, commencement or approval")
        line, = [t for t in paragraph.splitlines() if t.startswith("The approved form in which additional information")]
        check("filing product provided by HMRC" in line and "Support your claim for creative industry tax reliefs." in line,
              "Filing product")
        return line
    before = clause("direct24", "1 April 2024")
    after = clause("direct25", "15 April 2025")
    check("hereby revoke" in guidance["direct25"] and "25th March 2024" in guidance["direct25"]
          and changed_once(before, ", and in accordance with the guidance for,", "") == after,
          "Change to the wording of direction 2(d)")
    return {"2024-04-01": before, "2025-04-15": after}

def previous_instruments(docs):
    notes = {}
    for key in ["2024-320", "2024-950", "2025-172", "2026-804"]:
        root = docs[key]
        footnote, = (q for q in root.findall(".//{*}Footnote") if "2003/282" in text(q))
        pointer, = (q for q in root.findall(".//{*}FootnoteRef") if q.get("Ref") == footnote.get("id"))
        if key in ("2024-320", "2024-950"):
            check(pointer in reg(root, ("3" if key == "2024-320" else "4") + "-1").iter(),
                  "Footnote reference on the opening sentence of the amendment")
        notes[key] = text(footnote)
    check("2023/221" in notes["2024-320"] and "813" not in notes["2024-320"]
          and "2023/813" in notes["2024-950"] and "2023/813" in notes["2025-172"]
          and "2023/221, 813" in notes["2026-804"], "Quoted amendment history")
    return notes


def rendered():
    root = act(AREA, "83WA.html", S18 + "paragraph/83WA/2025-03-20")
    seed = "schedule-18-paragraph-83WA"
    body, = [z for z in root.iter() if "LegSnippet" in z.get("class", "").split()
             and any(c.get("id") == seed for c in z.iter())]
    anchors = [z.get("id") for z in body.iter() if z.get("id", "").startswith(seed)]
    check(anchors == [seed, seed, seed + "-a", seed + "-b", seed + "-c"], "Rendered paragraph labels")
    return anchors


# Page numbers are one-based file pages. Preserve identifiers, case and punctuation.
# Ignore differences in line breaks and spaces, including spaces inside words.
PRINTS = {
    "2009-3218": {
        2: ["In regulation 2(1)(a)(iv), after “1998” insert"],
        3: ["Such a person must use electronic communications to deliver a company tax return,",
            "and in doing so need only satisfy the second to fourth of those conditions."],
        5: ["after “approved” insert “, if necessary, ”",
            "A company tax return delivered under regulation 3(2A) by means of electronic communications",
            "must meet standards of accuracy and completeness set by a specific or general direction"],
    },
    "2023-813": {
        2: ["(viii) section 1142A of the Corporation Tax Act 2009, or",
            "(ix) paragraph 83EA(1) of Schedule 18 to the Finance Act 1998; and",
            "It does not apply to any other amendment to a company tax return."],
    },
    "2024-320": {
        2: ["after paragraph (1) (a) (ix), substitute “and” for “or;” and",
            "(x) paragraph 83WA(1) of Schedule 18 to the Finance Act 1998; and",
            "after “paragraph 83EA”, insert “, or paragraph 83WA”",
            "This paragraph also applies to an amendment made on or after 1 April 2024",
            "relevantly amended by S.I. 2009/3218, 2010/2942, 2014/489 and 2023/221"],
    },
    "2024-950": {
        8: ["after paragraph (ix), omit “or”", "after paragraph (x), for “; and” substitute “, or",
            "for the words from “a company” to “1998,” substitute",
            "(c) information provided under paragraph 83WA of Schedule 18 to the Finance Act 1998"],
    },
    "2025-172": {
        1: ["after paragraph (x), omit “or”", "after paragraph (xi), for “; and” substitute “, or",
            "except in relation to value added tax;", "2023/221, 2023/813, 2024/320 and 2024/950"],
        2: ["The conditions mentioned in the relevant paragraph are nevertheless to be treated as satisfied",
            "omit paragraphs (8) and (9)", "are treated under regulation 3(7B) as being satisfied."],
    },
}
ACT_PRINT = "83WA The Commissioners for His Majesty’s Revenue and Customs may"
OUTER = "3 (1) After paragraph 83W of Schedule 18 to FA 1998 insert—"
EARLY = {
    2: ["(iv) Schedule 18 to the Finance Act 1998", "The second condition is that the person uses",
        "The third condition is that any information or payment sent by means of electronic"],
    3: ["includes the manner in which the information is presented",
        "unless it is accepted by the system to which it is delivered."],
    4: ["shall be conclusively presumed not to have resulted in the delivery of that information"],
}


def check_pages(key, pages):
    def project(*readings):
        for (n, expected), reading in zip(pages.items(), readings, strict=True):
            stream = "".join(reading.split())
            for phrase in expected:
                check(stream.count("".join(phrase.split())) == 1, f"{key} page {n}, check {phrase}")
        return list(pages)
    return project


def check_location(raw):
    from contextlib import closing
    import pypdf
    import pypdfium2 as pdfium
    page = pypdf.PdfReader(BytesIO(raw)).pages[146]
    lines = [" ".join(line.split()) for line in page.extract_text(extraction_mode="layout").splitlines()]
    check(lines.count(OUTER) == lines.count(ACT_PRINT) == 1 and lines.index(OUTER) < lines.index(ACT_PRINT),
          "Location of (1) on printed page 141, layout mode")
    with closing(pdfium.PdfDocument(raw)) as file, closing(file[146]) as page, closing(page.get_textpage()) as layer:
        outside = layer.get_text_bounded(70, 488, 515, 504).strip()
        inside = layer.get_text_bounded(70, 445, 515, 462).strip()
        check(outside.count("(1)") == 1 and "After paragraph 83W" in outside and inside == ACT_PRINT,
              "Location of (1) on printed page 141, bounded extraction")


def old_print(raw):
    import pypdf
    file = pypdf.PdfReader(BytesIO(raw))
    # This particular font is exposed as /g3 for space, /g36 for A etc.
    # Do not extend this simple mapping to punctuation or other documents.
    readings = []
    for n in EARLY:
        runs = file.pages[n - 1].extract_text()
        codes = map(int, re.findall(r"/g(\d+)", runs))
        readings.append("".join(chr(value + 29) if 3 <= value <= 97 else "?" for value in codes))
    check_pages("2003-282", EARLY)(*readings)


def prints(inspect):
    rows = {}
    for key, pages in PRINTS.items():
        folder, leaf = (PROCEDURE, "made.pdf") if key == "2024-320" else (AREA, key + ".pdf")
        year, n = key.split("-")
        address = f"uksi/{year}/{n}/pdfs/uksi_{year}{int(n):04d}_en.pdf"
        raw = source(folder, leaf, address)
        if inspect:
            pdf_compare(raw, list(pages), check_pages(key, pages))
        rows[key] = {"pages": pages, "sha256": digest(raw)}
    outer = source(DELIVERY, "8.pdf", "ukpga/2024/3/pdfs/ukpga_20240003_en.pdf")
    oldest = source(AREA, "2003-282.pdf", "uksi/2003/282/pdfs/uksi_20030282_en.pdf")
    if inspect:
        check_location(outer)
        old_print(oldest)
    rows["2024 c. 3"] = {"Act": "Finance Act 2024", "pages": {147: [OUTER, ACT_PRINT]}, "sha256": digest(outer)}
    rows["2003-282"] = {"pages": EARLY, "sha256": digest(oldest)}
    return rows


def verify(inspect=False):
    check(digest((HERE.parent / "protocol.md").read_bytes()) ==
          "83e9c57ebf4f03b68329257c92367d76c4e57d5b52aabe02f80be70911b69eae", "Filing protocol")
    docs = inputs()
    separate_applications(docs)
    return dict(missing=dates_without_consolidation(), catalogue=change_table(docs),
                powers=authority(), numbering=rendered(), history=previous_instruments(docs),
                scope=trace_scope(docs), filing=mandatory(docs), conditions=conditions(docs),
                directions=directions(load()), prints=prints(inspect))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    p.add_argument("--pdf", action="store_true")
    args = p.parse_args()
    body = serial(verify(args.pdf))
    if args.write:
        OUT.write_bytes(body)
    check(OUT.read_bytes() == body, "Delivery study differs")
    print("56 changes from 16 sources, six readings of 83WA and two directions", digest(body))
