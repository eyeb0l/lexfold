"""Optional private extraction. The projection contains no extracts from the reasons."""
from __future__ import annotations

from bisect import bisect_right
from itertools import pairwise
from pathlib import Path
import sys

from phrases import scan, comparison, forward

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from editions import source
finally:
    sys.path.pop(0)

locate, require = source.locate, source.require

# Statutory heading, including the initial number, up to the first subsection.
# Width and SHA-256 are over the case-preserving letter and digit sequence.
# These short, hand-selected controls test a proposed explanation for [18].
HEADINGS = {
    2: (38, "7cc6e47000524698dcfe85d23518d8f46122fc33bbf8c1694ea87b84e355eddd"),
    3: (35, "cf01f758ec20109ada35241dbf0b6cfb319e5f9579e30f66b8e92dccfc25dbcc"),
    4: (41, "76f9778f3561e3f7d6a9645d192ea20950c4d6efe72b03bdf3ae6232f32f91e0"),
    5: (36, "64df69852d2e9d5a382fffaeb1d6641543e47ceb50eeabe0f2a4c496de9dfbe6"),
    6: (30, "08f8d336bad96b69eaf6d87f27c978229e56b116ad3812fd6d67de91a752c407"),
    16: (16, "e661c19caf9333a0da07e32430ebccee0c422bd3330c5f601cf5c07ed8c6f12b"),
}


def headings(n, section, stream, offsets):
    for number, (size, digest) in HEADINGS.items():
        for i in range(len(stream) - size + 1):
            if (stream.startswith(str(number), i)
                    and source.fingerprint(stream[i:i+size]) == digest):
                loc = section[bisect_right(offsets, i)-1][0]
                yield [number, n, i, loc]


def web(root, case):
    article = locate.Article()
    article.feed(locate.original(root / "observed", case["html"]).decode("utf-8"))
    article.close()
    return article


def extract(root, case, seal):
    citation = case["html"]["citation"]
    article = web(root, case)
    starts, ties = source.sequence(article.lines, article.kinds)
    first, heading = source.blocks(article.lines, starts)
    require([first, len(heading), source.fingerprint(heading)] == seal["heading"][:3]
            and ties == seal["ties"], "Changed opening")
    pdf = locate.original(root / "editions", case["pdf"])
    pages = list(locate.pdf_readers(pdf))
    require(len(pages) == 2 and all(len(p) == case["pages"] for p in pages), "Wrong page count")
    readings = [source.pdf_lines(p, citation) for p in pages]
    offsets = [source.pdf_starts(r, heading, article.lines, starts)[0] for r in readings]
    selected, follow_up = [], []
    witnesses = [[], [], []]
    for n, (b, end) in enumerate(pairwise(starts), 1):
        observed = seal["passages"][n - 1]
        require(b == observed[0], "Changed block number")
        sections = [list(enumerate(article.lines[b-1:end-1], b))]
        for data, where in zip(readings, offsets, strict=True):
            section = data[where[n-1]:where[n]]
            require([section[0][0], section[-1][0]] == observed[1:3], "Changed page numbering")
            sections.append(section)
        reading, texts = [], []
        for i, section in enumerate(sections):
            stream, positions = source.index([line for _, line in section])
            require([len(stream), source.fingerprint(stream)] ==
                    (observed[3:5] if not i else observed[-2:]), f"Changed passage {citation} [{n}]")
            result, text = scan(section)
            reading.append(result)
            texts.append(text)
            if citation == "[2024] UKSC 24" and 52 <= n <= 58:
                witnesses[i].extend(headings(n, section, stream, positions))
        if any(values[2] for values in reading):
            gaps = [comparison(*texts[1:], mode) for mode in (False, True)]
            selected.append([n, *reading, gaps])
            follow_up.extend([n, j] for j in forward(texts[0]))
    require(len(starts) - 1 == len(seal["passages"]), "Different paragraph count")
    result = dict(citation=citation, spans=selected, forward=follow_up)
    if citation == "[2024] UKSC 24":
        web_hits, paper, other = witnesses
        require(paper == other, "Heading offsets differ in the PDF extractions")
        require([x[:3] for x in web_hits] == [x[:3] for x in paper], "Statutory heading moved")
        result["headings"] = [h + [p[-1]] for h, p in zip(web_hits, paper, strict=True)]
    return result


def assemble(root, cases, records):
    return [extract(root, c, r) for c, r in zip(cases, records, strict=True)]
