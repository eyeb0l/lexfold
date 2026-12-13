"""Read the archived articles and enactments, declining an unexpected edition."""
from __future__ import annotations
from contextlib import closing
from functools import lru_cache
import gzip
import io
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from guidance import check, digest, serial, words

BASE=Path(__file__).resolve().parent
PUBLISHER="https://www.legislation.gov.uk/"
ID="{http://purl.org/dc/elements/1.1/}identifier"


def text(node):
    return words("".join(node.itertext()))


def legal(node):
    return [text(n) for n in node.iter() if n.tag.endswith("}Text")]


def unique(node,ref,attribute="id"):
    hits=[p for p in node.iter() if p.get(attribute)==ref]
    check(len(hits)==1,f"{len(hits)} occurrences of {ref}")
    return hits[0]


@lru_cache(None)
def manifest(folder):
    return json.loads((BASE/folder/"manifest.json").read_bytes())


def source(folder,leaf,locator=None):
    entry=manifest(folder)[leaf]
    url=entry["url"]
    check(url.startswith(PUBLISHER) and (locator is None or url==PUBLISHER+locator),f"Address {folder} {leaf}")
    check(entry["http"]==200 and not entry.get("failure") and entry.get("effective",url)==url,"Response for "+url)
    raw=gzip.decompress((BASE/folder/entry["file"]).read_bytes())
    check(digest(raw)==entry["sha256"],"Changed capture "+url)
    return raw


@lru_cache(None)
def act(folder,leaf,locator=None):
    raw=source(folder,leaf,locator)
    root=ET.fromstring(raw)
    if leaf.endswith(".xml"):
        url=manifest(folder)[leaf]["url"].removesuffix("/data.xml")
        check(root.findtext(".//"+ID)==url.replace("https://","http://",1),"Unexpected edition "+url)
    return root


def pdf_compare(raw,pages,project):
    import pypdf
    import pypdfium2 as pdfium
    check(raw.startswith(b"%PDF"),"Expected a PDF")
    doc=pypdf.PdfReader(io.BytesIO(raw))
    left=project(*(words(doc.pages[p-1].extract_text()) for p in pages))
    with closing(pdfium.PdfDocument(raw)) as other:
        check(len(other)==len(doc.pages),"Different page counts")
        readings=[]
        for n in pages:
            with closing(other[n-1]) as page,closing(page.get_textpage()) as layer:
                readings.append(words(layer.get_text_bounded()))
    check(left==project(*readings),"Different evidence in the two PDF readings")
    return dict(projected=left,extent=len(doc.pages),pages=pages,sha256=digest(raw))
