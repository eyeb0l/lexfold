"""Recover the scope from the amending words, without resolving any link."""
from __future__ import annotations

from itertools import combinations
import re

from sources import BLOCK, LEG, PARA, SITE, ancestors, number, require, words


# Test whole CLML Text elements anywhere in the Primary, then inspect context.
# The optional extra 'to' is a sensitivity check for Sch 9 para 5(2) of c 8.
UNIT = r"(?:sub[- ]?)?(?:sections?|paragraphs?)|schedules?|regulations?|articles?|parts?|chapters?"
DIGIT = r"(?:\([A-Za-z0-9]+\)|[0-9]+[A-Za-z]*\b)"
DIRECTION = re.compile(
    rf"(?P<subject>.+?) (?:is|are) (?:amended|modified) (?:in accordance with|by|as (?:is )?set out in) "
    rf"(?P<unit>{UNIT})(?P<extra> to)? (?P<left>{DIGIT})"
    rf"(?: (?P<join>to|and) (?P<right>{DIGIT}))?(?: of this Schedule)?\.", re.I)
# Independent controls. Never infer that every hit specifies an amendment.
ACTION = re.compile(r"\b(?:is|are|be) (?:amended|modified)\b", re.I)
PAIR = re.compile(rf"\b(?:{UNIT})\s*(?:to\s+)?{DIGIT}\s*(?:to|and|or|–|—|-|,)\s*{DIGIT}", re.I)
OLD = re.compile(r"\b(subsections|sub-paragraphs) \(([0-9]+)\) to \(([0-9]+)\)", re.I)
SECTION = re.compile(r"(?:^|, )section ([0-9A-Z]*[0-9][0-9A-Z]*)\b", re.I)
# These decisions come from the directions and adjacent context, not the target href.
ADDED_SECTIONS = {
    ("ukpga/2025/24/enacted", "section-27-1"): ("ukpga/1981/14", "24"),
    ("ukpga/2025/26/enacted", "section-134-1"): ("ukpga/2004/34", "212A"),
    ("ukpga/2025/26/enacted", "section-134-4"): ("ukpga/2004/34", "237"),
    ("ukpga/2025/31/enacted", "section-44-14"): ("ukpga/2016/19", "51"),
    ("ukpga/2025/8/enacted", "schedule-9-paragraph-5-2"): ("ukpga/2007/3", "809L"),
}


def select(opener, labels, join, first, last):
    """Translate a one-, two- or through-reference into later positions."""
    require(join in {"one", "and", "to"} and 0 < first <= last <= first + 1000, "Check bounds")
    require((join == "one") == (first == last), "Check connector")
    expected = [str(i) for i in range(first, last + 1)]
    found = [i for i, label in enumerate(labels) if label in expected]
    require([labels[i] for i in found] == expected and found[0] > opener
            and found == list(range(found[0], found[-1] + 1)), "Missing or competing sibling")
    return [found[0], found[-1]] if join == "and" else found


def related(unit, tier, parents):
    """Return the actual XML container, the starting position and the numbered candidates."""
    if tier in ("subsection", "subsections", "sub-paragraphs"):
        container = parents[unit]
        host = parents[container]
        require(unit.tag == LEG + "P2" and container.tag == LEG + "P1para" and host.tag == LEG + "P1",
                "A different reference level")
        peers = container.findall(LEG + "P2")
        return host, peers.index(unit), peers, [number(n) for n in peers]
    host = next(n for n in ancestors(unit, parents) if n.tag == LEG + "Schedule")
    require(unit.tag == LEG + "P1", "Check schedule paragraph")
    if tier == "paragraphs":
        peers = [n for n in host.iter(LEG + "P1")
                 if not any(p.tag in BLOCK for p in ancestors(n, parents))]
        return host, peers.index(unit), peers, [number(n) for n in peers]
    require(tier == "parts", "Check schedule reference")
    part = next(n for n in ancestors(unit, parents) if n.tag == LEG + "Part")
    peers = parents[part].findall(LEG + "Part")
    return host, peers.index(part), peers, [words(n.find(LEG + "Number")).removeprefix("Part ") for n in peers]


def role(subject):
    targets = SECTION.findall(subject)
    if targets:
        require(len(targets) == 1, "Competing section numbers")
        return "section", targets[0]
    first = subject.lower().split()[0]
    return (first if first in {"part", "schedule", "paragraph", "regulation"} else "instrument"), None


def direction(key, unit, match, parents, original):
    tier = match["unit"].lower()
    host, start, peers, labels = related(unit, tier, parents)
    join = (match["join"] or "one").lower()
    left, right = match["left"], match["right"] or match["left"]
    require(all(x.strip("()").isdecimal() for x in (left, right)), "Check non-decimal endpoints")
    lo, hi = (int(token.strip("()")) for token in (left, right))
    selected = select(start, labels, join, lo, hi)
    members = [peers[i] for i in selected]
    address = unit.get("id")
    obj, section = role(match["subject"])
    require(bool(original) == (match["extra"] is None and join == "to" and tier == "subsections"),
            "Compare the old sampling criterion")
    if original:
        require(original["purpose"] == "amend/" + obj, "Compare subject at " + address)
    row = dict(edition=key, host=host.get("id"), source=address, law=SITE + key + "#" + address,
               object=obj, subject=match["subject"], tier=tier, join=join, first=lo, last=hi,
               position=labels[start], extra_to=bool(match["extra"]), original=bool(original),
               text=match.string, members=[n.get("id") for n in members])
    if section:
        act, target = ((original["section_act"], original["section"]) if original else
                       ADDED_SECTIONS[key, address])
        require(section == target and act != "-", "Check receiving section " + address)
        row.update(act=act, section=target)
    require(row["host"] and all(row["members"]) and len(set(row["members"])) == len(members),
            "Ambiguous member address")
    return row, members


def containment(directions):
    nested = []
    for a, b in combinations(directions, 2):
        left, right = (set(e["members"]) for e in (a, b))
        if not left & right:
            continue
        outer, inner = (a, b) if left > right else (b, a)
        require(a["host"] == b["host"] and (left < right or left > right)
                and inner["source"] in outer["members"] and outer["object"] != "section",
                "Competing directions at " + a["source"] + " and " + b["source"])
        nested.append(dict(edition=a["edition"], outer=outer["source"], inner=inner["source"],
                           count=len(left & right)))
    return nested


def scan(key, root, parents, readings, stats):
    """The returned decisions are invariant to the recorded addresses."""
    selected, older, inserted, residual = [], [], [], []
    primary = root.find(LEG + "Primary")
    for line in primary.iter(LEG + "Text"):
        text = words(line)
        stats["text"] += 1
        action = ACTION.search(text)
        pair = PAIR.search(text)
        old = OLD.search(text)
        if not (action or pair or old):
            continue
        chain = list(ancestors(line, parents))
        block = any(x.tag in BLOCK for x in chain)
        unit = next((x for x in chain if x.tag in PARA), None)
        address = unit.get("id") if unit is not None else None
        match = DIRECTION.fullmatch(text)
        if action:
            mode = "direction" if match else "as follows" if "as follows" in text.lower() else "other"
            stats["action_" + ("inside_" if block else "outside_") + mode] += 1
        if pair:
            stats["pair"] += 1
            if action:
                stats["pair_action"] += 1
                if not match:
                    residual.append(dict(edition=key, address=address, block=block, text=text))
        original = None
        if old and not block and unit is not None and unit.tag == LEG + "P2":
            para = parents[line]
            if (parents[unit].tag == LEG + "P1para" and para is unit.find(LEG + "P2para")
                    and all(t.tag == LEG + "Text" for t in list(para)[:list(para).index(line)])):
                original = readings[key, address]
                require(bool(match) == original["purpose"].startswith("amend/"), "Review " + address)
                older.append((original, line, unit))
        if match and block:
            anchor = next(n.get("id") for n in chain if n.get("DocumentURI"))
            inserted.append(dict(edition=key, host=anchor, text=text, position=number(unit)))
        if match and not block:
            require(unit is not None and address, "Direction outside numbered text")
            row, members = direction(key, unit, match, parents, original)
            selected.append((row, line, members, match))
    return selected, older, inserted, residual
