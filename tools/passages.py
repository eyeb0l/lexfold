"""Extract short, source-addressed contexts for every measured title match.

The original graph is an invariant. Passage-level work is in a new dataset so
a different text boundary or reordered traversal does not silently rebase it.
"""
from __future__ import annotations

from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

DATA = Path(__file__).resolve().parents[1]/"data"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
EXCLUDE = {"BlockAmendment","BlockExtract","Versions","Metadata","ExplanatoryNotes","Commentaries","Footnotes"}


def plain(node):
    """Approximate the line the matcher saw, preserving tails after quoted blocks."""
    yield node.text or ""
    for child in node:
        if child.tag not in (LEG+"Text",LEG+"BlockExtract",LEG+"BlockAmendment"):
            yield from plain(child)
        yield child.tail or ""


def excerpt(text,left,right,margin=122):
    """Mark only the matched title. Clip all other material at word boundaries."""
    start = max(0,left-margin)
    if start:
        space = text.find(" ",start,left)
        start = space+1 if space!=-1 else start
    end = min(len(text),right+margin)
    if end < len(text):
        end = max(right,text.rfind(" ",right,end)) or end
    return [
        ("…" if start else "") + text[start:left],
        text[left:right],
        text[right:end] + ("…" if end < len(text) else ""),
    ]


def extract(source, title_lookup, pattern):
    key = source["id"]
    raw = gzip.decompress((DATA/"raw"/(key.replace("/","-")+".xml.gz")).read_bytes())
    if hashlib.sha256(raw).hexdigest() != source["sha256"]:
        raise ValueError("Capture changed for "+key)
    root = ET.fromstring(raw)
    stack = [(root,None,"","",False)]
    hits = []
    while stack:
        node,origin,anchor,status,prospective = stack.pop()
        if not node.tag.startswith(LEG):
            continue
        tag = node.tag[len(LEG):]
        if tag in EXCLUDE:
            continue
        if tag=="P1":
            origin = node.get("IdURI","").partition("/id/")[2]
            anchor = node.get("id","")
        if origin and tag in {"P2","P3","P4","P5","P6","P7"}:
            anchor = node.get("id",anchor)
        status = node.get("Status",status)
        prospective = prospective or status=="Prospective"
        if tag == "Text" and origin:
            line = " ".join("".join(plain(node)).split())
            for found in pattern.finditer(line):
                dest = title_lookup[found[0].lower()]
                if dest == key:
                    continue
                hits.append(dict(source=key, target=dest, origin=origin, anchor=anchor,
                                 status=status, prospective=prospective,
                                 snippet=excerpt(line,*found.span())))
        stack.extend((child,origin,anchor,status,prospective) for child in reversed(node))
    expected = Counter((address,dest.partition("/id/")[2]) for address, method,dest in source["edges"] if method=="SampleTitle")
    actual = Counter((hit["origin"],hit["target"]) for hit in hits)
    if expected != actual:
        raise ValueError(f"{key}: title counts differ at {actual-expected} and {expected-actual}")
    return hits


def analyse():
    original=json.load(gzip.open(DATA/"corpus.json.gz"))
    if original["missing"]:
        raise ValueError("Missing instruments")
    sources = original["records"]
    titles={row["title"].removeprefix("The ").lower(): row["id"] for row in sources}
    if len(titles)!=len(sources):
        raise ValueError("Non-unique instrument titles")
    pattern=re.compile(r"(?<!\w)(?:"+"|".join(re.escape(t) for t in sorted(titles,key=len,reverse=True))+r")(?!\w)",re.I)
    hits=[hit for doc in sources for hit in extract(doc,titles,pattern)]
    by_origin={p["uri"]:p for doc in sources for p in doc["provisions"]}
    def pairs(rows):
        return {(r["source"],r["target"]) for r in rows}
    all_pairs=pairs(hits)
    filtered=pairs(r for r in hits if not r["prospective"])
    coarse=pairs(r for r in hits if by_origin[r["origin"]]["editorialStatus"]!="Prospective")
    summary={
        "matches":len(hits),"locations_by_target":len({(r["origin"],r["target"]) for r in hits}),
        "pairs":len(all_pairs),"hits_below_prospective":sum(r["prospective"] for r in hits),
        "p1_retained":len(coarse),"full_path_retained":len(filtered),
        "only_prospective":sorted(all_pairs-filtered),
        "missed_at_p1":sorted(coarse-filtered),
    }
    return {"cutoff":original["cutoff"],"summary":summary,"passages":hits}


if __name__=="__main__":
    result = analyse()
    (DATA/"passages.json").write_text(json.dumps(result, ensure_ascii=False, separators=(",",":"))+"\n")
    print(result["summary"])
