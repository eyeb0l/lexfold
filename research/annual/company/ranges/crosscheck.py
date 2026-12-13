"""Check the selected rows a second way using XML events and actual sibling order."""
from __future__ import annotations

from collections import defaultdict
import re
from xml.parsers import expat

from sources import HTTP, LEG, require


TAIL = re.compile(
    r"\b(subsections?|sub-paragraphs|paragraphs|Parts) (?:to )?\(?(\d+)\)?"
    r"(?: (to|and) \(?(\d+)\)?)?(?: of this Schedule)?\.$", re.I)


def compare(body, directions, sections):
    """This pass knows the selected addresses. It does not rerun the search."""
    if not directions:
        return
    hosts = {d["host"] for d in directions}
    sources = {d["source"] for d in directions}
    units = {m["address"]: m for s in sections for m in s["members"]}
    paths = []
    contexts = []
    headings = {}
    labels = defaultdict(list)
    links = defaultdict(list)
    capture = None
    marker = None
    external = internal = 0

    def nearest(names):
        return next((a for tag, a in reversed(paths) if tag in names), None)

    def start(tag, attrs):
        nonlocal capture, marker, external, internal
        tag = tag.removeprefix(LEG[1:])
        key = attrs.get("id")
        if tag in ("BlockAmendment", "BlockExtract", "InlineAmendment"):
            contexts.append(tag)
        if not contexts and tag in ("Pnumber", "Number") and paths:
            level, code = paths[-1]
            if level in {"P1", "P2", "Part"}:
                owner = nearest({"P1"} if level == "P2" else {"Schedule"})
                if owner in hosts:
                    capture = ("label", (owner, level, code), [])
        if not contexts and tag == "Text":
            opening = nearest({"P1", "P2", "P3"})
            if opening in sources and opening not in headings:
                capture = ("text", opening, [])
        if tag in ("InternalLink", "Citation", "ExternalLink"):
            if tag == "InternalLink":
                internal += 1
                href, ordinal = "#" + attrs["Ref"], internal
            else:
                external += 1
                href, ordinal = attrs["URI"].replace(HTTP, "/", 1), external
            unit = next((v for _, v in reversed(paths) if v in units), None)
            if unit:
                require(marker is None, "Check nested anchors")
                kind = ("block" if any(c.startswith("Block") for c in contexts) else
                        "inline" if contexts else "instruction")
                marker = (unit, tag == "InternalLink", ordinal, href, kind, [])
        paths.append((tag, key))

    def data(text):
        if capture:
            capture[-1].append(text)
        if marker:
            marker[-1].append(text)

    def flattened(chunks):
        return " ".join("".join(chunks).split())

    def close(tag):
        nonlocal capture, marker
        tag = tag.removeprefix(LEG[1:])
        paths.pop()
        if tag in ("BlockAmendment", "BlockExtract", "InlineAmendment"):
            contexts.pop()
        if capture and tag in ("Text", "Number", "Pnumber"):
            role, target, chunks = capture
            if role == "text":
                headings[target] = flattened(chunks)
            else:
                owner, level, code = target
                labels[owner, level].append((flattened(chunks).split()[-1], code))
            capture = None
        if marker and tag in ("InternalLink", "Citation", "ExternalLink"):
            unit, local, index, address, context, chunks = marker
            links[unit, local].append((index, address, context, flattened(chunks)))
            marker = None

    parser = expat.ParserCreate(namespace_separator="}")
    parser.StartElementHandler, parser.CharacterDataHandler, parser.EndElementHandler = start, data, close
    parser.Parse(body, True)
    for d in directions:
        opening = headings[d["source"]]
        match = TAIL.search(opening)
        require(opening == d["text"] and match, "Opening in second reading")
        tier = {"paragraphs": "P1", "parts": "Part"}.get(match[1].lower(), "P2")
        lo, hi = int(match[2]), int(match[4] or match[2])
        sequence = labels[d["host"], tier]
        lower, = [i for i, (label, _) in enumerate(sequence) if label == str(lo)]
        upper, = [i for i, (label, _) in enumerate(sequence) if label == str(hi)]
        chosen = sequence[lower:upper + 1]
        if match[3] == "and":
            chosen = [chosen[0], chosen[-1]]
        require([key for _, key in chosen] == d["members"], "Re-read connector and positions")
    for address, unit in units.items():
        for local, key in [(True, "local"), (False, "links")]:
            expected = [(r["index"], r["href"], r["context"], r["label"]) for r in unit[key]]
            require(expected == links[address, local], f"Re-read links in {address}: {expected[:3]} vs {links[address, local][:3]}")
