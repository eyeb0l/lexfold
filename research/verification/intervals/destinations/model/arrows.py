"""Read the two XHTML captures and independently enumerate four-row tables."""
from __future__ import annotations

from collections import Counter
from gzip import decompress
from hashlib import sha256
from itertools import permutations, product
from pathlib import Path
import re
from xml.etree import ElementTree as ET


HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parent / "evidence"
HOST = "/ukpga/2003/1/section/114"
ACT = "/ukpga/2017/10/schedule/2/paragraph/19"
CAPTURES = {
    "4.html.gz": ("2954650473d26e524c309bda4a843737bba5cfb9eefd2d46adbca30193d98f69",
                  HOST + "/2025-01-01"),
    "15.html.gz": ("83b5576f492e7ddf0e9a8f0f88b28a990889cabb3634e065cf86b314ae70caf2",
                   ACT + "/enacted"),
}
XHTML = "{http://www.w3.org/1999/xhtml}"
LETTERS = "abcd"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def one(items, name):
    values = list(items)
    require(len(values) == 1, f"Expected one {name}, found {len(values)}")
    return values[0]


def text(element):
    return " ".join("".join(element.itertext()).split())


def read(pattern, value):
    match = re.fullmatch(pattern, value)
    require(match, f"Unexpected text or address {value!r}")
    return match.groups()


def has(element, cls):
    return cls in element.get("class", "").split()


def part(element, cls):
    return one((e for e in element.iter() if has(e, cls)), cls)


def by_id(element, identifier):
    return one((e for e in element.iter() if e.get("id") == identifier), identifier)


def snippet(data, path):
    root = ET.fromstring(data)
    xml = one((e for e in root.iter(XHTML + "link") if e.get("type") == "application/xml"
               and e.get("rel") == "alternate"), "edition link")
    require(xml.get("href") == path + "/data.xml", "Check the selected edition")
    return by_id(root, "viewLegSnippet")


def instructions(data):
    """Read the host named in the operative words separately from the paragraph number."""
    body = snippet(data, CAPTURES["15.html.gz"][1])
    lead = part(body, "LegSP1Container")
    require(text(lead[0]) == "19" and text(part(lead, "LegP1Text")) ==
            "In section 114 (cars, vans and related benefits), in subsection (2)—", "Check the opening")
    rows = [e for e in body if has(e, "LegSP3Container")]
    require(len(rows) == 4 and list(body).index(lead) < list(body).index(rows[0]), "Check paragraph 19")
    result = {}
    for position, row in zip(LETTERS, rows, strict=True):
        heading = part(row, "LegP3No")
        require(text(heading) == f"({position})" and
                heading.get("id") == f"schedule-2-paragraph-19-{position}", "Check instruction heading")
        named_host, old, new = read(r"in paragraph \(([a-d])\), for “([^”]+)” substitute “([^”]+)”[;.]",
                                    text(part(row, "LegP3Text")))
        require(old == "the cash equivalent of", "Check the displaced words")
        result[position] = dict(amendment_id=heading.get("id"), named_host=named_host, replacement=new)
    return result


def attachment(body, row, words):
    """Find the marker immediately preceding this substitution, including nested additions."""
    candidates = []
    for parent in part(row, "LegP3Text").iter():
        for index, child in enumerate(parent):
            if has(child, "LegSubstitution") and text(child) == words:
                require(index > 0, "Missing marker before the substitution")
                candidates.append(parent[index - 1])
    link = one(candidates, "marker at the substitution")
    require(link.tag == XHTML + "a" and has(link, "LegCommentaryLink") and
            not (link.tail or "").strip(), "Missing attached marker")
    marker = text(link)
    read(r"F[0-9]+", marker)
    key, = read(r"#commentary-key-([0-9a-f]{32})", link.get("href", ""))
    ref_id = "reference-key-" + key
    note_id = "commentary-key-" + key
    require(by_id(body, ref_id) is link, "Check the marker identifier")
    note = by_id(body, note_id)
    require(has(note, "LegCommentaryItem"), "Expected a commentary item")
    back = one(part(note, "LegCommentaryType").iter(XHTML + "a"), "return link")
    require(text(back) == marker and back.get("href") == "#" + ref_id, "Marker and note disagree")
    return marker, ref_id, note_id, part(note, "LegCommentaryText")


def citation(link, label_pattern, prefix, title):
    require(has(link, "LegCitation") and link.get("rel") == "cite", "Expected a citation")
    label, href = text(link), link.get("href", "")
    printed, = read(label_pattern, label)
    sent, = read(re.escape(prefix) + r"/([a-d])", href)
    require(link.get("title") == title + label, "Title and written citation disagree")
    return dict(label=label, title=link.get("title"), href=href), printed, sent


def extract(host_data, amendment_data):
    """Use printed positions in subsection (2). Keep each actual HTML identifier separately."""
    act = instructions(amendment_data)
    body = snippet(host_data, CAPTURES["4.html.gz"][1])
    require(text(part(body, "LegP1No")) == "114", "Check the section number")
    children = list(body)
    start = one((i for i, p in enumerate(body) if has(p, "LegP2Container") and
                 text(part(p, "LegP2No")) == "(2)"), "subsection (2)")
    require(part(body[start], "LegP2No").get("id") == "section-114-2" and
            text(part(body[start], "LegP2Text")) == "Where this Chapter applies to a car or van—",
            "Check the subsection opening")
    rows = children[start + 1:start + 5]
    require(all(has(r, "LegP3Container") for r in rows) and
            has(children[start + 5], "LegP2Container"), "Check the extent of subsection (2)")
    examples = []
    for position, row in zip(LETTERS, rows, strict=True):
        heading = part(row, "LegP3No")
        require(text(heading) == f"({position})", "Check the printed host position")
        marker, ref_id, note_id, note = attachment(body, row, act[position]["replacement"])
        links = list(note.iter(XHTML + "a"))
        require(len(links) == 3 and text(links[1]) == "Finance Act 2017 (c. 10)" and
                links[1].get("href") == "/id/ukpga/2017/10", "Check the amending Act")
        host, h, p = citation(links[0], r"s\. 114\(2\)\(([a-d])\)", "/id" + HOST + "/2", "Go to ")
        instruction, i, q = citation(links[2], r"Sch\. 2 para\. 19\(([a-d])\)",
                                     "/id" + ACT, "Go to Finance Act 2017 ")
        require(text(note) == f"Words in {host['label']} substituted (with effect in accordance with "
                f"Sch. 2 para. 62 of the amending Act) by Finance Act 2017 (c. 10), {instruction['label']}",
                "Check the operation in the note")
        require(h == position == act[i]["named_host"] and i == position,
                "Check the host, printed references and operative words")
        examples.append(dict(position=position, heading_id=heading.get("id"), marker=marker,
                             reference_id=ref_id, note_id=note_id, host=host, instruction=instruction,
                             written=h + i, paths=p + q, **act[position], linked_host=act[q]["named_host"]))
    require(len({r["marker"] for r in examples}) == 4, "Repeated F marker")
    return examples


def captures():
    values = []
    for file, (digest, _) in CAPTURES.items():
        data = decompress((EVIDENCE / file).read_bytes())
        require(sha256(data).hexdigest() == digest, f"Review changed capture {file}")
        values.append(data)
    return values


def page_row(r):
    return "|".join(["page", r["position"], r["marker"], r["written"], r["paths"],
                     r["named_host"], r["replacement"], r["linked_host"]])


def bits(values):
    return "".join("1" if v else "0" for v in values)


def compare(p, q):
    """Compare sorted pairs directly, keeping duplicates and dropping the names of the rows."""
    require(len(p) == len(q) == 4 and set(p + q) <= set(LETTERS), "Expected four destinations per column")
    pairs = list(zip(p, q, strict=True))
    complete = sorted(pairs) == list(zip(LETTERS, LETTERS, strict=True))
    return ("".join(sorted(p)) == LETTERS, "".join(sorted(q)) == LETTERS, p == q, complete,
            bits(pair == (x, x) for x, pair in zip(LETTERS, pairs, strict=True)))


def passing(perms, marks, checked):
    """Enumerate surviving tables directly and read all attainable answers from those tables."""
    rows = [p for p in perms if all(marks[x] == marks[y] and (x not in checked or x == y)
                                    for x, y in zip(LETTERS, p, strict=True))]
    answers = [{p[i] for p in rows} for i in range(4)]
    return rows, answers


def reference():
    examples = extract(*captures())
    trace = [page_row(r) for r in examples]
    functions = ["".join(t) for t in product(LETTERS, repeat=4)]
    perms = ["".join(t) for t in permutations(LETTERS)]
    counts, aligned = Counter(), Counter()
    for p, q in product(functions, repeat=2):
        host, act, agrees, full, mask = compare(p, q)
        require(full == (host and act and agrees), "Failed the paired inventory criterion")
        trace.append("|".join(["paths", p, q, *bits([host, act, agrees, full]), mask]))
        counts["separate_inventories"] += host and act
        counts["row_agreement"] += agrees
        counts["paired_inventory"] += full
        if full:
            aligned[mask.count("1")] += 1
    masks = list(product((False, True), repeat=4))
    sizes = Counter()
    for m, k in product(masks, repeat=2):
        marks = dict(zip(LETTERS, m, strict=True))
        checked = {x for x, is_checked in zip(LETTERS, k, strict=True) if is_checked}
        rows, answers = passing(perms, marks, checked)
        possible = bits(y in choices for choices in answers for y in LETTERS)
        sizes[len(rows)] += 1
        for p in perms:
            trace.append("|".join(["check", bits(m), bits(k), p, *bits([p in rows, len(rows) == 1]), possible]))
    grid = dict(comparisons=len(trace) - len(examples), assignments=len(functions)**2,
                **counts, aligned_among_complete={str(n): aligned[n] for n in range(5)},
                common_permutations=len(perms), property_masks=len(masks), check_masks=len(masks),
                screens=len(masks)**2 * len(perms),
                masks_by_surviving_tables={str(n): sizes[n] for n in sorted(sizes)})
    return examples, grid, "\n".join(trace) + "\n"
