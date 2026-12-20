"""Build the reflowable Lexfold reading edition from the full report, offline."""
from __future__ import annotations

import os
import re
from copy import deepcopy
from datetime import datetime
from hashlib import sha256
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from uuid import NAMESPACE_URL, uuid5
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from library import (
    BASELINE,
    DECISIONS,
    EDITION,
    MODEL_LIMITS,
    ROOT,
    ROUTES,
    area_id,
    catalogue,
    draft_baselines,
    read,
    reassessments,
    slug,
)
from markdown_it import MarkdownIt

MODIFIED = "2026-12-20T00:00:00Z"
MIME = b"application/epub+zip"
EPUB = "http://www.idpf.org/2007/ops"
XHTML = "http://www.w3.org/1999/xhtml"
OPF = "http://www.idpf.org/2007/opf"
DC = "http://purl.org/dc/elements/1.1/"
XML = b'<?xml version="1.0" encoding="UTF-8"?>\n'
CONTAINER = XML + b"""<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""
MD = MarkdownIt("commonmark", {"html": False, "xhtmlOut": True}).enable("table")

# The English-language studies quote these Welsh terms as complete inline
# elements or table cells. Do not infer language from the link's destination.
WELSH = {
    "gydsyniad heneb gofrestredig", "gydsyniad adeilad rhestredig", "cydsyniad adeilad rhestredig",
    "heneb gofrestredig", "adeilad rhestredig", "ardal gadwraeth", "ymddiriedolaeth dai", "blaendal",
    "elusen gofrestredig", "cytundebaugwahanu", "Gweinidog y Goron", "is-adrannau (3) i (6)",
    "is-adran (3)", "is-adran", "ffurflen", "Ddeddf",
}

# Leave the typeface, colours, base size and page margins to the reader.
STYLE = b"""
body { line-height: 1.48; max-width: 38em; margin: 0 auto; padding: 0 3%; overflow-wrap: anywhere; }
h1, h2, h3 { text-align: left; line-height: 1.2; page-break-after: avoid; }
h1 { font-size: 1.75em; margin: .25em 0 .85em; }
h2 { font-size: 1.32em; margin: 1.6em 0 .55em; }
h3 { font-size: 1.1em; margin: 1.3em 0 .4em; }
p { margin: .55em 0; widows: 2; orphans: 2; }
a { text-decoration: underline; }
ul, ol { padding-left: 1.4em; }
li { margin: .4em 0; }
blockquote { border-left: .16em solid; margin: 1em 0 1em .25em; padding-left: .9em; }
code, pre { white-space: pre-wrap; word-wrap: break-word; overflow-wrap: anywhere; }
.rubric, .jumps, .return, .marker, .locator { font: .9em/1.5 sans-serif; text-align: left; }
.rubric { font-weight: bold; letter-spacing: .045em; margin: 1.4em 0 .6em; }
.title { margin: 2.4em 0 1.5em; padding: .7em 0 1.5em; border-top: .28em solid; border-bottom: .07em solid; }
.title h1 { font-size: 2.7em; margin: .25em 0 0; }
.subtitle { font-size: 1.5em; font-style: italic; margin: 0 0 1.35em; text-align: left; }
.jumps { padding: .6em 0; border-top: .06em solid; border-bottom: .06em solid; margin: 1em 0; }
.return { margin-top: 2em; padding-top: .7em; border-top: .06em solid; }
.contents ol { padding: 0; list-style-type: none; }
.contents ol ol { margin: .45em 0 1.5em .8em; }
.contents span { font-size: 1.12em; font-weight: bold; }
.clauses, .extract { text-align: left; margin: 1em 0; }
.clauses { border-left: .15em solid; padding-left: .75em; }
.subclause, .depth-1 { margin-left: 1em; }
.depth-2 { margin-left: 2em; }
table { border-collapse: collapse; width: 100%; text-align: left; margin: 1.3em 0; }
caption { text-align: left; font-style: italic; margin-bottom: .45em; }
thead { border-bottom: .13em solid; }
/* In WebKit automatic hyphenation can push a cell past the page edge
   with enlarged text. Allow long words to wrap at the available width. */
th, td { text-align: left; vertical-align: top; padding: .42em .24em; border-bottom: .05em solid;
         word-wrap: break-word; overflow-wrap: anywhere; hyphens: manual; }
th[scope="rowgroup"] { border-top: .13em solid; }
tr { page-break-inside: avoid; }
"""


def node(parent, tag, text=None, *, css=None, **attributes):
    if css:
        attributes["class"] = css
    item = ET.SubElement(parent, tag, attributes)
    item.text = text
    return item


def label(element):
    return "".join(element.itertext()).strip()


def links(parent, items, css="jumps"):
    row = node(parent, "p", css=css)
    previous = None
    for href, title in items:
        if previous is not None:
            previous.tail = " · "
        previous = node(row, "a", title, href=href)


def markdown(parent, text):
    # Parse the output as XML now, before introducing EPUB or XHTML namespaces.
    parent.extend(ET.fromstring("<body>" + MD.render(text) + "</body>"))


class Page:
    def __init__(self, key, title, group, kind="chapter"):
        self.key, self.title, self.group = key, title, group
        self.href = key + ".xhtml"
        self.main = ET.Element("main", {"epub:type": kind})
        if group:
            node(self.main, "p", group, css="rubric")
            node(self.main, "h1", title)

    def document(self):
        root = ET.Element("html", {"xmlns": XHTML, "xmlns:epub": EPUB, "lang": "en-GB", "xml:lang": "en-GB"})
        head = node(root, "head")
        node(head, "title", self.title)
        node(head, "link", rel="stylesheet", type="text/css", href="book.css")
        node(root, "body").append(self.main)
        return XML + b"<!DOCTYPE html>\n" + ET.tostring(root, encoding="utf-8")


def format_table(table, caption, number):
    headers = table.find("thead/tr")
    rows = table.find("tbody")
    if headers is None or not len(headers) or rows is None or any(len(row) != len(headers) for row in rows):
        raise ValueError("Invalid table in " + caption)
    title = ET.Element("caption")
    title.text = caption
    table.insert(0, title)
    if len(headers) > 4:
        # Five or six columns can leave a phone reader a single letter per
        # line. Keep each observation together, retaining the header order.
        table.remove(rows)
        fields = list(headers)
        headers.clear()
        key = f"table-{number}"
        node(headers, "th", "Field", id=key + "-field")
        node(headers, "th", "Value", id=key + "-value")
        for index, record in enumerate(rows, 1):
            body = node(table, "tbody")
            group = f"{key}-record-{index}"
            first = node(node(body, "tr"), "th", label(fields[0]) + " · ",
                         id=group, scope="rowgroup", colspan="2")
            first.text += record[0].text or ""
            first.extend(record[0])
            for i, (field, value) in enumerate(zip(fields[1:], record[1:], strict=True), 1):
                row = node(body, "tr")
                heading = deepcopy(field)
                # The same field recurs once per record. Tie each value to
                # its own observation even in readers that ignore rowgroup.
                heading_id = f"{group}-field-{i}"
                heading.attrib.update(scope="row", id=heading_id, headers=f"{group} {key}-field")
                value.set("headers", f"{group} {heading_id} {key}-value")
                if label(field) == "Rate":
                    heading.text = "Rate · " + label(fields[i - 1])
                row.append(heading)
                row.append(value)
    else:
        for row in rows:
            row[0].tag = "th"
            row[0].set("scope", "row")
    for column in headers:
        column.set("scope", "col")


def format_page(page):
    topic = page.title
    table_number = 0
    for item in page.main.iter():
        if item.tag in ("h2", "h3"):
            topic = label(item)
            if "id" not in item.attrib:
                item.set("id", slug(topic))
        elif item.tag == "table":
            table_number += 1
            format_table(item, f"{topic} · Table {table_number}", table_number)
        elif item.tag in ("em", "strong", "td") and label(item).strip("“”") in WELSH:
            item.attrib.update({"xml:lang": "cy", "lang": "cy"})


def draft_sources(main, key, comparison):
    """Keep the enacted extracts and later checks distinct from the draft."""
    node(main, "h2", "Source law · Selected extracts", id="words")
    node(main, "p", comparison["note"])
    node(main, "p", "Paragraph layout adapted from legislation.gov.uk. Each extract has its own version date.")
    roles = {"base": "Source", "amendment": "Amendment", "context": "Related provision"}
    for n, extract in enumerate(comparison["extracts"], 1):
        node(main, "h3", extract["title"] + " · " + extract["pin"], id=f"extract-{n}")
        links(main, [(extract["url"], roles[extract["role"]] + " · " + extract["version"]),
                     (extract["xml_url"], "Source XML")], "locator")
        node(main, "p", extract["note"])
        block = node(main, "blockquote", css="extract")
        for row in extract["rows"]:
            if row["kind"] == "table-head":
                table = node(block, "table")
                header = node(node(table, "thead"), "tr")
                node(header, "th", row["label"])
                node(header, "th", row["text"])
                body = node(table, "tbody")
            elif row["kind"] == "table-row":
                cells = node(body, "tr")
                node(cells, "td", row["number"] + " " + row["label"])
                node(cells, "td", row["text"])
            else:
                text = (row["number"] + " " + row["text"]).strip()
                node(block, "p", text, css="depth-" + str(row["depth"]))
    node(main, "h2", "What the model can test", id="model")
    node(main, "p", MODEL_LIMITS[key])


def record_page(group, key, title, text, record, comparison=None):
    page = Page(key, title, group)
    main = page.main
    is_draft = comparison is not None
    if is_draft:
        node(main, "p", "Research draft only. These proposed clauses have no legal effect.")
        links(main, [("#reassessment", "Second reading"), ("#later", "Later law"),
                     ("#draft-wording", "Draft clauses"), ("#words", "Source law"),
                     ("#correspondence-table", "Correspondence table"),
                     (record["dossier"] + ".xhtml", "Underlying proposal"),
                     ("review-" + key + ".xhtml", "Original review")])
        # A Markdown numbered list may silently change the legislative
        # numbering. Keep each authored line, including its literal marker.
        before, found, after = text.partition("\n\n" + record["text"] + "\n\n")
        if not found or not before.endswith("### Draft provisions"):
            raise ValueError("Missing verbatim draft " + key)
        markdown(main, before)
        clauses = node(main, "div", css="clauses")
        for line in record["text"].splitlines():
            if line.strip():
                node(clauses, "p", line, css="subclause" if re.match(r"^\([a-z]+\)", line) else None)
        markdown(main, after)
    else:
        links(main, [("#reassessment", "Decision"), ("#original", "Original proposal"),
                     ("programme.xhtml#task-" + key, "Next step"), ("#sources", "Sources"),
                     (area_id(record["area"]) + ".xhtml", record["area"]),
                     ("review-" + key + ".xhtml", "Original review")])
        markdown(main, text)
    anchors = {"Draft provisions": "draft-wording", "The practical problem": "the-decision-at-stake",
               "What the law says": "applicable-law", "What could change": "proposed-intervention"}
    original = False
    for heading in main.findall("h3"):
        name = label(heading)
        if is_draft and name.startswith("Later law · "):
            heading.tag = "h2"
            heading.set("id", "later")
        elif not original:
            heading.tag = "h2"
            original = name.startswith("Original ")
            heading.set("id", "original" if original else "reassessment")
        elif name in anchors:
            heading.set("id", anchors[name])
    if is_draft:
        suggestion = main.find("blockquote")
        if suggestion is not None:
            heading = ET.Element("h3")
            heading.text = "Suggested amendment"
            main.insert(list(main).index(suggestion), heading)
        draft_sources(main, key, comparison)
    return page


def title_page(title, introduction, first):
    page = Page("title", title, "", "titlepage")
    panel = node(page.main, "div", css="title")
    node(panel, "p", EDITION + " · Research report", css="rubric")
    node(panel, "h1", "Lexfold")
    node(panel, "p", "How UK law fits together", css="subtitle")
    links(panel, [(first + ".xhtml", "Read the findings"), ("contents.xhtml", "Contents"),
                  ("reassessment.xhtml", "Find a decision")], "locator")
    markdown(page.main, introduction)
    node(page.main, "p", "The reviews were carried out by AI investigators. No draft has legal effect. "
         "Check the applicable law and any later changes before relying on a historical example.")
    links(page.main, [("method.xhtml", "How to read the evidence"), ("updates.xhtml", "Later developments"),
                      ("publication-notes.xhtml", "Using this edition")], "locator")
    return page


def decision_index(proposals, guide):
    page = Page("reassessment", ROUTES["reassessment"], "Decisions and next steps")
    notes = reassessments()
    node(page.main, "p", "Each link opens the decision and its evidence. The original proposal follows it. "
         "The programme sets out who could test the idea and what to check.")
    links(page.main, [("programme.xhtml", "Programme by proposal"),
                      ("contents.xhtml#catalogue", "Original proposals"), ("contents.xhtml#drafts", "Draft legislation")])
    for action, (title, description) in DECISIONS.items():
        rows = [r["id"] for r in proposals if notes[r["id"]]["action"] == action]
        node(page.main, "h2", f"{title} · {len(rows)}", id=action)
        node(page.main, "p", description)
        listing = node(page.main, "ul")
        for key in rows:
            node(node(listing, "li"), "a", key + " · " + guide[key]["question"], href=key + ".xhtml#reassessment")
    return page


def notices(rights):
    page = Page("publication-notes", "Using this edition", "Publication notes", "copyright-page")
    node(page.main, "h2", "Reading offline")
    node(page.main, "p", "The studies, proposals, drafts and reviews are in this book. Links marked [site] "
         "lead to a note giving the page or file in the separate Lexfold website. The address starts in "
         "the folder containing index.html. If it includes a question mark or a hash, keep the rest of "
         "the address to preserve the selection or pinpoint.")
    node(page.main, "p", "Links to external sources need an internet connection. An online page can change "
         "or disappear. Check the date, place and version in the citation before comparing texts.")
    node(page.main, "h2", "Credits and reuse")
    credits = node(page.main, "div", id="credits")
    markdown(credits, rights.partition("\n")[2].replace("\n## ", "\n### "))
    return page


def reference_fields(page, record, text, fields):
    """Label the unheaded passages in the area studies and original reviews."""
    remainder = text.lstrip("\n")
    for field, title in fields:
        value = record[field]
        if not remainder.startswith(value + "\n\n"):
            raise ValueError("Unrecognised report field in " + page.key)
        if title:
            node(page.main, "h2", title)
        markdown(page.main, value)
        remainder = remainder[len(value) + 2:]
    node(page.main, "h2", "Sources")
    markdown(page.main, remainder)


def report_pages(chapters, report):
    """Use the same ordered study and appendix texts as downloads.documents."""
    dossiers, drafts, areas, reviews = catalogue()
    records = {r["id"]: r for r in dossiers + drafts}
    guide = read(ROOT / "data/guide.json")
    baselines = draft_baselines()
    if report[2:2 + len(chapters)] != [c["text"] for c in chapters.values()]:
        raise ValueError("The report and the EPUB must use the same studies in the same order")
    yield title_page(report[0].removeprefix("# "), report[1], next(iter(chapters)))
    for key, chapter in chapters.items():
        page = Page(key, chapter["title"], chapter["group"])
        markdown(page.main, chapter["body"])
        yield page

    # Each top-level appendix may contain a single joined string or one
    # string per record. Check the records against the catalogue before use.
    parts = re.split(r"(?m)^# (.+)\n", "\n\n".join(report[2 + len(chapters):-1]))
    if parts[0].strip() or parts[1::2] != ["Programme by proposal", "Areas of law · " + BASELINE,
                                          "Reform proposals", "Draft legislation", "Objections and decisions"]:
        raise ValueError("Unexpected report appendices")
    yield decision_index(dossiers, guide)
    page = Page("programme", parts[1], "Decisions and next steps")
    markdown(page.main, parts[2])
    for heading in page.main.findall("h3"):
        title = label(heading)
        key = title.partition(" · ")[0]
        heading.clear()
        heading.set("id", "task-" + key)
        node(heading, "a", title, href=key + ".xhtml#reassessment")
    yield page
    for group, body, rows in zip(parts[3::2], parts[4::2], (areas, dossiers, drafts, reviews), strict=True):
        prefix, *chunks = re.split(r"(?m)^## ", body)
        if prefix.strip():
            raise ValueError("Unassigned text before " + group)
        for chunk, record in zip(chunks, rows, strict=True):
            title, _, text = chunk.partition("\n")
            key = record.get("id")
            if rows is areas:
                if title != record["name"]:
                    raise ValueError("Unexpected area " + title)
                page = Page(area_id(title), title, group)
                reference_fields(page, record, text, [("analysis", None)])
                related = [(r["id"] + ".xhtml", guide[r["id"]]["question"]) for r in dossiers if r["area"] == title]
                if related:
                    node(page.main, "h2", "Proposals in this area")
                    links(page.main, related, "locator")
            elif rows is reviews:
                if title != key:
                    raise ValueError("Unexpected review " + title)
                page = Page("review-" + key, "Review of " + title + " · " + records[key]["title"], group)
                links(page.main, [(key + ".xhtml#original", "Original draft" if key in baselines else "Original proposal"),
                                  (key + ".xhtml#reassessment", "Later review")])
                reference_fields(page, record, text, [("objection", "Objection"), ("evidence", "Evidence checked"),
                                                     ("disposition", "Response to the objection")])
            else:
                if title != key + " · " + record["title"]:
                    raise ValueError("Unexpected record " + title)
                page = record_page(group, key, title, text, record, baselines.get(key))
                related = []
                for other in guide.get(key, {}).get("links", []):
                    if other in chapters or other in records:
                        related.append((other + ".xhtml", (chapters.get(other) or records[other])["title"]))
                if related:
                    node(page.main, "h2", "Related reading")
                    links(page.main, related, "locator")
            yield page
    yield notices(report[-1])


def contents(pages):
    page = Page("contents", "Contents", "", "backmatter")
    node(page.main, "h1", "Contents")
    links(page.main, [("reassessment.xhtml", "Decisions"), ("programme.xhtml", "Programme"),
                      ("#areas", "Areas of law"), ("#catalogue", "Proposals"), ("#drafts", "Drafts"),
                      ("#reviews", "Objections and responses")])
    toc = node(page.main, "nav", css="contents", role="doc-toc", title="Reading order", **{"epub:type": "toc"})
    listing = node(toc, "ol")
    labels = {"Areas of law · " + BASELINE: "areas", "Reform proposals": "catalogue",
              "Draft legislation": "drafts", "Objections and decisions": "reviews"}
    for group, entries in groupby(pages, key=lambda p: p.group):
        section = listing
        if group:
            item = node(listing, "li", id=labels.get(group, slug(group)))
            node(item, "span", group, role="heading", **{"aria-level": "2"})
            section = node(item, "ol")
        for entry in entries:
            node(node(section, "li"), "a", entry.title, href=entry.href)
    guide = node(page.main, "nav", hidden="hidden", **{"epub:type": "landmarks"})
    node(guide, "h2", "Landmarks")
    points = node(guide, "ol")
    for kind, href, title in [("titlepage", "title.xhtml", "Title page"), ("toc", page.href, page.title),
                              ("bodymatter", pages[1].href, pages[1].title),
                              ("copyright-page", "publication-notes.xhtml", "Using this edition")]:
        node(node(points, "li"), "a", title, href=href, **{"epub:type": kind})
    return page


# These full articles are in the book. Their interactive figures live on
# the site. Only exact locators get a companion note, so a mistyped heading
# elsewhere in the same chapter still fails the link check.
SITE_FIGURES = {"followup.html#possible-returns", "notices.html#compare-five", "management.html#five-flats"}


def resolve_links(page, keys):
    """Links to site-only views are exact locators, never dead relative URLs."""
    notes = []
    for link in list(page.main.iter("a")):
        href = link.get("href")
        target = urlsplit(href)
        if target.scheme or not target.path or target.path.endswith(".xhtml"):
            continue
        key = target.path.removesuffix(".html")
        fragment = "#" + target.fragment if target.fragment else ""
        if not target.query and key in keys and href not in SITE_FIGURES:
            if key == "roadmap" and fragment.startswith("#task-"):
                key = "programme"
            link.set("href", key + ".xhtml" + fragment)
        elif not target.query and key == "reviews" and fragment:
            link.set("href", "review-" + target.fragment + ".xhtml")
        elif not target.query and not fragment and key in {"catalogue", "areas", "drafts", "reviews", "report"}:
            link.set("href", "contents.xhtml" + ("" if key == "report" else "#" + key))
        else:
            if not (target.path.startswith("downloads/") or key in keys or key in ROUTES or key.startswith(("act-", "atlas-"))):
                raise ValueError(f"Unknown companion link in {page.key}: {href}")
            notes.append((label(link), href))
            number = str(len(notes))
            link.set("href", "#site-" + number)
            link.set("id", "ref-" + number)
            link.set("epub:type", "noteref")
            link.set("role", "doc-noteref")
            node(link, "span", " [site]", css="marker")
    if notes:
        node(page.main, "h2", "In the companion site", id="companion")
        for n, (name, path) in enumerate(notes, 1):
            note = node(page.main, "aside", id=f"site-{n}", role="doc-footnote",
                        **{"epub:type": "footnote", "aria-label": f"Companion note {n} · {name}"})
            node(node(note, "p"), "a", "Return to “" + name + "”", href=f"#ref-{n}", role="doc-backlink")
            node(node(note, "p"), "code", path)


def package(pages, fingerprint):
    book = ET.Element("package", {"xmlns": OPF, "version": "3.0", "unique-identifier": "book-id",
                                  "xml:lang": "en-GB"})
    metadata = node(book, "metadata", **{"xmlns:dc": DC})
    node(metadata, "dc:identifier", uuid5(NAMESPACE_URL, "lexfold:" + fingerprint).urn, id="book-id")
    node(metadata, "dc:title", pages[0].title + " · " + EDITION)
    node(metadata, "dc:language", "en-GB")
    node(metadata, "dc:creator", "Lexfold")
    node(metadata, "dc:description", "AI-assisted research on UK legislation and judgments, with proposals, "
         "draft clauses and critical reviews. Historical baseline " + BASELINE + ".")
    credits = next(page for page in pages if page.key == "publication-notes").main.find("div[@id='credits']")
    node(metadata, "dc:rights", label(credits))
    node(metadata, "meta", MODIFIED, property="dcterms:modified")
    for name, value in [
        ("accessMode", "textual"), ("accessModeSufficient", "textual"), ("accessibilityHazard", "none"),
        ("accessibilityFeature", "tableOfContents"), ("accessibilityFeature", "readingOrder"),
        ("accessibilityFeature", "structuralNavigation"), ("accessibilityFeature", "displayTransformability"),
        ("accessibilitySummary", ("Reflowable text with chapter navigation, headings and labelled tables. "
                                  "The companion website and external sources are separate from the reading edition.")),
    ]:
        node(metadata, "meta", value, property="schema:" + name)
    manifest = node(book, "manifest")
    node(manifest, "item", id="style", href="book.css", **{"media-type": "text/css"})
    spine = node(book, "spine")
    for page in pages:
        entry = node(manifest, "item", id=page.key, href=page.href, **{"media-type": "application/xhtml+xml"})
        if page.key == "contents":
            entry.set("properties", "nav")
        node(spine, "itemref", idref=page.key)
    return XML + ET.tostring(book, encoding="utf-8")


def validate(target):
    """Read back the packaged book and resolve all publication-local links."""
    with ZipFile(target) as archive:
        names = archive.namelist()
        first = archive.infolist()[0]
        if (first.filename != "mimetype" or first.compress_type != ZIP_STORED or first.extra
                or archive.read("mimetype") != MIME or len(names) != len(set(names))
                or archive.read("META-INF/container.xml") != CONTAINER):
            raise ValueError("Invalid EPUB container")
        root = ET.fromstring(archive.read("EPUB/package.opf"))
        entries = root.findall(f"{{{OPF}}}manifest/{{{OPF}}}item")
        files = {row.get("id"): row.get("href") for row in entries}
        if (len(files) != len(entries) or len(set(files.values())) != len(entries)
                or set(names) != {"mimetype", "META-INF/container.xml", "EPUB/package.opf",
                                  *("EPUB/" + href for href in files.values())}):
            raise ValueError("EPUB manifest differs from its files")
        spine = [files[item.get("idref")] for item in root.findall(f"{{{OPF}}}spine/{{{OPF}}}itemref")]
        if spine != [href for href in files.values() if href.endswith(".xhtml")]:
            raise ValueError("EPUB spine omits or reorders a document")
        nav, = [row.get("href") for row in entries if row.get("properties") == "nav"]
        ids, links = {}, []
        if archive.read("EPUB/book.css") != STYLE:
            raise ValueError("Unexpected stylesheet")
        for href in spine:
            document = ET.fromstring(archive.read("EPUB/" + href))
            anchors = [item.get("id") for item in document.iter() if "id" in item.attrib]
            if len(anchors) != len(set(anchors)) or "" in anchors:
                raise ValueError("Empty or duplicate anchor in " + href)
            ids[href] = set(anchors)
            if len(document.findall(".//{*}h1")) != 1:
                raise ValueError("Missing or repeated chapter title in " + href)
            if href == nav:
                toc = document.find(f".//{{{XHTML}}}nav[@{{{EPUB}}}type='toc']")
                if toc is None or [a.get("href") for a in toc.findall(".//{*}a")] != spine[:-1] or nav != spine[-1]:
                    raise ValueError("Contents differ from the reading order")
            for item in document.iter():
                if "src" in item.attrib or item.tag.endswith("}script"):
                    raise ValueError("Unexpected embedded resource in " + href)
                if item.tag == f"{{{XHTML}}}a":
                    links.append((href, item.get("href")))
                elif "href" in item.attrib and item.get("href") != "book.css":
                    raise ValueError("Unexpected dependency in " + href)
        for source, link in links:
            dest = urlsplit(link)
            if dest.scheme in ("http", "https") and dest.netloc:
                continue
            path = dest.path or source
            if (not link or dest.scheme or dest.netloc or dest.query or path not in ids
                    or (dest.fragment and dest.fragment not in ids[path])):
                raise ValueError(f"Broken EPUB link in {source}: {link}")


def publish(target: Path, chapters, report) -> Path:
    """Atomically replace target after checking a complete, deterministic EPUB."""
    pages = list(report_pages(chapters, report))
    # Put the long, fully expanded contents at the back. A reader paging
    # forwards from the title lands on the findings, even without a TOC menu.
    pages.append(contents(pages))
    keys = {p.key for p in pages}
    if len(keys) != len(pages) or any(not re.fullmatch(r"[A-Za-z][\w-]*", key) for key in keys):
        raise ValueError("Duplicate or invalid EPUB document key")
    files = {"mimetype": MIME, "META-INF/container.xml": CONTAINER, "EPUB/book.css": STYLE}
    for page in pages:
        resolve_links(page, keys)
        format_page(page)
        if page.group:
            links(page.main, [("contents.xhtml", "Contents"), ("reassessment.xhtml", "Decision index")], "return")
        files["EPUB/" + page.href] = page.document()
    fingerprint = sha256(b"".join(files.values())).hexdigest()
    files["EPUB/package.opf"] = package(pages, fingerprint)
    stamp = datetime.fromisoformat(MODIFIED).timetuple()[:6]
    with TemporaryDirectory(dir=target.parent) as folder:
        stage = Path(folder) / target.name
        with stage.open("wb") as stream:
            with ZipFile(stream, "w") as archive:
                for name, data in files.items():
                    info = ZipInfo(name, stamp)
                    info.create_system = 3
                    info.compress_type = ZIP_STORED if name == "mimetype" else ZIP_DEFLATED
                    archive.writestr(info, data)
            stream.flush()
            os.fsync(stream.fileno())
        validate(stage)
        stage.replace(target)
    return target
