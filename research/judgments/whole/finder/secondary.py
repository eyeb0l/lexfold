"""Look outside the main sequence for separately numbered divisions."""
from __future__ import annotations

from bisect import bisect_left
from hashlib import sha256
from itertools import groupby
import re

from geometry import candidates, folio, layout, options, require

CASE = "[2024] UKSC 36"
WEBS = {
    2024: "0a9a857e216880af965998d261119b6794b07f920f5f452a01e212c58d0ebf20",
    2025: "14600ccaeead8167f3e7f30ac3e76a4bdb3b8544128b0de78344ac851897b2f6",
    2026: "b401edc7180315578b3119bee6f54d45879a0f2483691eb06dcd77a8af06b209",
}
HEADING = re.compile(r"^\s*(?:the )?(?:appendi(?:x|ces)|annex(?:es|ure)?)\b", re.I)
DOT = re.compile(r"^\s*([1-9][0-9]{0,2})\.(?![0-9])")


def runs(pairs):
    """Maximal adjacent sequences in the list of remaining dotted numbers."""
    for _, group in groupby(enumerate(pairs), lambda pair: pair[1][1] - pair[0]):
        run = [list(m) for _, m in group]
        if len(run) > 1:
            yield run


def outside(markers):
    """Ignore every possible main marker. Never bridge a main start."""
    possible = {m for candidates in options(markers) for m in candidates}
    for used, group in groupby(markers, possible.__contains__):
        if not used:
            yield from runs([(m[0], m[1]) for m in group])


def html_runs(extra, main):
    """A run can only span one gap between main paragraphs."""
    def previous(entry):
        pos = bisect_left(main, entry[0])
        if pos < len(main) and main[pos] == entry[0]:
            raise ValueError("Main paragraph marked as an extra")
        return pos
    for prior, group in groupby(extra, previous):
        for run in runs(group):
            yield dict(after=prior, entries=run)


def manifest(base, read):
    docs = [r for year, digest in WEBS.items()
            for r in read(base.parent / f"web{year}/manifest.json", digest)]
    return {r["citation"]: r for r in docs}


def text_check(raw, record):
    """Use the same, numbered HTML blocks as the edition comparison."""
    from pathlib import Path
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    try:
        from screen import Reader
    finally:
        sys.path.pop(0)
    if sha256(raw).hexdigest() != record["html"]:
        raise ValueError("Different HTML file for " + record["citation"])
    reader = Reader()
    reader.feed(raw.decode("utf-8"))
    reader.close()
    if (reader.starts, reader.stops) != (1, 1):
        raise ValueError("Check article framing")
    return reader.lines


def letters(text):
    from unicodedata import normalize
    return "".join(c for c in normalize("NFKC", text) if c.isalnum())


def hit(value, limit):
    sample = letters(value)[:limit]
    return [len(sample), sha256(sample.encode()).hexdigest()]


def extract(directory, receipts, html, editions, appendix):
    """Private check of detached numbering and candidate annex headings."""
    from contextlib import closing
    import pypdfium2 as pdf
    check = []
    for src in editions:
        cite = src["citation"]
        raw = (directory / "observed" / html[cite]["file"]).read_bytes()
        lines = text_check(raw, src)
        main = {row[0]: n for n, row in enumerate(src["passages"], 1)}
        dots, webheads = [], []
        for b, line in enumerate(lines, 1):
            if HEADING.match(line):
                webheads.append(b)
            marker = DOT.match(line)
            if b in main:
                if not marker or int(marker[1]) != main[b]:
                    raise ValueError(f"Check main label in {cite} block {b}")
            elif marker:
                dots.append([b, int(marker[1])])
        pdfheads = []
        data = (directory / "editions" / receipts[cite]["document"]["file"]).read_bytes()
        if sha256(data).hexdigest() != src["pdf"]:
            raise ValueError("Different PDF for " + cite)
        pdftext = {}
        with closing(pdf.PdfDocument(data)) as document:
            for i in range(len(document)):
                with closing(document[i]) as page, closing(page.get_textpage()) as text:
                    values = text.get_text_range().splitlines()
                    pdfheads.extend([i + 1, j] for j, v in enumerate(values, 1) if HEADING.match(v))
                    if cite == CASE:
                        pdftext[i + 1] = values
        row = dict(citation=cite, html=src["html"], pdf=src["pdf"],
                   extras=dots, web_heads=webheads, pdf_heads=pdfheads)
        if cite == CASE:
            row["openings"] = []
            for (b, h), (p, n) in zip([v for v in dots if 892 < v[0] < 993],
                                       appendix, strict=True):
                source = lines[b - 1]
                web = hit(source[DOT.match(source).end():], 48)
                candidates = []
                for j, line in enumerate(pdftext[p]):
                    if (m := DOT.match(line)) and int(m[1]) == n:
                        candidates.append(hit(line[m.end():] + "".join(pdftext[p][j + 1:]), web[0]))
                if candidates.count(web) != 1:
                    raise ValueError(f"Check appendix opening on page {p} [{n}]")
                row["openings"].append([n, p, h, b, *web])
        check.append(row)
    return check


OUTSIDE = "ff635692ba1929454faa0a1c9eb1d277e4ccfe35720b25565dc891304368fa2b"
DIVISIONS = "3ce9a34e5c192e09c4cbf5a95d7da15da8f577cee34630c61da1717450a092bd"


def validate_divisions(divisions, sources, cases, receipts):
    """Account for all 17 web and 34 PDF heading candidates in the projections."""
    web = {(s["citation"], b) for s in sources for b in s["web_heads"]}
    pdf = {(s["citation"], p, i) for s in sources for p, i in s["pdf_heads"]}
    require(len(divisions) == 14 and len({r["citation"] for r in divisions}) == 13,
            "Changed attachment inventory")
    for row in divisions:
        cite, p = row["citation"], row["page"]
        line = 1 if cite == "[2026] UKSC 38" else 2
        web_id, pdf_id = (cite, row["block"]), (cite, p, line)
        require(web_id in web and pdf_id in pdf
                and row["pdf"] == receipts[cite]["document"]["url"]
                and folio(cases[cite]["pages"][p - 1][0]) == row["printed"],
                f"Check division starting on {cite} page {p}")
        web.remove(web_id)
        pdf.remove(pdf_id)
    require(web == {(CASE, 78), ("[2026] UKSC 4", 26), ("[2026] UKSC 38", 130)},
            "Check contents, quoted legislation and image caption")
    # In the PDFs, exclude the contents entry and the heading in quoted legislation.
    pdf.remove((CASE, 5, 2))
    pdf.remove(("[2026] UKSC 4", 6, 8))
    require(len(pdf) == 18 and all(line > 2 for _, _, line in pdf), "Check lines in running text")


def case_appendix(pdf_starts, supplement, receipt, case):
    beginnings = supplement["openings"]
    labels = [v for v in supplement["extras"] if 892 < v[0] < 993]
    require(len(beginnings) == len(labels) == len(pdf_starts) == 33, "Appendix size")
    paragraphs = {}
    for number, (pdf, web, pair) in enumerate(zip(pdf_starts, labels, beginnings, strict=True), 1):
        p, n = pdf
        b, h = web
        require(pair[:4] == [n, p, h, b] and pair[4] in range(24, 49)
                and re.fullmatch("[0-9a-f]{64}", pair[5]) and n == number
                and h == (476 if n == 1 else n), f"Check Appendix [{number}]")
        printed = folio(case["pages"][p - 1][0])
        require(printed is not None, f"Missing page for Appendix [{n}]")
        paragraphs[str(n)] = dict(page=p, printed=printed, html_number=h, block=b)
    return dict(citation=CASE, pdf=receipt["document"]["url"], paragraphs=paragraphs)


def survey(sources, records, editions, receipts, html, divisions):
    cases = {r["citation"]: r for r in records}
    require(list(cases) == list(html) == [s["citation"] for s in sources]
            == [e["citation"] for e in editions], "Missing supplementary edition")
    validate_divisions(divisions, sources, cases, receipts)
    basic, aligned, web = [], [], []
    for src, edition in zip(sources, editions, strict=True):
        cite = src["citation"]
        require(src["html"] == html[cite]["sha256"] == edition["html"]
                and src["pdf"] == cases[cite]["sha256"] == edition["pdf"], "Wrong comparison copy")
        require(src["extras"] == sorted(src["extras"])
                and len({b for b, n in src["extras"]}) == len(src["extras"]), "Changed extra labels")
        for run in html_runs(src["extras"], [p[0] for p in edition["passages"]]):
            web.append(dict(citation=cite, **run))
        markers = candidates(cases[cite]["pages"])
        for table, stream in [(basic, markers), (aligned, [m for m in markers if layout(m)])]:
            for run in outside(stream):
                table.append(dict(citation=cite, entries=run))
    require(len(aligned) == 1 and aligned[0]["citation"] == CASE and aligned[0] in basic,
            "Check separate sequence")
    starts = aligned[0]["entries"]
    separate = next(r for r in sources if r["citation"] == CASE)
    appendix = case_appendix(starts, separate, receipts[CASE], cases[CASE])
    counts = dict(pdf_heads=sum(len(s["pdf_heads"]) for s in sources),
                  web_heads=sum(len(s["web_heads"]) for s in sources),
                  attachments=len(divisions), pdf_runs=len(basic), aligned_runs=len(aligned),
                  web_extras=sum(len(s["extras"]) for s in sources),
                  web_runs=len(web), web_judgments=len({r["citation"] for r in web}),
                  web_numbers=sum(len(r["entries"]) for r in web))
    return appendix, dict(counts=counts, pdf=basic, aligned=aligned, html=web)
