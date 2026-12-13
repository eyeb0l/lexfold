"""Replay section 260 against the words directed by Parliament. Offline throughout."""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import date, datetime
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ARCHIVE = HERE / "evidence"
BASE = "https://www.legislation.gov.uk/"
L = "{http://www.legislation.gov.uk/namespaces/legislation}"
M = "{http://www.legislation.gov.uk/namespaces/metadata}"
H = "{http://www.w3.org/1999/xhtml}"
DC = "{http://purl.org/dc/elements/1.1/}"
DCT = "{http://purl.org/dc/terms/}"
CJA = "ukpga/2003/44"
SECTION = CJA + "/section/260/"
CHANGE = "ukpga/2022/36"
DAY = "2025-01-01"
DATES = {
    "2008-before": "2008-11-02", "2008-after": "2008-11-03",
    **{d: d for d in ("2009-03-28", "2009-10-31", "2012-12-02", "2012-12-03")},
    "2015-before": "2015-04-12", "2015-after": "2015-04-13",
    "2020-before": "2020-02-25", "2020-after": "2020-02-26",
    "before": "2022-06-27", "after": "2022-06-28", "historical": DAY, "december": "2026-12-01",
}
SOURCES = {
    **{name: SECTION + day for name, day in DATES.items() if name != "december"},
    "2008-change": "ukpga/2008/4/section/34/enacted",
    "2008-start": "uksi/2008/2712/made",
    "2015-change": "ukpga/2015/2/section/15/enacted",
    "2015-start": "uksi/2015/778/made",
    "insert": "ukpga/2020/3/section/7/enacted",
    "first-start": "ukpga/2020/3/section/10/enacted",
    "change": CHANGE + "/section/47/enacted",
    "extent": CHANGE + "/section/86/enacted",
    "power": CHANGE + "/section/87/enacted",
    "start": "uksi/2022/590/made",
    "parallel": "ukpga/2022/32/section/130/enacted",
    "parallel-start": "ukpga/2022/32/section/208/enacted",
}
SHARED = {
    "december": ("notes/evidence", "s260", SECTION + DATES["december"]),
    "later": ("controls", "s35", "ukpga/2026/2/section/35/enacted"),
    "appointment": ("controls", "order", "uksi/2026/1249/made"),
}
HTML = {key: SECTION + DATES[key] for key in ("before", "after", "historical", "december")}
PRINT = {
    "2008-change": "ukpga/2008/4/pdfs/ukpga_20080004_en.pdf",
    "2015-change": "ukpga/2015/2/pdfs/ukpga_20150002_en.pdf",
    "insert": "ukpga/2020/3/pdfs/ukpga_20200003_en.pdf",
    "change": CHANGE + "/pdfs/ukpga_20220036_en.pdf",
    "start": "uksi/2022/590/pdfs/uksi_20220590_en.pdf",
}
GUIDANCE = ("https://www.gov.uk/government/publications/the-early-removal-scheme-for-foreign-offenders/"
            "criminal-casework-the-early-removal-scheme-ers-accessible")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def one(seq, label):
    found = list(seq)
    check(len(found) == 1, f"Expected one {label}, found {len(found)}")
    return found[0]


def at(node, name):
    return one(node.iterfind(".//*[@id='" + name + "']"), name)


def text(node):
    return " ".join("".join(node.itertext()).split())


def contains(root, key, *words):
    line = text(at(root, key))
    for phrase in words:
        check(phrase in line, "Check " + key + " for " + phrase)


def read(path):
    return json.loads(path.read_bytes())


def saved(directory, filename, path):
    row = read(directory / "manifest.json")[filename]
    url = BASE + path
    check(row["url"] == row.get("effective", url) == url and row["http"] == 200 and
          row["file"] == filename + ".gz" and "failure" not in row, "Check request for " + filename)
    check(datetime.fromisoformat(row["observed"]).utcoffset() is not None, "Undated " + filename)
    data = gzip.decompress((directory / row["file"]).read_bytes())
    check(sha256(data).hexdigest() == row["sha256"], "Digest mismatch for " + filename)
    return data


def document(data, path):
    root = ET.fromstring(data)
    origin = BASE.replace("https:", "http:")
    parts = path.split("/")
    check(root.tag == L+"Legislation" and root.findtext(".//"+DC+"identifier") == origin + path and
          root.get("DocumentURI") == origin + "/".join(parts[:3] + parts[-1:]), "Wrong XML for " + path)
    return root


def load():
    for name in ("protocol", "follow", "earlier"):
        digest, filename = (HERE / (name + ".sha256")).read_text().split()
        check(filename == name + ".md" and sha256((HERE / filename).read_bytes()).hexdigest() == digest,
              "Check design record " + name)
    files = {k+suffix for m, suffix in [(SOURCES, ".xml"), (PRINT, ".pdf"), (HTML, ".html")] for k in m}
    check(set(read(ARCHIVE / "manifest.json")) == files, "Check the local evidence inventory")
    docs = {k: document(saved(ARCHIVE, k+".xml", path+"/data.xml"), path) for k, path in SOURCES.items()}
    for key, (folder, name, path) in SHARED.items():
        docs[key] = document(saved(HERE.parent / folder, name+".xml", path+"/data.xml"), path)
    items = read(ROOT / "data/analysis.json")["summary"]
    for key, key_id in (("whole", CJA), ("interpretation", "ukpga/1978/30")):
        item = one((i for i in items if i["id"] == key_id), key_id)
        data = gzip.decompress((ROOT / "data/raw" / (key_id.replace("/", "-")+".xml.gz")).read_bytes())
        check(sha256(data).hexdigest() == item["sha256"] and item["source"] == BASE+key_id+"/"+DAY+"/data.xml",
              "Check original " + key_id)
        docs[key] = document(data, key_id+"/"+DAY)
    path = CJA+"/"+DAY
    docs["repeat"] = document(saved(HERE.parent/"evidence", "ukpga-2003-44.xml", path+"/data.xml"), path)
    pages = {k: ET.fromstring(saved(ARCHIVE, k+".html", path)) for k, path in HTML.items()}
    pdf = {k: saved(ARCHIVE, k+".pdf", path) for k, path in PRINT.items()}
    check(all(p.startswith(b"%PDF-") for p in pdf.values()), "PDF header")
    return docs, pages, pdf


def section(root, day):
    node = at(root, "section-260")
    group = one((g for g in root.iter(L+"P1group") if node in g), "section 260 group")
    start = group.get("RestrictStartDate")
    end = group.get("RestrictEndDate")
    check(node.get("DocumentURI") == BASE.replace("https:", "http:")+SECTION+day and
          group.get("RestrictExtent") == "E+W" and start and start <= day and (end is None or day < end),
          "Different date or extent at " + day)
    return group


def sentence(root, suffix):
    node = at(root, "section-260-" + suffix)
    check(text(node[0]) == suffix.split("-")[-1], "Printed number at " + suffix)
    return one(node.iter(L+"Text"), "sentence in " + suffix)


def substitute(before, old, new):
    check(old and new and old != new and before.count(old) == 1, "Ambiguous or missing old words")
    return before.replace(old, new, 1)


def quoted(root, key):
    instruction = text(at(root, key))
    return one(re.findall(r'for “([^”]+)” substitute “([^”]+)”', instruction), "word pair at " + key)


def blocks(root):
    """Compare numbering, nesting, words and punctuation in document order."""
    result = []

    def visit(node, labels):
        if node.tag == L+"Text":
            result.append((labels, "text", text(node)))
        elif node.tag in {L+"P1", L+"P2", L+"P3", L+"P4"}:
            level = int(node.tag[-1])
            check(len(node) == 2 and node[0].tag == L+"Pnumber" and node[1].tag == node.tag+"para",
                  "Unexpected structure at " + str(labels))
            path = labels + ((level, text(node[0])),)
            result.append((path, "number", text(node[0])))
            for child in node[1]:
                visit(child, path)
        else:
            raise ValueError("Unhandled block " + node.tag)

    visit(root, ())
    check("".join("".join(line.split()) for _, _, line in result) == "".join(text(root).split()),
          "Words outside numbered blocks")
    return result


def paragraph(root, name):
    return at(root, "section-260-"+name)


def labels(nodes):
    return [text(n[0]) for n in nodes]


def june_pair(docs):
    left, right, change = docs["before"], docs["after"], docs["change"]
    contains(change, "section-47-1", "The Criminal Justice Act 2003 is amended as follows.")
    contains(change, "section-47-2", "Section 260", "as set out in subsections (3) to (8).")
    for n, line in {
        3: "For subsections (1) to (2B) substitute—",
        4: "In subsection (2C), for “Subsections (1) and (2A) do” substitute “Subsection (1) does”.",
        5: "In subsection (4), for paragraph (b) substitute—",
        6: "After subsection (4) insert—",
        7: "Omit subsection (5).",
        8: "In subsection (6), for paragraphs (a) to (c) substitute—",
    }.items():
        check(text(at(change, f"section-47-{n}")[1][0]) == line, f"Instruction {n}")
    parts = {n: one(at(change, f"section-47-{n}").iter(L+"BlockAmendment"), "block") for n in (3,5,6,8)}
    for n, numbers in {3:["1","2"], 5:["b"], 6:["4A","4B"], 8:["a","b"]}.items():
        check(labels(parts[n]) == numbers, f"Replacement numbers in instruction {n}")
    # Edit a copy of the section on 27 June. No address from the later version is used to apply a change.
    draft = deepcopy(at(left, "section-260"))
    body = draft[1]
    check(labels(body) == ["1","2","2A","2B","2C","3","3A","4","5","6","7","8","9"], "June order")
    body[:4] = list(parts[3])
    old, new = quoted(change, "section-47-4")
    before = text(sentence(left, "2C"))
    expected = substitute(before, old, new)
    line = sentence(draft, "2C")
    line.clear()
    line.text = expected
    four = paragraph(draft, "4")[1]
    check(labels(four[1:]) == ["a","b"], "Paragraphs of (4)")
    four[2:] = list(parts[5])
    index = list(body).index(paragraph(draft, "4")) + 1
    body[index:index] = list(parts[6])
    body.remove(paragraph(draft, "5"))
    six = paragraph(draft, "6")[1]
    check(labels(six[1:]) == ["a","b","c"], "Paragraphs of (6)")
    six[1:] = list(parts[8])
    actual = deepcopy(at(right,"section-260"))
    check(labels(actual[1]) == ["1","2","2C","3","3A","4","4A","4B","5","6","7","8","9"], "Later order")
    placeholder = sentence(actual, "5")
    check(set(text(placeholder).split()) == {"."}, "Omitted (5) is not just dots")
    ref = one(paragraph(actual,"5").iter(L+"CommentaryRef"), "omission reference")
    contains(right, ref.get("Ref"), "S. 260(5) omitted", "47(7)")
    actual[1].remove(paragraph(actual, "5"))
    wanted, found = blocks(draft), blocks(actual)
    check(len(found) == len(wanted), "Different block count")
    diffs = [(a, b) for a,b in zip(wanted,found,strict=True) if a != b]
    check(diffs == [((((1,"260"),(2,"2C")), "text", expected),
                     (((1,"260"),(2,"2C")), "text", text(sentence(right,"2C"))))],
          "Revisit all differences in June")
    check(text(section(left, DATES["before"])[0]) == text(section(right, DATES["after"])[0]),
          "Different heading")
    return {"before":before, "removed":old, "replacement":new, "expected":expected,
            "returned":text(sentence(right,"2C")), "number_and_text_blocks":len(found),
            "different_blocks":len(diffs), "controls":["47(3)","47(5)"], "other_instructions":["47(6)","47(7)","47(8)"],
            "omitted_5":"Dots and an omission reference"}


def trace_spans(docs, pair):
    insert = at(docs["insert"], "section-7-5-c")
    check(text(insert[1][0]) == "after subsection (2B) insert—", "Insertion point")
    block = one(insert.iter(L+"BlockAmendment"), "original subsection")
    check(labels(block) == ["2C"] and text(one(block.iter(L+"Text"), "original words")) == pair["before"],
          "Compare with the 2020 insertion")
    check(not docs["2020-before"].findall(".//*[@id='section-260-2C']"), "Unexpected prior provision")
    first = sentence(docs["2020-after"], "2C")
    original = first[0].get("CommentaryRef")
    contains(docs["2020-after"], original, "S. 260(2C) inserted", "7(5)(c)")
    for key in ("2020-after", "before"):
        node = sentence(docs[key], "2C")
        check(text(node) == pair["before"] and len(node) == 1 and node[0].tag == L+"Addition" and
              node[0].get("CommentaryRef") == original, "The pre-change clause has changed")
    changed = sentence(docs["after"], "2C")[0][0].get("CommentaryRef")
    check(pair["removed"].endswith(" do") and
          substitute(pair["before"], pair["removed"][:-3], pair["replacement"]) == pair["returned"],
          "Stopping before ‘do’ no longer explains the difference")
    for key in ("after", "historical", "december", "whole", "repeat"):
        node = sentence(docs[key], "2C")
        check(text(node) == pair["returned"] and len(node) == 2 and
              all(c.tag == L+"Addition" and c.get("CommentaryRef") == original for c in node),
              "Check the two additions at " + key)
        head, tail = node
        check(len(head) == 1 and head[0].tag == L+"Substitution" and head[0].get("CommentaryRef") == changed
              and head[0].text == pair["replacement"] and len(tail) == 0
              and tail.text == "  do" + pair["before"].removeprefix(pair["removed"]),
              "Check the boundary, including two spaces at " + key)
        contains(docs[key], changed, "Words in s. 260(2C) substituted", "47(4)")
        contains(docs[key], original, "S. 260(2C) inserted", "7(5)(c)")
    return [original, changed]


def html_clause(page, name, pair, refs):
    href = "/" + HTML[name] + "/data.xml"
    alternate = one((n for n in page.iter(H+"link") if n.get("type") == "application/xml" and
                     n.get("rel") == "alternate"), "alternate XML link")
    check(alternate.get("href") == href, "Undated HTML")
    number = at(page, "section-260-2C")
    para = one((p for p in page.iter(H+"p") if number in p), "enclosing paragraph")
    check(len(para) == 2 and para[0] is number and text(number).endswith("(2C)") and
          "LegP2Text" in para[1].get("class", "").split(), "HTML paragraph")
    anchors = list(para.iter(H+"a"))
    earlier = name == "before"
    check([a.get("href") for a in anchors] == ["#commentary-"+ref for ref in refs[:1 if earlier else 2]],
          "Check note identities in " + name)
    marks = [text(a) for a in anchors]
    for a, mark in zip(anchors, marks, strict=True):
        check(text(at(page, a.get("href")[1:])).startswith(mark), "Check commentary back-link")
    if earlier:
        check(text(para[1]) == pair["before"]+"]", "Original HTML wording")
    else:
        # Delimiters and the F-number remain in this comparison. Check the XML separately.
        head, tail, closing = para[1]
        check(text(para[1]) == "["+marks[1]+pair["returned"].replace("does", "does]", 1)+"]" and
              text(head) == "["+marks[1]+pair["replacement"]+"]" and
              head[-2].get("class") == "LegSubstitution" and head[-1].get("class") == "LegChangeDelimiter"
              and tail.get("class") == "LegAddition" and tail.text.startswith(" do not ")
              and closing.get("class") == "LegChangeDelimiter", "HTML boundary at " + name)
    return {"requested":DATES[name], "url":BASE+HTML[name]+"#section-260-2C",
            "markers":marks, "text_with_markers":text(para)}


def previous(docs):
    """The earlier leads were chosen after seeing the 27 June text."""
    rows = []
    for key, source, clause, target, note, kind in (
        ("2008", "2008-change", "section-34-4-a", "1", "34(4)(a)", "space before comma"),
        ("2015", "2015-change", "section-15-6", "2B", "15(6)", "extra word before replacement"),
        ("2020", "insert", "section-7-5-a", "1", "7(5)(a)", "initial capital"),
    ):
        left, right = key+"-before", key+"-after"
        old, new = quoted(docs[source], clause)
        before = text(sentence(docs[left], target))
        expected = substitute(before, old, new)
        actual = sentence(docs[right], target)
        shown = text(actual)
        tag = one((e for e in actual.iter(L+"Substitution") if text(e).lower() == new.lower()),
                  "tagged words in " + key)
        contains(docs[right], tag.get("CommentaryRef"), "s. 260("+target+")", note)
        check(expected != shown, "Revisit match in " + key)
        if key == "2008":
            check((old, new) == ("subsections (2) and (3)", "subsection (2)") and
                  before.startswith("Subject to ") and expected == shown.replace(" ,", ",", 1),
                  "2008 spacing")
        elif key == "2015":
            check((old, new) == ("section 246A", "this Chapter") and
                  shown == substitute(before, "246A", new), "2015 boundary")
        else:
            check((old, new) == ("subsection (2)", "subsections (2) and (2C)") and
                  shown == expected[0].upper()+expected[1:], "2020 case")
        rows.append({"effective":DATES[right], "target":"260("+target+")", "instruction":note,
                     "before":before, "removed":old, "replacement":new, "expected":expected,
                     "returned":shown, "difference":kind, "commentary":tag.get("CommentaryRef")})
    # Bound the disappearance of two words. The 2020 substitution itself does not account for it.
    sequence = [k for k,day in DATES.items() if DATES["2008-after"] <= day <= DATES["2020-after"]]
    starts = [section(docs[k], DATES[k]).get("RestrictStartDate") for k in sequence]
    urls = [n.get("title") for n in docs["before"].findall(".//{*}link")
            if n.get("rel") == "http://purl.org/dc/terms/hasVersion"]
    check(list(dict.fromkeys(starts)) == [u for u in urls if DATES["2008-after"] <= u <= DATES["2020-after"]],
          "An intervening section version was missed")
    check(section(docs["2008-after"], DATES["2008-after"]).get("RestrictEndDate") == "2009-03-28",
          "2008 interval")
    for key in sequence[1:-1]:
        node = sentence(docs[key], "1")
        check(text(node) == rows[0]["expected"].removeprefix("Subject to ") and node.text is None and
              node[0].get("CommentaryRef") == rows[0]["commentary"] and
              text(node[0]) == rows[0]["replacement"], "Trace of ‘Subject to’ in " + key)
    contains(docs["2009-03-28"], "c19241661", "260(3A) inserted", "Sch. 16 para. 225")
    check(text(sentence(docs["before"], "2B")) == rows[1]["returned"] and
          text(sentence(docs["before"], "1")) == rows[2]["returned"], "Unexpected later words")
    return {"instructions":rows, "trace":[{"requested":DATES[k], "section_start":start,
            "opening":text(sentence(docs[k], "1")).split(",")[0].strip()} for k,start in zip(sequence, starts, strict=True)]}


def calendar(prison, country):
    """Only the two time conditions. Assume qualifying events and a later return."""
    check(prison <= country, "A departure from the UK cannot precede this prison removal")
    return {"leaves_prison":prison.isoformat(), "leaves_uk":country.isoformat(),
            "schedule_2_para_9_time":country < date(2022,6,28),
            "new_section_261_a_time":prison >= date(2022,6,28),
            "if_saving_uses_prison_date":prison < date(2022,6,28)}


def legal_checks(docs):
    """Pin the specific words on which the accompanying reading depends."""
    for source, node, phrases in [
        ("2008-change", "section-34-3", ["Section 260"]),
        ("2008-change", "section-34-4", ["In subsection (1)"]),
        ("2008-start", "article-2", ["Subject to articles 3 and 4", "3rd November 2008"]),
        ("2008-start", "schedule-paragraph-5", ["Section 34(1), (3), (4)(a)", "subsection (6)"]),
        ("2015-change", "section-15-6", ["In section 260(2B)"]),
        ("2015-start", "article-3", ["Subject to Schedule 2", "13th April 2015"]),
        ("2015-start", "schedule-1-paragraph-11", ["Section 15 "]),
        ("insert", "section-7-5", ["In section 260"]),
        ("insert", "section-7-5-a", ["in subsection (1)"]),
        ("first-start", "section-10-1", ["England and Wales only", "sections 2, 5, 6 and 7."]),
        ("first-start", "section-10-4", ["comes into force on the day on which it is passed."]),
        ("extent", "section-86-2", ["same extent within the United Kingdom as the provision"]),
        ("power", "section-87-1", ["Subject to subsections (3) to (5)", "appoints by regulations"]),
        ("start", "regulation-1-2", ["“the appointed day” means 28th June 2022"]),
        ("start", "regulation-1-4", ["Paragraph 24 of Schedule 1 and paragraph 9 of Schedule 2",
                                     "extend to England and Wales only."]),
        ("start", "regulation-2", ["coming into force", "Schedule 1 is 28th June 2022."]),
        ("start", "regulation-3", ["Schedule 2", "transitional and saving provisions", "has effect."]),
        ("start", "schedule-1-paragraph-24", ["Section 47", "Schedule 8"]),
        ("start", "schedule-2-paragraph-9", ["Section 47", "Schedule 8", "do not apply",
                                                "from the United Kingdom under section 260", "before the appointed day."]),
        ("after", "section-260-4-a", ["only for the purpose of enabling", "remove him from the United Kingdom"]),
        ("after", "section-260-9", ["Subsection (2C) does not affect", "removed from prison under this section",
                                    "before subsection (2C) came into force"]),
        ("after", "section-260-9-b", ["subsection (5) is to be read as including reference to section 247A."]),
        ("change", "section-47-9", ["For section 261 substitute", "removed from prison under section 260 on or after",
                                    "removed from the United Kingdom following that removal from prison", "returns to the United Kingdom"]),
        ("whole", "section-261", ["removed from prison under section 260 on or after", "that removal from prison"]),
        ("interpretation", "section-16", ["unless the contrary intention appears", "previous operation",
                                           "liability acquired, accrued or incurred"]),
        ("later", "section-35-1-d", ["in subsection (9) omit from", "to the end of that subsection"]),
        ("appointment", "regulation-2", ["Section 35", "comes into force on 12th February 2027."]),
    ]:
        contains(docs[source], node, *phrases)
    check(one(docs["first-start"].iter(M+"EnactmentDate"), "2020 enactment").get("Date") == "2020-02-26",
          "2020 enactment date")
    check(labels(at(docs["later"], "section-35-1")[1][1:]) == list("abcd"), "Review the 2026 instructions")
    first = date(2022, 6, 27)
    appointed = date(2022, 6, 28)
    examples = [calendar(first, first), calendar(first, appointed), calendar(appointed, appointed)]
    return {"territory":"England and Wales", "inserted":"2020-02-26", "substituted":appointed.isoformat(),
            "examples":examples, "further_appointment":"2027-02-12"}


def operations(paragraph, actions):
    """Record whether each direction actually found its target, even if the end text vanishes."""
    steps = []
    for action in actions:
        found = paragraph is not None
        if action == "omit":
            paragraph = None
        elif action == "insert":
            if found:
                paragraph = substitute(paragraph, "244,", "244, 244ZA,")
        else:
            raise ValueError("Unknown operation")
        steps.append({"action":action, "target_present":found})
    return {"steps":steps, "end_text":paragraph}


def parallel(docs):
    parallel, start = docs["parallel"], docs["parallel-start"]
    contains(parallel, "section-130-4", "In section 260(5)", "after “244,” insert “244ZA,”.")
    contains(parallel, "section-130-3", "is not a prisoner to whom section 244A, 246A or 247A applies")
    contains(start, "section-208-5", "end of the period of two months beginning with the day on which this Act is passed")
    contains(start, "section-208-5-m", "sections 130 and 131;")
    enactment = one(start.iter(M+"EnactmentDate"), "2022 enactment").get("Date")
    check(enactment == "2022-04-28", "Date of passage")
    contains(start, "section-208-6", "transitional, transitory or saving provision")
    effect = one((n for n in docs["after"].iter(M+"UnappliedEffect")
                  if n.get("AffectingURI") == "http://www.legislation.gov.uk/id/ukpga/2022/32" and
                  n.get("AffectingProvisions") == "s. 130(4)" and n.get("AffectedProvisions") == "s. 260(5)"),
                 "parallel instruction")
    entry = one(effect.iter(M+"InForce"), "parallel date")
    check(entry.get("Date") == DATES["after"] and entry.get("Qualification") == "wholly in force"
          and effect.get("RequiresApplied") == "false", "Check the publisher's two labels")
    original = text(sentence(docs["before"], "5"))
    intermediate = substitute(original, "244,", "244, 244ZA,")
    check("244, 244ZA, 244ZB," in intermediate and "244ZA," not in original, "Parallel insertion")
    paths = [operations(original, order) for order in (("insert","omit"),("omit","insert"))]
    check(all(p["end_text"] is None for p in paths) and
          [p["steps"][1]["target_present"] for p in paths] == [True,False], "Order sensitivity")
    return {"date":entry.get("Date"), "effect_id":effect.get("EffectId"), "publisher_requires_applied":False,
            "before":original, "insert_first":intermediate, "operations":paths,
            "qualification":"Mechanical order only, without the saving."}


def print_checks(docs):
    """Recreate the quoted blocks from the ordered text and number elements."""
    def printed(node):
        return "".join("("+s+")" if kind == "number" else s for _,kind,s in blocks(node))

    def quotation(source, number):
        block = one(at(docs[source],number).iter(L+"BlockAmendment"), "amendment for print")
        return "“"+"".join(printed(n) for n in block)+"”"

    return {
        "2008-change": {
            36:["Section 260 (early removal of prisoners liable to removal from United Kingdom) is amended",
                "(4) In subsection (1) (the power of removal)—"],
            37:[printed(at(docs["2008-change"], "section-34-4-a"))],
        },
        "2015-change": {
            23:[printed(at(docs["2015-change"], "section-15-6"))],
            98:["95 Commencement", "the Lord Chancellor or the Secretary of State may appoint by order",
                "96 Extent", "An amendment or repeal made by this Act has the same extent as the provision"],
            110:["8 In section 260(2B)", "after “Board” insert “or a recall adjudicator”."],
        },
        "insert": {
            11:[printed(at(docs["insert"],"section-7-5-a")), "(c) after subsection (2B) insert—",
                quotation("insert","section-7-5-c"), "before subsection (2C) came into force and in such a case—"],
            12:["(b) subsection (5) is to be read as including reference to section 247A."],
            14:["(b) sections 2, 5, 6 and 7.", "(4) This Act comes into force on the day on which it is passed."],
        },
        "change": {
            61:["47 Prisoners liable to removal from the United Kingdom",
                "(3) For subsections (1) to (2B) substitute—", quotation("change","section-47-3"),
                printed(at(docs["change"],"section-47-4")), "(5) In subsection (4), for paragraph (b) substitute—",
                quotation("change","section-47-5"), "(6) After subsection (4) insert—"],
            62:[quotation("change","section-47-6"), "(7) Omit subsection (5).",
                "(8) In subsection (6), for paragraphs (a) to (c) substitute—", quotation("change","section-47-8"),
                "has been removed from prison under section 260 on or after the day on which section 47"],
            93:["86 Extent", "Any amendment, repeal or revocation made by this Act has the same extent"],
            94:["87 Commencement", "such day as the Secretary of State appoints by regulations."],
        },
        "start": {
            1:["(4) Paragraph 24 of Schedule 1 and paragraph 9 of Schedule 2 extend to England and Wales only.",
               "2. The day appointed for the coming into force of the provisions of the 2022 Act listed in Schedule 1 is 28th June 2022."],
            3:["24. Section 47 (prisoners liable to removal from the United Kingdom) and Schedule 8"],
            5:["9. Section 47 (prisoners liable to removal from the United Kingdom) of, and Schedule 8",
               "do not apply in respect of the removal of a prisoner from the United Kingdom under section 260",
               "United Kingdom)(a) before the appointed day."],
            6:["and therefore saves the previous version of section 261 of that Act"],
        },
    }


def printed_page(page, expected, name):
    # PDF text readers can add spaces inside words. Enforce case, punctuation, order and multiplicity.
    raw, end = "".join(page.split()), 0
    for phrase in expected:
        token = "".join(phrase.split())
        check(token and raw.count(token) == 1 and raw.index(token) >= end, "Check "+name+" at "+phrase[:64])
        end = raw.index(token) + len(token)


def read_print(pdf, tests):
    from pypdf import PdfReader
    import pypdfium2

    for source, pages in tests.items():
        reader = PdfReader(io.BytesIO(pdf[source]))
        second = pypdfium2.PdfDocument(pdf[source])
        try:
            check(len(reader.pages) == len(second), "Reader page counts for "+source)
            for number, expected in pages.items():
                label = source + " physical page " + str(number)
                printed_page(reader.pages[number-1].extract_text(), expected, "pypdf "+label)
                page = second[number-1]
                try:
                    words = page.get_textpage()
                    try:
                        printed_page(words.get_text_bounded(), expected, "PDFium "+label)
                    finally:
                        words.close()
                finally:
                    page.close()
        finally:
            second.close()


def analyse(docs, pages):
    editions = {}
    for key, day in {**DATES, "whole":DAY, "repeat":DAY}.items():
        root = docs[key]
        group = section(root, day)
        editions[key] = {"requested":day, "location":root.findtext(".//"+DC+"identifier").replace("http:","https:"),
                         "valid":root.findtext(".//"+DCT+"valid"), "section_start":group.get("RestrictStartDate"),
                         "section_end":group.get("RestrictEndDate")}
    for k in ("2008","2015","2020","2022"):
        prefix = "" if k == "2022" else k+"-"
        a, b = (editions[prefix+s] for s in ("before","after"))
        check(a["section_end"] == b["section_start"] == b["requested"], "Version boundary for "+k)
    june = june_pair(docs)
    refs = trace_spans(docs, june)
    for key in ("whole", "repeat"):
        check(blocks(at(docs[key],"section-260")) == blocks(at(docs["historical"],"section-260")),
              "Section and complete edition do not agree")
    return {
        "substitution":june, "notes":refs, "editions":editions,
        "html":{k:html_clause(page, k, june, refs) for k,page in pages.items()},
        "earlier":previous(docs), "parallel":parallel(docs), "dates":legal_checks(docs),
        "instructions":{k:BASE+path for k,path in SOURCES.items() if k not in DATES},
        "additional_readings":{**{k:BASE+path for k,(_,_,path) in SHARED.items() if k not in DATES},
                               "interpretation":BASE+"ukpga/1978/30/section/16/"+DAY,
                               "explanatory_notes":BASE+"ukpga/2022/36/pdfs/ukpgaen_20220036_en.pdf#page=62",
                               "armed_forces":BASE+"ukpga/2006/52/pdfs/ukpga_20060052_en.pdf#page=329",
                               "guidance":GUIDANCE},
        "print":{k:{"url":BASE+PRINT[k], "physical_pages":list(pages)} for k,pages in print_checks(docs).items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="check listed pages with pypdf and PDFium")
    parser.add_argument("--write", action="store_true", help="regenerate the reviewed comparison")
    opts = parser.parse_args()
    docs, pages, pdf = load()
    results = analyse(docs, pages)
    if opts.pdf:
        checks = print_checks(docs)
        read_print(pdf, checks)
        print(f"Two readers agreed with the specified extracts on {sum(map(len, checks.values()))} PDF pages.")
    filename = HERE/"results.json"
    if opts.write:
        filename.write_text(json.dumps(results, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    check(results == read(filename), "Revisit the saved comparison")
    pair = results["substitution"]
    print(f"June 2022, six instructions, {pair['different_blocks']} difference in "
          f"{pair['number_and_text_blocks']} number and text blocks. Checked {len(pages)} HTML versions.")


if __name__ == "__main__":
    main()
