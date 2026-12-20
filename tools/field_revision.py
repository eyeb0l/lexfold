"""Two disjoint TX-01 version 3 packages, one without the key, card or digest."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
from xml.etree import ElementTree as ET

from field_sheets import (MASTERS, FOLIOS, ROLES, _document, _field, _parse, _plain, _response, _spaces)

SOURCE = MASTERS / "v3"
STUDY_PACK = "TX-01-v3-masters.zip"
REVIEW_PACK = "TX-01-v3-review.zip"
PAGES = {
    "protocol": ("Prepare one series", "Run one session"),
    "operations": ("Enter a block",),
    "assessor": ("Mark independently", "Compare readers"),
    "practice": ("Sealed comparison",),
}


def checked():
    seal = json.loads((SOURCE/"seal.json").read_bytes())
    if seal["protocol_version"] != 3:
        raise ValueError("Unexpected TX-01 version")
    for name, digest in {**seal["sha256"], **seal["results"]}.items():
        if sha256((SOURCE/name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Changed TX-01 v3 material {name}")
    module = runpy.run_path(str(SOURCE/"materials.py"))
    readers, review = module["readers"](), module["review"]()
    for role, texts in (("readers", readers), ("review", review)):
        if {k: sha256(v.encode()).hexdigest() for k, v in texts.items()} != seal[role]:
            raise ValueError(f"Changed TX-01 v3 {role}")
    return readers, review


def guide(main, name):
    for heading in PAGES[name]:
        match, = [e for e in main.findall("h2") if _plain(e) == heading]
        match.set("class", "start")
    folio = FOLIOS.replace("Version 2", "Version 3").replace("GUIDE", name.title())
    return _document(main, "guide").replace("</style>", folio+"</style>")


def documents(texts):
    pages = {}
    for name, text in texts.items():
        if name in ("card.md", "sources.md"):
            html = _document(_parse(text), "steps" if name == "card.md" else "reference")
        elif name.endswith("/intro.md"):
            main = _parse(text)
            main.append(_field("Packet code", "packet field"))
            html = _document(main, "intro")
        else:
            main = _response(text.strip().removeprefix("# "))
            tag = ET.Element("span")
            tag.text = "TX-01 · v3"
            main.find("header").insert(1, tag)
            html = _document(main, "response")
        pages["reader/"+name.lower().replace(".md", ".html")] = html

    def read(name):
        return (SOURCE/name).read_text(encoding="utf-8")

    for name in PAGES:
        source = read("README.md" if name == "protocol" else name+".md")
        pages[f"staff/{name}.html"] = guide(_parse(source), name)
    preface, *sections = read("records.md").split("\n## ")
    for role, section in zip(ROLES, sections, strict=True):
        record = _parse(preface+"\n## "+section)
        if _plain(record.find("h2")) != role.title()+"’s record":
            raise ValueError("Unexpected role")
        record.set("data-role", role)
        _spaces(record)
        pages[f"staff/records/{role}.html"] = _document(record, "record")
    blank = _parse(read("volunteer.md"))
    _spaces(blank)
    pages["staff/agreement.html"] = _document(blank, "intro").replace(
        "</style>", "@media print { .intro { font-size: 11pt; line-height: 1.32 } "
        ".intro h2 { break-before: page } .intro .line { display: block } "
        ".intro .field { display: block } .intro [role=textbox] { min-height: 17mm } }</style>")
    return pages


def kits():
    readers, review = checked()
    start = """TX-01 · VERSION 3 · ORGANISER ONLY
An unadministered proposal, 15 December 2026. This folder contains answers.
Begin with staff/protocol.html. Do not distribute this archive to readers or
independent reviewers. The separate review package contains no answer key.
Complete the local agreement sheet before use. Keep signed records separately.

Print from the browser without headers or footers. Check each sheet. Issue
one assigned file at a time. Provide an accessible copy in the agreed format.
The offline pages have no submit or save function. Protect any written work.

Use the three reconstruction archives for the command-line checks. Never
keep real study data, reviewer returns or private draws inside this project.
"""
    masters = {"START-HERE.txt": start, **documents(readers)}
    return {name: {k: v.encode("utf-8") for k, v in packet.items()}
            for name, packet in ((STUDY_PACK, masters), (REVIEW_PACK, review))}
