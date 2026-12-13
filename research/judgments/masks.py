"""Make a privacy-minimised, searchable projection of the two court editions.

No names, general vocabulary or word lengths retained. The sole purpose of the
projection is replay of the five pre-specified lexical searches, including zeros.
"""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re

from paper import pages, pdf_text
from screen import HERE, SEARCH, body, digest, require

# Fixed independently of the hits. x = any other word, - = a permitted
# intra-word joiner, . = all other punctuation. Whitespace is already folded.
VOCAB = frozenset("""
    overrule overrules overruled overruling disapprove disapproves disapproved
    disapproving wrongly decided should no longer not be followed
    depart departs departed departing from
""".split())
WORDS = re.compile(r"\w+")
PUNCT = re.compile(r"[^\w'’ -]+")
FILE = HERE / "masks.json.xz"


def mask(text):
    """Project a normalised string, preserving boundaries and the search grammar."""
    def word(match):
        w = match.group().lower()
        return w if w in VOCAB else "x"

    return PUNCT.sub(".", WORDS.sub(word, text).replace("’", "-").replace("'", "-"))


def sequence(text):
    return [(m.lastgroup,m.group().casefold()) for m in SEARCH.finditer(text)]


def safe(text):
    reduced = mask(text)
    require(sequence(reduced) == [(name,mask(value)) for name,value in sequence(text)],
            "The projection loses or introduces hits")
    return reduced


def project(html, pdf):
    index = {}
    for rec in json.loads((HERE/"readings.json").read_text())["pages"]:
        if rec["sha256"] in index:
            continue
        meta, lines = body(pages(html,rec["receipt"]).read_bytes())
        text = " ".join(lines)
        require(meta["neutral-citation-number"] == rec["citation"], "Wrong judgment")
        require(digest(text)==rec["sha256"], "Different HTML text")
        index[rec["sha256"]] = safe(text)
    for rec in json.loads((HERE/"papers.json").read_text())["documents"].values():
        text = " ".join(pdf_text(pages(pdf,rec["document"])))
        require(digest(text)==rec["reading"]["sha256"], "Different PDF text")
        index[rec["reading"]["sha256"]] = safe(text)
    return index


def read_index():
    return json.loads(lzma.decompress(FILE.read_bytes()))


def main():
    args = ArgumentParser(description=__doc__)
    args.add_argument("html",type=Path)
    args.add_argument("pdf",type=Path)
    args.add_argument("--save",type=Path)
    opts = args.parse_args()
    data = project(opts.html.resolve(),opts.pdf.resolve())
    raw = json.dumps(data,sort_keys=True,separators=(",",":")).encode("ascii")
    if opts.save:
        opts.save.write_bytes(lzma.compress(raw,preset=4))
    else:
        require(data==read_index(),"Recreated index differs")
    print(len(data),"distinct projections",sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
