"""Compare only the passages which later courts attribute to a missing report."""
from functools import cache
from html.parser import HTMLParser
import re

from collate import differences, fingerprint, once, require


# Fields are the question, two later decision/paragraph pairs and the first and
# last words common to the passages. Neither side is an earlier report. Work
# within the numbered paragraph: several phrases recur elsewhere in these cases.
JR = ("croke-r", 24)
TOTHAM = ("croke-totham", 44)
THG = ("pri-ca", 106)
PAIRS = (
    ("ash-4", JR, ("2026-5", 113), "In the case of a living", "never exist."),
    ("ash-4", JR, ("2026-5", 203), "However, when", "compensate him for the lost years."),
    ("ash-4", JR, ("2026-5", 31), "the court should", "never exist"),
    ("ash-4", JR, TOTHAM, "the court should", "never exist"),
    ("ash-4", JR, TOTHAM, "very different", "care for him."),
    ("elm-16", ("rice-ut", 43), ("rice-ca", 18), "the existence of a chargeable", "retrospective taxation"),
    ("elm-16", ("rice-ca", 18), ("2025-34", 31), "in all other respects", "supply is actually made"),
    ("elm-16", ("rice-ut", 44), ("rice-ca", 20), "They are obvious bookkeeping", "in the continuum."),
    ("elm-16", ("rice-ut", 44), ("rice-ca", 20), "In my judgment, ss", "prerequisite of liability."),
    ("elm-16", ("rice-ca", 20), ("2025-34", 32), "it is by definition", "in the continuum"),
    ("oak-14", ("burnden", 511), THG, "One example of a case", "setting aside of the transaction."),
    ("oak-14", ("pri-hk-alt", 48), THG, "Where there is doubt", "pursue it"),
    ("oak-14", THG, ("2026-6", 142), "if it can fairly", "those sections"),
    ("oak-14", THG, ("2026-6", 151), "look to see what", "case before it is"),
    ("oak-14", THG, ("2026-6", 151), "The court is not limited", "may look at the substance behind the pleading"),
)


class Html(HTMLParser):
    """The paragraph numbers and the italicised case names are separate text nodes."""

    def __init__(self):
        super().__init__()
        self.lines = []
        self.omit = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.omit = True

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.omit = False

    def handle_data(self, s):
        if not self.omit and s.strip():
            self.lines.append(s.strip())


def select(text, n, first, last):
    # Restrain edits to page furniture at an observed break. Retain broken
    # words, ellipses, punctuation, spelling, hyphens, capitals and numbers.
    text = re.sub(r"\f\s*Page (?:31|56)\s+", " ", text)
    sections = re.findall(rf"(?ms)^ *{n}\.\s+(.*?)^ *{n+1}\.\s+", text)
    require(len(sections) == 1, f"Ambiguous or missing paragraph {n}")
    _, tail = once(" ".join(sections[0].split()), first)
    middle, _ = once(tail, last)
    return first + middle + last


def overlaps(directory, sources):
    import pypdf

    @cache
    def document(key, n):
        if key == "pri-hk-alt":
            html = Html()
            html.feed((directory / key).read_text(encoding="utf-8"))
            html.close()
            return "\n".join(html.lines)
        pages = sources[key]["starts"]
        start, end = pages[str(n)], pages[str(n+1)]
        with pypdf.PdfReader(directory / key) as pdf:
            return "\f".join(p.extract_text() for p in pdf.pages[start-1:end])

    result = []
    for case, left, right, first, last in PAIRS:
        a, b = [select(document(key, n), n, first, last) for key, n in (left, right)]
        result.append(dict(question=case, left=dict(source=left[0], paragraph=left[1], **fingerprint(a)),
                           right=dict(source=right[0], paragraph=right[1], **fingerprint(b)),
                           changes=differences(a, b)))
    return result
