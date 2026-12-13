"""Test references read from the source side of a quoted amendment."""

from __future__ import annotations

import gzip
import json
import re
import sys
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import survey
from survey import BLOCK, LEG, LEVELS, audit, require

PLAN = "15803dd8ea440a817e5cb503b48464c0842b41713e1c866b54619d36c369c8de"
GAP = r"[\s\u2010\u2011-]?"
SUBSECTION = rf"(?:sub{GAP}sections?|is{GAP}adran(?:nau)?)"
SUBPARAGRAPH = rf"(?:sub{GAP}paragraphs?|is{GAP}baragraff(?:au)?)"
PARAGRAPH = r"(?:paragraphs?|[pb]aragraff(?:au)?)"
CUE = re.compile(
    rf"(?<![\w\u2010\u2011-])(?P<word>{SUBSECTION}|{SUBPARAGRAPH}|{PARAGRAPH})"
    r"\s*\(\s*(?P<number>[A-Za-z0-9]+)\s*\)",
    re.IGNORECASE,
)
PRESENT = re.compile(
    r"\s*(?:(?:\(\w+\))\s*)*(?:of this (?:section|paragraph)\b|"
    r"o(?:'r|’r) (?:adran hon|paragraff hwn)\b)",
    re.IGNORECASE,
)
SELF = re.compile(
    rf"(?:this (?:section|{SUBSECTION}|paragraph|{SUBPARAGRAPH})|"
    r"(?:(?:yr|y) )?(?:adran hon|paragraff hwn|is-adran hon|is-baragraff hwn))",
    re.IGNORECASE,
)


def read_cue(left, token, right):
    """The marked span must cover the first parenthesised component itself."""
    if SELF.fullmatch(token):
        name = token.lower().removeprefix("this ").removeprefix("yr ").removeprefix("y ")
        if name in ("section", "adran hon"):
            return "self", "section", None
        if name in ("paragraph", "paragraff hwn"):
            return "self", "paragraph", None
        if re.fullmatch(SUBSECTION, name, re.IGNORECASE) or name == "is-adran hon":
            return "self", "subsection", None
        return "self", "sub-paragraph", None
    full = left + token + right
    for hit in CUE.finditer(full):
        start, end = hit.span("number")
        if len(left) <= start and end <= len(left) + len(token):
            word = hit["word"]
            if re.fullmatch(SUBSECTION, word, re.IGNORECASE):
                return "named", "subsection", hit["number"]
            if re.fullmatch(SUBPARAGRAPH, word, re.IGNORECASE):
                return "named", "sub-paragraph", hit["number"]
            return "paragraph", "paragraph", hit["number"]
    if PRESENT.match(right) and re.fullmatch(r"\(\w+\)", token):
        return "present", "qualified", token[1:-1]
    return None


def span(text, mark):
    """Retain text on both sides, even if another reference is intervening."""

    def read(node):
        if node is mark:
            yield "\x00" + audit.words(mark) + "\x00"
        else:
            yield node.text or ""
            for child in node:
                yield from read(child)
                yield child.tail or ""

    left, token, right = "".join(read(text)).split("\x00")
    return left, token, right


class Addresses:
    def __init__(self, root):
        self.parents = {c: p for p in root.iter() for c in p}
        self.owner = {}
        self.parents_in_block = {}
        self.by_parent = defaultdict(list)
        self.ids = defaultdict(list)
        self.marks = []
        self.serial = {}

        def visit(node, block=None, stack=(), main=False):
            if node.get("id"):
                self.ids[node.get("id")].append(node)
            if node.tag == BLOCK:
                block, stack = node, ()
                self.serial[block] = len(self.serial) + 1
            elif (
                node.tag in (LEG + "Body", LEG + "Schedules") and self.parents[node].tag == LEG + "Primary"
            ):
                main = True
            if node.tag in LEVELS or node.tag == audit.LINK or node.get("id"):
                self.owner[node] = block
                self.parents_in_block[node] = stack
            if node.tag in LEVELS and block is not None:
                self.by_parent[stack[-1] if stack else block].append(node)
                stack = (*stack, node)
            if node.tag == audit.LINK and main:
                self.marks.append(node)
            for child in node:
                visit(child, block, stack, main)

        visit(root)

    def text(self, mark):
        holder = next(
            (n for n in audit.ancestors(mark, self.parents) if n.tag == LEG + "Text"), self.parents[mark]
        )
        return span(holder, mark)

    def resolve(self, mark, cue):
        """Predict using marked wording and local hierarchy only, never Ref."""
        kind, word, number = cue
        chain = self.parents_in_block[mark]
        block = self.owner[mark]
        if kind == "self":
            level = {"section": "P1", "subsection": "P2", "paragraph": "P3", "sub-paragraph": "P2"}[word]
            nearest = [n for n in reversed(chain) if n.tag == LEG + level]
            if not nearest and word == "paragraph":
                nearest = [n for n in reversed(chain) if n.tag == LEG + "P1"]
            return "enclosing", nearest[:1]
        if kind == "named":
            first = next((n for n in reversed(chain) if n.tag == LEG + "P1"), None)
            top = block if first is None else first
            choices = [
                n for n in self.by_parent.get(top, []) if n.tag == LEG + "P2" and audit.number(n) == number
            ]
            return ("fragment" if first is None else "P1"), choices
        return self.nearby(mark, number)

    def nearby(self, mark, number):
        for node in (*reversed(self.parents_in_block[mark]), self.owner[mark]):
            choices = [n for n in self.by_parent.get(node, []) if audit.number(n) == number]
            if choices:
                return "nearest", choices
        return "nearest", []

    def describe(self, node):
        return {
            "id": node.get("id"),
            "level": audit.name(node),
            "path": [audit.number(n) for n in (*self.parents_in_block[node], node) if n.tag in LEVELS],
            "block": self.serial.get(self.owner[node]),
        }


def scan(root, doc, expected):
    tree = Addresses(root)
    crossing = {r["index"]: r for r in doc["crossing"]}
    controls = {r["index"] for r in doc["controls"]}
    require(len(tree.marks) == len(expected), "Different annual perimeter")
    counts = Counter()
    records = []
    for index, (mark, row) in enumerate(zip(tree.marks, expected, strict=True), 1):
        require(
            (index, audit.words(mark), mark.get("Ref")) == (row["index"], row["label"], row["ref"]),
            "Source order, label or target changed",
        )
        trail = list(audit.ancestors(mark, tree.parents))
        require(audit.location(trail) == row["source"], "Source provision changed")
        origin = tree.owner[mark]
        if origin is None:
            continue
        matches = tree.ids[mark.get("Ref")]
        target = matches[0] if len(matches) == 1 else None
        if target is None:
            group = "unresolved"
        elif tree.owner[target] is None:
            group = "leaves"
        elif tree.owner[target] is origin:
            group = "within"
        else:
            group = "between"
        require((group == "between") == (index in crossing), "Quote classification changed")
        require(len(matches) == row["matches"], "Annual identifier multiplicity changed")
        counts[group] += 1
        sample = group
        if group == "between":
            old = crossing[index]
            require(
                old["block"] == tree.serial[origin]
                and old["target"]["block"] == tree.serial[tree.owner[target]]
                and old["target"]["id"] == row["ref"],
                "Link has moved",
            )
            sample = "earlier" if len(old["alternatives"]) == 1 else "fresh"
        if index in controls:
            require(group == "within", "Earlier control changed")
        left, token, right = tree.text(mark)
        cue = read_cue(left, token, right)
        if not cue:
            continue
        method, choices = tree.resolve(mark, cue)
        result = (
            "missing"
            if not choices
            else "ambiguous"
            if len(choices) > 1
            else ("aligned" if choices[0] is target else "elsewhere")
        )
        wider = []
        if cue[0] == "named" and not choices:
            _, wider = tree.nearby(mark, cue[2])
        records.append(
            {
                "index": index,
                "group": sample,
                "prior_control": index in controls,
                "kind": cue[0],
                "word": cue[1],
                "component": cue[2],
                "method": method,
                "result": result,
                "source": tree.describe(mark),
                "target": tree.describe(target) if target is not None else None,
                "equal_words": (
                    audit.words(choices[0]) == audit.words(target)
                    if len(choices) == 1 and target is not None
                    else None
                ),
                "local": [tree.describe(c) for c in choices],
                "wider": [tree.describe(c) for c in wider],
                "left": " ".join(left.split())[-90:],
                "label": token,
                "right": " ".join(right.split())[:90],
                "url": row["source"]["address"],
            }
        )
    for name in ("within", "between", "leaves", "unresolved"):
        require(counts[name] == doc["counts"].get(name, 0), "Different " + name + " count")
    return counts, records


def analyse():
    require(sha256((HERE / "protocol.md").read_bytes()).hexdigest() == PLAN, "Changed plan")
    annual = audit.load_json(HERE.parents[1] / "results.json")
    raw = gzip.decompress((HERE.parents[1] / "links.json.gz").read_bytes())
    require(sha256(raw).hexdigest() == annual["ledger_sha256"], "Changed annual index")
    ledger = json.loads(raw)
    ledger.update(
        {
            d["key"]: d["links"]
            for d in audit.load_json(HERE.parents[1] / "primary/results.json")["documents"]
        }
    )
    past = survey.check()
    keys = set()
    sizes = Counter()
    flags = {(r["key"], r["index"]) for r in annual["flags"]}
    overlap = []
    docs = {}
    totals = Counter()
    for entry, (group, key, n, digest, root) in zip(past["documents"], survey.inputs(), strict=True):
        if group == "control":
            continue
        require(key == entry["key"] and digest == entry["sha256"] and n == len(ledger[key]), "Wrong text")
        counts, items = scan(root, entry, ledger[key])
        keys.add(key)
        sizes[group + "_texts"] += 1
        sizes[group + "_marks"] += n
        totals.update(counts)
        for r in items:
            if (key, r["index"]) in flags:
                overlap.append({"key": key, "index": r["index"], "group": r["group"]})
        if items:
            docs[key] = items
    require(keys == set(ledger), "Some texts are missing")
    all_cases = [r for group in docs.values() for r in group]
    earlier = sum(
        len([r for r in d["crossing"] if len(r["alternatives"]) == 1])
        for d in past["documents"]
        if d["group"] != "control"
    )
    tables = {}
    for group in ("within", "earlier", "fresh", "leaves", "unresolved"):
        cases = [r for r in all_cases if r["group"] == group]
        by_kind = {}
        for kind in sorted({r["kind"] for r in cases}):
            matches = [r for r in cases if r["kind"] == kind]
            by_kind[kind] = {
                "count": len(matches),
                "results": dict(Counter(r["result"] for r in matches)),
                "wider": sum(bool(r["wider"]) for r in matches),
                "no_local_id": sum(len(r["local"]) == 1 and r["local"][0]["id"] is None for r in matches),
                "earlier_controls": sum(r["prior_control"] for r in matches),
            }
        tables[group] = {"count": len(cases), "cues": by_kind}
    return {
        "plan": PLAN,
        "scope": dict(sizes),
        "counts": dict(totals),
        "earlier": earlier,
        "fresh": totals["between"] - earlier,
        "annual_overlap": overlap,
        "tables": tables,
        "documents": docs,
    }


def verify(record=False):
    data = analyse()
    out = HERE / "results.json.gz"
    content = (json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
    if record:
        out.write_bytes(gzip.compress(content, mtime=0))
    require(gzip.decompress(out.read_bytes()) == content, "Changed readings")
    return data


if __name__ == "__main__":
    args = ArgumentParser(description=__doc__)
    args.add_argument("--record", action="store_true")
    data = verify(args.parse_args().record)
    print(data["scope"], data["counts"])
    for name, table in data["tables"].items():
        print(name, table["count"], {kind: row["results"] for kind, row in table["cues"].items()})
