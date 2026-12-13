"""Sensitivity checks kept outside the 172 standalone passive openings."""
from __future__ import annotations

from collections import Counter
import re

from scan import ACTION, DIGIT, DIRECTION, UNIT, related, select
from sources import BLOCK, LEG, PARA, ancestors, number, require, single, words


ACTIVE = re.compile(
    rf"\b(?P<tier>{UNIT})\s+(?P<left>{DIGIT})(?:\s+(?P<join>to|and)\s+(?P<right>{DIGIT}))?"
    rf"\s+(?:of this Schedule\s+)?(?:amends?|modif(?:y|ies))\b", re.I)
OPEN = re.compile(r"^Section [0-9]+[A-Z]*\b.*?\b(?:is amended|is modified) as follows", re.I)
LIST = re.compile(r"(?:is|are) (?:amended|modified) (?:in accordance with|by)\s*[—–:]$", re.I)


def compare(key, root, parents):
    rows = []
    for line in root.find(LEG + "Primary").iter(LEG + "Text"):
        text = words(line)
        hit = ACTIVE.search(text)
        follows = OPEN.search(text)
        sequence = LIST.search(text)
        other = ACTION.search(text) and "as follows" not in text.lower() and not DIRECTION.fullmatch(text)
        if not (hit or follows or sequence or other):
            continue
        chain = list(ancestors(line, parents))
        quoted = any(n.tag in BLOCK for n in chain)
        unit = next((n for n in chain if n.tag in PARA), None)
        if unit is None:
            require(not hit and not sequence, "Active or multi-line provision outside a numbered unit")
        src = unit.get("id") if unit is not None else None
        origin = dict(edition=key, source=src, quoted=quoted, text=text)
        if follows and not quoted and unit is not None and unit.tag == LEG + "P2":
            host, _, _, _ = related(unit, "subsection", parents)
            rows.append(dict(**origin, kind="open", host=host.get("id")))
        if other:
            rows.append(dict(**origin, kind="other"))
        if hit:
            record = dict(**origin, kind="active", level=hit["tier"].lower())
            if record["level"] in {"subsection", "subsections"} and not hit.start() and not quoted:
                host, start, peers, labels = related(unit, record["level"], parents)
                left = int(hit["left"].strip("()"))
                right = int(hit["right"].strip("()")) if hit["right"] else left
                positions = select(start, labels, hit["join"] or "one", left, right)
                record.update(kind="reverse", members=[peers[i].get("id") for i in positions], host=host.get("id"))
                require("the 2014 Act" in text or "the 2016 Act" in text, "Review reverse direction")
            rows.append(record)
        if sequence:
            require(key == "ukpga/2025/8/enacted" and src == "schedule-4-paragraph-1", "Check a split direction")
            owner, = (n for n in chain if n.tag == LEG + "Schedule")
            clauses = [words(n) for n in unit.iter(LEG + "P3")]
            require(len(clauses) == 2 and all(f"Part {i} of this Schedule" in s for i, s in enumerate(clauses, 2)),
                    "Parts in the two limbs")
            chapters = [single(owner, f"schedule-4-part-{i}") for i in (2, 3)]
            require(all(n.tag == LEG + "Part" and not any(a.tag in BLOCK for a in ancestors(n, parents))
                        for n in chapters), "Check the Parts in the host Schedule")
            rows.append(dict(**origin, kind="split", members=[n.get("id") for n in chapters], clauses=clauses))
    if key == "asc/2025/5/enacted":
        group = single(root, "schedule-2-paragraph-21-h")
        changes = [single(root, f"schedule-2-paragraph-{i}") for i in range(38, 42)]
        require("those provisions are amended by paragraphs 38 to 41" in words(group)
                and "italic heading before section 118" in words(changes[0])
                and all(f"In section {i}" in words(n) for i, n in enumerate(changes[1:], 118)),
                "Parenthetical map to changes")
    if key == "asc/2025/1/enacted":
        require("Section 26 amends section 47" in words(single(root, "section-23-2")) and
                all(f"In section 47({i})" in words(single(root, f"section-26-{i+1}")) for i in (1, 2)),
                "A cross-section overview")
    if key == "asp/2025/8/enacted":
        required = [(2, "Section 40"), (4, "Section 42"), (7, "Subsections (4) to (6) are repealed")]
        require(all(label in words(single(root, f"section-36-{i}")) for i, label in required), "Check open boundaries")
    return rows


def summary(rows):
    counts = Counter(r["kind"] for r in rows)
    repeated = Counter((r["edition"], r["host"]) for r in rows if r["kind"] == "open")
    multiple = [(k, v) for k, v in repeated.items() if v > 1]
    require(multiple == [(("asp/2025/8/enacted", "section-36"), 2)], "Check repeated open forms")
    return dict(counts=dict(counts), repeated=multiple,
                active_members=sum(len(r["members"]) for r in rows if r["kind"] == "reverse"))
