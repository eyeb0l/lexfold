"""Print masters for the unused TX-01 pilot. No draw, grouping or participant data.

The reader files are individually issued. In particular, a packet is never a
directory, a web page linking all the cases, or a fixed run of six pages.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from markdown_it import MarkdownIt

MASTERS = Path(__file__).resolve().parents[1] / "research" / "fieldwork"
MD = MarkdownIt("commonmark", {"html": False, "xhtmlOut": True}).enable("table")
ROLES = ("organiser", "facilitator", "assessor", "adjudicator", "monitor")
# Break at usefully separable tasks. Keep the answers to a given file on
# one page and the four practice mark columns coverable with one sheet.
STARTS = {
    "protocol": ("Allocate and counterbalance", "Run a session"),
    "operations": ("Make one private draw", "Closure.", "Analyse after closure"),
    "assessor": ("4 · A smaller estimate", "Decision", "Reason, authority", "Invented example"),
    "practice": ("The B2 instruction",),
}

BASE = """
* { box-sizing: border-box; }
html { color: #162e27; background: white; font: 100%/1.54 Georgia, serif; }
body { margin: 0; }
main { max-width: 45rem; padding: clamp(1rem,5vw,3rem) 1.15rem 4rem; margin: auto;
  overflow-wrap: anywhere; font-size: 1.14rem; font-variant-numeric: lining-nums tabular-nums; }
h1,h2,h3 { line-height: 1.16; margin: 0; color: #073a2d; font-weight: 400; text-wrap: balance; }
h1 { border-top: .17rem solid; padding-top: .4em; font-size: clamp(1.95rem,5vw,2.93rem);
  letter-spacing: -.032em; }
h2 { margin: 1.35em 0 .35em; font-size: 1.53em; letter-spacing: -.018em; }
h3 { margin: 1.25em 0 .4em; font-size: 1.24em; font-weight: bold; }
p,ol,ul { margin: .76em 0; }
h1 + p { margin: .8em 0 1.46em; padding-bottom: 1.1em; border-bottom: 1px solid #90a79e;
  color: #0b4938; font: .83em/1.45 system-ui,sans-serif; }
h2 + p,h3 + p { margin-top: .45em; }
strong { color: #073a2d; }
ol,ul { padding-left: 1.45em; }
li { padding-left: .16em; margin: .45em 0; }
li::marker { color: #0b4938; font-weight: bold; }
:focus-visible { outline: 3px solid #9d351e; outline-offset: 3px; }
@page { margin: 15mm 16mm; }
@media print {
  :focus-visible { outline: none; }
  html { color: #101b17; }
  main { font-size: 11.5pt; line-height: 1.37; max-width: none; padding: 0; }
  h1 { font-size: 24pt; } h2 { font-size: 16pt; margin-top: 1em; }
  h1,h2,h3 { break-after: avoid; }
  p,li { orphans: 3; widows: 3; }
  .intro { font-size: 14.5pt; line-height: 1.54; }
  .steps { font-size: 13.5pt; line-height: 1.45; }
}
"""

# Use expanding plain text areas. A clipped, fixed-height field could remove
# decisive working from a printout. No submit endpoint or scripted storage.
SPACES = """
[role=textbox] { display: block; flex: 1 1 9ch; min-width: 0; min-height: 2.1em; padding: .2em;
  font: 1.05rem/1.45 system-ui,sans-serif; white-space: pre-wrap; overflow-wrap: anywhere;
  border-bottom: 1px solid #617d70; color: #14241f; cursor: text; }
.field,.line { display: flex; flex-wrap: wrap; align-items: baseline; column-gap: .65em; }
.field { flex: 1 0 auto; max-width: 100%; }
.line { margin: .8em 0; column-gap: 1.4em; }
.line,.packet,.mark { font: 600 .88em/1.4 system-ui,sans-serif; }
.packet { width: min(100%, 21em); }
.packet [role=textbox] { font-family: ui-monospace,monospace; min-width: min(100%,18ch); }
.notes { display: block; }
.notes [role=textbox],.response .line [role=textbox] { position: relative; min-height: 4.8em; }
.notes [role=textbox]:empty::before,.response .line [role=textbox]:empty::before {
  content: ""; position: absolute; inset: 0 0 50%;
  border-bottom: 1px solid #a8b7b0; pointer-events: none; }
@media print {
  .line { margin: .38em 0; break-inside: avoid; }
  [role=textbox] { font-size: 11pt; min-height: 1.95em; padding: .1em; }
}
"""

RESPONSE = """
header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
  gap: 1em; padding: .95em 0; border-block: .14rem solid #073a2d; }
header h1 { font-size: 3.1em; border: 0; padding: 0; }
.prompt { font-size: 1.37em; line-height: 1.36; margin: 1.15em 0 1.4em; }
.line .field { display: block; }
.line { margin: 1.25em 0; }
.mark { border-top: 1.5px dashed #617d70; margin-top: 2.1em; padding-top: 1.25em; }
fieldset { margin: 0; padding: 0; border: 0; min-inline-size: 0; }
legend { padding: 0; margin-bottom: .65em; }
.choices { display: flex; flex-wrap: wrap; gap: .5em .73em; align-items: center; }
label { display: inline-flex; align-items: center; min-height: 2em; gap: .42em; cursor: pointer; }
input { margin: 0; font: inherit; width: 1.2em; height: 1.2em; accent-color: #0b4938; }
@media print {
  header { padding-block: 6pt; }
  .prompt { font-size: 16pt; margin: 16pt 0; }
  .line { margin: 13pt 0; }
  .response .line [role=textbox] { min-height: 26mm; }
  .response .line + .line [role=textbox] { min-height: 32mm; }
  .mark { break-inside: avoid; }
  fieldset { display: flex; align-items: center; }
  legend { float: left; margin: 0 4em 0 0; line-height: 2; }
}
"""

STAFF = """
blockquote { margin: 1em 0; padding-left: 1.1em; border-left: .19em solid #0b4938; }
code,pre { white-space: pre-wrap; font-size: .92em; }
pre { border-block: 1px solid #90a79e; padding: .7em 0; }
.grid { overflow-x: auto; margin: 1.1em 0; }
table { border-collapse: collapse; width: 100%; min-width: 33rem; text-align: left; overflow-wrap: normal;
  font-size: .93em; line-height: 1.38; }
th,td { padding: .45em .5em; border-bottom: 1px solid #90a79e; vertical-align: top; }
thead th { border-bottom: 1.5px solid #0b4938; font: 650 .88em/1.32 system-ui,sans-serif; }
td [role=textbox] { border: 0; min-height: 2em; }
.record th,.record td { border: 1px solid #617d70; }
.record td { padding: .16em; }
.record table { table-layout: fixed; }
[data-role=assessor] td:first-child [role=textbox] { padding-inline-start: 1.4em; }
[data-role=adjudicator] .notes [role=textbox],[data-role=monitor] .notes [role=textbox] { min-height: 10em; }
@media screen and (max-width: 38rem) {
  table[data-columns="2"],table[data-columns="3"] { min-width: 0; }
  table[data-columns="3"] th:last-child { min-width: 13rem; }
}
@media print {
  main { font-size: 11pt; line-height: 1.34; }
  .guide { line-height: 1.3; }
  .guide h2,.guide h3 { margin-top: .8em; }
  .guide p,.guide ol,.guide ul { margin-block: .55em; }
  .guide li { margin-block: .3em; }
  .guide .start { break-before: page; margin-top: 0; }
  .record h1 { font-size: 20pt; }
  .record h2 { font-size: 17pt; }
  .grid { overflow: visible; margin: .85em 0; }
  table { min-width: 0; font-size: 10.5pt; }
  th,td { padding: .3em .35em; }
  tr,pre,blockquote { break-inside: avoid; }
  .record td [role=textbox] { min-height: 8mm; }
  .record .notes [role=textbox] { min-height: 13mm; }
  .record[data-role=adjudicator] .notes [role=textbox],
  .record[data-role=monitor] .notes [role=textbox] { min-height: 43mm; }
}
"""

FOLIOS = """
@page {
  @bottom-left { content: "TX-01 · Version 2 · GUIDE"; font: 9pt system-ui,sans-serif; }
  @bottom-right { content: counter(page) " / " counter(pages); font: 9pt system-ui,sans-serif; }
}
"""


def _plain(el):
    return "".join(el.itertext()).strip()


def _parse(text):
    root = ET.fromstring("<main>" + MD.render(text) + "</main>")
    for link in root.iter("a"):
        link.tag = "span"
        link.attrib.clear()
    if len(root.findall("h1")) != 1 or root.find(".//img") is not None:
        raise ValueError("Expected a stand-alone handout")
    return root


def _blank(label, value=""):
    box = ET.Element("div", {"role": "textbox", "aria-label": label, "aria-multiline": "true",
                             "contenteditable": "plaintext-only", "spellcheck": "false",
                             "autocapitalize": "off", "autocorrect": "off"})
    box.text = value
    return box


def _field(label, css="field"):
    field = ET.Element("div", {"class": css})
    ET.SubElement(field, "span").text = label
    field.append(_blank(label))
    return field


def _spaces(main):
    for p in main.findall("p"):
        if p.text and re.search("_{3,}", p.text):
            parts = re.split(r"\s+_{3,}\s*", p.text)
            if len(p) or parts[-1] or not all(parts[:-1]):
                raise ValueError("Unexpected writing space")
            p.clear()
            p.tag = "div"
            p.set("class", "line")
            for label in parts[:-1]:
                notes = label.startswith(("Oversight,", "Material hashes", "Ambiguity,", "Reason for",
                                          "Dated authority", "Action taken", "Clearance,"))
                p.append(_field(label, "field notes" if notes else "field"))


def _response(block):
    main = _parse("# " + block)
    _spaces(main)
    heading, prompt, *lines, mark = main
    if len(lines) != 4 or not all(line.get("class") == "line" for line in lines):
        raise ValueError("Each response needs four separate writing spaces")
    main.remove(heading)
    header = ET.Element("header")
    main.insert(0, header)
    header.extend([heading, _field("Packet code", "packet field")])
    prompt.set("class", "prompt")

    # A separate, optional mark. An empty line and an ambiguous response
    # both remain possible, just as on paper. Staff must mask this line.
    legend, options = re.split(r"\s{2,}", mark.text, maxsplit=1)
    low, medium, high = re.split(r"\s*/\s*", options)
    mark.clear()
    mark.tag = "div"
    mark.set("class", "mark")
    group = ET.SubElement(mark, "fieldset")
    ET.SubElement(group, "legend").text = legend
    choices = ET.SubElement(group, "div", {"class": "choices"})
    for i, choice in enumerate([low, medium, high]):
        if i:
            ET.SubElement(choices, "span", {"aria-hidden": "true"}).text = "/"
        label = ET.SubElement(choices, "label")
        ET.SubElement(label, "input", type="checkbox", autocomplete="off").tail = " " + choice
    return main


def _tables(main, record):
    title = ""
    for element in list(main):
        if element.tag in ("h1", "h2", "h3"):
            title = _plain(element)
        if element.tag != "table":
            continue
        columns = element.find("thead/tr")
        element.set("data-columns", str(len(columns)))
        for col in columns:
            col.set("scope", "col")
        for i, row in enumerate(element.find("tbody"), 1):
            if len(row) != len(columns):
                raise ValueError("Malformed table in " + title)
            for cell, column in zip(row, columns, strict=True):
                if record:
                    value = _plain(cell)
                    cell.clear()
                    cell.append(_blank(f"Row {i}, {_plain(column)}", value))
        region = ET.Element("div", {"class": "grid", "role": "region", "aria-label": title, "tabindex": "0"})
        main.insert(list(main).index(element), region)
        main.remove(element)
        region.append(element)


def _document(main, kind, guide=None):
    main.set("class", kind)
    style = BASE
    if kind in ("response", "record", "intro"):
        style += SPACES
    if kind == "response":
        style += RESPONSE
    if kind in ("record", "guide"):
        style += STAFF
        _tables(main, kind == "record")
    if guide:
        style += FOLIOS.replace("GUIDE", guide.title())
        for opening in STARTS[guide]:
            start, = [el for el in main if el.tag in ("h2", "h3", "p") and _plain(el).startswith(opening)]
            start.set("class", "start")

    page = ET.Element("html", lang="en-GB")
    head = ET.SubElement(page, "head")
    ET.SubElement(head, "meta", charset="utf-8")
    ET.SubElement(head, "meta", name="viewport", content="width=device-width,initial-scale=1")
    ET.SubElement(head, "meta", {
        "http-equiv": "Content-Security-Policy",
        "content": "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'",
    })
    title = main.find("h2") if kind == "record" else main.find(".//h1")
    ET.SubElement(head, "title").text = _plain(title)
    ET.SubElement(head, "style").text = style
    ET.SubElement(page, "body").append(main)
    return "<!doctype html>\n" + ET.tostring(page, encoding="unicode", method="html") + "\n"


def documents() -> dict[str, str]:
    """Return UTF-8 HTML by relative path, ready for a reproducible ZIP."""
    register = json.loads((MASTERS / "assurance.json").read_bytes())
    if register["protocol_version"] != 2 or register["files"] != 12 or register["orders"] != 6:
        raise ValueError("Review the print masters against the new study")

    def read(name):
        raw = (MASTERS / name).read_bytes()
        if sha256(raw).hexdigest() != register["sha256"][name]:
            raise ValueError("Changed TX-01 master " + name)
        return raw.decode("utf-8").strip()

    pages = {
        "reader/sources.html": _document(_parse(read("sources.md")), "reference"),
        "reader/card.html": _document(_parse(read("card.md")), "steps"),
    }
    for form in ("a", "b"):
        opening, *blocks = read(f"form-{form}.md").split("\n## ")
        intro = _parse(opening)
        intro.append(_field("Packet code", "packet field"))
        pages[f"reader/{form}/intro.html"] = _document(intro, "intro")
        for number, block in zip("123456", blocks, strict=True):
            expected = form + number
            if block.splitlines()[0] != expected.upper():
                raise ValueError("Wrong prompt for " + expected)
            pages[f"reader/{form}/{expected}.html"] = _document(_response(block), "response")

    for name in ("protocol", "operations", "assessor", "practice"):
        source = read("README.md" if name == "protocol" else name + ".md")
        pages[f"staff/{name}.html"] = _document(_parse(source), "guide", guide=name)
    preface, *sections = read("records.md").split("\n## ")
    for role, section in zip(ROLES, sections, strict=True):
        if section.splitlines()[0] != role.title() + "’s record":
            raise ValueError("Unexpected staff role " + role)
        record = _parse(preface + "\n## " + section)
        record.set("data-role", role)
        _spaces(record)
        pages[f"staff/records/{role}.html"] = _document(record, "record")
    return pages


def print_kit():
    instructions = """TX-01 · PRINT MASTERS · VERSION 2
For the organiser only

Start with staff/protocol.html. The staff folder contains answers.
Do not issue either folder to participants or show them this archive.
The materials have been rehearsed with invented records. There is no
participant evidence or live allocation here.

Before use, obtain the independent legal and accessibility checks,
local approvals and private allocation described in the protocol.
The code and research archive from the Lexfold downloads page contains
research/fieldwork, including the case key, software and evidence
needed for the commands in staff/operations.html. Those files are
separate from these print masters.

Open each HTML master in a browser and print without headers or
footers. Check the resulting copy. Issue only the assigned version,
materials and order, one file at a time according to the protocol.
Arrange a privately issued accessible version where required.

These pages do not send, store or record answers. Keep any real
responses and the private draw outside the project and its downloads.
"""
    return {"START-HERE.txt": instructions.encode(), **{k: v.encode() for k, v in documents().items()}}
