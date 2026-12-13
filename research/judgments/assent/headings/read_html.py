"""Optional, local-only extraction. No reasons, party names or page HTML retained."""

from __future__ import annotations

import html
import re
import sys

from bylines import NAMES, STUDY, digest, require, roles, roster

sys.path.insert(0, str(STUDY))
try:
    from screen import Reader, norm
finally:
    sys.path.pop(0)


class Structure(Reader):
    """Extend the original reader with the Justices field and first-text style."""

    STYLES = {"b", "strong", "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self):
        super().__init__()
        self.in_panel = False
        self.panel_count = 0
        self.panel_tokens = []
        self.style_stack = []
        self.styles = []
        self.first_style = None

    def handle_starttag(self, tag, attrs):
        if self.article and not self.reading and tag == "h3":
            self.in_panel = dict(attrs).get("id") == "justices"
            if self.in_panel:
                self.panel_count += 1
        super().handle_starttag(tag, attrs)
        if self.reading and tag in self.STYLES:
            self.style_stack.append(tag)

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        if self.style_stack and tag == self.style_stack[-1]:
            self.style_stack.pop()

    def handle_data(self, data):
        if not self.ignored and norm(data):
            if self.in_panel:
                self.panel_tokens.append(norm(data))
            if self.reading and self.first_style is None:
                self.first_style = self.style_stack[-1] if self.style_stack else ""
        super().handle_data(data)

    def flush(self):
        previous = len(self.lines)
        super().flush()
        if len(self.lines) != previous:
            self.styles.append(self.first_style)
        self.first_style = None


NAME_RE = re.compile(r"\b(?:" + "|".join(map(re.escape, sorted(NAMES))) + r")\b", re.I)
JUDICIAL = re.compile(r"^(?:lord|lady|dame|sir|baroness|lords|m(?:r|rs|s) justice)\b", re.I)
LOOK_AGAIN = re.compile(r"\b(?:lord|lady|dame|sir|dissenting|concurring|with whom)\b", re.I)
COURT = re.compile(r"(?:judgment of )?the court:?", re.I)


def reduce_byline(text, panel):
    """Keep panel indices, punctuation and a closed vocabulary only."""
    ordinals = []
    lookup = {name.casefold(): i for i, name in enumerate(panel, 1)}

    def person(match):
        key = match[0].casefold()
        require(key in lookup, "Byline names someone absent from the panel")
        ordinals.append(lookup[key])
        return "j"

    sig = NAME_RE.sub(person, text).casefold()
    sig = re.sub(r"\(dissenting on the [a-z’-]+ appeal\)", "(dissenting on one appeal)", sig)
    # Reject anything beyond the supported grammar before it could be saved.
    roles(sig, [panel[i - 1] for i in ordinals])
    return sig, ordinals


TITLE = r"(?:(?:Lord|Lady) [A-Za-z-]+|(?:Dame|Sir) [A-Za-z-]+ [A-Za-z-]+)"
WRITERS = re.compile(
    rf"({TITLE}(?:(?:, | and ){TITLE})*|(?:Judgment of )?The Court)(?: \(([^()]+)\))?:?", re.I
)


def audit_markup(raw, raw_panel, headings):
    """A separate pass over these pages, irrespective of styling or known names."""
    def visible(text):
        return norm(html.unescape(re.sub(r"<[^>]+>", " ", text)))

    article = raw.decode().split("<article ", 1)[1].split("</article>", 1)[0]
    section = article.split('<h3 id="justices"', 1)[1].split("</h3>", 1)[1]
    before, body = section.split('<h3 id="judgment-details"', 1)
    require(visible(before) == " ".join(raw_panel), "Panel text mismatch")
    found = []
    for block in re.findall(r"<(?:p|h[1-6])\b[^>]*>(.*?)</(?:p|h[1-6])>", body, re.S):
        line = visible(block)
        if match := WRITERS.fullmatch(line):
            found.append((digest(line.encode()), match))
    require([checksum for checksum, _ in found] == [row[2] for row in headings],
            "Different set or sequence of judicial headings")
    panel = roster(raw_panel)
    for (_, match), (_, _, _, signature, indices) in zip(found, headings):
        parsed = roles(signature, [panel[i - 1] for i in indices])
        for group, names in [(1, parsed["authors"]), (2, parsed["agree"] + parsed["qualified"])]:
            observed = re.findall(TITLE, (match[group] or "").lower(), re.I)
            require(observed == [name.lower() for name in names], "Judicial name or role differs")
        detail = (match[2] or "").lower()
        require(("dissenting" in detail) == parsed["dissent"]
                and ("concurring" in detail) == parsed["concurring"], "Position label differs")


def reduce_html(raw, source):
    require(digest(raw) == source["receipt"]["sha256"], "Original bytes differ")
    page = Structure()
    page.feed(raw.decode("utf-8"))
    page.close()
    require(page.starts == page.stops == page.panel_count == 1, "Article or panel boundary")
    require(norm(page.values["neutral-citation-number"]) == source["citation"]
            and norm(page.values["case-id"]) == source["case"], "Wrong edition")
    require(page.panel_tokens[0] == "Justices", "Missing Justices label")
    raw_panel = page.panel_tokens[1:]
    panel = roster(raw_panel)
    require(len(page.lines) == len(page.styles) == source["blocks"]
            and digest(" ".join(page.lines).encode()) == source["sha256"],
            "Normalised body differs")
    numbers, headings, annexes, other = [], [], [], []
    for index, (text, style) in enumerate(zip(page.lines, page.styles), 1):
        if COURT.fullmatch(text) or (JUDICIAL.match(text) and style):
            sig, ordinals = reduce_byline(text, panel)
            headings.append([index, style, digest(text.encode()), sig, ordinals])
        elif style and LOOK_AGAIN.search(text):
            other.append(index)
        elif not style and JUDICIAL.match(text) and (
            text.startswith(("LORD ", "LADY ", "DAME ", "SIR "))
            or re.fullmatch(r".+?\((?:with whom|dissenting|concurring).*\):?", text, re.I)
        ):
            raise ValueError(f"Inspect possible unformatted byline at block {index}")
        if not style and (match := re.match(r"^(\d{1,3})\.(?!\d)", text)):
            numbers.append([index, int(match[1])])
        if headings and re.match(r"^(?:appendix|annex)\b", text, re.I):
            annexes.append(index)
    audit_markup(raw, raw_panel, headings)
    return dict(sha256=digest(raw), blocks=len(page.lines), panel=raw_panel,
                bylines=headings, other=other, annexes=annexes, numbers=numbers)


def extract(grouped, originals):
    return {url: reduce_html((originals / source["receipt"]["file"]).read_bytes(), source)
            for group in grouped.values() for url, source in sorted(group.items())}
