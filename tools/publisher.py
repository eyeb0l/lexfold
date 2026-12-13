"""Pure presentation helpers. No network access during a publication build."""
from __future__ import annotations

from datetime import date
import json
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markdown_it import MarkdownIt
from markupsafe import Markup

from library import ROOT, SITE, BASELINE, EDITION, NAV, slug, url, read


def paragraphs(text):
    """Preserve authored breaks. Break long survey text at complete sentences."""
    paras = [p.strip() for p in text.split("\n") if p.strip()]
    pieces = []
    for p in paras:
        while len(p) > 495:
            stops = [m.end() for m in re.finditer(r"(?<=[a-z0-9)\]])[.?!](?= [A-Z])", p)]
            choices = [pos for pos in stops if 125 <= pos <= len(p) - 90]
            if not choices:
                break
            stop = min(choices, key=lambda pos: abs(pos - min(340, len(p) // 2)))
            pieces.append(p[:stop])
            p = p[stop:].strip()
        pieces.append(p)
    return Markup("").join(Markup("<p>{}</p>").format(p) for p in pieces)


def clauses(text):
    rows = []
    for line in text.splitlines():
        if not line.strip():
            continue
        # Numbering remains selectable and part of the verbatim text.
        level = "subclause" if re.match(r"^\([a-z]+\)", line.strip()) else "clause"
        rows.append(Markup('<p class="{}">{}</p>').format(level, line))
    return Markup("").join(rows)


def full_date(value):
    parsed = date.fromisoformat(value)
    return f"{parsed.day} {parsed.strftime('%B')} {parsed.year}"


def locator(path):
    fields = path.split("/")
    return " ".join(s.replace("-", " ") for s in fields[3:]) or path


def pinpoint(anchor):
    """Print legislative locators without flattening nested numbers."""
    m=re.fullmatch(r"((?:schedule-[^-]+-(?:part-[^-]+-)?(?:chapter-[^-]+-)?paragraph|"
                   r"section|rule|article|regulation)-[\w.]+)((?:-[A-Za-z0-9]+)*)",anchor)
    if not m:
        return anchor.replace("-"," ")
    top=re.sub(r"-(part|chapter|paragraph)-",r", \1 ",m[1]).replace("-"," ")
    return top+"".join(f"({v})" for v in m[2].split("-") if v)


def filesize(size):
    if size < 1024:
        return f"{size:,} B"
    if size < 1024 * 1024:
        return f"{size / 1024:,.0f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.chunks = []

    def handle_data(self, data):
        self.chunks.append(data)

    @classmethod
    def read(cls, html):
        parser = cls()
        parser.feed(str(html))
        return " ".join(" ".join(parser.chunks).split())


class Publisher:
    def __init__(self):
        self.env = Environment(
            loader=FileSystemLoader(ROOT / "web/templates"),
            autoescape=select_autoescape(),
            undefined=StrictUndefined,
            lstrip_blocks=True, trim_blocks=True,
        )
        self.env.filters.update(
            paragraphs=paragraphs, clauses=clauses, date=full_date, url=url, slug=slug, locator=locator, pinpoint=pinpoint,
            num=lambda value: f"{value:,}", size=filesize,
        )
        folder=ROOT/"research/verification/pinpoints"
        fallbacks=read(folder/"fallbacks.json")
        if any(not fragment or base!=page for full,page in fallbacks.items()
               for base,_,fragment in (full.partition("#"),)):
            raise ValueError("A pinpoint fallback must open the same provision")
        self.env.globals.update(nav=NAV, edition=EDITION, baseline=BASELINE,
                                fallbacks=fallbacks, pinpoint_labels=read(folder/"labels.json"))
        self.documents = []
        self.keys = set()

    def include(self, kind, href, title, text="", label="", subjects=(), targets=()):
        fields = [kind, href, title, label, " ".join(str(text).split())]
        if subjects or targets:
            fields.append(list(subjects))
        if targets:
            fields.append(list(targets))
        self.documents.append(fields)

    def render(self, template, **params):
        return self.env.get_template(template + ".html").render(**params)

    def page(self, key, title, template, *, current=None, body_class="", scripts=(),
             description=None, index=None, subjects=(), **params):
        if key in self.keys:
            raise ValueError("Duplicate output " + key)
        self.keys.add(key)
        text = self.render(
            template, key=key, title=title, current=current or key, body_class=body_class,
            description=description or f"{title}. Independent research on UK law from Lexfold.",
            scripts=scripts, **params,
        )
        (SITE / f"{key}.html").write_text(text.rstrip() + "\n", encoding="utf-8")
        if index:
            kind, label, body = index
            self.include(kind, key + ".html", title, body or description or "", label, subjects)

    def write_search(self):
        # An ordinary script works from a local file without a web server or CORS.
        payload = json.dumps(self.documents, ensure_ascii=False, separators=(",", ":"))
        (SITE / "assets/search-index.js").write_text(
            "window.lexfoldIndex = " + payload + ";\n", encoding="utf-8"
        )


md = MarkdownIt("commonmark", {"html": False}).enable("table")


def trailing_sources(children):
    """Separate trailing citation runs, keeping links embedded in sentences in place."""
    end = len(children)
    links = []
    while end >= 3 and children[end - 1].type == "link_close":
        start = end - 3
        if children[start].type != "link_open" or children[start+1].type != "text":
            break
        href = children[start].attrGet("href")
        if urlsplit(href).scheme not in {"http", "https"}:
            break
        if start == 0 or children[start - 1].type != "text":
            break
        before = children[start - 1].content
        if before.strip() != "·" and not before.rstrip().endswith((".", "?", "!", "”", ")")):
            break
        links.insert(0, (href, children[start + 1].content))
        end = start - 1 if before.strip() == "·" else start
    if len(links) < 2:
        return children, []
    return children[:end], links


def render_article(publication, text):
    parsed = md.parse(text)
    outline = []
    # Work on token structure so table cells, quotes, footnote labels and emphasis survive.
    citations = {}
    for i, token in enumerate(parsed):
        if token.type == "heading_open" and token.tag in {"h2", "h3"}:
            label = PlainText.read(md.renderInline(parsed[i + 1].content))
            anchor = slug(label)
            if any(k == anchor for k, _ in outline):
                raise ValueError("Duplicate heading " + label)
            token.attrSet("id", anchor)
            if token.tag == "h2":
                outline.append((anchor, label))
        if token.type == "inline" and parsed[i-1].type == "paragraph_open":
            children, links = trailing_sources(token.children)
            if links:
                token.children = children
                citations[i + 1] = links
    # Insert disclosure blocks after paragraphs, not inside a paragraph.
    rendered = []
    for i, token in enumerate(parsed):
        if token.type == "table_open":
            rendered.append('<div class="tablewrap" tabindex="0" role="region" aria-label="Data table">')
        if token.type == "th_open":
            token.attrSet("scope", "col")
        if token.type == "inline":
            rendered.append(md.renderer.renderInline(token.children, md.options, {}))
        else:
            rule = md.renderer.rules.get(token.type)
            rendered.append(rule(parsed, i, md.options, {}) if rule else md.renderer.renderToken(parsed, i, md.options, {}))
        if token.type == "table_close":
            rendered.append("</div>")
        if i in citations:
            rendered.append(publication.render("citations", citations=citations[i]))
    return Markup("".join(rendered)), outline
