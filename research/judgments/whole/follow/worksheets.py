"""Only for a private replay. Never put the sheets into the public tree."""
from __future__ import annotations

from argparse import ArgumentParser
from itertools import pairwise
import json
import lzma
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "references"), str(HERE.parent)]
try:
    from locations.verify import cohort, require
    import originals
    import phrases
finally:
    del sys.path[:2]


def write(root, output):
    base = HERE.parent
    if output.resolve().is_relative_to(base.parents[2]):
        raise ValueError("Write the private copies outside the project")
    output.mkdir(exist_ok=False, parents=True, mode=0o700)
    fixed = json.loads(lzma.decompress((base / "editions/observations.json.xz").read_bytes()))
    frame = json.loads(lzma.decompress((base / "references/phrases.json.xz").read_bytes()))
    jobs = {}
    for court, book, directions in zip(cohort(), fixed, frame, strict=True):
        cite = book["citation"]
        require(cite == directions["citation"] == court["html"]["citation"], "Wrong citation")
        yy, code = cite[3:5], cite.split()[-1]
        key = yy + "." + code
        last = {"24": (11,20,26,43), "25": (17,29,39,49), "26": (8,15,24,38)}[yy]
        batch = yy + next(c for c, n in zip("abcd", last) if int(code) <= n)
        article = originals.web(root, court)
        starts, ties = originals.source.sequence(article.lines, article.kinds)
        require(ties == book["ties"], "Rival paragraph starts")
        expected = {n: stream for n, stream, *_ in directions["spans"]}
        texts = {}
        for n, ((a,b), record) in enumerate(zip(pairwise(starts), book["passages"], strict=True), 1):
            require(a == record[0], "Changed paragraph")
            values = article.lines[a-1:b-1]
            stream = originals.source.index(values)[0]
            require(originals.source.fingerprint(stream) == record[4], "Changed text")
            data, text = phrases.scan(list(enumerate(values, a)))
            texts[n] = text
            if data[2]:
                require(data == expected.pop(n), "Changed wording in " + cite)
            for index, pattern, tag in ((0, phrases.PATTERN, ""), (3, phrases.REVERSE, "r")):
                for j, (m, hit) in enumerate(zip(pattern.finditer(text), data[index], strict=True), 1):
                    label = f"{key}.{n}.{tag}{j}"
                    target = phrases.read(hit[3], bool(tag))[1]
                    jobs.setdefault(batch, {})[label] = dict(
                        case=key, source=n, start=m.start(), end=m.end(), phrase=m[0],
                        numbers=target, paragraphs=len(starts)-1,
                    )
        require(not expected, "Unmatched references")
        (output / (key+".json")).write_text(json.dumps(texts, ensure_ascii=False))
    require(sum(map(len, jobs.values())) == 1378, "Coverage")
    for batch, rows in jobs.items():
        (output / (batch+".json")).write_text(json.dumps(rows, ensure_ascii=False, indent=2))
        print(batch, len(rows))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write(args.originals, args.output)
