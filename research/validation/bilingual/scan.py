"""Independent reconstruction of the one-label rule and a two-label sensitivity test."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import gzip
from hashlib import sha256
import re
import unicodedata
from xml.etree import ElementTree as ET

LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"
SITE = "https://www.legislation.gov.uk/"
DATE = "2025-01-01"
EXCLUDE = {LEG + t for t in (
    "Commentaries", "Footnotes", "Versions", "ExplanatoryNotes", "BlockAmendment",
    "BlockExtract", "InlineAmendment", "InlineExtract", "Metadata",
)}
PINS = {LEG + "P" + str(i) for i in range(1, 8)}
PUNCTUATION = str.maketrans("‘’“”", "''\"\"")
QUOTE = re.compile(r'["“]([^"“”]{1,120})["”]')
SECOND = re.compile(r"\s*\(\s*" + QUOTE.pattern + r"\s*\)\s*")
OPERATOR = re.compile(r"(?:means|includes|does not include|has the (?:same )?meaning)\b", re.I)


def require(test, message):
    if not test:
        raise ValueError(message)


def expand(path, digest):
    raw = gzip.decompress(path.read_bytes())
    require(sha256(raw).hexdigest() == digest, f"Changed source {path}")
    return raw


def clean(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def label(text):
    return clean(text).translate(PUNCTUATION).casefold()


@dataclass(frozen=True)
class Unit:
    act: str
    number: int
    address: str
    status: str
    text: str


@dataclass(frozen=True)
class Entry:
    unit: Unit
    first: str
    second: str
    formula: str
    incomplete: bool


def units(root, act, counts):
    """Ascend from each Text to its address. The original scanner descends with inherited state."""
    parent = {child: node for node in root.iter() for child in node}
    for node in root.iter(LEG + "Text"):
        branch = [node]
        while branch[-1] in parent:
            branch.append(parent[branch[-1]])
        if any(n.tag in EXCLUDE or not n.tag.startswith(LEG) for n in branch):
            continue
        main = next((n for n in branch if n.tag == LEG + "P1"), None)
        if main is None or not main.get("DocumentURI"):
            continue
        counts["textUnits"] += 1
        if any(n.tag in EXCLUDE for n in node.iter()):
            counts["unitsWithQuotedBlocksExcluded"] += 1
            continue
        pin = next(n.get("DocumentURI") for n in branch if n.tag in PINS and n.get("DocumentURI"))
        status = next((n.get("Status") for n in branch if n.get("Status")), "")
        text = clean("".join(node.itertext()))
        yield Unit(act, counts["textUnits"], pin.replace("http:", "https:"), status, text)


def introduction(unit):
    """Keep the baseline separator. Only the alternative permits an intervening pair of brackets."""
    text = unit.text
    first = QUOTE.match(text)
    if not first:
        return None
    pos = first.end()
    second = SECOND.match(text, pos)
    if second:
        pos = second.end()
    elif pos < len(text) and text[pos].isspace():
        pos += 1  # Space has already been collapsed.
    else:
        return None
    if not OPERATOR.match(text[pos:]):
        return None
    formula = text[pos:].translate(PUNCTUATION)
    formula = re.sub(r"[;,] (?:and|or)$", "", formula).rstrip(".,;").strip()
    incomplete = (formula.endswith(("—", "–", "-", ":")) or "…" in text
                  or "..." in text.replace(" ", "") or formula.casefold() in {"means", "includes"})
    return Entry(unit, clean(first[1]), second[1] if second else "", formula, incomplete)


def measure(rows):
    """Rebuild the term/formula/destination multiset before comparing any published count."""
    occurrences = defaultdict(Counter)
    for entry in rows:
        u = entry.unit
        occurrences[label(entry.first), entry.formula][u.act, u.address, u.status] += 1
    documents = defaultdict(set)
    variants = Counter()
    exact = set()
    for key, locations in occurrences.items():
        term = key[0]
        variants[term] += 1
        acts = {a for a, _, _ in locations}
        documents[term].update(acts)
        if len(acts) >= 2:
            exact.add(key)
    shared = {term for term, acts in documents.items() if len(acts) >= 2}
    repeated = {key[0] for key in exact}
    multiple = {term for term in shared if variants[term] >= 2}
    totals = dict(instrumentsWithMatches=len({r.unit.act for r in rows}), retained=len(rows),
                  distinctTerms=len(documents), crossInstrumentTerms=len(shared),
                  termsWithCrossInstrumentExactFormula=len(repeated),
                  crossInstrumentExactTermFormulas=len(exact),
                  crossInstrumentTermsWithMultipleFormulas=len(multiple),
                  repeatedAndVaried=len(repeated & multiple))
    return totals, {key: occ for key, occ in occurrences.items() if key[0] in shared}, exact


def published_ledger(book):
    ledger = {}
    for cluster in book["sharedTerms"]:
        acts = set()
        for row in cluster["variants"]:
            key = (cluster["term"], row["formula"])
            require(key not in ledger, "Duplicate published formula")
            ledger[key] = Counter((o["instrument"], o["pin"], o["status"]) for o in row["occurrences"])
            sources = {a for a, _, _ in ledger[key]}
            require(row["instruments"] == len(sources), "Mismatch in published occurrence counts")
            acts.update(sources)
        require(cluster["instruments"] == len(acts), "Mismatch in published instrument counts")
    return ledger


def reverse(entry, candidates):
    """Test adjacent quoted strings in Welsh reading order, regardless of their position in a Text."""
    expected = label(entry.second), label(entry.first)
    matches = []
    for u in candidates:
        if u.address.removesuffix("/welsh") != entry.unit.address:
            continue
        words = list(QUOTE.finditer(u.text))
        for i, (left, right) in enumerate(zip(words, words[1:]), 1):
            if (label(left[1]), label(right[1])) != expected:
                continue
            parens = (u.text[left.end():right.start()].strip() == "(" and
                      u.text[right.end():].lstrip().startswith(")"))
            matches.append(dict(kind="parentheses" if parens else "separated", unit=u.number,
                                first_quote=i, status=u.status, text=u.text))
    return matches
