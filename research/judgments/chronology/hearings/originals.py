"""Local replay only. Neither PDF reader nor any Court copy is needed offline."""
from __future__ import annotations

from hashlib import sha256
from html.parser import HTMLParser
import re

from check import KINDS, MONTHS, OUTCOMES, day, require

# Fingerprint the particular HTML paragraphs read for the procedural notes.
# The first paragraph number in 2024-30 also appears on a heading.
PASSAGES = {
    "2024-16": (119, "596cfe0a642436c82d05b200ba2325dba96a5e29c319b7db86d9b111458f3e84"),
    "2024-30": (1, "c9fb8dda2b7e47dcc866b52774437e9260768e90f1c8246cf9a1807099964179"),
    "2024-33": (89, "678f70647b4eb23155fb95ea4ee163e44606ee57a7b3631fcd320b81f1a23895"),
    "2025-3": (35, "b53263c687dbd3db5516fea636f90c31e9710991252a31f42962247b2d6d47ad"),
    "2025-38": (182, "3871d0792bfb171eeac675985a7d1bb913181575d2d3cfdf5ce783a0438b7b3b"),
    "2026-32": (14, "aa332558bb66dc3e45d24299da75548b6e9fc70388dafe5770551d8a090f08ef"),
}


def read_copy(folder, receipt):
    path = folder / receipt["file"]
    require(path.parent == folder and receipt["http"] == 200, "Invalid receipt")
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == receipt["sha256"], f"Different bytes in {path.name}")
    return raw


def cover(text, citation):
    flat = " ".join(text.split())
    labels = re.findall(r"\[\s*([0-9]{4})\s*\]\s*UKSC\s+([0-9]+)\b", flat)
    require([f"[{y}] UKSC {n}" for y, n in labels] == [citation],
            f"{citation} missing or ambiguous cover citation")
    require(flat.count("JUDGMENT GIVEN ON ") == 1, f"{citation} delivery label")
    tail = flat.split("JUDGMENT GIVEN ON ")[1]
    match = re.fullmatch(r"(?P<handed>.+?) Heard on (?P<hearing>.+)", tail)
    require(match, f"{citation} inspect for a paper case or unknown hearing")
    return match.groupdict()


def pdf_evidence(raw, citation):
    from io import BytesIO
    from pypdf import PdfReader
    from pypdfium2 import PdfDocument

    with PdfDocument(raw) as pdf:
        first = cover(pdf[0].get_textpage().get_text_bounded(), citation)
    second = cover(PdfReader(BytesIO(raw)).pages[0].extract_text(), citation)
    require(first == second, f"{citation} PDF readers disagree")
    return first


class Header(HTMLParser):
    """Read visible Court article fields. Repeated hearing IDs belong to separate spans."""

    def __init__(self):
        super().__init__()
        self.in_article = False
        self.reasons = False
        self.field = None
        self.fields = []
        self.paragraphs = []

    def handle_starttag(self, tag, attrs):
        if tag == "article":
            self.in_article = True
        if self.in_article and tag in ("p", "h3", "h4"):
            ident = dict(attrs).get("id", "")
            if tag == "h3" and ident == "judgment-details":
                self.reasons = True
            self.field = (tag, ident)
            self.buf = []

    def handle_data(self, data):
        if self.field:
            self.buf.append(data)

    def handle_endtag(self, tag):
        if self.field and tag == self.field[0]:
            text = " ".join("".join(self.buf).split())
            if self.reasons and tag == "p":
                self.paragraphs.append(text)
            elif not self.reasons:
                self.fields.append((*self.field, text))
            self.field = None
        if tag == "article":
            self.in_article = False

    def listing(self, case, parent, *, lead):
        key = parent["key"]
        fields = self.fields

        def values(name):
            return [text for tag, ident, text in fields if tag == "p" and ident == name]

        require(set(values("case-id")) == {case}, f"{key} HTML case identity")
        require(values("neutral-citation-number") == [parent["citation"]], f"{key} HTML citation")
        require([day(v) for v in values("judgment-date")] == [parent["handed"]],
                f"{key} HTML date")
        require(self.reasons != lead, f"{key} wrong page type")
        if not lead and key in PASSAGES:
            number, digest = PASSAGES[key]
            if key in OUTCOMES:
                require(number == OUTCOMES[key]["paragraph"], f"{key} earlier outcome pinpoint")
            require(sum(p.startswith(f"{number}. ") and sha256(p.encode()).hexdigest() == digest
                        for p in self.paragraphs) == 1, f"{key} procedural passage")
        spans, sessions = [], set()
        kind = start = None
        for tag, ident, text in fields:
            if tag == "h4" and ident.endswith("-hearing"):
                require(not (kind or start), f"{key} unmatched hearing label")
                kind = ident.removesuffix("-hearing")
                require(kind in KINDS and text == f"{kind.capitalize()} hearing",
                        f"{key} hearing label")
            elif ident == "hearing-start-date":
                require(not start, f"{key} duplicate hearing start")
                start = day(text)
            elif ident == "hearing-end-date":
                require(start, f"{key} missing hearing start")
                spans.append([kind or "unlabelled", start, day(text)])
                kind = start = None
            elif tag in ("h3", "h4") and text.endswith(" session"):
                sessions.add(day(text.split(" - ")[0]))
        require(spans and not (start or kind), f"{key} incomplete hearing listing")
        if lead:
            endpoints = {v for _, a, b in spans for v in (a, b)}
            if key == "2025-1":
                require(not sessions, f"{key} recording headings changed")
            else:
                require(endpoints <= sessions and
                        all(any(a <= v <= b for _, a, b in spans) for v in sessions),
                        f"{key} session headings differ")
        return spans


def header(raw):
    page = Header()
    page.feed(raw.decode("utf-8"))
    page.close()
    return page


def extract(root, parent, paper, linked):
    editions = root / "editions"
    raw = read_copy(editions, paper["document"])
    evidence = pdf_evidence(raw, parent["citation"])
    lead = header(read_copy(editions, paper["case"]))
    first = next(iter(linked))
    listing = lead.listing(first, parent, lead=True)
    listings = {}
    for case, receipt in linked.items():
        page = header(read_copy(root / "observed", receipt))
        listings[case] = page.listing(case, parent, lead=False)
    require(listings[first] == listing, f"{first} case and judgment headers differ")
    return evidence, listings


DATE = re.compile(r"\b([1-9]|[12][0-9]|3[01])(?:st|nd|rd|th)? (" + "|".join(MONTHS) +
                  r"),? (20[0-9]{2})\b")
ANNOUNCEMENT = re.compile(
    r"\b(?:announc(?:e[ds]?|ing)|reasons (?:to follow|(?:would|will|were to) (?:follow|be given))|"
    r"(?:informed|notified|told) (?:the )?parties|"
    r"(?:at|on) (?:the )?(?:end|conclusion|close) of (?:the )?(?:hearing|oral argument)|"
    r"oral (?:judgment|order|decision|ruling))\b", re.I)


def leads(paragraphs, end, handed):
    """Review prompts only. Return dates and one-based HTML paragraph positions."""
    dates, cues = set(), []
    for position, text in enumerate(paragraphs, 1):
        for n, month, year in DATE.findall(text):
            value = day(f"{n} {month} {year}")
            if end < value < handed:
                dates.add(value)
        if ANNOUNCEMENT.search(text):
            cues.append(position)
    return sorted(dates), cues


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    from check import check, sources

    parser = argparse.ArgumentParser(description="Reproduce prompts for the earlier outcome review.")
    parser.add_argument("observed", type=Path, help="Private folder of captured judgment HTML")
    folder = parser.parse_args().observed
    data = check()
    found = set()
    for parent, _, linked in sources():
        key = parent["key"]
        article = header(read_copy(folder, next(iter(linked.values()))))
        dates, cues = leads(article.paragraphs, data[key]["end"], data[key]["handed"])
        if dates or cues:
            found.add(key)
            print(key, "dates", dates, "cue positions", cues)
    require(len(found) == 29 and OUTCOMES.keys() <= found, "Check the earlier outcome review")
    print(len(found), "judgments flagged for manual reading")
