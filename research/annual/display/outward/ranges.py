"""Locate explicit ranges in the words before consulting outward destinations."""
from __future__ import annotations

from collections import Counter
import re
from outward import KINDS, LEG, X, ancestors, name, require, words
from contexts import in_quote
from audit import number

NAMED = re.compile(r"^Section ([0-9A-Z]*[0-9][0-9A-Z]*)\b.*?\bis amended\b", re.I)
RUN = re.compile(r"\b(subsections|sub-paragraphs) \(([0-9]+)\) to \(([0-9]+)\)", re.I)
SHORT = re.compile(r"(?:(?:subsections?|paragraphs?|sub-paragraphs?) )?\([A-Za-z0-9]+\)", re.I)


def openings(host):
    container = host.find(LEG + "P1para")
    if container is None:
        return
    units = container.findall(LEG + "P2")
    for pos, unit in enumerate(units):
        para = unit.find(LEG + "P2para")
        if para is None:
            continue
        for text in para:
            if name(text) != "Text":
                break
            line = words(text)
            matches = list(RUN.finditer(line))
            if not matches:
                continue
            broad = {"host": host.get("id"), "source": unit.get("id"), "line": line}
            subject = NAMED.match(line)
            if not subject or len(matches) != 1 or matches[0].start() < subject.end():
                yield dict(broad, status="other wording"), []
                continue
            section = subject.group(1)
            wording, a, b = matches[0].groups()
            first, last = int(a), int(b)
            require(last >= first and last - first <= 1000, "Review endpoint range")
            expected = [str(i) for i in range(first, last + 1)]
            governed = [t for t in units[pos+1:] if number(t) in expected]
            indices = [units.index(t) for t in governed]
            if ([number(t) for t in governed] != expected
                    or indices != list(range(indices[0], indices[0] + len(indices)))):
                yield dict(broad, status="check siblings"), []
                continue
            markers = [link.get("Ref") for link in text.iter(LEG + "InternalLink")]
            ends = [governed[0].get("id"), governed[-1].get("id")]
            yield dict(broad, status="range", section=section, first=first, last=last, unit=wording,
                       elements=[t.get("id") for t in governed], refs=markers, linked=ends == markers), governed


def ranges(root, rows, nodes, parents):
    positions = dict(zip(nodes, rows, strict=True))
    occupied = set()
    for host in root.iter(LEG + "P1"):
        if in_quote(host, parents):
            continue
        for entry, governed in openings(host):
            if not governed:
                yield entry
                continue
            require(not occupied.intersection(governed), "Overlapping ranges")
            occupied.update(governed)
            links = []
            for unit in governed:
                for n in unit.iter():
                    if n not in positions:
                        continue
                    r = positions[n]
                    quote = in_quote(n, parents)
                    section = re.search(r"/section/([^/#?]+)", r["href"])
                    number = section.group(1) if section else ""
                    if quote:
                        decision = "quotation"
                    elif not SHORT.fullmatch(r["label"]):
                        decision = "other words"
                    elif not section:
                        decision = "missing"
                    else:
                        decision = "same" if number == entry["section"] else "different"
                    links.append(dict(index=r["index"], source=unit.get("id"), label=r["label"],
                                      section=number, result=decision))
            yield dict(entry, links=links)


def offsets(line):
    """Provide the inline-element coverage of each non-whitespace character."""
    glyphs, owners = [], []

    def append(text, marks):
        for c in text or "":
            if not c.isspace():
                glyphs.append(c)
                owners.append(marks)

    def flatten(n, marks):
        if name(n) in {"InternalLink", "ExternalLink", "Citation"}:
            marks += (n,)
        append(n.text, marks)
        for c in n:
            flatten(c, marks)
            append(c.tail, marks)

    flatten(line, ())
    require("".join(glyphs) == "".join(words(line).split()), "Offsets do not match text")
    return owners


def endpoints(root, parents):
    identities = {n.get("id"): n for n in root.iter() if n.get("id")}
    outward = {n: i for i, n in enumerate((n for n in root.iter() if n.tag in KINDS), 1)}
    internal = {n: i for i, n in enumerate(root.iter(LEG + "InternalLink"), 1)}
    for host in root.iter(LEG + "P1"):
        if in_quote(host, parents):
            continue
        container = host.find(LEG + "P1para")
        if container is None:
            continue
        siblings = container.findall(LEG + "P2")
        for unit in siblings:
            para = unit.find(LEG + "P2para")
            if para is None:
                continue
            for text in para:
                if name(text) != "Text":
                    break
                line = words(text)
                for m in RUN.finditer(line):
                    owners = offsets(text)
                    ends = []
                    for position in (2, 3):
                        a, b = m.span(position)
                        start, stop = [len("".join(line[:i].split())) for i in (a - 1, b + 1)]
                        marks = {n for ch in owners[start:stop] for n in ch}
                        expected = m.group(position)
                        result = {"number": expected,
                                  "sibling": [t.get("id") for t in siblings if number(t) == expected]}
                        if not marks:
                            ends.append(dict(result, kind="plain"))
                            continue
                        if len(marks) > 1 or any(not owner for owner in owners[start:stop]):
                            ends.append(dict(result, kind="partial"))
                            continue
                        link, = marks
                        result.update(label=words(link))
                        if link not in internal:
                            ends.append(dict(result, kind="outward", index=outward[link], uri=link.get("URI")))
                            continue
                        dest = identities[link.get("Ref")]
                        section = next((p for p in (dest, *ancestors(dest, parents)) if name(p) == "P1"), None)
                        ends.append(dict(result, kind="local", index=internal[link],
                                         ref=link.get("Ref"), target_number=number(dest), level=name(dest),
                                         target_host=section.get("id") if section is not None else None))
                    left, right = ends
                    if left["kind"] == right["kind"] == "local":
                        if left["index"] == right["index"]:
                            status = "shared"
                        elif left["target_host"] != right["target_host"]:
                            status = "split"
                        elif left["target_host"] != host.get("id"):
                            status = "elsewhere"
                        elif any(t["number"] != t["target_number"] or t["ref"] not in t["sibling"] for t in ends):
                            status = "other"
                        else:
                            status = "host"
                    else:
                        status = left["kind"] + "/" + right["kind"]
                    yield {"source": unit.get("id"), "host": host.get("id"), "line": line,
                           "start": m.start(), "left": left, "right": right, "status": status}


def check_endpoints(panel, rows, entries):
    """Retain the ambiguous pairs. Check the endpoint itself against the panel."""
    markers = Counter(n.get("id") for n in panel.iter() if n.get("id"))
    local = [n for n in panel.iter(X + "a") if n.get("href", "").startswith("#")]
    for entry in entries:
        for end in (entry["left"], entry["right"]):
            if end["kind"] == "outward":
                r = rows[end["index"] - 1]
                require((r["uri"], r["label"]) == (end["uri"], end["label"]), "Check outward endpoint")
            if end["kind"] == "local":
                link = local[end["index"] - 1]
                require(link.get("href") == "#" + end["ref"] and words(link) == end["label"]
                        and markers[end["ref"]] == 1, "Check local endpoint")
                require(end["level"] == "P2" and end["number"] == end["target_number"],
                        "Endpoint level or number changed")


def summary(pages):
    directions = [entry for d in pages for entry in d["directions"]]
    selected = [e for e in directions if e["status"] == "range"]
    other = [entry for d in pages for entry in d["directions"]
             if entry["status"] == "range" and not (d["key"] == "ukpga/2025/8/enacted"
                                                   and entry["host"] == "section-27")]
    pairs = [e for d in pages for e in d["endpoints"]]

    def stats(entries):
        return {
            "directions": len(entries),
            "governed": sum(len(e["elements"]) for e in entries),
            "with_outward": sum(bool(e["links"]) for e in entries),
            "outward": sum(len(e["links"]) for e in entries),
            "results": dict(Counter(v["result"] for e in entries for v in e["links"])),
        }
    return {
        "lines": dict(Counter(e["status"] for e in directions)),
        "explicit": stats(selected),
        "excluding_film_and_games": stats(other),
        "linked_as_expected": sum(e["linked"] for e in selected),
        "pairs": dict(Counter(e["status"] for e in pairs)),
        "endpoints": dict(Counter(e[side]["kind"] for e in pairs for side in ["left", "right"])),
    }
