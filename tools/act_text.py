"""Make a reading copy from the contemporaneous legislative text, never the site's chrome."""
from __future__ import annotations

from collections import Counter
from functools import cache
import gzip
from hashlib import sha256
import json
import re
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

from markupsafe import Markup

from library import RESEARCH, SITE, read
from pointers import location

BASE="https://www.legislation.gov.uk/"
X="{http://www.w3.org/1999/xhtml}"
XML="{http://www.w3.org/XML/1998/namespace}"
EDITION=RESEARCH/"annual/display"
ALLOWED=set("span p a div td h4 tr li th h3 h5 h6 ul em col h2 strong table tbody thead colgroup h1 img sub sup tfoot".split())
ATTRIBUTES=set("class id href alt src title rel cellpadding style scope rowspan width colspan target height".split())
ALTS={
    "ukpga_20250008_en_001":"A divided by B",
    "ukpga_20250026_en_001":"(R divided by D) multiplied by 30.42",
    "ukpga_20250026_en_002":"(D divided by T) multiplied by R",
    "ukpga_20250028_en_001":"1 divided by N",
    "ukpga_20250028_en_002":"1 divided by N",
    "ukpga_20250036_en_001":"H multiplied by (D1 divided by D2)",
}


def require(ok,message):
    if not ok:
        raise ValueError(message)


def checked(folder,record):
    require(record["http"]==200 and "/" not in record["file"],"Invalid capture")
    raw=gzip.decompress((folder/record["file"]).read_bytes())
    require(sha256(raw).hexdigest()==record["sha256"],"Changed capture "+record["file"])
    return raw


@cache
def readouts():
    records=json.loads(gzip.decompress((EDITION/"alignment.json.gz").read_bytes()))
    pages={d["key"]:d for d in records["documents"]}
    require(len(pages)==73 and sum(len(d["rows"]) for d in pages.values())==19976,"Reader coverage")
    survey=json.loads(gzip.decompress((EDITION/"outward/survey.json.gz").read_bytes()))
    require(len(survey)==len(pages) and {s["key"] for s in survey}==pages.keys(),"Outward survey coverage")
    for s in survey:
        d=pages[s["key"]]
        require((s["page"],s["xml"])==(d["page"],d["xml"]),"Wrong outward edition "+s["key"])
        d["outward"]=s["rows"]
    numbers={d["key"]:[s for s in d["targets"] if s["hits"]] for d in read(EDITION/"recovery.json")["documents"]}
    validated={(r["key"],r["ref"]):r for r in read(EDITION/"localise/results.json")["rows"]}
    for key,d in pages.items():
        d["additions"]=numbers[key]
        for s in numbers[key]:
            other=validated.pop((key,s["ref"]))
            require(other["status"]=="located" and other["number"]==s["number"]
                    and other["title"]==s["title"] and other["pointers"]==s["hits"],"Disputed recovery")
    require(not validated,"Missing number in the published register")
    return pages


def sources(pages):
    files={}
    for folder in ["display/evidence","display/retry","blocks/limits/evidence","blocks/whole"]:
        directory=RESEARCH/"annual"/folder
        for row in read(directory/"manifest.json").values():
            key=row["url"].removeprefix(BASE)
            if key in pages and row["http"]==200:
                require(key not in files,"Competing reading pages")
                files[key]=(directory,row)
    require(files.keys()==pages.keys(),"Missing reading pages")
    return files


def formulae():
    folder=EDITION/"formulae"
    sources={}
    for file,r in read(folder/"manifest.json").items():
        name=file.removesuffix(".image")
        data=checked(folder,r)
        require(data.startswith(b"GIF89a") and r["url"].endswith("/images/"+name),"Check formula "+name)
        href="assets/"+name+".gif"
        (SITE/href).write_bytes(data)
        sources[r["url"]]=(href,ALTS[name])
    require(len(sources)==len(ALTS),"Check the six printed formulae")
    return sources


def words(node):
    return " ".join("".join(node.itertext()).split())


def address(url):
    parts=urlsplit(url).path.removesuffix("/welsh").strip("/").split("/")[3:-1]
    if "crossheading" in parts:
        return "Heading · "+parts[-1].replace("-"," ")
    if parts in (["schedule"],["introduction"],["body"]):
        return parts[0].capitalize()
    if parts[:2]==["schedule","paragraph"]:
        return "Schedule, "+location("-".join(parts[1:]))
    return location("-".join(parts))


def xml_tags(body):
    # Only carry text presentation. Keep no author scripts, interaction
    # attributes, external image sources, inline styles or fixed cell widths.
    for n in body.iter():
        local=n.tag.removeprefix(X)
        require(local in ALLOWED and n.tag==X+local,"Unknown element "+n.tag)
        n.tag=local
        require(set(n.attrib)<=ATTRIBUTES|{XML+"lang"},"Unexpected attributes "+str(n.attrib))
        if XML+"lang" in n.attrib:
            n.set("lang",n.attrib.pop(XML+"lang"))
        if local=="h1" and n.get("class")!="LegTitle":
            n.tag="h2" if n.get("class")=="LegSchedulesTitle" else "p"
        for attr in ("style","target","width","height","cellpadding","rel"):
            n.attrib.pop(attr,None)


def initials(body):
    # The page can repeat an id on nested post-numbering spans or later
    # headings. Keep its first occurrence at its original position.
    ids=set()
    duplicates=0
    for n in body.iter():
        ref=n.get("id")
        if not ref:
            n.attrib.pop("id",None)
            continue
        if ref in ids:
            del n.attrib["id"]
            duplicates+=1
        ids.add(ref)
    return ids,duplicates


def restore(body,ids,additions):
    spans=list(body.iter("span"))
    for row in additions:
        node=spans[row["span"]]
        ref=row["ref"]
        require(ref not in ids and not node.get("id") and words(node)==row["display"] and node.get("class")==row["style"],
                "Check number "+ref)
        node.set("id",ref)
        node.set("data-restored",row["number"])
        ids.add(ref)


def internal(node,row,ids,notes):
    i=row["index"]
    require(row["ref"] in ids and node.get("href")=="#"+row["ref"] and not node.get("id"),
            "Check address at link "+str(i))
    node.set("id","ref-"+str(i))
    node.set("data-from",address(row["source_page"]))
    if row["landmark"]:
        node.set("data-origin",row["landmark"])
    if row["inside"]:
        node.set("data-quote","")
    if row["ids"]==0:
        node.set("data-address","restored")
        node.set("aria-describedby","restored-note")
    elif row["ids"]>1:
        node.set("data-address","repeated")
        node.set("data-positions",str(row["positions"]))
        node.set("aria-describedby","repeated-note")
    if i in notes:
        href,reading=notes[i]
        node.set("data-study",href)
        node.set("data-reading",reading)
        descriptions=node.get("aria-describedby","").split()
        node.set("aria-describedby"," ".join([*descriptions,"study-note"]))


def external(node,doc,position,warning):
    key=doc["key"]
    name="out-"+str(position)
    require(position<=len(doc["outward"]),"Extra outward link "+key+" "+name)
    row=doc["outward"][position-1]
    require(not node.get("id") and (position,node.get("href"),words(node))==
            (row["index"],row["href"],row.get("shown",row["label"]))
            and row.get("warning")==(warning["code"] if warning else None),
            "Revisit outward reference "+key+" "+name)
    node.set("id",name)
    node.set("data-from",address(row["source"]))
    if warning:
        require((name,key,row["href"],row["label"],row["source"])==
                (warning["anchor"],warning["key"],warning["href"],warning["label"],warning["provision"]),
                "Revisit outward warning "+warning["code"])
        node.set("aria-describedby","note-"+name)
        node.set("data-study",warning["study"])
        node.set("data-reading","outward")
        node.set("title",warning["reason"])


def references(body,doc,ids,images,notes,warnings):
    used=set()
    refs=iter(doc["rows"])
    position=0
    for n in body.iter():
        if n.tag=="img":
            path,alt=images[urljoin(BASE,n.get("src"))]
            n.set("src",path)
            n.set("alt",alt)
            n.attrib.pop("title",None)
            used.add(path)
        if n.tag!="a":
            continue
        if "href" not in n.attrib:
            n.tag="span"
            continue
        link=n.get("href")
        if link.startswith("#"):
            internal(n,next(refs),ids,notes)
        else:
            url=urljoin(BASE+doc["key"],link)
            require(url.startswith(BASE),"Unexpected external destination")
            if n.get("class")=="previewImg":
                n.set("data-source",url)
                url=images[url][0]
            else:
                position+=1
                external(n,doc,position,warnings.get(position))
            n.set("href",url.replace(" ","%20"))
    require(not list(refs),"Unmatched links")
    require(position==len(doc["outward"]),"Unmatched outward links")
    require(set(warnings)=={r["index"] for r in doc["outward"] if "warning" in r},"Unmatched outward warning")
    return used,position


def contents(body):
    """Build the outline from the top-level headings, excluding quoted insertions."""
    entries=[]
    marker=None
    headings=0
    for i,n in enumerate(body):
        css=n.get("class","")
        if css=="LegAnchorID":
            marker=n.get("id")
            continue
        if not n.tag.startswith("h"):
            if words(n) and not css.startswith("LegArticleRef"):
                marker=None
            continue
        headings+=1
        if "Amend" in css or any("Amend" in x.get("class","") for x in n.iter()):
            marker=None
            continue
        # A heading can contain a number, title and reference in separate spans.
        if len(n) and not (n.text or "").strip() and not any((x.tail or "").strip() for x in n):
            text=" ".join(s for s in map(words,n) if s)
        else:
            text=words(n)
        if not text:
            marker=None
            continue
        if css in {"LegP1GroupTitle","LegP1GroupTitleFirst"} and i+1<len(body):
            following=body[i+1]
            if following.get("class")=="LegP1ParaText" and len(following):
                text=words(following[0])+" "+text
        marker=marker or n.get("id")
        if not marker:
            marker="heading-"+str(headings)
            n.set("id",marker)
        major=bool(re.search(r"\bLeg(?:Chapter|Part|Schedule(?:sTitle|First)?\b|SchedulePart|Pblock)",css))
        entries.append(dict(id=marker,text=text,major=major))
        marker=None
    return entries


def supply_headers(body,expected):
    """Link the two-level headings and the estimate labels in the Supply Acts."""
    tables=list(body.iter("table"))
    require(len(tables)==expected,"Check the number of Supply tables")
    labels=["Estimate","Net resources authorised for current purposes",
            "Net resources authorised for capital purposes","Net Cash Requirement"]
    for table in tables:
        titles,units=table.findall("thead/tr")
        department,*rows=table.findall("tbody/tr")
        require([words(n) for n in titles]==labels and [words(n) for n in units]==["(£)"]*3
                and len(department)==1 and department[0].get("colspan")=="4"
                and all(n.tag=="th" and n.get("id") for group in [titles,units,department] for n in group),
                "Check estimate column labels")
        name=department[0].get("id")
        if len(rows[-1])==1:
            note=rows.pop()[0]
            require(note.tag=="td" and note.get("colspan")=="4","Check estimate note")
            note.set("headers",name)
        require(words(rows[-1][0])=="Total","Missing estimate total")
        for row in rows:
            require(len(row)==4 and words(row[0])
                    and all(n.tag=="td" and n.get("id") and "colspan" not in n.attrib for n in row),
                    "Check estimate row")
            label=row[0]
            label.tag="th"
            label.set("scope","row")
            label.set("headers",titles[0].get("id")+" "+name)
            for i,cell in enumerate(row[1:],1):
                cell.set("headers"," ".join((titles[i].get("id"),units[i-1].get("id"),name,label.get("id"))))


def layout(body):
    """Describe label columns and nesting without replacing printed labels."""
    table_count=0
    for n in list(body.iter()):
        css=n.get("class","")
        if (n.tag in {"p","ul"} and "Amend" in css) or (
                n.tag in {"h2","h3","h4","h5","h6"} and
                ("Amend" in css or any("Amend" in c.get("class","") for c in n))):
            n.set("data-amendment","")
        if n.tag=="p":
            match=re.search(r"\bLegS?P([1-7])(?:Container\b|ParaText\b|Text)",css)
            if match:
                n.set("data-level",match[1])
            if "LegRHS" in css:
                n.set("data-columns","continue")
            if len(n) and not (n.text or "").strip():
                first=n[0].get("class","")
                if len(n)>=3 and "LegSN2No" in n[1].get("class",""):
                    n.set("data-columns","two")
                elif len(n)>=2 and ("LegLHS" in first or "LegP1No" in first) and "LegRHS" in n[1].get("class",""):
                    n.set("data-columns","one")
                elif "LegRHS" in first:
                    n.set("data-columns","continue")
        if n.tag=="table":
            table_count+=1
            # Wrappers stay outside the table. Row and column spans are preserved.
            n.set("data-table",str(table_count))
    for parent in list(body.iter()):
        for i,child in enumerate(list(parent)):
            if child.tag!="table":
                continue
            wrapper=ET.Element("div",{"class":"statute-table","tabindex":"0","role":"region",
                                      "aria-label":"Table "+child.get("data-table")+", scroll horizontally if needed"})
            parent[i]=wrapper
            wrapper.append(child)
    return table_count


def transform(doc,files,images,notes,warnings):
    directory,r=files[doc["key"]]
    require(r["sha256"]==doc["page"],"Wrong edition")
    raw=checked(directory,r)
    tree=ET.fromstring(raw)
    body,=tree.findall('.//*[@id="viewLegSnippet"]')
    require(body[0].get("class")=="crest" and not words(body[0]),"Review the crest")
    body.remove(body[0])
    original=words(body)
    xml_tags(body)
    body.attrib={"id":"statute","class":"statute-copy","lang":"cy" if doc["key"].endswith("/welsh") else "en-GB"}
    ids,duplicates=initials(body)
    restore(body,ids,doc["additions"])
    used,count=references(body,doc,ids,images,notes,warnings)
    contents_list=contents(body)
    supply={"ukpga/2025/6/enacted":56,"ukpga/2025/19/enacted":58}.get(doc["key"])
    if supply:
        supply_headers(body,supply)
    tables=layout(body)
    require(words(body)==original,"Text changed")
    require(len(list(body.iter("h1")))==1,"Check Act title")
    identifiers=[n.get("id") for n in body.iter() if n.get("id")]
    require(len(identifiers)==len(set(identifiers)),"Two destinations share an id")
    return dict(text=Markup(ET.tostring(body,encoding="unicode",method="html")),
                outline=contents_list,art=used,duplicates=duplicates,tables=tables,outward=count)
