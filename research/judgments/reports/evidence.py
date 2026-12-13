"""Local-only extraction of reference forms. The public archive contains no judgments."""
from __future__ import annotations

from bisect import bisect_right
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re
import sys

from grammar import (DIVISIONS, FAMILIES, FORMS, MARKER, NEUTRAL, SCOTTISH,
                     find_junctions, gap, neutral, reports)

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path[:0] = [str(STUDY / "assent/headings"), str(STUDY)]
try:
    import bylines
    from screen import body, digest, require
finally:
    del sys.path[:2]

SEALS = {
    "reports/dictionary.md": "cdcbf3085c026890e78acaa6f28a7030ea31513740a93d35454a37a376e364eb",
    "reports/repeated-year.md": "e5b35f7c01baae4659e5846048da04e3008def953ee7994f84066357755cc518",
    "reports/coverage.md": "23ae4bd20b0f121f41ee6bb6927bfa6f8d33357b613d7153200b7af7f6d219f4",
    "reports/backfill.md": "68786e676d960394b7f00d2942636c01fd2d9c59ff240a37de8321f842809a99",
    "chronology/results.json": "fc97a717318fa39fc58ffb14365c8da0e640153b743031490d1ca5bb06d42b26",
    "reports/protocol.md": "c861380949aad4ccb40aeee834a65279d0914701b93211c05841e976db9a20f1",
    "reports/choices.md": "4c860bed1851e8406c4597085c3c625b16e10147ee36cde8e35abbbac9ec7269",
    "readings.json": "944362053930f5179de49d67ea0646a7cf7ef0004116d3b79e3424467e0ec297",
    "papers.json": "3fad63b93c727c2bc0d78603b25620400e4df416b4fbf4bf416c7241996ebd20",
    "results.json": "3cb8793d8d4069f094c3cdc67079fd1b13bdf061c5e8338f8518b742aabb74ea",
    "assent/headings/markers.json.xz": "d0fd20dd444cc7e1801b7fbf28beb720e174b46423e57f848937afb23f202ba4",
    "assent/headings/register.json": "f161f8a7c11d91f26cca3ce7eaa099352da477d9f0e6639b0abe806f9aa11314",
}


def read(path):
    def unique(items):
        obj = dict(items)
        require(len(items) == len(obj), "Duplicate key in " + path.name)
        return obj
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def inputs():
    for name, sha in SEALS.items():
        require(sha256((STUDY / name).read_bytes()).hexdigest() == sha, "Changed " + name)
    scope = read(STUDY / "results.json")["records"]
    reg, locations = bylines.load()
    sources = bylines.sources(read(STUDY / "readings.json")["pages"])
    papers = read(STUDY / "papers.json")["documents"]
    require(len(reg) == len(scope) == 130 and len(locations) == 161, "Changed scope")
    choices = {}
    for row in scope:
        cite = row["citation"]
        entry = reg[cite]
        urls = row["html"]
        require(urls == entry["editions"] == sorted(sources[cite])
                and urls[0] == entry["url"], "Changed HTML order")
        rec = papers[cite]
        require(row["pdf"] == rec["document"]["url"]
                and row["handed"] <= "2026-12-01", "Check PDF or date")
        require(cite not in choices, "Duplicate judgment")
        choices[cite] = row
    return choices, reg, locations, sources, papers


# Truncate each marker's surroundings at the nearest word outside this
# citation vocabulary. This reduction never needs to identify a citation pair.
LEXICON = set(re.findall("[A-Za-z]+", " ".join((*FORMS, *DIVISIONS, *FAMILIES,
                                                "Civ Crim D P Q PC s ALL"))))
LETTERS = re.compile(r"[^\W\d_]+|\d{5,}|[^A-Za-z0-9 \[\]().,;:’'&/\-]+")
RADIUS = 82


def window(text, marker):
    """Keep literal citation forms and enough of the stop character to test word boundaries."""
    lo, hi = max(0, marker.start() - RADIUS), min(len(text), marker.end() + RADIUS)
    start, stop = lo, hi
    for token in LETTERS.finditer(text, lo, hi):
        if marker.start() <= token.start() and token.end() <= marker.end():
            continue
        if token[0] in LEXICON:
            continue
        if token.start() and text[token.start() - 1].isdigit() and token[0] in {"per", "the", "at"}:
            continue
        if token.end() <= marker.start():
            start = token.end()
        elif token.start() >= marker.end():
            stop = token.start()
            break
        else:
            require(False, "Marker outside lexicon")
    # A cut must not turn e.g. 24A into a recognised page 24. 'x' indicates a
    # word boundary obstruction. The mask is never evidence of surrounding words.
    left = "x" if start and text[start - 1].isalnum() else ""
    right = "x" if stop < len(text) and text[stop].isalnum() else ""
    return [marker.start(), left + text[start:marker.start()],
            marker[0], text[marker.end():stop] + right]


def direct(text, found):
    """Review adjacency in both directions in the full text, without clipping."""
    out = []
    starts = [m.start() for m, _ in found]
    for item in NEUTRAL.finditer(text):
        if neutral(item) is None:
            continue
        point = bisect_right(starts, item.start())
        for r, _ in found[max(0, point-1):point+1]:
            if gap(text, item.end(), r.start()) or gap(text, r.end(), item.start()):
                out.append([item.start("family"), r.start()])
    return out


def unpack(row):
    at, before, marker, after = row
    text = before + marker + after
    require(MARKER.fullmatch(marker) and any(m.start() == len(before)
            for m in MARKER.finditer(text)), "Clipped court marker")
    return text, len(before), at-len(before)


# A separate search for neighbouring dates. No closed list of reporters in
# either direction. Keep only locations for review against the originals.
DATE = r"(?:\[ *[0-9]{4} *\]|\( *[0-9]{4} *\))"
AFTER = re.compile(rf"[^\w]{{0,8}}?(?:{DATE}|(?<!\d)[0-9]{{4}} +[A-Z])")
BEFORE = re.compile(rf"{DATE} *(?:[0-9]+ *)?[A-Za-z][A-Za-z. ’'&()/\-]{{0,30}}"
                    r" *\[?[0-9]+\]?[\W]{0,8}$")


def neighbours(text, exact):
    paired = {k for k, _ in exact}
    missing = {"before": [], "after": []}
    for m in NEUTRAL.finditer(text):
        n = neutral(m)
        if n is None or n.missing:
            continue
        at = m.start("family")
        if BEFORE.search(text[max(0, m.start()-80):m.start()]):
            missing["before"].append(at)
        if at not in paired and AFTER.match(text, m.end()):
            missing["after"].append(at)
    return missing


def starts(blocks):
    out = []
    pos = 0
    for block in blocks:
        out.append(pos)
        pos += len(block) + 1
    return out


def reduce_text(blocks):
    text = " ".join(blocks)
    all_reports = list(reports(text))
    markers = [window(text, m) for m in MARKER.finditer(text)]
    exact = direct(text, all_reports)
    cut = []
    for item in markers:
        part, index, off = unpack(item)
        for _, _, m, r, _, _ in find_junctions(part, index):
            cut.append([m.start("family") + off, r.start() + off])
    require(cut == exact, "Full and reduced junctions disagree")
    return dict(sha256=digest(text), starts=starts(blocks), size=len(text), markers=markers,
                forms=[[m.start(), m[0]] for m, _ in all_reports],
                sc=[[m.start(), m[0]] for m in SCOTTISH.finditer(text)],
                neighbours=neighbours(text, exact), junction_sha256=digest(json.dumps(exact)))


def project(folder, refs):
    from importlib import import_module
    sys.path.insert(0, str(STUDY))
    try:
        paper = import_module("paper")
    finally:
        sys.path.pop(0)
    import secondary
    choices, _, _, sources, papers = refs
    out = {"html": {}, "pdf": {}, "second": {}}
    for cite in choices:
        for _, rec in sources[cite].items():
            source = rec["receipt"]
            require("/" not in source["file"], "Wrong folder")
            raw = (folder / "observed" / source["file"]).read_bytes()
            require(sha256(raw).hexdigest() == source["sha256"], "Different private HTML")
            head, lines = body(raw)
            reduced = reduce_text(lines)
            require(head["neutral-citation-number"] == cite and head["case-id"] == rec["case"]
                    and reduced["sha256"] == rec["sha256"]
                    and len(lines) == rec["blocks"], "Wrong HTML body")
            require(out["html"].setdefault(rec["sha256"], reduced) == reduced,
                    "Equal body digests, different HTML results")
        rec = papers[cite]
        path = paper.pages(folder / "editions", rec["document"])
        pages = paper.pdf_text(path)
        require(len(pages) == rec["reading"]["pages"]
                and digest(" ".join(pages)) == rec["reading"]["sha256"], "Wrong PDF body")
        # The first physical page is the cover. Later docket numbers remain
        # in the register, identified separately from neutral citations.
        reduced = reduce_text(pages[1:])
        reduced["cover_length"] = len(pages[0])
        out["pdf"][cite] = reduced
        other = secondary.pdf_text(path.read_bytes())
        out["second"][cite] = secondary.collect(other[1:], reduced)
    return out


def archive(data):
    return lzma.compress(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode(), preset=6)


def validate(book, count, size):
    offsets = book["starts"]
    require(len(offsets) == count and offsets[0] == 0 and offsets == sorted(set(offsets))
            and offsets[-1] <= book["size"] == size, "Bad page or block lengths")
    points = [a[0] for a in book["markers"]]
    require(points == sorted(set(points)) and (not points or 0 <= points[0] <= points[-1] < size),
            "Repeated or misplaced marker")
    for key, pattern in (("forms", reports), ("sc", SCOTTISH.finditer)):
        end = 0
        for start, literal in book[key]:
            matches = list(pattern(literal))
            require(len(matches) == 1, "Extra characters in report")
            found = matches[0][0] if key == "forms" else matches[0]
            require(found[0] == literal and end <= start and start + len(literal) <= size,
                    "Unrecognised report or offset")
            end = start + len(literal)
    return book
