"""Review links labelled 'subsection (n)' and the wording that governs them."""
from __future__ import annotations

from collections import Counter
import re
from urllib.parse import urlsplit

from outward import LEG, KINDS, ancestors, name, words, require
from audit import RUN, number

SHORT = re.compile(r"subsections? \(([0-9]+[a-z]*)\)", re.I)


def in_quote(node, parents):
    return any(p.tag in RUN for p in ancestors(node, parents))


def matches(node, parents):
    """A number can recur in the host, even where a sentence amends a different Act."""
    match = SHORT.fullmatch(words(node))
    if not match:
        return None
    host = next((p for p in ancestors(node, parents) if name(p) == "P1" and not in_quote(p, parents)), None)
    need = match.group(1).lower()
    found = [] if host is None else [p for p in host.iter(LEG + "P2")
                                     if not in_quote(p, parents) and number(p).lower() == need]
    return host, found


def context(key, nodes, rows, parents):
    by_node = dict(zip(nodes, rows, strict=True))
    for node, r in by_node.items():
        match = matches(node, parents)
        if match is None:
            continue
        host, found = match
        require(host is not None, "Review an unnumbered host")
        row = dict(key=key, index=r["index"], source=r["source"], href=r["href"],
                   label=r["label"], host=host.get("id"), quote=in_quote(node, parents),
                   inside=[a.get("id") for a in found], line=words(next(a for a in ancestors(node, parents) if name(a) == "Text")))
        row["earlier"] = []
        # Earlier named sections (never a reference buried in inserted text).
        for before in host.iter():
            if before is node:
                break
            if (before.tag in KINDS and not in_quote(before, parents)
                    and re.fullmatch(r"sections? [0-9A-Z]+", words(before), re.I)):
                row["earlier"].append(by_node[before]["index"])
        yield row


UNIT = re.compile(r"(section|schedule|part|chapter|paragraph|article|regulation)s? "
                  r"([A-Za-z0-9]*[0-9][A-Za-z0-9]*|[IVXLCDM]+|\([a-zA-Z]\))", re.I)
SECTION = r"(?i:\bsections?) ([A-Za-z0-9]*[0-9][A-Za-z0-9]*)\b"
AFTER = re.compile(r"^(?:(?:,| and| or| to|, and|, or)? *\([A-Za-z0-9]+\))* of " + SECTION)
BEFORE = re.compile(SECTION)


def level(label, href):
    match = UNIT.fullmatch(label)
    if not match:
        return None
    kind, value = match.groups()
    if value.startswith("(") and kind.lower() != "paragraph":
        return None
    path = urlsplit(href).path.strip("/").split("/")
    supplied = [b for a, b in zip(path, path[1:]) if a == kind.lower()]
    last = supplied[-1] if supplied else ""
    result = "absent" if not last else "same" if last == value.strip("()") else "different"
    return {"level": kind.lower(), "number": value.strip("()"), "path": last, "result": result}


def citation_context(node, parents, *, instruction=False):
    """Use words only. Neither the section's markup nor its address is consulted."""
    scope = next(p for p in ancestors(node, parents) if p.tag in RUN or name(p) == "P1")
    source = next(a for a in ancestors(node, parents) if name(a) == "Text")
    texts = []

    def walk(n):
        if n.tag in RUN and n is not scope:
            return
        if name(n) == "Text":
            texts.append(n)
        else:
            for c in n:
                walk(c)

    walk(scope)
    prior = []
    for text in texts:
        if text is source:
            break
        prior.append(words(text))
    else:
        raise ValueError("No line for link")
    def parts(p):
        if p is node:
            yield "\0"
            return
        yield p.text or ""
        for child in p:
            yield from parts(child)
            yield child.tail or ""
    left, right = "".join(parts(source)).split("\0")
    before = " ".join(left.split())
    suffix = re.sub(r"\s+", " ", right)
    following = AFTER.match(suffix)
    if following:
        return "following", following.group(1), words(source)
    for pos, line in enumerate([before] + list(reversed(prior))):
        if instruction:
            # Exploratory comparison, developed after inspecting the plain
            # nearest-mention failures. Ignore cited words inside a heading.
            hits = re.findall(r"(?i:^|, )(?i:in )?" + SECTION, line)
        else:
            hits = BEFORE.findall(line)
        if hits:
            return ("line" if pos == 0 else "earlier"), hits[-1], words(source) if pos == 0 else line
    return "missing", "", ""


def compare(node, parents, row):
    method, candidate, cue = citation_context(node, parents)
    target = re.search(r"/section/([^/#?]+)", row["href"])
    target_section = target.group(1) if target else ""
    result = ("no words" if not candidate else "no section path" if not target_section
              else "same" if candidate == target_section else "different")
    where, first, introduction = citation_context(node, parents, instruction=True)
    alternate = ("no words" if not first else "no section path" if not target_section
                 else "same" if first == target_section else "different")
    return dict(method=method, candidate=candidate, cue=cue, section=target_section, result=result,
                opening=where, initial=first, introduction=introduction, alternate=alternate)


def depth(label, href):
    """Where a path continues below a section, test the last printed number."""
    match = re.fullmatch(r".*/section/[^/]+/([^/]+(?:/[^/]+)?)/?", urlsplit(href).path)
    if not match:
        return None
    last = match.group(1).split("/")[-1]
    token = re.search(r"\(([A-Za-z0-9]+)\)$", label)
    value = token.group(1) if token else ""
    return {"number": value, "path": last,
            "result": "no number" if not value else "same" if last == value else "different"}


def explain(node, parents, check):
    """Preserve a mismatch even where surrounding words account for it."""
    kind, visible, part = check["level"], check["number"], check["path"]
    if kind == "paragraph" and re.fullmatch("[a-zA-Z]", visible):
        host = next(a for a in ancestors(node, parents) if name(a) == "P1")
        for n in host.iter():
            if n is node:
                break
            if (n.tag in KINDS and n.get("URI") == node.get("URI")
                    and re.fullmatch(r"paragraphs? " + re.escape(part), words(n), re.I)):
                return "earlier outer paragraph"
    if kind in {"part", "chapter"} and {"1": "I", "2": "II", "3": "III", "4": "IV"}.get(visible) == part:
        return "Roman"
    return "review"


def analyse(key, nodes, rows, parents):
    for node, r in zip(nodes, rows, strict=True):
        same_level = level(r["label"], r["href"])
        if same_level:
            if same_level["result"] == "different":
                same_level["reading"] = explain(node, parents, same_level)
            r["named"] = same_level
        last = depth(r["label"], r["href"])
        if last:
            r["below_section"] = last
    for v in context(key, nodes, rows, parents):
        idx = v["index"] - 1
        prior = rows[v["earlier"][-1] - 1]["href"] if v["earlier"] else None
        v["prior"] = "none" if prior is None else "same" if prior == v["href"] else "different"
        v.update(compare(nodes[idx], parents, v))
        rows[idx]["short"] = {k: value for k, value in v.items()
                              if k not in {"key", "index", "source", "href", "label"}}


def summary(rows):
    labelled = [r["named"] for r in rows if "named" in r]
    deep = [r["below_section"] for r in rows if "below_section" in r]
    short = [r["short"] for r in rows if "short" in r]
    collision = [s for s in short if s["inside"] and not s["quote"]]
    return {
        "named": {
            "count": len(labelled),
            "results": dict(Counter(a["result"] for a in labelled)),
            "by_level": {k: dict(Counter(a["result"] for a in labelled if a["level"] == k))
                         for k in sorted({a["level"] for a in labelled})},
            "differences": dict(Counter(a["reading"] for a in labelled if "reading" in a)),
        },
        "below_section": dict(Counter(a["result"] for a in deep)),
        "short": {
            "count": len(short),
            "in_quotations": sum(a["quote"] for a in short),
            "collisions_outside": len(collision),
            "prior_in_collisions": dict(Counter(a["prior"] for a in collision)),
            "prior": dict(Counter(a["prior"] for a in short)),
            "nearest_method": dict(Counter(a["method"] for a in short)),
            "nearest": dict(Counter(a["result"] for a in short)),
            "instruction": dict(Counter(a["alternate"] for a in short)),
            "joint": dict(Counter(a["result"] + " / " + a["alternate"] for a in short)),
        },
    }
