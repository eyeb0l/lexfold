"""A small grammar for directional paragraph references. Only structural codes leave the reader."""
from __future__ import annotations

from bisect import bisect_right
import re
import unicodedata

# A numeral means a printed main number. Subdivisions are opaque.
LABEL = r"(?:paragraphs?|paras?)"
NUMBER = r"(?:\[\s*[0-9]{1,4}\s*\]|[0-9]{1,4})"
PART = r"(?:\s*\([a-z0-9]{1,5}\))*"
ITEM = NUMBER + PART
JOIN = r"(?:,(?:\s*\b(?:and|or)\b|\s*&)?|\b(?:and|or|to)\b|&|[-–—])"
DIRECTION = r"\b(?P<direction>above|below)\b"
PATTERN = re.compile(
    rf"\b(?P<label>{LABEL})\b\.?\s*(?P<items>{ITEM}(?:\s*{JOIN}\s*{ITEM})*)\s*,?\s*{DIRECTION}",
    re.IGNORECASE,
)
REVERSE = re.compile(
    rf"{DIRECTION}\s*,?\s*\(\s*(?P<label>{LABEL})\b\.?\s*"
    rf"(?P<items>{ITEM}(?:\s*{JOIN}\s*{ITEM})*)\s*\)", re.IGNORECASE,
)
TAIL = re.compile(rf"(?<!\w){ITEM}\s*,?\s*{DIRECTION}", re.IGNORECASE)
DIRECTIONS = re.compile(DIRECTION, re.IGNORECASE)
FORWARD = re.compile(r"\bset out,? (?:in full in|in|at) $", re.IGNORECASE)
ITEMS = re.compile(ITEM, re.IGNORECASE)
SYMBOLS = {"para":"p", "paras":"P", "paragraph":"g", "paragraphs":"G",
           "and":"+", "or":"|", "to":"~", "above":"<", "below":">"}
WORDS = {v:k for k,v in SYMBOLS.items()}
SUBDIVISION = re.compile(r"\([a-z0-9]{1,5}\)", re.IGNORECASE)


def norm(text):
    return " ".join(unicodedata.normalize("NFKC", text).replace("\u00ad", "").split())


def encode(match):
    """Keep only punctuation, main numbers, token types and spacing."""
    text = SUBDIVISION.sub("(x)", match[0].lower())
    return re.sub("[a-z]+", lambda m: SYMBOLS.get(m[0], m[0]), text)


def read(code, reverse=False):
    text = "".join(WORDS.get(c, c) for c in code)
    match = (REVERSE if reverse else PATTERN).fullmatch(text)
    if not match or encode(match) != code:
        raise ValueError("Unrecognised reference code")
    numbers = [int(re.search(r"[0-9]+", m[0])[0]) for m in ITEMS.finditer(match["items"])]
    return match["label"], numbers, match["direction"]


def movement(source, target, last, direction):
    if not 1 <= target <= last:
        return "absent"
    if target == source:
        return "same"
    if (direction == "above") != (target < source):
        return "opposite"
    return "as_stated"


def enclosed(text, match):
    """Simple screen. Deliberately do not try to reconstruct the syntax of a quotation."""
    left = text[:match.start()]
    right = text[match.end():]
    return (left.rfind("“") > left.rfind("”") and right.find("”") >= 0
            and (right.find("“") < 0 or right.find("”") < right.find("“")))


def forward(text):
    """Exploratory selection made after seeing the reference in [2024] UKSC 24."""
    return [i for i, m in enumerate(PATTERN.finditer(text), 1)
            if m["direction"].lower() == "below" and FORWARD.search(text[:m.start()])]


def scan(values):
    """Input is a list of (one-based block or page, text) within a main numbered span."""
    pieces, locations, starts = [], [], []
    size = 0
    for loc, value in values:
        part = norm(value)
        if part:
            pieces.append(part)
            locations.append(loc)
            starts.append(size)
            size += len(part) + 1
    text = " ".join(pieces)
    matches = list(PATTERN.finditer(text))
    reversed_hits = list(REVERSE.finditer(text))
    digits = {m.end() for m in TAIL.finditer(text)}
    terminals = {m.end() for m in matches}
    if not terminals <= digits:
        raise ValueError("Direction phrase missing from numeric tails")
    near = sorted(digits - terminals)
    def where(pos):
        return locations[bisect_right(starts, pos) - 1]
    def item(m):
        return [m.start(), where(m.start()), where(m.end() - 1), encode(m), enclosed(text, m)]
    evidence = [[item(m) for m in matches], [[pos, where(pos-1)] for pos in near],
                len(DIRECTIONS.findall(text)), [item(m) for m in reversed_hits]]
    return evidence, text


def comparison(left, right, reverse=False):
    """Align PDF extractions by letter and digit offsets, including a missing match."""
    pattern = REVERSE if reverse else PATTERN
    def spans(text):
        return {sum(c.isalnum() for c in text[:m.start()]): m for m in pattern.finditer(text)}

    expected, observed = spans(left), spans(right)
    if set(observed) - set(expected):
        raise ValueError("An additional reference needs inspection")
    missing = []
    for i, (start, match) in enumerate(expected.items(), 1):
        if start in observed:
            if encode(match).replace(" ", "") != encode(observed[start]).replace(" ", ""):
                raise ValueError("PDF reference differs")
            continue
        # Determine whether a whole-word test failed because the second
        # extraction added an internal space. Do not join numbers to get a hit.
        a = [j for j, c in enumerate(match[0]) if c.isalnum()]
        b = [j for j, c in enumerate(right) if c.isalnum()][start:start+len(a)]
        if "".join(match[0][j] for j in a) != "".join(right[j] for j in b):
            raise ValueError("Unmatched PDF characters")
        splits = []
        for k in range(1, len(a)):
            if a[k] == a[k-1] + 1 and right[b[k-1]+1:b[k]].isspace():
                j = match.start() + a[k]
                if match.start("label") < j < match.end("label"):
                    splits.append("label")
                elif match.start("direction") < j < match.end("direction"):
                    splits.append("direction")
                elif match[0][a[k-1]:a[k]+1].isdigit():
                    splits.append("digits")
                else:
                    raise ValueError("Inspect word break in list")
        if not splits:
            raise ValueError("Missing PDF phrase without an internal space")
        missing.append([i, splits])
    return missing
