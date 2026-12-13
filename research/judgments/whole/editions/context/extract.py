"""Re-extract reduced evidence from the sealed Supreme Court pages, if available."""
from __future__ import annotations

from collections import Counter
from contextlib import closing
from html.parser import HTMLParser
from io import BytesIO
from itertools import pairwise
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    import source
finally:
    sys.path.pop(0)

locate = source.locate
require = source.require
ADOPTION = "[2026] UKSC 13"
DM = "[2026] UKSC 32"
JR = "[2025] UKSC 8"

# Deliberately small grammar. Inspect every remaining direction word separately.
NUMBER = r"para(?:graph)?s?\s+\d+(?:\s*[-–]\s*\d+|\s+and\s+\d+)?"
POINT = re.compile(
    rf"\b(?:(?P<before>above|below)\s+(?:\(\s*|at\s+)(?P<one>{NUMBER})\b"
    rf"|(?P<two>{NUMBER})\s+(?P<after>above|below)\b)", re.I)
WORD = re.compile(r"\b(?:above|below)\b", re.I)


def references(chunks):
    """Input pairs are (paragraph number, list of (page or block, text))."""
    entries, other = [], Counter()
    for n, rows in chunks:
        text = " ".join(t for _, t in rows)
        for match in POINT.finditer(text):
            word = (match["before"] or match["after"]).lower()
            label = match["one"] or match["two"]
            targets = [int(value) for value in re.findall(r"\d+", label)]
            if re.search("[-–]", label):
                require(targets[0] < targets[-1], "Non-increasing range")
                targets = list(range(targets[0], targets[-1] + 1))
            number = match.start("one" if match["before"] else "two")
            offset = 0
            for block, line in rows:
                offset += len(line) + 1
                if offset > number:
                    break
            entries.append(dict(origin=n, word=word, targets=targets, location=block))
        for ignored in WORD.finditer(POINT.sub(" ", text)):
            other[n] += 1
    return entries, dict(sorted(other.items()))


def html_body(root, article):
    raw = locate.original(root / "observed", article["receipt"])
    doc = locate.Article()
    doc.feed(raw.decode("utf-8"))
    doc.close()
    require(doc.starts == doc.stops == 1 and len(doc.lines) == article["blocks"]
            and locate.digest(" ".join(doc.lines)) == article["sha256"]
            and locate.norm(doc.values["neutral-citation-number"]) == article["citation"]
            and locate.norm(doc.values["case-id"]) == article["case"], "Wrong HTML body")
    starts, _ = source.sequence(doc.lines, doc.kinds)
    return doc, starts


def html_chunks(doc, starts):
    return [(n, list(enumerate(doc.lines[i - 1:j - 1], i)))
            for n, (i, j) in enumerate(pairwise(starts), 1)]


def pdf_chunks(cite, pages, doc, starts):
    rows = source.pdf_lines(pages, cite)
    _, heading = source.blocks(doc.lines, starts)
    begin, _, _ = source.pdf_starts(rows, heading, doc.lines, starts)
    return [(n, rows[i:j]) for n, (i, j) in enumerate(pairwise(begin), 1)]


def join_targets(html, pdfs):
    require(len(pdfs) == 2 and pdfs[0] == pdfs[1], "Different PDF direction readings")
    printed, ignored = pdfs[0]
    entries, other = html
    require(other == ignored, "Unclassified occurrences differ")
    pairs = []
    for left, right in zip(entries, printed, strict=True):
        require((left["origin"], left["word"]) == (right["origin"], right["word"]),
                "Different direction or referring paragraph")
        pairs.append(dict(origin=left["origin"], word=left["word"], html=left["targets"],
                          pdf=right["targets"], block=left["location"], page=right["location"]))
    return dict(instructions=pairs, remaining=other)


class Labels(HTMLParser):
    """Read only the visible case-page label, ignoring embedded update fields."""
    def __init__(self):
        super().__init__()
        self.dates = []

    def handle_data(self, data):
        value = data.strip()
        if re.fullmatch(r"Last updated \d{1,2} [A-Za-z]+ \d{4}", value):
            self.dates.append(value.removeprefix("Last updated "))


def timestamps(root, case, document):
    from pypdf import PdfReader

    case_page = locate.original(root / "editions", case)
    visible = Labels()
    visible.feed(case_page.decode("utf-8"))
    visible.close()
    last, = visible.dates
    with closing(PdfReader(BytesIO(document))) as reader:
        metadata = reader.metadata
    return dict(case_page_label=last, created=metadata["/CreationDate"], modified=metadata["/ModDate"])


def compare_extra(case, primary, alt, paper):
    """Find changes before and after removing punctuation in the three alternate readings."""
    citation = case["html"]["citation"]
    differences = []
    for left, right, pdf1, pdf2 in zip(primary, alt, *paper, strict=True):
        n = left[0]
        require(n == right[0] == pdf1[0] == pdf2[0], "Non-aligned numbers")
        texts = [" ".join(t for _, t in item[1]) for item in (left, right)]
        if texts[0] == texts[1]:
            continue
        words = [source.letters(t) for t in texts]
        pages = []
        for _, lines in (pdf1, pdf2):
            stream = " ".join(t for _, t in lines)
            pages.append((lines[0][0], lines[-1][0], source.letters(stream)))
            if citation == "[2025] UKSC 17":
                lead, tail = source.edges(*texts)
                # Locate the punctuation with private context, without printing that context.
                marker = "".join(texts[1][lead-15:lead+1].split())
                first = "".join("".join(t for p, t in lines if p == 6).split())
                require(n == 14 and lead + tail == len(texts[0])
                        and texts[1][lead:len(texts[1]) - tail] == "?" and marker in first,
                        "Check the question mark in [14]")
            elif citation == "[2025] UKSC 29":
                heading = words[0].removeprefix(words[1])
                last = source.letters(" ".join(t for p, t in lines if p == 67))
                require(n == 211 and re.fullmatch(r"12[A-Za-z]+", heading)
                        and last.endswith(heading),
                        "Check the heading after [211]")
            elif citation == DM:
                require(n in {104, 107}, "Unexpected DM difference")
                if n == 104:
                    require(words[1].count("therefore") == 1
                            and words[1].replace("therefore", "thereforetherefore") == words[0],
                            "Check duplicate at [104]")
                else:
                    require(words[0] == pages[-1][2] and words[1] != words[0],
                            "Check the account of the Strasbourg decision at [107]")
            else:
                raise ValueError("Another variant " + citation)
        require(pages[0] == pages[1], "PDF readers disagree")
        start, end, body = pages[0]
        differences.append(dict(n=n, pages=[start, end],
                                selected=source.fingerprint(words[0]),
                                other=source.fingerprint(words[1]),
                                pdf=source.fingerprint(body)))
    return differences


def quotation(html, pdf, condition):
    """Compare each possible deletion with the full compacted [23] in both PDF readings."""
    def compact(rows):
        return source.letters(" ".join(t for _, t in rows))

    web = html[22][1]
    paper, second = [chunks[22][1] for chunks in pdf]
    body, printed = compact(web), compact(paper)
    hits = [m.start() for m in re.finditer(re.escape(condition), body)]
    require(len(hits) == 2 and printed == compact(second) and printed.count(condition) == 1,
            "Check occurrences of the condition in [23]")
    reduced = [source.fingerprint(body[:i] + body[i + len(condition):]) for i in hits]
    require(reduced[0] != reduced[1] == source.fingerprint(printed),
            "The second occurrence does not explain the entire difference")
    return dict(condition_sha256=source.fingerprint(condition),
                blocks=[b for b, line in web if condition in source.letters(line)],
                pages=[p for p in sorted({p for p, _ in paper})
                       if condition in compact([(i, t) for i, t in paper if i == p])],
                offsets=hits, removing_first=reduced[0], removing_second=reduced[1])


def extract(root, cases, groups, papers, readings, condition):
    """Never save the reasons, party details, or the text of witness statements."""
    dates, variants, directions, quoted = {}, [], {}, {}
    for case in cases:
        citation = case["html"]["citation"]
        primary = case["article"]
        articles = [r for r in readings if r["citation"] == citation]
        others = [r for r in articles if r["sha256"] != primary["sha256"]]
        if citation not in groups and not others:
            continue
        raw = locate.original(root / "editions", case["pdf"])
        if citation in groups:
            dates[citation] = timestamps(root, papers[citation]["case"], raw)
        if not others and citation not in {ADOPTION, JR}:
            continue
        doc, starts = html_body(root, primary)
        html = html_chunks(doc, starts)
        pdf = [pdf_chunks(citation, pages, doc, starts) for pages in locate.pdf_readers(raw)]
        if citation == ADOPTION:
            directions = join_targets(references(html), [references(chunks) for chunks in pdf])
        if citation == JR:
            quoted = quotation(html, pdf, condition)
        for alternate in others:
            alt = html_chunks(*html_body(root, alternate))
            delta = compare_extra(case, html, alt, pdf)
            variants.append(dict(citation=citation, other=alternate["receipt"]["url"], changes=delta))
    return dict(dates=dates, variants=variants, adoption=directions, quotation=quoted)
