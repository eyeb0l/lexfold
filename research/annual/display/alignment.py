"""Align each XML mark to its occurrence in the as-enacted whole document."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from assets import HERE, SITE, documents, load_json, require, selection
sys.path.insert(0,str(HERE.parent/"blocks"))
from survey import audit, inputs, BLOCK
sys.path.pop(0)

X="{http://www.w3.org/1999/xhtml}"
L=audit.LEG
UNITS={L+"Title":"heading",L+"Text":"text",X+"td":"cell"}
SEALS={"protocol.md":"029a76aecf63b016421d169d7e524f1e81fd831d59a008a754b2c28513328aa4",
       "recovery.md":"244ce1a8d7dcade8c1c25ace8bfddc6950e3bb9f3863d2b1e5fd1d6b1a0aaf6c",
       "resources.json":"4309163e19c2383c314bafbb7df93ee14b345fbf5b3fd726fabcf78b0589f021",
       "evidence/manifest.json":"d1be7222211717f3f212a673cf85ed182b87f1a6b01b7bfb56614b7483cbc81c",
       "retry/manifest.json":"232bc2286abf2cabf413ab40256d00cb70b52b347ce0bfa4fc2d71a05a24d413"}
OUTPUT=HERE/"alignment.json.gz"


def compact(text):
    return "".join((text or "").split())


def spans(node):
    """Offsets in the entire visible character sequence, including mixed content."""
    portions=[]
    pos=0
    offsets={}
    def visit(n):
        nonlocal pos
        start=pos
        for child in (None,*n):
            if child is not None:
                visit(child)
            value=compact(child.tail if child is not None else n.text)
            portions.append(value)
            pos+=len(value)
        offsets[n]=(start,pos)
    visit(node)
    return "".join(portions),offsets


def highlighted(node,mark):
    def emit(n):
        if n is mark:
            value="".join(mark.itertext())
            yield (" " if value[:1].isspace() else "")+"⟦"+audit.words(mark)+"⟧"+(" " if value[-1:].isspace() else "")
            return
        yield n.text or ""
        for child in n:
            yield from emit(child)
            yield child.tail or ""
    line=" ".join("".join(emit(node)).split())
    require(line.count("⟦")==line.count("⟧")==1 and line.replace("⟦","").replace("⟧","")==audit.words(node),
            "Missing marked text")
    return line


def links(root,parents):
    for n in root.iter(audit.LINK):
        if any(audit.name(p) in audit.REGIONS and audit.name(parents[p])=="Primary"
               for p in audit.ancestors(n,parents)):
            yield n


def xml_passage(n,parents):
    """Use the entire table row when a cell contains the reference alone."""
    unit=next(x for x in audit.ancestors(n,parents) if x.tag in UNITS)
    kind=UNITS[unit.tag]
    if compact(audit.words(unit))==compact(audit.words(n)):
        require(kind=="cell" and parents[unit].tag==X+"tr","No identifying context")
        unit=parents[unit]
        kind="row"
    value,positions=spans(unit)
    left,right=positions[n]
    require(left or right<len(value),"Only a label")
    return kind,value[:left],value[left:right],value[right:],highlighted(unit,n)


def pair(mark,parents,text,limits):
    """Compare all characters of the enclosing unit before looking at the href."""
    kind,before,label,after,line=xml_passage(mark,parents)
    start,end=limits
    visible=text[start:end]
    require(label and visible.count(label)==1,"Different rendered label")
    prefix,_,suffix=visible.partition(label)
    require((prefix,suffix) in {("",""),("“",""),("","”."),("","”;"),("","”,and")},
            "Unexpected clickable characters")
    require(start>=len(before) and text[start-len(before):start]==before
            and text[end:end+len(after)]==after,"Different surrounding words")
    return kind,line,(prefix or suffix)


def page(raw,url):
    root=ET.fromstring(raw)
    alternate=[n.get("href") for n in root.iter(X+"link")
               if n.get("rel")=="alternate" and n.get("type")=="application/xml"]
    require(alternate==[urlsplit(url).path+"/data.xml"],"Different advertised edition")
    snippet,=root.findall('.//*[@id="viewLegSnippet"]')
    require(not any(n.tag in {X+"script",X+"style"} for n in snippet.iter()),"Code in the text")
    # The tooltip form and lack of a citation class separate the two sorts
    # of anchors without using an href or any number inside the tooltip.
    anchors=[a for a in snippet.iter(X+"a") if not a.get("class") and a.get("title","").startswith("Go to ")]
    return root,snippet,anchors


def mapping(root,raw,url):
    tree,body,anchors=page(raw,url)
    parents={child:p for p in root.iter() for child in p}
    marks=list(links(root,parents))
    require(len(marks)==len(anchors),"Review missing or extra marks at "+url)
    text,positions=spans(body)
    aligned=[]
    for i,(n,anchor) in enumerate(zip(marks,anchors,strict=True),1):
        try:
            unit,line,padding=pair(n,parents,text,positions[anchor])
        except ValueError as e:
            raise ValueError(f"{url} at link {i}: {e}") from e
        aligned.append((n,anchor,unit,line,padding))

    # Only now open the addresses. Look for fallback names across the
    # whole document as well as destination identifiers within the text.
    fragments=[a for a in body.iter(X+"a") if a.get("href","").startswith("#")]
    require(anchors==fragments,"Review unpaired HTML fragments")
    ids=defaultdict(list)
    for e in tree.iter():
        if e.get("id"):
            ids[e.get("id")].append(e)
    require(not list(tree.iter(X+"base")) and not any(n.get("name") for n in tree.iter(X+"a")),
            "Check fragment resolution and fallback names")
    same=defaultdict(list)
    for e in root.iter():
        if e.get("id"):
            same[e.get("id")].append(e)
    rows=[]
    for i,(n,anchor,container,line,padding) in enumerate(aligned,1):
        ref=n.get("Ref")
        require(bool(ref) and len(same[ref])==1,"Unresolved CLML")
        require(anchor.get("href")=="#"+ref,"Different address at "+url+" "+str(i))
        slots=ids.get(ref,[])
        require(all(s in positions for s in slots),"A fragment lands outside the reading page")
        source=list(audit.ancestors(n,parents))
        dest=same[ref][0]
        trail=list(audit.ancestors(dest,parents))
        address=audit.location(source)
        # This fallback is an enclosing provision, never a substitute for
        # legal interpretation or an assertion that it has the same text.
        landing=next((p.get("id") for p in source if len(ids.get(p.get("id"),[]))==1),None)
        block=next((p for p in trail if p.tag==BLOCK),None)
        context=block.get("Context") if block is not None else None
        rows.append(dict(index=i,source=address["id"],source_page=address["address"],landmark=landing,
                         inside=any(p.tag==BLOCK for p in source),label=audit.words(n),line=line,unit=container,
                         extra=padding,ref=ref,kind=audit.name(dest),number=audit.number(dest),
                         context=context,ids=len(slots),positions=len({positions[s][0] for s in slots})))
    return rows


def state(r):
    return "absent" if r["ids"]==0 else "single" if r["ids"]==1 else "repeated"


def counts(rows):
    return dict(marks=len(rows),by_id=dict(Counter(map(state,rows))),
                units=dict(Counter(r["unit"] for r in rows)),with_extra=sum(bool(r["extra"]) for r in rows),
                inside_quote=sum(r["inside"] for r in rows),
                absent_inside=sum(r["inside"] and not r["ids"] for r in rows),
                no_landmark=sum(not r["landmark"] for r in rows))


def run():
    for f,digest in SEALS.items():
        require(sha256((HERE/f).read_bytes()).hexdigest()==digest,"Changed "+f)
    pages={u:(receipt,raw) for u,_,receipt,raw in documents()}
    chosen=selection()
    result=[]
    for group,key,n,digest,root in inputs():
        if group=="control":
            continue
        url=SITE+key
        receipt,raw=pages.pop(url)
        rows=mapping(root,raw,url)
        require(n==len(rows),"Different link count "+key)
        ids={r["ref"]:state(r) for r in rows}
        result.append(dict(key=key,title=chosen[url]["title"],group=group,xml=digest,
                           page=receipt["sha256"],summary=counts(rows),distinct=dict(Counter(ids.values())),rows=rows))
    require(not pages,"Unmatched HTML")
    rows=[r for d in result for r in d["rows"]]
    return dict(totals=counts(rows),distinct=dict(sum((Counter(d["distinct"]) for d in result),Counter())),
                documents=result)


def check(record=False):
    data=run()
    if record:
        OUTPUT.write_bytes(gzip.compress((json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode(),mtime=0))
    require(json.loads(gzip.decompress(OUTPUT.read_bytes()))==data,"Check the saved alignments")
    return data


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record",action="store_true")
    result=check(cli.parse_args().record)
    print(result["totals"],result["distinct"])
