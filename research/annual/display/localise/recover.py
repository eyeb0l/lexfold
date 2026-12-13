"""Locate the printed counterpart of an unaddressed CLML P1 in the frozen XHTML."""
from __future__ import annotations

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urldefrag, urljoin, urlsplit
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
SITE = "https://www.legislation.gov.uk/"
L = "{http://www.legislation.gov.uk/namespaces/legislation}"
H = "{http://www.w3.org/1999/xhtml}"
M = "{http://www.w3.org/1998/Math/MathML}"
LEVELS = {L + f"P{i}" for i in range(1, 8)}
HEADINGS = {H + f"h{i}" for i in range(1, 7)}
SEPARATORS = HEADINGS | {H+x for x in ("p", "td", "th", "div", "li")}
PROTOCOL = "02ce2f10452c6fd555d615f3829b14badf7267698f250095a3f05740947445fc"
OBJECT = "\ufffc"  # One object marker per linked graphic, no equation inferred from it.


class Incomplete(ValueError):
    """Missing or unfamiliar evidence must not produce a positive identification."""


def need(test, message):
    if not test:
        raise Incomplete(message)


def one(items, message):
    values = list(items)
    need(len(values) == 1, message)
    return values[0]


def plain(node):
    return " ".join("".join(node.itertext()).split())


def classes(node):
    return node.get("class", "").split()


def index_ids(tree):
    found = defaultdict(list)
    for node in tree.iter():
        if node.get("id"):
            found[node.get("id")].append(node)
    return found


def ancestors(node, parents):
    while node in parents:
        node = parents[node]
        yield node


def missing_links(html, url):
    need(not any(el.get("href") for el in html.iter(H+"base")), "Unexpected HTML base URL")
    ids = index_ids(html)
    missing = Counter()
    for a in html.iter(H+"a"):
        href = a.get("href", "")
        if "#" in href:
            page, fragment = urldefrag(urljoin(url, href))
            ref = unquote(fragment, errors="strict")
            if page == url and ref and ref not in ids:
                missing[ref] += 1
    return missing


class Neighbours:
    """Closest preceding and following occurrences, including repeated IDs."""
    def __init__(self, tree, public_ids):
        self.offset = {node: i for i, node in enumerate(tree.iter())}
        self.anchors = {i: node.get("id") for node, i in self.offset.items()
                        if node.get("id") in public_ids}
        self.positions = sorted(self.anchors)

    def around(self, node):
        i = bisect_left(self.positions, self.offset[node])
        return (self.anchors[self.positions[i-1]] if i else None,
                self.anchors[self.positions[i]] if i < len(self.positions) else None)


def tokens(text):
    # Retain case, all punctuation and word boundaries. Ignore layout whitespace.
    return re.findall(r"\w+|[^\w\s]", text)


def graphic(url):
    need(url.startswith("/") or urlsplit(url).scheme in {"http", "https"},
         "Graphic address needs a document base")
    location = urlsplit(urljoin(SITE, url))
    need(location.scheme in {"http", "https"} and location.netloc == "www.legislation.gov.uk"
         and "/images/" in location.path and not location.query and not location.fragment,
         "Unexpected graphic address")
    return location.path


def xml_body(body, ids):
    images = []

    def render(n):
        if n.tag == L+"Pnumber":
            return n.get("PuncBefore", "(") + plain(n) + n.get("PuncAfter", ")")
        if n.tag == L+"OrderedList":
            labels = {"alpha": "abcdefghijklmnopqrstuvwxyz",
                      "roman": "i ii iii iv v vi vii viii ix x".split()}.get(n.get("Type"))
            need(labels and len(n) <= len(labels) and n.get("Decoration") == "parens"
                 and set(n.attrib) == {"Type", "Decoration"}
                 and all(x.tag == L+"ListItem" and set(x.attrib) <= {"id"} for x in n),
                 "Unsupported list labels")
            return " ".join(f"({labels[i]})" + render(item) for i, item in enumerate(n))
        if n.tag == L+"BlockAmendment":
            need(n.get("Format") == "double", "Unsupported nested quotation")
            return "“" + " ".join(render(child) for child in n) + "”"
        if n.tag == L+"Formula":
            one(n.findall(M+"math"), "Expected a single equation")
            version = one(ids.get(n.get("AltVersionRefs"), []), "Missing graphic alternative")
            need(version.tag == L+"Version" and version.get("Class") == "graphic",
                 "Expected a graphic version")
            image = one(version.iter(L+"Image"), "Ambiguous graphic version")
            resource = one(ids.get(image.get("ResourceRef"), []), "Ambiguous graphic resource")
            need(resource.tag == L+"Resource", "Expected a resource")
            path = one(resource.findall(L+"ExternalVersion"), "Ambiguous graphic URI")
            images.append(graphic(path.get("URI", "")))
            return OBJECT + " " + " ".join(render(x) for x in n if x.tag != M+"math")
        if n.tag in {L+"Text", L+"Title", L+"AppendText"}:
            return "".join(n.itertext())
        return " ".join([n.text or ""] + [render(c) + (c.tail or "") for c in n])

    result = tokens(render(body))
    need(result and any(x[0].isalnum() for x in result), "No body words")
    need(result.count(OBJECT) == len(images), "Unexpected XML graphic marker")
    return result, images


class EndQuote(Exception):
    pass


def html_body(snippet, slot):
    """Read independently to the next heading or the end of the outer quotation."""
    text, images = [snippet[slot].tail or ""], []
    depth = 0

    def consume(node):
        nonlocal depth
        if "LegAmendQuote" in classes(node):
            quote = plain(node)
            need(quote in {"“", "”"}, "Unrecognised quotation marker")
            if quote == "”" and depth == 0:
                raise EndQuote
            depth += 1 if quote == "“" else -1
        if node.tag == H+"img":
            need("LegInlineImage" in classes(node), "Unexpected body image")
            images.append(graphic(node.get("src", "")))
            text.append(OBJECT)
        text.append(node.text or "")
        for child in node:
            consume(child)
            text.append(child.tail or "")
        if node.tag in SEPARATORS:
            text.append(" ")

    for i in range(slot+1, len(snippet)):
        sibling = snippet[i]
        if sibling.tag in HEADINGS and "LegP2GroupTitle" not in classes(sibling):
            need(depth == 0, "Unclosed nested quotation")
            boundary = "heading"
            break
        need("LegAnchorID" not in classes(sibling), "Unexpected anchor in body")
        try:
            consume(sibling)
            text.append(sibling.tail or "")
        except EndQuote:
            boundary = "quote"
            break
    else:
        raise Incomplete("No independent body boundary")
    result = tokens("".join(text))
    need(result.count(OBJECT) == len(images), "Unexpected HTML graphic marker")
    return result, images, boundary


@dataclass
class Heading:
    node: ET.Element
    slot: int
    number: str
    title: str
    number_class: str
    class_ordinal: int
    type_ordinal: int
    neighbours: tuple
    instruction: str | None

    @property
    def quoted(self):
        return bool(re.fullmatch(r"LegP1No(?:C\d+)+Amend\d*", self.number_class))

    @property
    def css(self):
        tag = self.node.tag.removeprefix(H)
        return (f"#viewLegSnippet > {tag}:nth-of-type({self.type_ordinal})"
                f" > span.{self.number_class}:nth-child(1)")


def headings(html, snippet, public_ids):
    neighbourhood = Neighbours(html, public_ids)
    ordinals, frequencies, by_tag = {}, Counter(), Counter()
    for span in html.iter(H+"span"):
        for cls in classes(span):
            if cls.startswith("LegP1No"):
                frequencies[cls] += 1
                ordinals[span, cls] = frequencies[cls]

    # Track only explicitly marked quotation delimiters. Opening quotation marks
    # inside the words of a definition do not start a new amendment.
    leads = []
    previous_text = None
    for i, node in enumerate(snippet):
        by_tag[node.tag] += 1
        for item in node.iter():
            if item.get("id") in public_ids:
                leads.clear()
            if "LegAmendQuote" in classes(item):
                if plain(item) == "“":
                    leads.append(previous_text)
                elif plain(item) == "”" and leads:
                    leads.pop()
        if node.tag in HEADINGS and {"LegP1Container", "LegP1ContainerFirst"} & set(classes(node)):
            need(len(node) == 2 and all(c.tag == H+"span" for c in node)
                 and any(c.startswith("LegP1GroupTitle") for c in classes(node[1])),
                 "Unrecognised P1 heading layout")
            cls = one((c for c in classes(node[0]) if c.startswith("LegP1No")),
                      "Ambiguous printed number element")
            number = plain(node[0])
            if any("LegAmendQuote" in classes(x) and plain(x) == "“" for x in node[0].iter()):
                number = number.removeprefix("“")
            yield Heading(node, i, number, plain(node[1]), cls, ordinals[node[0], cls],
                          by_tag[node.tag], neighbourhood.around(node[0]),
                          leads[-1] if leads else None)
        if plain(node):
            rhs = [x for x in [node, *node] if "LegRHS" in classes(x)]
            previous_text = plain(rhs[0]) if node.tag == H+"p" and len(rhs) == 1 else None


def locate(row, node, parents, ids, public, html_ids, snippet, candidates):
    group = parents.get(node)
    need(node.tag == L+"P1" and group is not None and group.tag == L+"P1group"
         and [x.tag for x in group] == [L+"Title", L+"P1"]
         and [x.tag for x in node] == [L+"Pnumber", L+"P1para"], "Expected one grouped P1")
    block = one((x for x in ancestors(node, parents) if x.tag == L+"BlockAmendment"),
                "Expected one enclosing amendment")
    need(block.get("Context") == "main", "Unexpected amendment context")
    container = parents[block]
    slot = list(container).index(block)
    need(slot and container[slot-1].tag == L+"Text", "Missing introductory instruction")
    lead = plain(container[slot-1])
    number = one(node.findall(L+"Pnumber"), "Expected one printed number")
    label = plain(number)
    printed = number.get("PuncBefore", "") + label + number.get("PuncAfter", "")
    title = plain(group[0])
    before, after = public.around(node)
    need(label and title and lead and before and after, "Missing XML context")
    need(len(ids[before]) == len(ids[after]) == 1, "Ambiguous XML context")
    for anchor in (before, after):
        nodes = html_ids[anchor]
        # Some schedule numbers carry the same ID on both wrapper and child.
        need(len(nodes) == 1 or (len(nodes) == 2 and nodes[1] in nodes[0]
                                and plain(nodes[0]) == plain(nodes[1])),
             "Absent or separated public markers")
    body, images = xml_body(one(node.findall(L+"P1para"), "Expected one provision body"), ids)
    row.update(number=label, printed_number=printed, title=title, instruction=lead,
               public_before=before, public_after=after, body_tokens=len(body),
               body_sha256=sha256("\n".join(body).encode()).hexdigest(),
               graphic_paths=images, public_id_occurrences=[len(html_ids[before]), len(html_ids[after])])

    same_number = [h for h in candidates if h.number == printed]
    same_pair = [h for h in same_number if h.title == title]
    quoted = [h for h in same_pair if h.quoted]
    neighbours = [h for h in quoted if h.neighbours == (before, after)]
    contextual = [h for h in neighbours if h.instruction == lead]
    matches, issues = [], []
    for h in contextual:
        try:
            wording, paths, end = html_body(snippet, h.slot)
            need(wording == body, "Body token sequence differs")
            need(paths == images, "Graphic resource differs")
            matches.append((h, end))
        except Incomplete as error:
            issues.append(str(error))
    row["candidates"] = {
        "number": len(same_number), "quoted_number": sum(h.quoted for h in same_number),
        "title": sum(h.title == title for h in candidates), "number_title": len(same_pair),
        "quoted_pair": len(quoted), "neighbours": len(neighbours),
        "instruction": len(contextual), "body": len(matches),
    }
    need(matches, ", ".join(sorted(set(issues))) or "No matching heading in public context")
    if len(matches) > 1:
        row["status"] = "ambiguous"
        row["alternatives"] = [h.css for h, _ in matches]
        raise Incomplete("Multiple equally supported destinations")
    h, end = matches[0]
    row.update(status="located", confidence="high", number_css=h.css,
               number_class=h.number_class, class_ordinal=h.class_ordinal,
               number_text=plain(h.node[0]), heading_tag=h.node.tag.removeprefix(H),
               body_end=end)


def analyse(key, root, html):
    missing = missing_links(html, SITE+key)
    if not missing:
        return []
    ids, html_ids = index_ids(root), index_ids(html)
    named = {a.get("name") for a in html.iter(H+"a")}
    refs = Counter(link.get("Ref") for link in root.iter(L+"InternalLink"))
    parents = {c: node for node in root.iter() for c in node}
    outside = {n.get("id") for n in root.iter() if n.tag in LEVELS and n.get("id")
               and not any(a.tag == L+"BlockAmendment" for a in ancestors(n, parents))}
    public = Neighbours(root, outside)
    try:
        snippet = one(html_ids["viewLegSnippet"], "Expected one legislative text")
        candidates = list(headings(html, snippet, outside))
    except Incomplete as error:
        # Without an exhaustive heading inventory, uniqueness is unproved.
        return [dict(key=key, ref=ref, pointers=count, status="open", confidence="unresolved",
                     number_css=None, reason=str(error)) for ref, count in sorted(missing.items())]
    rows = []
    for ref, count in sorted(missing.items()):
        row = dict(key=key, ref=ref, pointers=count, status="open",
                   confidence="unresolved", number_css=None)
        try:
            need(ref not in named, "Legacy named anchor exists")
            need(refs[ref] == count, "Pointer counts differ")
            node = one(ids[ref], "Missing or duplicated XML target")
            locate(row, node, parents, ids, public, html_ids, snippet, candidates)
        except Incomplete as error:
            row["reason"] = str(error)
        rows.append(row)
    collisions = Counter(r["number_css"] for r in rows if r["number_css"])
    for row in rows:
        if collisions[row["number_css"]] > 1:
            row.update(status="ambiguous", confidence="unresolved",
                       alternatives=[row["number_css"]], number_css=None,
                       reason="Distinct XML references share a number element")
            for field in ("number_class", "class_ordinal", "number_text", "heading_tag", "body_end"):
                row.pop(field)
    return rows


def build():
    # These shared readers validate the archived capture receipts. Neither performs
    # the present matching, and this script does not fetch pages or graphic files.
    sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]
    from assets import documents
    from blocks.survey import inputs

    need(sha256((HERE/"protocol.md").read_bytes()).hexdigest() == PROTOCOL, "Protocol changed")
    pages = {}
    for url, _, receipt, raw in documents():
        key = url.removeprefix(SITE)
        need(url.startswith(SITE) and key not in pages and "/2025/" in key,
             "Unexpected page identity")
        need(sha256(raw).hexdigest() == receipt["sha256"], "HTML capture changed")
        pages[key] = (receipt["sha256"], raw)
    rows, sources = [], {}
    for source, key, _, xml_hash, root in inputs():
        if source == "control":
            continue
        need(key in pages, "Unpaired source " + key)
        html_hash, raw = pages.pop(key)
        found = analyse(key, root, ET.fromstring(raw))
        sources[key] = dict(html=SITE+key, xml=SITE+key+"/data.xml",
                            html_sha256=html_hash, xml_sha256=xml_hash,
                            targets=len(found), pointers=sum(r["pointers"] for r in found))
        rows.extend(found)
    need(not pages, "Unpaired HTML capture")
    rows.sort(key=lambda r: (r["key"], r["ref"]))
    located = [r for r in rows if r["status"] == "located"]
    summary = dict(
        pages=len(sources), affected_pages=sum(d["targets"] > 0 for d in sources.values()),
        pointers=sum(r["pointers"] for r in rows), targets=len(rows), located=len(located),
        unresolved=len(rows)-len(located), located_pointers=sum(r["pointers"] for r in located),
        multiple_candidates={n: sum(r.get("candidates", {}).get(n, 0) > 1 for r in rows)
                             for n in ("number", "quoted_number", "title", "number_title",
                                       "quoted_pair", "body")},
        number_classes=dict(Counter(r["number_class"] for r in located)),
        headings=dict(Counter(r["heading_tag"] for r in located)),
        body_ends=dict(Counter(r["body_end"] for r in located)),
        body_tokens=sum(r["body_tokens"] for r in located),
        graphic_targets=sum(bool(r["graphic_paths"]) for r in located),
        marked_numbers=sum(r["number_text"] != r["printed_number"] for r in located),
        punctuated_numbers=sum(r["printed_number"] != r["number"] for r in located),
        repeated_public_ids=sum(max(r["public_id_occurrences"]) > 1 for r in located))
    need((len(sources), len(rows), summary["pointers"]) == (73, 515, 2040),
         "Reconcile the archived sample before reporting")
    return dict(protocol_sha256=PROTOCOL, summary=summary, documents=dict(sorted(sources.items())),
                rows=rows)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="compare with saved results without writing")
    args = cli.parse_args()
    result = build()
    path = HERE/"results.json"
    raw = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode()
    if args.check:
        need(path.read_bytes() == raw, "Reconstructed results changed")
    else:
        path.write_bytes(raw)
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
