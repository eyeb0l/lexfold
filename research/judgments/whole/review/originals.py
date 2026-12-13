"""Optional source replay. Check every post hoc locator in the archived HTML and PDFs."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from editions import source
finally:
    sys.path.pop(0)

locate, require = source.locate, source.require


def folios(citation, pages, selected):
    """Read the number actually printed on each selected sheet, including bare folios."""
    observed = {}
    for page in selected:
        require(1 <= page <= len(pages), f"Page outside {citation}")
        sheet = pages[page - 1].replace("\r\n", "\n").replace("\r", "\n")
        pattern = locate.BARE if citation == "[2024] UKSC 26" and page >= 3 else locate.FOLIO
        labels = pattern.findall(sheet)
        require(len(labels) == 1, f"Check printed number on page {page} in {citation}")
        observed[page] = int(labels[0])
    return observed


def check(root, cases, previous, observations, records):
    requested = defaultdict(dict)
    for row in records:
        for pin in row["pins"]:
            pages = requested[row["citation"]]
            pages[pin["page"]] = pin["printed"]
            if "intended_page" in pin:
                pages[pin["intended_page"]] = pin["intended_printed"]
    for case, old, observed in zip(cases, previous, observations, strict=True):
        citation = old["citation"]
        web = locate.original(root / "observed", case["html"])
        pdf = locate.original(root / "editions", case["pdf"])
        article = locate.Article()
        article.feed(web.decode("utf-8"))
        article.close()
        require(locate.html_stream(web, case)[0] == old["pins"][0]["fragment"],
                f"Changed HTML starting point in {citation}")
        streams = list(locate.pdf_readers(pdf))
        require(len(streams) == 2, "Need both PDF extracts")
        for pages in streams:
            require(len(pages) == old["pages"], f"Changed PDF length in {citation}")
            require(folios(citation, pages, requested[citation]) == requested[citation],
                    f"Printed folio mismatch in {citation}")
        require(source.compare(article, streams, case) == observed,
                f"Passage extraction changed in {citation}")
