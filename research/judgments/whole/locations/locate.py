"""Private replay. Retain positions and digests, never the text used to match them."""
from __future__ import annotations

from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import sys
import unicodedata

# Keep the published block coordinates and compare the complete HTML text digest.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
try:
    from screen import Reader, digest, norm, require
finally:
    sys.path.pop(0)

MARKER = re.compile(r"^[ \t]*([1-9]\d{0,2})\.(?!\d)")
TERM = re.compile(r"(?:hilary|easter|trinity|michaelmas)-term(?:-20\d\d)?")
FIGURE_IDS = {"div": "undefined-container", "figure": "undefined-figure",
              "img": "undefined", "figcaption": "undefined-caption"}
FOLIO = re.compile(r"(?im)^[ \t]*Page[ \t]+(\d+)[ \t]*$")
BARE = re.compile(r"\A\s*(\d+)[ \t]*\n")
COVER = re.compile(r"\[\s*(20\d\d)\s*\]\s*UKSC\s*(\d+)\b")


def original(folder, entry):
    raw = (folder / entry["file"]).read_bytes()
    require(sha256(raw).hexdigest() == entry["sha256"], f"Wrong bytes for {entry['file']}")
    return raw


class Article(Reader):
    def __init__(self):
        super().__init__()
        self.ids = Counter()
        self.details = []
        self.terms = []
        self.paragraph_anchors = 0
        self.kind = None
        self.kinds = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        ident = attrs.get("id")
        if ident:
            self.ids[ident] += 1
        if ident == "judgment-details":
            self.details.append(tag)
        if self.reading:
            if (tag == "a" and attrs.get("name")) or (ident and tag == "p"):
                self.paragraph_anchors += 1
            elif ident:
                require(tag in {"h2", "h3", "h4"} or FIGURE_IDS.get(tag) == ident,
                        "Review unexpected reason anchor")
                if tag in {"h2", "h3", "h4"} and TERM.fullmatch(ident):
                    self.terms.append((len(self.lines) + 1, ident))
        super().handle_starttag(tag, attrs.items())
        if self.reading:
            if tag in self.BLOCKS:
                self.kind = tag
            elif tag in {"b", "strong"} and not norm("".join(self.buf)):
                self.kind = "bold"

    def flush(self):
        if norm("".join(self.buf)):
            self.kinds.append(self.kind)
        super().flush()

    def fragment(self, first):
        require(self.details == ["h2", "h3"] and self.paragraph_anchors == 0,
                "Review changed anchors")
        usable = [name for index, name in self.terms if index < first and self.ids[name] == 1]
        target = usable[-1] if usable else "neutral-citation-number"
        require(self.ids[target] == 1, "Missing or repeated target")
        return "#" + target


def cleaned(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())


def index(rows):
    """Map numbered starts to their offset in an alphanumeric stream."""
    positions = defaultdict(list)
    chunks, offset = [], 0
    for loc, value in rows:
        text = cleaned(value)
        if m := MARKER.match(value):
            positions[int(m[1])].append((loc, offset))
        chunks.append(text)
        offset += len(text)
    return "".join(chunks), positions


def witness(text, offset, number, size):
    """Bind a specified marker to both its opening text and the text immediately before it."""
    left = offset - (256 - size)
    right = offset + len(str(number))
    if left < 0 or right + size > len(text):
        return None
    require(text[offset:right] == str(number), "Invalid marker offset")
    return digest(f"{text[left:offset]}|{number}|{text[right:right+size]}")


def choose(lines, kinds, numbers):
    """Keep ordinary numbered paragraphs. Resolve nested lists by the return to the main sequence."""
    eligible = []
    for block, (line, kind) in enumerate(zip(lines, kinds, strict=True), 1):
        m = MARKER.match(line)
        if m and kind == "p" and line[m.end():].startswith(" "):
            eligible.append((block, int(m[1])))
    chosen = {}
    for n in numbers:
        options = [i for i, (_, number) in enumerate(eligible) if number == n]
        if len(options) > 1:
            # Allow a numbered subheading before the next paragraph, as at
            # [2024] UKSC 36 [476]. Both PDFs must still match the chosen text.
            options = [i for i in options
                       if any(number == n + 1 for _, number in eligible[i + 1:i + 3])]
        require(len(options) == 1, f"Review competing HTML candidates for [{n}]")
        chosen[n] = eligible[options[0]][0]
    return chosen


def html_stream(raw, case):
    doc = Article()
    doc.feed(raw.decode("utf-8"))
    doc.close()
    src = case["article"]
    require(doc.starts == doc.stops == 1 and len(doc.lines) == src["blocks"]
            and digest(" ".join(doc.lines)) == src["sha256"], "Changed HTML body")
    require(norm(doc.values["neutral-citation-number"]) == src["citation"]
            and norm(doc.values["case-id"]) == src["case"], "Wrong HTML citation or docket")
    text, positions = index(enumerate(doc.lines, 1))
    chosen = choose(doc.lines, doc.kinds, case["numbers"])
    stream = []
    for n, block in chosen.items():
        line = doc.lines[block - 1]
        size = min(192, len(cleaned(line.split(".", 1)[1])))
        require(size >= 20, f"Inspect short opening at [{n}]")
        offset = dict(positions[n])[block]
        token = witness(text, offset, n, size)
        require(token is not None, f"Short context at [{n}]")
        stream.append([n, block, size, token, [b for b, _ in positions[n] if b != block]])
    return doc.fragment(min(chosen.values())), len(doc.details), doc.paragraph_anchors, stream


def pdf_stream(pages, case, html):
    cite = case["pdf"]["citation"]
    require(len(pages) == case["pages"], f"Changed page count for {cite}")
    covers = [f"[{y}] UKSC {n}" for y, n in COVER.findall(pages[0])]
    require(covers == [cite], f"Wrong PDF cover for {cite}")
    rows, folios = [], {}
    for i, page in enumerate(pages, 1):
        page = page.replace("\r\n", "\n").replace("\r", "\n")
        folio = BARE if cite == "[2024] UKSC 26" and i >= 3 else FOLIO
        labels = folio.findall(page)
        require(len(labels) <= 1, f"Repeated folio in {cite} on physical page {i}")
        if labels:
            folios[i] = int(labels[0])
        rows.extend((i, line) for line in folio.sub("", page).split("\n"))
    text, positions = index(rows)
    stream = []
    for n, _, size, target, _ in html:
        # Page fields from the answers never enter this search.
        candidates = [(p, witness(text, at, n, size)) for p, at in positions[n]]
        matches = [(p, token) for p, token in candidates if token == target]
        require(len(matches) == 1, f"Inspect PDF candidates in {cite} [{n}]")
        page, token = matches[0]
        require(page in folios, f"Missing printed folio in {cite} [{n}]")
        stream.append([n, page, folios[page], size, token,
                       [p for p, other in candidates if other != token]])
    return stream


def pdf_readers(raw):
    import pypdfium2
    from pypdf import PdfReader

    pages = []
    with closing(pypdfium2.PdfDocument(raw)) as pdf:
        for i in range(len(pdf)):
            with closing(pdf[i]) as page, closing(page.get_textpage()) as text:
                pages.append(text.get_text_bounded())
    yield pages
    with closing(PdfReader(BytesIO(raw))) as pdf:
        yield [page.extract_text() for page in pdf.pages]


def extract(root, case):
    article = original(root / "observed", case["html"])
    raw = original(root / "editions", case["pdf"])
    result = html_stream(article, case)
    return (*result, *(pdf_stream(pages, case, result[-1]) for pages in pdf_readers(raw)))
