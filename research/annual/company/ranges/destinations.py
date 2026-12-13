"""Compare the printed readings to the destinations after the scope pass."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from scan import OLD
from sources import BLOCK, HTTP, LEG, OUT, SITE, ancestors, number, require, words


MARK = OUT | {LEG + "InternalLink"}
SUB = re.compile(r"(?:In|Omit|After|For|Before|At the end of) subsections? (\(\w+\))", re.I)
HEADING = re.compile(r"(?:For|In) the (?:title|heading)\b", re.I)
SHORT = re.compile(r"(?:(?:subsections?|paragraphs?|sub-paragraphs?) )?\([A-Za-z0-9]+\)", re.I)
PRIOR = re.compile(r"^Section ([0-9A-Z]*\d[0-9A-Z]*)\b.*?\bis amended\b", re.I)


def matches_section(href, expected):
    url = urlsplit(href)
    if url.scheme not in ("http", "https") or url.netloc != "www.legislation.gov.uk":
        return False
    path = url.path.strip("/").removeprefix("id/")
    return path == expected or path.startswith(expected + "/")


def compact(s):
    return "".join((s or "").split())


def spans(text):
    """Start and end indices for each mark in the whitespace-free line."""
    offset = 0
    marks = []

    def visit(n):
        nonlocal offset
        start = offset
        offset += len(compact(n.text))
        for child in n:
            visit(child)
            offset += len(compact(child.tail))
        if n.tag in MARK:
            marks.append((start, offset, n))
    visit(text)
    require(offset == len(compact(words(text))), "Bad character map")
    return marks


def marked(text, start, stop):
    line = words(text)
    a, b = len(compact(line[:start])), len(compact(line[:stop]))
    matches = [(i, j, n) for i, j, n in spans(text) if i < b and a < j]
    if not matches:
        return None
    require(len(matches) == 1 and matches[0][0] <= a and matches[0][1] >= b,
            "Multiple or partial links at " + line[start:stop])
    return matches[0][-1]


class Edition:
    def __init__(self, page, root, parents):
        self.parents = parents
        self.key = page["key"]
        self.outward = {}
        self.local = {n: i for i, n in enumerate(root.iter(LEG + "InternalLink"), 1)}
        self.identifiers = {}
        requested = {n.get("Ref") for n in self.local}
        for node in root.iter():
            if node.get("id") in requested:
                require(node.get("id") not in self.identifiers, "Duplicate id " + node.get("id"))
                self.identifiers[node.get("id")] = node
        nodes = [n for n in root.iter() if n.tag in OUT]
        for i, (node, r) in enumerate(zip(nodes, page["rows"], strict=True), 1):
            src = next(n.get("DocumentURI") for n in ancestors(node, parents) if n.get("DocumentURI"))
            uri = node.get("URI")
            href = "/" + uri.removeprefix(HTTP) if uri.startswith(HTTP) else uri
            require((r["index"], r["label"], r["kind"], r["uri"], r["href"], r["source"]) ==
                    (i, words(node), node.tag.removeprefix(LEG), uri, href, src.replace(HTTP, SITE)),
                    "Unmatched outward link " + self.key + " " + str(i))
            self.outward[node] = r
        self.prior = {d["source"]: d for d in page["directions"]}
        self.pairs = {e["source"]: e for e in page["endpoints"]}
        require(len(self.prior) == len(page["directions"]) == len(page["endpoints"]) ==
                len(self.pairs) and self.prior.keys() == self.pairs.keys(), "Endpoint sample")

    def mark(self, text, start, stop):
        node = marked(text, start, stop)
        if node is None:
            return dict(kind="plain")
        if node in self.outward:
            r = self.outward[node]
            return dict(kind="outward", label=r["label"], index=r["index"], href=r["href"])
        ref = node.get("Ref")
        require(ref in self.identifiers, "Dangling endpoint")
        return dict(kind="local", label=words(node), index=self.local[node], href="#" + ref)

    def endpoint_checks(self, row, line, match):
        printed = ["left"] if row["join"] == "one" else ["left", "right"]
        expected = [row["members"][0], row["members"][-1]]
        ends = []
        for name, address in zip(printed, expected):
            end = self.mark(line, *match.span(name))
            end["expected"] = address
            if end["kind"] == "local":
                end["correct"] = end["href"] == "#" + address
            ends.append(end)
        row["endpoints"] = ends
        kinds = [r["kind"] if r["kind"] != "local" else "yes" if r["correct"] else "no" for r in ends]
        row["endpoint_result"] = "/".join(kinds)

    def earlier(self, decision, line, unit):
        code = decision["address"]
        prior, pair = self.prior.pop(code), self.pairs.pop(code)
        require(prior["line"] == pair["line"] == words(line) and pair["host"] == prior["host"],
                "Prior passage " + code)
        old, = OLD.finditer(words(line))
        for index, name in [(2, "left"), (3, "right")]:
            start, stop = old.span(index)
            seen = self.mark(line, start - 1, stop + 1)
            expected = pair[name]
            require((seen["kind"], seen.get("index"), seen.get("label"), old[index]) ==
                    (expected["kind"], expected.get("index"), expected.get("label"), expected["number"]),
                    "Earlier marked range " + code)
            if seen["kind"] == "local":
                target = self.identifiers[expected["ref"]]
                require(seen["href"] == "#" + expected["ref"] and number(target) == old[index] and
                        target.tag == LEG + "P2" and self.parents[self.parents[target]].get("id") == expected["target_host"],
                        "Different original target")
            if seen["kind"] == "outward":
                require(self.outward[marked(line, start - 1, stop + 1)]["uri"] == expected["uri"], "Outward range")
        tier = self.parents[unit]
        peers = [number(n) for n in tier.findall(LEG + "P2")]
        lo, hi = int(old[2]), int(old[3])
        proposed = [str(i) for i in range(lo, hi + 1)]
        run = [i for i, label in enumerate(peers) if label in proposed]
        complete = ([peers[i] for i in run] == proposed and run == list(range(run[0], run[-1] + 1)))
        return dict(edition=self.key, source=code, text=words(line), purpose=decision["purpose"],
                    direction=decision["purpose"].startswith("amend/"), status=pair["status"],
                    first=lo, last=hi, siblings=complete, later=complete and run[0] > peers.index(number(unit)),
                    original_section=prior["status"] == "range")

    def members(self, entry, elements):
        """Keep every link and the first local anchor, even when it is plain text."""
        expected = f'{entry["act"]}/section/{entry["section"]}'
        for unit in elements:
            line = unit.find(LEG + "P2para/" + LEG + "Text")
            opening = words(line)
            sub = SUB.match(opening)
            if sub:
                lead = self.mark(line, *sub.span(1))
                lead["number"] = sub[1]
            else:
                require(HEADING.match(opening), "Read the opening: " + opening)
                lead = dict(kind="heading")
            marks, local = [], []
            for n in unit.iter():
                if n.tag not in MARK:
                    continue
                chain = list(ancestors(n, self.parents))
                kind = ("block" if any(x.tag in BLOCK for x in chain) else
                        "inline" if any(x.tag == LEG + "InlineAmendment" for x in chain) else "instruction")
                if n in self.local:
                    local.append(dict(index=self.local[n], label=words(n), href="#" + n.get("Ref"), context=kind))
                    continue
                raw = self.outward[n]
                quoted = kind != "instruction"
                short = bool(SHORT.fullmatch(raw["label"]))
                role = "quoted" if quoted else "instruction" if short else "other"
                clause = next(x for x in chain if x.tag == LEG + "Text")
                offset, = [(i, j) for i, j, mark in spans(clause) if mark is n]
                mark = {k: raw[k] for k in ("index", "source", "href", "label")}
                mark.update(role=role, context=kind, short=short, agrees=matches_section(raw["href"], expected),
                            clause=words(clause), span=list(offset))
                marks.append(mark)
            yield dict(address=unit.get("id"), position=number(unit), lead=lead, opening=opening, links=marks, local=local)

    def compare(self, selected):
        sections = []
        for row, line, units, match in selected:
            self.endpoint_checks(row, line, match)
            row["outward"] = [self.outward[n]["index"] for member in units for n in member.iter() if n in self.outward]
            if row["object"] != "section":
                continue
            members = list(self.members(row, units))
            marks = [m for r in members for m in r["links"]]
            require([v["index"] for v in marks] == row["outward"], "Incomplete coverage")
            old = self.prior.get(row["source"])
            if old and old["status"] == "range":
                require(PRIOR.match(row["text"]) and row["members"] == old["elements"] and
                        row["section"] == old["section"], "Reconcile the earlier range")
                for mark, earlier in zip(marks, old["links"], strict=True):
                    answer = "quotation" if mark["role"] == "quoted" else "same" if mark["agrees"] else "different"
                    require((mark["index"], mark["label"], answer) ==
                            (earlier["index"], earlier["label"], earlier["result"]), "Earlier outward row")
            sections.append(dict(edition=self.key, source=row["source"], section=row["section"], act=row["act"],
                                 in_previous_24=bool(old and old["status"] == "range"), members=members))
        return sections
