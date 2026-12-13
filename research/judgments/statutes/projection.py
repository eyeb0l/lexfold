"""A restricted vocabulary replay of all the title searches and paragraph starts.

Run against private court downloads. The issued file includes neither complete
opinions nor extracts from the passages the editor read to classify them.
"""
from __future__ import annotations

from argparse import ArgumentParser
from collections import defaultdict
import csv
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re
import unicodedata

from locate import HERE, CPR, body, digest, inventory, pages, pdf_text, require, search

INDEX = HERE / "projection.json.xz"
TITLES, LOOKUP = inventory()
VOCAB = frozenset(re.findall(r"\w+", " ".join(LOOKUP) + " cpr"))


def shrink(text):
    masked = re.sub(r"\w+", lambda m: m[0] if m[0] in VOCAB else "x", text.lower())
    masked = re.sub(r"[^a-z0-9(), ]+", ".", masked)
    # No title includes an x word. Replace every run with a single delimiter.
    return re.sub(r"(?<!\w)x(?:[ .,()]+x)*(?!\w)", "x", masked)


def reduced(lines):
    result = [shrink(line) for line in lines]
    for pattern, lookup in ((TITLES, LOOKUP), (CPR, None)):
        require(signature(search(lines, pattern, lookup)) == signature(search(result, pattern, lookup)),
                "Mask loses or introduces a match")
    return result


def signature(matches):
    return [(v["target"], v["first"], v["last"]) for v in matches]


def unpack(text):
    found = []
    for pin in text.split(", "):
        require(re.fullmatch(r"[1-9]\d*(?:–[1-9]\d*)?", pin), "Invalid paragraph range")
        ends = list(map(int, pin.split("–")))
        require(len(ends) == 1 or ends[0] < ends[1], "Empty or reversed range")
        found.extend(range(ends[0], ends[-1]+1))
    require(sorted(set(found)) == found, "Unordered or duplicated references")
    return found


def annotations():
    with (HERE/"annotations.tsv").open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def paragraphs():
    all_numbers = defaultdict(set)
    for name, column in (("annotations.tsv", "paragraphs"), ("follow.tsv", "pin")):
        with (HERE/name).open() as source:
            for entry in csv.DictReader(source, delimiter="\t"):
                all_numbers[entry["case"]].update(unpack(entry[column]))
    all_numbers["2024-29"].add(41)
    return all_numbers


def compact(value):
    return re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", value).lower())


# Reviewed against both versions. Later occurrences are headings, provisions
# or treaty paragraphs reproduced in the reasons. Pin the block and page.
DUPLICATES = {
    ("2025-2", 6): (9, 4),
    ("2025-5", 6): (9, 4),
    ("2025-19", 5): (9, 4),
    ("2025-30", 5): (8, 4),
    ("2025-41", 3): (7, 3),
}


def align(key, numbers, html, pdf):
    """Index the same numbered openings in both formats, independent of title hits."""
    def markers():
        for block, line in enumerate(html, 1):
            m = re.fullmatch(r"(\d+)\.\s+(.+)", line)
            if m and int(m[1]) in numbers:
                head = compact(m[2])[:24]
                if len(head) >= 8:
                    yield int(m[1]), block, head

    found = defaultdict(list)
    for n, block, prefix in markers():
        pattern = re.compile(r"(?<![\w.])" + str(n) + r"\.\s*")
        for page, line in enumerate(pdf, 1):
            for m in pattern.finditer(line):
                if compact(line[m.end():m.end()+100]).startswith(prefix):
                    found[n].append({"block":block, "page":page, "prefix":digest(prefix)})
    answers = {}
    for n in sorted(numbers):
        candidates = found[n]
        if (key, n) in DUPLICATES:
            require(len(candidates) > 1, "Revisit the duplicate number")
            candidates = [c for c in candidates if (c["block"], c["page"]) == DUPLICATES[key,n]]
        if len(candidates) != 1:
            raise ValueError((key, n, candidates, [(b, len(h)) for i,b,h in markers() if n == i]))
        answers[str(n)] = candidates[0]
    return answers


def make(html, pdf):
    matches = json.loads((HERE/"matches.json").read_text())
    judgments = json.loads((HERE.parent/"results.json").read_text())["records"]
    readings = json.loads((HERE.parent/"readings.json").read_text())["pages"]
    documents = json.loads((HERE.parent/"papers.json").read_text())["documents"]
    by_url = {r["receipt"]["url"]:r for r in readings}
    numbers = paragraphs()
    masks = {}
    pins = {}
    for judgment in judgments:
        key = judgment["key"]
        docs = matches[key]
        primary = None
        for link, doc in zip(judgment["html"], docs["html"], strict=True):
            record = by_url[link]
            meta, lines = body(pages(html, record["receipt"]).read_bytes())
            token = digest(" ".join(lines))
            require(meta["neutral-citation-number"] == judgment["citation"], "Different citation")
            require(token == doc["digest"] == record["sha256"], "Different HTML text")
            if primary is None:
                primary = lines
            if token not in masks:
                masks[token] = reduced(lines)
        record = documents[judgment["citation"]]
        book = pdf_text(pages(pdf, record["document"]))
        token = digest(" ".join(book))
        require(token == docs["pdf"]["digest"] == record["reading"]["sha256"], "Different PDF text")
        masks[token] = reduced(book)
        if key in numbers:
            pins[key] = align(key, numbers[key], primary, book)
    return {"texts":masks, "pins":pins}


def read():
    return json.loads(lzma.decompress(INDEX.read_bytes()))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--save", type=Path)
    opts = parser.parse_args()
    table = make(opts.html, opts.pdf)
    payload = json.dumps(table, sort_keys=True, separators=(",", ":")).encode()
    if opts.save:
        opts.save.write_bytes(lzma.compress(payload, preset=4))
    else:
        require(table == read(), "Recreated projection differs")
    print(len(table["texts"]), "versions,", sum(map(len,table["pins"].values())),
          "paragraphs,", sha256(payload).hexdigest())


if __name__ == "__main__":
    main()
