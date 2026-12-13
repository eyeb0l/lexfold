"""Read the nine Acts with a DOM and compare all 9,730 unordered mark pairs.

This path takes only the sample codes and Act list from the panel. It neither
imports the main extractor nor uses its link ordinals, paths or grouping.
"""
from __future__ import annotations

from collections import defaultdict
import gzip
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from xml.dom import Node, minidom

ROOT = Path(__file__).resolve().parents[1]
NS = "http://www.legislation.gov.uk/namespaces/legislation"
NUMBERED = {"P1", "P2", "P3", "P4", "P5", "P6", "P7"}


def parts(node, mark=None):
    if node is mark:
        yield "⟦" + words(node) + "⟧"
    elif node.nodeType in (Node.TEXT_NODE, Node.CDATA_SECTION_NODE):
        yield node.data
    else:
        for child in node.childNodes:
            yield from parts(child, mark)


def words(node):
    return " ".join("".join(parts(node)).split())


def parents(node):
    n = node.parentNode
    while n and n.nodeType == Node.ELEMENT_NODE:
        yield n
        n = n.parentNode


def location(node):
    route = []
    nearest = None
    for n in [node, *parents(node)]:
        if n.namespaceURI != NS:
            continue
        if n.localName == "BlockAmendment":
            return n, list(reversed(route)), nearest
        if n.localName in NUMBERED:
            number, = [words(c) for c in n.childNodes if c.namespaceURI == NS and c.localName == "Pnumber"]
            route.append([n.localName, number])
            if nearest is None:
                nearest = n
    raise ValueError("No enclosing quotation")


def document(act, readings):
    key = act + "/enacted"
    path = ROOT.parent/"evidence"/(key.replace("/", "-") + ".xml.gz")
    with minidom.parseString(gzip.decompress(path.read_bytes())) as tree:
        all_ids = defaultdict(list)
        for n in tree.getElementsByTagName("*"):
            if n.hasAttribute("id"):
                all_ids[n.getAttribute("id")].append(n)
        blocks = {n: i for i, n in enumerate(tree.getElementsByTagNameNS(NS, "BlockAmendment"), 1)}
        index = 0
        for link in tree.getElementsByTagNameNS(NS, "InternalLink"):
            if not any(n.localName in {"Body", "Schedules"} and n.parentNode.localName == "Primary"
                       and n.namespaceURI == n.parentNode.namespaceURI == NS for n in parents(link)):
                continue
            index += 1
            code = sha256(f"2025-inside-quote-v1 {key} {index}".encode()).hexdigest()[:8]
            if code not in readings:
                continue
            ref = link.getAttribute("Ref")
            dest, = all_ids[ref]
            owner, start, unit = location(link)
            end, finish, _ = location(dest)
            url = next(n.getAttribute("DocumentURI") for n in parents(link)
                       if n.hasAttribute("id") and n.hasAttribute("DocumentURI"))
            # Compare node identity, independently of the assigned block numbers.
            actual = "inside" if owner is end else "outside"
            paragraph = " ".join(" ".join(parts(unit, link)).split())
            row = dict(act=act, index=index, source=url.replace("http://www.", "https://www."),
                       source_path=start, source_block=blocks[owner], label=words(link), paragraph=paragraph,
                       target=ref, target_block=blocks[end], target_path=finish, target_words=words(dest),
                       reading=readings[code], agreement=actual == readings[code])
            local, = [n for n in owner.getElementsByTagNameNS(NS, finish[-1][0])
                      if location(n)[:2] == (owner, finish)]
            row["local_words"] = words(local)
            if owner is not end:
                row["same_words_local"] = words(local) == words(dest)
            yield code, row


def rebuild():
    data = ROOT/"readings"
    panel = [json.loads(line) for line in (data/"passages.jsonl").read_text().splitlines()]
    readings = {}
    for name in ("print.tsv", "second.tsv"):
        lines = (data/name).read_text().splitlines()[1:]
        for line in lines:
            code, scope, *_ = line.split("\t")
            if readings.setdefault(code, scope) != scope:
                raise ValueError("Competing readings")
    if set(readings) != {p["code"] for p in panel}:
        raise ValueError("Unmatched readings")
    result = {}
    for act in sorted({p["act"] for p in panel}):
        for code, row in document(act, readings):
            if code in result:
                raise ValueError("Repeated mark code")
            result[code] = row
    if result.keys() != readings.keys():
        raise ValueError("Untraced marks")
    return result


def collisions(rows):
    # Within one Act the destination ID was independently resolved to a single
    # node. Still compare the raw destination text and both paths explicitly.
    keys = ("label", "target", "act", "target_words", "local_words", "target_path", "target_block", "source_path", "reading")
    result = set()
    for a, b in combinations(rows, 2):
        if not all(rows[a][field] == rows[b][field] for field in keys):
            continue
        if rows[a]["agreement"] == rows[b]["agreement"]:
            raise ValueError("Repeated input with identical outcome")
        if not rows[a]["agreement"]:
            a, b = b, a
        result.add((a, b, rows[a]["paragraph"] == rows[b]["paragraph"]))
    return result


def check(rows, pairs):
    other = rebuild()
    if other.keys() != rows.keys():
        raise ValueError("Different set of marks")
    for code, expected in other.items():
        row = {k: v for k, v in rows[code].items() if k != "read_path"}
        if row != expected:
            changed = [k for k in row.keys() | expected.keys() if row.get(k) != expected.get(k)]
            raise ValueError(f"DOM feature mismatch for {code} in {changed}")
    observed = collisions(other)
    given = {(p["agree"], p["disagree"], p["same_paragraph"]) for p in pairs}
    if given != observed or len(given) != len(pairs):
        raise ValueError("Pair identities differ")
