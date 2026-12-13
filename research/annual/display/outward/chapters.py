"""Compare an exact phrase in all 73 primary XML texts and the HTML panels."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import closing
from io import BytesIO
import re
import unicodedata

from outward import (ANNUAL, HERE, HTTP, KINDS, LEG, SITE, ancestors, compact, load_json,
                     name, number, profile, read_bytes, require, sources, words)
from contexts import in_quote

PREFIX = "Parts 1 to 7 or Chapter"
PHRASE = re.compile(re.escape(PREFIX), re.I)
READING = re.compile(re.escape(PREFIX) + r" (.+?) (of|to) the Investigatory Powers Act 2016\.$", re.I)
TABLE = HERE / "chapters.json"
# One-based PDF pages, read manually. Scope is limited to the matched lines.
PAGES = {
    10: [24],
    18: [54, 59],
    26: [174],
    28: [16, 47, 55, 60, 62, 72, 93],
    36: [161, 315],
}
PRINT = {
    10: (57, "34a5760ac3ba26fe51b5d6f74ee13620a13915527f27f6a2178beef42b78cc5d"),
    18: (276, "a67c955f68a17bef5d496e0cd47aca8dbfed29574a62d8ede3717637227c163a"),
    26: (270, "5aa96df1deb68461766aad07811e5dbb5bcf9fa46ef525fbc60cdf1753c78d57"),
    28: (140, "58337dc762421e6811928b9ee53266111146c04211cacb304c5f4a2848e724b3"),
    36: (334, "bc4617677678746a471449d626d593ea350a89bad14a6e7677d2100af4110c4b"),
}


def extracts(key, root, panel, nodes, rows, parents):
    primary, = root.findall(LEG + "Primary")
    count = len(PHRASE.findall(words(primary)))
    rendered = compact(words(panel))
    hits = list(re.finditer(compact(PREFIX), rendered, re.I))
    lines = [t for t in primary.iter(LEG + "Text") if PHRASE.search(words(t))]
    require(count == len(lines) == len(hits), "Phrase coverage " + key)
    if not lines:
        return
    lookup = dict(zip(nodes, rows, strict=True))
    series, year, act, edition = key.split("/")
    require((series, year, edition) == ("ukpga", "2025", "enacted"), "Unexpected series")
    pages = PAGES[int(act)]
    for t, hit, page in zip(lines, hits, pages, strict=True):
        text = words(t)
        match = READING.search(text)
        require(match is not None and len(PHRASE.findall(text)) == 1, "Unexpected chapter wording")
        start = hit.start() - len(compact(text[:match.start()]))
        require(start >= 0 and rendered.startswith(compact(text), start), "Chapter line changed in HTML")
        owner = next(n for n in ancestors(t, parents) if n.get("DocumentURI"))
        inside = [number(n) for n in ancestors(t, parents) if in_quote(n, parents)
                  and name(n) in {"P1", "P2", "P3", "P4"}]
        links = [lookup[n] for n in t.iter() if n.tag in KINDS]
        yield {
            "key": key, "source": owner.get("DocumentURI").replace(HTTP, SITE),
            "inserted": list(reversed(inside)), "line": text,
            "chapter": match.group(1), "preposition": match.group(2),
            "html_offset": hit.start(),
            "outward": [{k: r[k] for k in ("index", "label", "href")} for r in links],
            "local": [{"label": words(n), "ref": n.get("Ref")} for n in t.iter(LEG + "InternalLink")],
            "pdf": SITE + f"ukpga/2025/{act}/pdfs/ukpga_2025{int(act):04}_en.pdf#page={page}",
        }


def flatten(text):
    return compact(unicodedata.normalize("NFKC", text).casefold())


def printed(raw, size, passages):
    from pypdf import PdfReader
    from pypdfium2 import PdfDocument
    reader = PdfReader(BytesIO(raw))
    with closing(PdfDocument(raw)) as pdf:
        require(len(reader.pages) == len(pdf) == size, "PDF length")
        for page, line in passages:
            with closing(pdf[page - 1]) as leaf, closing(leaf.get_textpage()) as text:
                readings = [reader.pages[page - 1].extract_text(), text.get_text_bounded()]
            for reading in readings:
                value = flatten(reading)
                require(value.count(flatten(PREFIX)) == value.count(flatten(line)) == 1,
                        f"Check the complete text on PDF page {page}")


def check(items, pdf=False):
    require(items == load_json(TABLE), "Chapter evidence changed")
    require(Counter(r["chapter"] for r in items) == {"1 of Part 9": 12, "9": 1}
            and sum(bool(r["inserted"]) for r in items) == 7
            and sum(bool(r["outward"]) for r in items) == 2, "Chapter counts")
    groups = defaultdict(list)
    for r in items:
        url, page = r["pdf"].split("#page=")
        groups[url].append((int(page), r["line"]))
    require(len(groups) == len(PRINT), "PDF scope")
    for url, passages in groups.items():
        act = int(url.split("/")[-3])
        folder = HERE.parent / "comparison-print" if act == 10 else ANNUAL / "blocks/editions"
        file = url.rsplit("/", 1)[1]
        entry = load_json(folder / "manifest.json")[file]
        size, digest = PRINT[act]
        require(entry["sha256"] == digest, "Different printed source")
        raw = read_bytes(folder, entry, url, file + ".gz")
        if pdf:
            printed(raw, size, passages)


def rebuild():
    items = []
    for key, _, _, panel, root in sources():
        doc, nodes, parents = profile(key, panel, root)
        items.extend(extracts(key, root, panel, nodes, doc["rows"], parents))
    return items


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="Re-read all thirteen pages in pypdf and PDFium")
    check(rebuild(), parser.parse_args().pdf)
    print("13 occurrences in five Acts. Twelve name Chapter 1 of Part 9 and one names Chapter 9.")
