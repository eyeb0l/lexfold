"""Offline comparison of ITEPA 2003 s 675 with the two allowance amendments."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from copy import deepcopy
import csv
from dataclasses import dataclass
from datetime import datetime
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
from itertools import combinations, product
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "data"
EVIDENCE = HERE / "evidence"
PROTOCOL = "e3db00d4ccb16d80feae60769afb5dc0abfc1661bfd29765e2f30c98a14768dc"
PUBLIC = "https://www.legislation.gov.uk/"
URI = "http://www.legislation.gov.uk/"
L = "{http://www.legislation.gov.uk/namespaces/legislation}"
M = "{http://www.legislation.gov.uk/namespaces/metadata}"
H = "{http://www.w3.org/1999/xhtml}"
DC = "{http://purl.org/dc/elements/1.1/}"
DCT = "{http://purl.org/dc/terms/}"
ACT = "ukpga/2003/1"
TITLE = "Income Tax (Earnings and Pensions) Act 2003"
SEC = ACT + "/section/675"
DAY = "2025-01-01"
WHOLE = "ukpga-2003-1.xml"
VERSIONS = ["2003-04-06", "2005-12-05", "2013-04-29", "2017-04-01", "2017-09-27"]
DATES = {
    "original": "enacted", "first-version": VERSIONS[0], "second-version": VERSIONS[1],
    "before": "2013-04-28", "first": VERSIONS[2], "year": "2016-12-31",
    "A1-eve": "2017-03-31", "A1-start": VERSIONS[3], "eve": "2017-09-26",
    "next": VERSIONS[4], "frozen": DAY, "december": "2026-12-13",
}
NARROW = {"nested": ("2", "enacted"), "rest": ("1", DAY), "ni": ("2", DAY)}
SCOPES = {
    "1": "In sections 671 to 674, except in relation to Northern Ireland—",
    "2": "In sections 671 to 674, in relation to Northern Ireland—",
}
GB = "uksi/2013/630"
RULE = "nisr/2016/236"
CIVIL = "uksi/2005/3229"
WELFARE = "uksi/2017/338"
OPERATIONS = {
    "civil1": (CIVIL + "/regulation/167/a", "Words in s. 675(1) substituted", "Substitution"),
    "civil2": (CIVIL + "/regulation/167/b", "Words in s. 675(2) substituted", "Substitution"),
    "replace": (GB + "/regulation/16/4", "Words in s. 675(1) substituted", "Substitution"),
    "a1": (WELFARE + "/regulation/14", "S. 675(A1) inserted", "Addition"),
    "omit": (RULE + "/regulation/12/3/a", "Words in s. 675(2) omitted", "CommentaryRef"),
    "insert": (RULE + "/regulation/12/3/b", "Words in s. 675(2) inserted", "Addition"),
}
LABELS = ("contribution-based jobseeker’s allowance", "income-based jobseeker’s allowance")
PAIR = " and ".join("“" + label + "”" for label in LABELS)
AMENDMENTS = {
    "first-couples": CIVIL + "/regulation/167/made", "gb": GB + "/regulation/16/made",
    "tax14": WELFARE + "/regulation/14/made", "rule": RULE + "/regulation/12/made",
}
PDF = {
    "gb": (GB + "/pdfs/uksi_20130630_en.pdf", 6),
    "rule": (RULE + "/pdfs/nisr_20160236_en.pdf", 4),
    "slip": (ACT + "/pdfs/ukpgacs_20030001_en.pdf", 1),
    "rule-slip": (RULE + "/pdfs/nisrcs_20160236_en.pdf", 1),
}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def one(values, why):
    rows = list(values)
    check(len(rows) == 1, f"Expected one {why}, got {len(rows)}")
    return rows[0]


def at(node, identifier):
    return one(node.iterfind(".//*[@id='" + identifier + "']"), identifier)


def words(node):
    return " ".join("".join(node.itertext()).split())


def read(path):
    return json.loads(path.read_bytes())


def saved(folder, name, path):
    receipt = read(folder / "manifest.json")[name]
    url = PUBLIC + path
    check(receipt["url"] == receipt.get("effective", url) == url and receipt["http"] == 200
          and "failure" not in receipt and receipt["file"] == name + ".gz", "Request for " + name)
    check(datetime.fromisoformat(receipt["observed"]).utcoffset() is not None, "Undated " + name)
    raw = gzip.decompress((folder / receipt["file"]).read_bytes())
    check(sha256(raw).hexdigest() == receipt["sha256"] and receipt.get("bytes", len(raw)) == len(raw),
          "Digest or size of " + name)
    return raw


def document(raw, path):
    root = ET.fromstring(raw)
    parts = path.split("/")
    check(root.tag == L + "Legislation" and root.findtext(".//" + DC + "identifier") == URI + path
          and root.get("DocumentURI") == URI + "/".join(parts[:3] + parts[-1:]),
          "Wrong XML for " + path)
    return root


def load():
    check(sha256((HERE / "protocol.md").read_bytes()).hexdigest() == PROTOCOL, "Study protocol")
    paths = {**AMENDMENTS, **{key: SEC + "/" + day for key, day in DATES.items()},
             **{k: f"{SEC}/{n}/{day}" for k, (n, day) in NARROW.items()}}
    docs = {key: document(saved(EVIDENCE, key + ".xml", path + "/data.xml"), path)
            for key, path in paths.items()}
    pages = {key: ET.fromstring(saved(EVIDENCE, key + ".html", paths[key]))
             for key in ("eve", "frozen", "december")}
    prints = {key: saved(EVIDENCE, key + ".pdf", path) for key, (path, _) in PDF.items()}
    check(all(pdf.startswith(b"%PDF-") for pdf in prints.values()), "PDF signature")
    for key, slip in (("original", "slip"), ("rule", "rule-slip"), ("gb", None),
                      ("first-couples", None), ("tax14", None)):
        links = [n.get("URI") for n in docs[key].iter(M + "CorrectionSlip")]
        check(links == ([URI + PDF[slip][0]] if slip else []), "Check correction slips on " + key)
    path = ACT + "/" + DAY
    original = one((r for r in read(DATA / "analysis.json")["summary"] if r["id"] == ACT), "ITEPA record")
    pair = {"archive": gzip.decompress((DATA / "raw" / (WHOLE + ".gz")).read_bytes()),
            "repeat": saved(HERE.parent / "sameday/evidence", WHOLE, path + "/data.xml")}
    digests = {k: sha256(raw).hexdigest() for k, raw in pair.items()}
    check(original["sha256"] == digests["archive"] != digests["repeat"]
          and original["source"] == PUBLIC + path + "/data.xml", "Check the two whole-Act sources")
    docs.update({key: document(raw, path) for key, raw in pair.items()})
    return docs, pages, prints, digests


def children(node, *expected):
    check([x.tag for x in node] == [L + tag for tag in expected]
          and not (node.text or "").strip() and not any((x.tail or "").strip() for x in node),
          f"Unexpected child or stray words at {node.get('id', node.tag)}")


def numbered(node, level, label):
    tag = f"P{level}"
    children(node, "Pnumber", tag + "para")
    check(node.tag == L + tag and words(node[0]) == label, "Number at " + label)
    return node[1]


def list_texts(node):
    check(node.tag == L + "UnorderedList" and node.get("Class") == "Definition"
          and node.get("Decoration") == "none" and len(node), "Not a definition list")
    children(node, *(["ListItem"] * len(node)))
    lines = []
    for item in node:
        children(item, "Para")
        children(item[0], "Text")
        lines.append(item[0][0])
    return lines


def a1_lines(node):
    para = numbered(node, 2, "A1")
    children(para, "Text", "P3", "P3")
    for child, label in zip(para[1:], "ab", strict=True):
        children(numbered(child, 3, label), "Text")
    return [node[0], para[0], para[1][0], para[1][1][0], para[2][0], para[2][1][0]]


def commentary(root, key, kind):
    node = at(root, key)
    check(node.tag == L + "Commentary" and node.get("Type") == "F", "Expected textual amendment")
    cite = one(node.iter(L + "Citation"), "amending instrument")
    link = one((c for c in node.iter(L + "CitationSubRef") if c.get("Operative") == "true"),
               "operative direction")
    op = one((op for op, (path, phrase, type_) in OPERATIONS.items()
              if link.get("URI") == URI + "id/" + path and words(node).startswith(phrase + " ")
              and type_ == kind and cite.get("URI") == URI + "id/" + path.split("/regulation/")[0]
              and link.get("CitationRef") == cite.get("id")), "linked operation")
    return op, {"id": key, "note": words(node), "operative": link.get("URI").replace("http:", "https:")}


@dataclass
class Reading:
    layout: str
    a1: list[str]
    stems: dict[str, str]
    rows: dict[str, list[str]]
    marks: dict[str, list[str]]
    notes: dict[str, dict]
    changes: dict[str, set[str]]

    def live(self):
        return {s: [row for row in rows if row != "..."] for s, rows in self.rows.items()}


def extract(root, day, narrow=None):
    """Follow the actual sequence of blocks. Do not search for a term or borrow a distant list."""
    def address(node, suffix):
        check(node.get("id") == "section-675" + suffix.replace("/", "-")
              and node.get("IdURI") == URI + "id/" + SEC + suffix
              and node.get("DocumentURI") == URI + SEC + suffix + "/" + day, "Section identity " + suffix)

    sec = at(root, "section-675")
    group = one((g for g in root.iter(L + "P1group") if sec in g), "section group")
    children(group, "Title", "P1")
    check(words(group[0]) == "Interpretation" and not len(group[0]), "Section heading")
    address(sec, "")
    block = at(root, "part-10-chapter-4-crossheading-jobseekers-allowance")
    check(group in block and all(n.get("RestrictExtent") in (None, "E+W+S+N.I.")
                                  and not n.get("AltVersionRefs") and not n.get("Status")
                                  for n in (block, group)), "Review cross-heading or section variant")
    check(not any(set(n.attrib) & {"AltVersionRefs", "RestrictExtent", "RestrictStartDate",
                                  "RestrictEndDate", "Status"} for n in sec.iter()),
          "Review territorial, date or status variation within section 675")
    body = numbered(sec, 1, "675")
    check(not len(sec[0]), "Marked section number")
    labels = [narrow] if narrow else ["1", "2"]
    a1 = not narrow and day != "enacted" and day >= VERSIONS[3]
    nested = day == "enacted"
    following = not nested and not narrow
    kinds = (["P2"] if a1 else []) + (["P2", "UnorderedList"] if following else ["P2"]) * len(labels)
    children(body, *kinds)
    result = Reading("nested" if nested else "following" if following else "absent",
                     [], {}, {}, {}, {}, {})

    def line(node, location):
        value = words(node)
        check(value and all(n.tag in {L + t for t in ("Term", "Acronym", "CommentaryRef",
                                                      "Addition", "Substitution")} and len(n) == 0
                            for n in node), "Unexpected inline at " + location)
        markers = [n for n in node if n.tag in {L + "CommentaryRef", L + "Addition", L + "Substitution"}]
        if markers:
            kind, ref, change = one({(n.tag[len(L):], n.get("CommentaryRef") or n.get("Ref"),
                                      n.get("ChangeId")) for n in markers}, "edit at " + location)
            check(len(markers) == len(node) and ref, "Mixed marked and unmarked text at " + location)
            if kind == "CommentaryRef":
                check(len(node) == 1 and not words(node[0]) and (node[0].tail or "").strip() == "..."
                      and value == "..." and not change, "Unexpected omission at " + location)
            else:
                check(change and change.startswith(ref + "-") and not (node.text or "").strip()
                      and all(not (x.tail or "").strip() for x in node), "Partial edit at " + location)
            op, note = commentary(root, ref, kind)
            check(result.notes.setdefault(op, note) == note, "Conflicting references for " + op)
            result.marks.setdefault(op, []).append(location)
            if change:
                result.changes.setdefault(op, set()).add(change)
        elif value == "...":
            check(day == DATES["december"] and location in {"1/2", "1/4"} and len(node) == 0,
                  "Unexplained dots at " + location)
            result.marks.setdefault("bare_dots", []).append(location)
        return value

    if a1:
        result.a1 = [line(n, f"A1/{i}") for i, n in enumerate(a1_lines(body[0]), 1)]
        address(body[0], "/A1")
        for label, child in zip("ab", body[0][1][1:], strict=True):
            address(child, "/A1/" + label)
    cursor = int(a1)
    for number in labels:
        sub = body[cursor]
        address(sub, "/" + number)
        para = numbered(sub, 2, number)
        check(not len(sub[0]), "Marked subsection number")
        children(para, *(["Text", "UnorderedList"] if nested else ["Text"]))
        result.stems[number] = line(para[0], number + "/stem")
        check(result.stems[number] == SCOPES[number], "Scope at " + number)
        if nested or following:
            nodes = list_texts(para[1] if nested else body[cursor + 1])
            result.rows[number] = [line(n, f"{number}/{i}") for i, n in enumerate(nodes, 1)]
        cursor += 2 if following else 1
    return result, group


def quoted(block, size):
    children(block, "UnorderedList")
    rows = list_texts(block[0])
    check(len(rows) == size and all(n.tag == L + "Acronym" for row in rows for n in row),
          "Replacement block")
    return [words(row) for row in rows]


def footnote(root, stem, instrument):
    ref = one(stem.iter(L + "FootnoteRef"), "footnote pointer")
    note = at(root, ref.get("Ref"))
    check(note.tag == L + "Footnote" and any(n.get("URI") == URI + "id/" + instrument
                                            for n in note.iter(L + "Citation")), "Footnote citation")
    return words(note)


def instructions(docs):
    """Read the quoted payloads separately from punctuation, footnotes and directions."""
    def regulation(key, n):
        root = docs[key]
        node = at(root, "regulation-" + n)
        group = one((g for g in root.iter(L + "P1group") if node in g), key + " group")
        check(TITLE in words(group[0]) or key == "rule" and TITLE.removesuffix(" 2003") in words(group[0]),
              "Wrong Act in heading of " + key)
        return numbered(node, 1, n)

    both = regulation("first-couples", "167")
    children(both, "Text", "P3", "P3")
    check(words(both[0]) == "In section 675 (interpretation) —", "2005 section")
    couples = {}
    for number, label, node in zip("12", "ab", both[1:], strict=True):
        part = numbered(node, 3, label)
        children(part, "Text", "BlockAmendment", "AppendText")
        check(words(part[0]) == f"in subsection ({number}), for the definitions of “married couple” "
              "and “unmarried couple” substitute —", "2005 target " + label)
        couples[number] = quoted(part[1], 1)[0]
        check(couples[number].startswith("“couple” has the same meaning as in "), "2005 definition")

    welfare = regulation("tax14", "14")
    children(welfare, "Text", "BlockAmendment", "AppendText")
    check(words(welfare[0]) == "In Section 675 (interpretation), before subsection (1) insert—"
          and words(welfare[2]) == ".", "Position of (A1)")
    children(welfare[1], "P2")
    a1 = [words(n) for n in a1_lines(welfare[1][0])]

    gb = regulation("gb", "16")
    rule = regulation("rule", "12")
    for parent, key, numbers, instruction in [
        (gb, "gb", "1234", "as follows."),
        (rule, "rule", "123", "in accordance with paragraphs (2) and (3)."),
    ]:
        children(parent, *(["P2"] * len(numbers)))
        for node, n in zip(parent, numbers, strict=True):
            numbered(node, 2, n)
        check(words(parent[0][1]) == "The " + TITLE + " is amended " + instruction
              and footnote(docs[key], parent[0][1], ACT).startswith("2003 c.1"),
              "Target Act in " + key)
        check(all("675" not in words(node) for node in parent[1:-1]), "Another direction on 675")
    sub = gb[3][1]
    children(sub, "Text", "BlockAmendment", "AppendText")
    check(words(sub[0]) == "In section 675(1) (interpretation), for the definitions of " + PAIR
          + " substitute—" and words(sub[2]) == ".", "2013 target or substitution")
    replace = quoted(sub[1], 2)
    direction = rule[2][1]
    children(direction, "Text", "P3", "P3")
    omit, put = numbered(direction[1], 3, "a"), numbered(direction[2], 3, "b")
    children(omit, "Text")
    children(put, "Text", "BlockAmendment", "AppendText", "BlockAmendment", "AppendText")
    check(words(direction[0]) == "In section 675(2) (interpretation)—"
          and words(omit[0]) == "omit the definitions of " + PAIR + ";"
          and words(put[0]) == "in the appropriate places insert—"
          and [words(put[i]) for i in (2, 4)] == ["; and", "."], "2016 target, omission or insertion")
    insert = quoted(put[1], 1) + quoted(put[3], 1)
    for old, new, label in zip(replace, insert, LABELS, strict=True):
        check(all(s.startswith(f"“{label}” means ") and s.endswith(";") for s in [old, new])
              and "claimant’s satisfying" in old and "claimant satisfying" in new, "Allowance formula")
    check("section 2 of JSA 1995;" in replace[0] and "section 3 of JSA 1995" in replace[1]
          and "section 1(2B) of JSA 1995" in replace[1] and "Article 4 of the JS(NI)O 1995;" in insert[0]
          and "Article 5 of the JS(NI)O 1995" in insert[1] and "Article 3(2B) of the JS(NI)O 1995" in insert[1],
          "References in replacement text")
    notes = {"2013": footnote(docs["gb"], sub[0], CIVIL),
             "2016": footnote(docs["rule"], direction[0], CIVIL),
             "2017": footnote(docs["tax14"], welfare[0], GB)}
    check(notes["2013"] == "Section 675 was amended by S.I. 2005/3229."
          and notes["2016"] == "Section 675 was amended by regulation 167 of S.I. 2005/3229"
          and notes["2017"] == notes["2016"] + " and regulation 16 of S.I. 2013/630.",
          "Amendment histories in the footnotes")
    return {"couples": couples, "a1": a1, "replace": replace, "insert": insert, "footnotes": notes}


def defined(row):
    """Only the labels defined at the start, never a quotation in the formula."""
    match = re.match(r'^(“[^”]+”(?: and “[^”]+”)?) (?:mean|means|have|has) ', row)
    check(match, "Unrecognised definition: " + row[:50])
    return tuple(re.findall("“([^”]+)”", match[1]))


def affected(rows, names):
    hits = [(i, terms) for i, terms in enumerate(map(defined, rows)) if set(terms) & set(names)]
    check(tuple(name for _, group in hits for name in group) == names, "Missing, repeated or extra labels")
    indices = [i for i, _ in hits]
    check(indices == list(range(indices[0], indices[-1] + 1)), "Non-contiguous replacement")
    return slice(indices[0], indices[-1] + 1)


def interleave(survivors, insertions):
    """All placements in the receiving list, holding each input's internal order fixed."""
    size = len(survivors) + len(insertions)
    for selected in combinations(range(size), len(insertions)):
        old, new = iter(survivors), iter(insertions)
        yield [i + 1 for i in selected], [next(new if i in selected else old) for i in range(size)]


def alternatives(before, insert, actual):
    cases = []
    for omit, put in product("12", repeat=2):
        draft = deepcopy(before)
        del draft[omit][affected(draft[omit], LABELS)]
        trials, matches, unordered = 0, [], 0
        for positions, rows in interleave(draft[put], insert):
            trial = {**draft, put: rows}
            trials += 1
            if trial == actual:
                matches.append(positions)
            if all(Counter(trial[k]) == Counter(actual[k]) for k in SCOPES):
                unordered += 1
        cases.append({"omission_after": omit, "insertion_after": put, "placements": trials,
                      "matching_positions": matches, "matches_ignoring_order_within_lists": unordered})
    check([(c["omission_after"], c["insertion_after"], c["matching_positions"])
           for c in cases if c["matching_positions"]] == [("1", "1", [[2, 3]])]
          and [c["matches_ignoring_order_within_lists"] for c in cases] == [6, 0, 0, 0],
          "Reconsider placement models")
    return cases


def reconstruct(original, edits):
    """Work forward from enactment without using the later responses as a template."""
    civil = deepcopy(original)
    for number, source in (("1", "section 1(4) of JSA 1995;"), ("2", "Article 3(4) of JS(NI)O 1995;")):
        rows = civil[number]
        check(len(rows) == 3 and rows[1] == PAIR + " have the same meaning as in " + source
              and defined(rows[0]) == ("age-related amount", "applicable amount"), "Original list " + number)
        rows[affected(rows, ("married couple", "unmarried couple"))] = [edits["couples"][number]]
    first = deepcopy(civil)
    first["1"][affected(first["1"], LABELS)] = edits["replace"]
    directed = deepcopy(first)
    # Place the new entries at the vacated point for a concrete illustration only.
    old = affected(directed["2"], LABELS)
    del directed["2"][old]
    directed["2"][old.start:old.start] = edits["insert"]
    return civil, first, directed


def metadata(root, group, day, key):
    start, end = group.get("RestrictStartDate"), group.get("RestrictEndDate")
    extent = group.get("RestrictExtent")
    if day == "enacted":
        check(not (start or end or extent), "Restrictions on enacted copy")
    else:
        check(start == max(d for d in VERSIONS if d <= day)
              and end == next((d for d in VERSIONS if d > day), None), "Section interval for " + key)
        check(root.get("RestrictExtent") == "E+W+S+N.I."
              and extent == (None if day == VERSIONS[0] else "E+W+S+N.I."), "Extent for " + key)
    if key in DATES:
        versions = [n.get("href") for n in root.iter()
                    if n.get("rel") == "http://purl.org/dc/terms/hasVersion"]
        expected = [URI + SEC + "/" + d for d in ["enacted", *VERSIONS] if d != day] + [URI + SEC]
        check(versions == expected, "Revisit listed versions at " + key)
    effects = list(root.iter(M + "UnappliedEffect"))
    for effect in effects:
        affected = effect.find(M + "AffectedProvisions")
        check(affected is not None and not re.search(r"(?<!\d)675(?!\w)", effect.get("AffectedProvisions", ""))
              and not any(re.match(r"^section-675(?:-|$)", x.get("Ref", ""))
                          or (x.get("URI", "") + "/").startswith(URI + "id/" + SEC + "/") for x in affected.iter()),
              "Potential outstanding effect on 675")
        for span in affected.iter(M + "SectionRange"):
            bounds = [re.fullmatch(r"section-(\d+)(?:-.*)?", span.get(k, "")) for k in ("Start", "End")]
            check(all(bounds) and not (int(bounds[0][1]) <= 675 <= int(bounds[1][1])),
                  "Review outstanding section range")
    return {"url": root.findtext(".//" + DC + "identifier").replace("http:", "https:") + "/data.xml",
            "document_valid": root.findtext(".//" + DCT + "valid"), "section_start": start,
            "section_end": end, "section_extent": extent, "unapplied_records_checked": len(effects)}


def history(docs, edits):
    views, records, notes = {}, {}, {}
    for key, day in {**DATES, "archive": DAY, "repeat": DAY}.items():
        view, group = extract(docs[key], day)
        records[key] = metadata(docs[key], group, day, key)
        views[key] = view
        for op, note in view.notes.items():
            check(notes.setdefault(op, note) == note, "Commentary changes at " + key)
        direct = {n.get("id") for n in docs[key].iter(L + "Commentary")
                  if n.get("Type") == "F" and re.search(r"\bs\. 675\b", words(n), re.I)}
        check(direct == {n["id"] for n in view.notes.values()}, "Unlinked s 675 commentary in " + key)
    # The revised joint entries can carry identical Term ids. They do not identify the list.
    wrappers = {}
    for key in ("before", "first", "eve", "frozen"):
        groups = at(docs[key], "section-675")[1].findall(L + "UnorderedList")
        wrappers[key] = [[n.get("id") for n in g.iter(L + "Term") if words(n) in LABELS] for g in groups]
    ids = ["term-contribution-based-jobseekers-allowance", "term-income-based-jobseekers-allowance"]
    check(wrappers["before"] == [ids, ids] and wrappers["first"] == wrappers["eve"] == wrappers["frozen"]
          == [[], ids], "Check repeated Term identifiers")
    check(set(notes) == set(OPERATIONS), "Incomplete commentary record")
    check(views["archive"] == views["repeat"] == views["frozen"] == views["next"],
          "Whole Act and section controls differ")
    original = views["original"].rows
    civil, first, directed = reconstruct(original, edits)
    observed = views["frozen"].live()
    cases = alternatives(first, edits["insert"], observed)
    phases = {"enacted": original, "couples": civil, "substitution": first, "returned": observed}
    positions = {}
    for key, view in views.items():
        day = DATES.get(key, DAY)
        phase, marks = "enacted", {}
        if day != "enacted" and day >= VERSIONS[1]:
            phase, marks = "couples", {"civil1": ["1/3"], "civil2": ["2/3"]}
        if day != "enacted" and day >= VERSIONS[2]:
            phase = "substitution"
            marks.update({"replace": ["1/2", "1/3"], "civil1": ["1/4"]})
        if day != "enacted" and day >= VERSIONS[3]:
            marks["a1"] = [f"A1/{i}" for i in range(1, 7)]
        if day != "enacted" and day >= VERSIONS[4]:
            phase = "returned"
            del marks["replace"]
            marks["bare_dots" if key == "december" else "omit"] = ["1/2", "1/4"]
            marks.update({"insert": ["1/3", "1/5"], "civil1": ["1/6"]})
        check(view.live() == phases[phase] and view.a1 == (edits["a1"] if "a1" in marks else []),
              "Check full section wording at " + key)
        check(view.marks == marks and all(len(view.changes[op]) == (2 if op == "insert" else 1)
                                          for op in marks.keys() - {"omit", "bare_dots"}),
              "Check editorial marks at " + key)
        stage = "december" if key == "december" else "a1" if key in {"A1-start", "eve"} else phase
        check(positions.setdefault(stage, marks) == marks, "Conflicting placement in " + stage)
        records[key].update({"layout": view.layout, "lists": phase, "markers": stage})
    narrow = {}
    for key, (number, day) in NARROW.items():
        view, group = extract(docs[key], day, number)
        check(view.rows == ({number: original[number]} if day == "enacted" else {}), "Narrow response")
        narrow[key] = {**metadata(docs[key], group, day, key), "stem": view.stems[number],
                       "definition_items": len(view.rows.get(number, []))}

    # The last pair alone cannot tell whether two earlier definitions or one joint row was removed.
    skipped = deepcopy(civil)
    skipped["1"][affected(skipped["1"], LABELS)] = edits["insert"]
    check(skipped == observed and civil != views["eve"].live(), "Earlier-version control")
    reverse = deepcopy(civil)
    reverse["2"][affected(reverse["2"], LABELS)] = edits["insert"]
    reverse["1"][affected(reverse["1"], LABELS)] = edits["replace"]
    check(reverse == directed and observed not in (directed, first), "Order or non-application control")
    names = {"1": ["amounts_1", "joint_1", "couples_1"], "2": ["amounts_2", "joint_2", "couples_2"]}
    catalogue = {name: row for k, labels in names.items() for name, row in zip(labels, original[k], strict=True)}
    catalogue.update({"couple_" + k: row for k, row in edits["couples"].items()})
    for op in ("replace", "insert"):
        catalogue.update({op + "_" + label: row
                          for label, row in zip(("contribution", "income"), edits[op], strict=True)})
    index = {row: name for name, row in catalogue.items()}
    check(len(catalogue) == len(index), "Shared wording needs more precise location keys")
    lists = {key: {k: [index[row] for row in rows] for k, rows in pair.items()}
             for key, pair in {**phases, "directed_example": directed}.items()}
    return views, directed, {
        "stems": SCOPES, "definitions": catalogue, "lists": lists, "A1_numbers_and_text": edits["a1"],
        "editions": records, "narrow": narrow, "commentary": notes, "marker_positions": positions,
        "placements": cases, "without_2013_then_redirect": {"same_final_words": skipped == observed,
                                                           "same_prechange_words": civil == views["eve"].live()},
        "history_footnotes": edits["footnotes"], "allowance_term_ids_by_list": wrappers,
    }


def html_words(node):
    """Remove only presentation brackets and note labels, preserving adjacent text and tails."""
    def collect(n):
        if n.get("class") == "LegChangeDelimiter":
            check(words(n) in {"[", "]"} and not len(n), "Unexpected HTML delimiter")
        elif n.get("class") != "LegCommentaryLink":
            yield n.text or ""
            for child in n:
                yield from collect(child)
                yield child.tail or ""
    return " ".join("".join(collect(node)).split())


def html_section(root, day, view):
    check(root.tag == H + "html" and at(root, "leg").get("about") == URI + SEC + "/" + day,
          "HTML version for " + day)
    sn = at(root, "viewLegSnippet")
    check([n.tag[len(H):] for n in sn] == ["a", "h5", "div", "p", "p", "p", "p", "ul",
                                           "p", "ul", "div", "span"] and sn[0].get("id") == "section-675"
          and words(sn[1]) == "675InterpretationU.K.", "HTML section boundaries")
    section = {}
    for i, n in enumerate(("A1", "A1-a", "A1-b", "1", "2")):
        row = sn[3 + i if i < 4 else 8]
        label = n.split("-")[-1]
        sentence = view.a1[2*i + 1] if i < 3 else view.stems[n]
        check(len(row) == 2 and row[0].get("id") == "section-675-" + n and
              html_words(row) == f"({label})" + sentence, "HTML paragraph " + n)
    section["A1/1"] = sn[3]
    for key, ul in zip("12", (sn[7], sn[9]), strict=True):
        check(ul.get("class") == "LegTabbedDef LegUnorderedList"
              and all(row.tag == H + "li" and len(row) == 1 and row[0].tag == H + "p" for row in ul)
              and [html_words(row) for row in ul] == view.rows[key], "HTML list after (" + key + ")")
        section.update({f"{key}/{i}": row for i, row in enumerate(ul, 1)})
    for op in ("replace", "insert", "civil1", "civil2"):
        for location in view.marks.get(op, []):
            row = section[location]
            parts = [n for n in row.iter() if n.get("class") == "Leg" + OPERATIONS[op][2]]
            delimiters = "".join(words(n) for n in row.iter() if n.get("class") == "LegChangeDelimiter")
            expected = ("[" if location == "1/2" else "]") if op == "replace" else "[]"
            check(delimiters == expected and " ".join("".join("".join(n.itertext()) for n in parts).split())
                  == html_words(row), "HTML change span at " + location)
    annotation = sn[10]
    check(annotation.get("class") == "LegAnnotations" and len(annotation) == 1 + len(view.notes),
          "HTML annotation count")
    labels = {}
    for i, note in enumerate(annotation[1:], 1):
        op = one((op for op, item in view.notes.items() if note.get("id") == "commentary-" + item["id"]),
                 "HTML commentary")
        source = view.notes[op]
        check(words(note[0][0]) == f"F{i}" and words(note[0][1]) == source["note"]
              and note[0][1][-1].get("href") == "/id/" + OPERATIONS[op][0]
              and note[0][0][0].get("href") == "#reference-" + source["id"], "HTML note text or link")
        labels[op] = f"F{i}"
    links = {}
    for k, node in section.items():
        found = [a for a in node.iter(H + "a") if a.get("class") == "LegCommentaryLink"]
        if found:
            link = one(found, "HTML marker at " + k)
            op = one((op for op, n in view.notes.items() if link.get("href") == "#commentary-" + n["id"]),
                     "HTML marker target")
            check(words(link) == labels[op], "Wrong F number at " + k)
            links.setdefault(op, []).append(k)
    check(links == {op: view.marks[op][:1] if op in {"replace", "a1"} else view.marks[op]
                    for op in view.notes}
          and sum(map(len, links.values())) == sum(n.get("class") == "LegCommentaryLink" for n in sn.iter()),
          "Unexpected HTML marker position")
    return {"url": PUBLIC + SEC + "/" + day, "labels": labels, "links": links}


def changes(key, notes):
    """Check the paginated exports and compare every ITEPA hit with its page-three HTML row."""
    if key == "gb":
        instrument, code, size = GB, "2013 SI0630", 405
        note = ""
        expected = [
            ("s. 318D(2)", "words inserted", "reg. 16(2)", None),
            ("s. 660(1) Table A", "words substituted", "reg. 16(3)", None),
            ("s. 675(1)", "words substituted", "reg. 16(4)", "replace"),
        ]
    else:
        instrument, code, size = RULE, "2016 SR0236", 458
        note = "This amendement comes into operation on the day on which the Universal Credit Regulations come into operation."
        expected = [
            ("s. 318D(2)", "words inserted", "reg. 12(2)", None),
            ("s. 675(2)", "words omitted", "reg. 12(3)(a)", "omit"),
            ("s. 675(2)", "words inserted", "reg. 12(3)(b)", "insert"),
        ]
    stem = key + "-changes"
    route = "changes/affecting/" + instrument
    query = "?results-count=100&sort=affected-year-number"
    index = ET.fromstring(saved(EVIDENCE, stem + ".html", route + "?results-count=100"))
    check({n.get("href") for n in index.iter(H + "a") if words(n).startswith("Results page ")}
          == {"/" + route + query + "&page=" + str(i) for i in range(2, 6)}, "Check pagination")
    unique, hits = set(), []
    for page in range(1, 6):
        name = stem + (f"-{page}" if page > 1 else "") + ".csv"
        path = route + "/data.csv" + query + (f"&page={page}" if page > 1 else "")
        content = saved(EVIDENCE, name, path).decode("utf-8-sig")
        reader = csv.DictReader(StringIO(content, newline=""), strict=True)
        rows = list(reader)
        check(len(set(reader.fieldnames)) == len(reader.fieldnames) == 24
              and len(rows) == (100 if page < 5 else size - 400), "Page size or schema of " + name)
        for ordinal, row in enumerate(rows, 1):
            check(None not in row and None not in row.values() and row["Affecting Legislation"] == code
                  and row["ID"] and row["ID"] not in unique, "Malformed or duplicate row in " + name)
            unique.add(row["ID"])
            if row["Affected Legislation"] == "2003 c. 001":
                check(page == 3, "Check other hits for the Act")
                hits.append((ordinal, row))
    page_path = route + query + "&page=3"
    website = ET.fromstring(saved(EVIDENCE, stem + "-3.html", page_path))
    display = website.findall(".//" + H + "tbody/" + H + "tr")
    check(len(display) == 100 and [i for i, r in enumerate(display, 1) if words(r[0]) == TITLE]
          == [i for i, _ in hits] and len(hits) == len(expected), "ITEPA row positions")
    evidence = []
    for (position, row), (target, effect, origin, op) in zip(hits, expected, strict=True):
        check((row["Affected Provision(s)"], row["Type of Effect"], row["Affecting Provision"],
               row["Amendment applied to Database"], row["IF Date"], row["Notes"])
              == (target, effect, origin, "Y", "", note), "Changes export at " + origin)
        if op:
            check(row["ID"] == notes[op]["id"], "Effect ID and commentary differ at " + origin)
        cells = display[position - 1]
        check(len(cells) == 9 and [words(cells[i]) for i in (2, 3, 6, 7, 8)]
              == [target, effect, origin, "Yes", note], "HTML changes record at " + origin)
        dest = ACT + "/section/" + target[3:].partition(" Table")[0].replace("(", "/").replace(")", "")
        source = instrument + "/regulation/" + origin[5:].replace("(", "/").replace(")", "")
        check([cells[i][0].get("href") for i in (1, 2, 5, 6)]
              == ["/id/" + k for k in (ACT, dest, instrument, source)], "Changes links at " + origin)
        evidence.append({"page_3_row": position, "id": row["ID"], "target": target, "effect": effect,
                         "direction": origin, "applied_to_database": row["Amendment applied to Database"]})
    return {"page_3_url": PUBLIC + page_path, "pages": 5, "unique_ids": len(unique),
            "itepa": evidence, "note_on_all_three": note}


def print_passages(edits):
    # The printed footnote letters and the quotation boundaries are part of the check.
    return {
        "gb": [
            "16.—(1) The " + TITLE + "(b) is amended as follows.",
            "(4) In section 675(1) (interpretation)(d), for the definitions of " + PAIR
            + " substitute—“" + "".join(edits["replace"]) + "”.",
            "(d) " + edits["footnotes"]["2013"],
        ],
        "rule": [
            "12.—(1) The " + TITLE + "(d) is amended in accordance with paragraphs (2) and (3).",
            "(3) In section 675(2) (interpretation)(e)—(a) omit the definitions of " + PAIR
            + ";(b) in the appropriate places insert—“" + "”; and “".join(edits["insert"]) + "”.",
            "(e) " + edits["footnotes"]["2016"],
        ],
        "slip": [
            TITLE, "CORRECTION Schedule 6 Page 499: In paragraph 162(d), “(q)” should read “(r)” "
            "and “(r)” should read “(s)”. December 2003",
        ],
        "rule-slip": [
            "STATUTORY RULES OF NORTHERN IRELAND 2016 No. 236",
            "CORRECTION Page 12, in regulation 26, in paragraph (8)(a)(i), (ii) and (iii), "
            "“sub-paragraph” should read “paragraph”. "
            "Page 13, in regulation 26, paragraph (10)(a)(i) should be omitted. "
            "Page 13, in regulation 26, in paragraph (10)(a)(ii) “sub-paragraph” should read “paragraph”. "
            "Page 15, in regulation 28, in paragraph (8)(a)(i), “sub-paragraph” should read “paragraph”. "
            "Page 35, “CHAPTER 6”, in the second place where it appears, should be renumbered as “CHAPTER 7”. "
            "Page 38, “CHAPTER 7” should be renumbered as “CHAPTER 8”. "
            "Page 38, “CHAPTER 8” should be renumbered as “CHAPTER 9”. "
            "Page 39, “CHAPTER 9” should be renumbered as “CHAPTER 10”. June 2016",
        ],
    }


def printed(page, pieces, source):
    text, end = "".join(page.split()), 0
    for piece in pieces:
        token = "".join(piece.split())
        check(token and text.count(token) == 1 and text.index(token) >= end,
              "Check " + source + " at " + piece[:70])
        end = text.index(token) + len(token)


def read_print(prints, edits):
    from pypdf import PdfReader
    import pypdfium2

    for key, pieces in print_passages(edits).items():
        number = PDF[key][1]
        first = PdfReader(BytesIO(prints[key]))
        second = pypdfium2.PdfDocument(prints[key])
        try:
            check(len(first.pages) == len(second) and (not key.endswith("slip") or len(second) == 1),
                  "Page count of " + key)
            printed(first.pages[number - 1].extract_text(), pieces, "pypdf " + key)
            page = second[number - 1]
            try:
                content = page.get_textpage()
                try:
                    printed(content.get_text_bounded(), pieces, "PDFium " + key)
                finally:
                    content.close()
            finally:
                page.close()
        finally:
            second.close()


def projection(root, directed):
    """Synthetic text-unit sensitivity. Preserve the revised layout and the two flanking items."""
    draft = deepcopy(root)
    lists = at(draft, "section-675")[1].findall(L + "UnorderedList")
    for key, node in zip("12", lists, strict=True):
        before = [words(n) for n in list_texts(node)]
        after = directed[key]
        check((before[0], before[-1]) == (after[0], after[-1]), "Would change a control item")
        inserts = []
        for value in after[1:-1]:
            item = ET.Element(L + "ListItem")
            ET.SubElement(ET.SubElement(item, L + "Para"), L + "Text").text = value
            inserts.append(item)
        node[1:-1] = inserts
        check([words(n) for n in list_texts(node)] == after, "Synthetic list " + key)
    return draft


def definition_extractor():
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import definitions
    finally:
        sys.path.pop(0)
    check(Path(definitions.__file__).resolve() == ROOT / "tools/definitions.py", "Wrong extractor")
    return definitions


def inventories(root, directed):
    """Use the published extractor on all 61 inputs twice. Its output stays in temporary storage."""
    definitions = definition_extractor()
    with TemporaryDirectory() as folder:
        temp = Path(folder)
        shutil.copytree(DATA / "raw", temp / "raw")
        table = temp / "instruments.csv"
        shutil.copyfile(DATA / table.name, table)

        def run():
            with patch.object(definitions, "DATA", temp), redirect_stdout(StringIO()):
                definitions.main()
            return read(temp / "definitions.json")

        supplied = run()
        check(supplied == read(DATA / "definitions.json") and supplied["cutoff"] == DAY,
              "Cannot reproduce the published definition inventory")
        synthetic = ET.tostring(projection(root, directed), encoding="utf-8")
        (temp / "raw" / (WHOLE + ".gz")).write_bytes(gzip.compress(synthetic, compresslevel=1, mtime=0))
        with table.open(encoding="utf-8", newline="") as source:
            records = list(csv.DictReader(source))
        row = one((r for r in records if r["id"] == ACT), "temporary ITEPA record")
        row.update(sha256=sha256(synthetic).hexdigest(), source="Synthetic section 675 sensitivity")
        with table.open("w", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(target, fieldnames=records[0])
            writer.writeheader()
            writer.writerows(records)
        model = run()
    return supplied, model


def hits(index):
    return Counter((group["term"], variant["formula"], item["instrument"], item["pin"], item["status"])
                   for group in index["sharedTerms"] for variant in group["variants"]
                   for item in variant["occurrences"])


def inventory_delta(supplied, model, edits):
    """Compare actual occurrence multisets, including the complete attachment address and status."""
    left, right = hits(supplied), hits(model)
    pin = PUBLIC + SEC + "/" + DAY
    entries = Counter(x for x in left.elements() if x[2] == ACT and x[3].startswith(PUBLIC + SEC + "/"))

    def entry(line):
        label, rhs = line[1:].split("” ", 1)
        return (label.replace("’", "'"), rhs.replace("’", "'").removesuffix(";"), ACT, pin, "")

    retained = Counter(map(entry, edits["insert"] + list(edits["couples"].values())))
    extra = Counter(map(entry, edits["replace"]))
    check(entries == retained and right - left == extra and not left - right,
          "Check s 675 pins, formulas or additional changes to shared terms")
    check([r for r in supplied["instruments"] if r["id"] != ACT]
          == [r for r in model["instruments"] if r["id"] != ACT], "Change outside ITEPA")
    delta = {k: v - supplied["metrics"][k] for k, v in model["metrics"].items() if v != supplied["metrics"][k]}
    check(delta == {"textUnits": -1, "introductions": 2, "retained": 2}, "Check aggregate effects")
    compare = {}
    for key, index in (("supplied", supplied), ("synthetic", model)):
        totals = index["metrics"]
        act = one((r for r in index["instruments"] if r["id"] == ACT), "ITEPA totals")
        compare[key] = {"itepa": {k: act[k] for k in ("textUnits", "introductions", "retained", "distinctTerms")},
                        "sample": totals}
    check({k: compare["synthetic"]["itepa"][k] - v for k, v in compare["supplied"]["itepa"].items()
           if compare["synthetic"]["itepa"][k] != v} == delta, "Check ITEPA effects")
    trail = []
    for actual, missing in zip(edits["insert"], edits["replace"], strict=True):
        term, formula, *_ = entry(actual)
        trail.append({"term": term, "pin_in_both_runs": pin, "retained_in_both_runs": formula,
                      "additional_in_synthetic_run": entry(missing)[1],
                      "directions": [PUBLIC + OPERATIONS[op][0] + "/made" for op in ("replace", "omit", "insert")]})
    return {"occurrences_at_section": {"supplied": entries.total(), "synthetic": entries.total() + extra.total()},
            "allowances": trail, "metrics": compare}


def secondary(root, directed, edits, digest):
    result = inventory_delta(*inventories(root, directed), edits)
    corpus = json.loads(gzip.decompress((DATA / "corpus.json.gz").read_bytes()))
    record = one((r for r in corpus["records"] if r["id"] == ACT), "corpus ITEPA")
    item = one((r for r in record["provisions"] if r["uri"] == SEC), "provision index at s 675")
    passages = read(DATA / "passages.json")
    check(corpus["cutoff"] == passages["cutoff"] == DAY and record["sha256"] == digest
          and item["annotations"] == len(list(at(root, "section-675").iter(L + "CommentaryRef"))) == 2,
          "Check corpus record or CommentaryRef count")
    edges = [r for r in record["edges"] if r[0] == SEC]
    contexts = [r for r in passages["passages"] if r["origin"] == SEC]
    check(not edges and not contexts, "Check citation graph or title-match extracts")
    result["other_supplied_measures"] = {"provision": item, "outgoing_edges": len(edges),
                                         "sample_title_passages": len(contexts)}
    return result


def analyse(pdf=False):
    docs, pages, prints, digests = load()
    edits = instructions(docs)
    views, directed, result = history(docs, edits)
    result["whole_act_sha256"] = digests
    result["html"] = {key: html_section(page, DATES[key], views[key]) for key, page in pages.items()}
    result["changes"] = {key: changes(key, result["commentary"]) for key in ("gb", "ni")}
    result["as_made"] = {key: PUBLIC + path for key, path in AMENDMENTS.items()}
    result["print_pages"] = {key: PUBLIC + path + "#page=" + str(page) for key, (path, page) in PDF.items()}
    if pdf:
        read_print(prints, edits)
    result["lexfold"] = secondary(docs["archive"], directed, edits, digests["archive"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="check both prints and both correction slips with two readers")
    parser.add_argument("--write", action="store_true", help="replace only this study’s results.json")
    args = parser.parse_args()
    result = analyse(args.pdf)
    path = HERE / "results.json"
    payload = (json.dumps(result, indent=2, ensure_ascii=False) + "\n").encode()
    if args.write:
        path.write_bytes(payload)
    check(path.read_bytes() == payload, "Revisit the saved comparison")
    print(f"{len(result['editions'])} full section readings, {len(result['narrow'])} subsection responses, "
          f"{len(result['html'])} HTML sections. One ordered match in "
          f"{sum(c['placements'] for c in result['placements'])} placements. "
          "Two additional definitions in the synthetic inventory.")
    if args.pdf:
        print("pypdf and PDFium matched both directions and both correction slips.")


if __name__ == "__main__":
    main()
