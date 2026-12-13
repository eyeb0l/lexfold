"""Context for a second, separately counted set of reference readings."""
from __future__ import annotations

from collections import Counter, defaultdict
import csv
from functools import cache
from urllib.parse import urljoin, urlsplit

from act_text import BASE, address, readouts, require
from library import RESEARCH, ROUTES, read
from pointers import reading_key, short_key

AREA = RESEARCH/"annual"
OUTWARD = AREA/"display/outward"
LIMITS = AREA/"blocks/limits"
GROUPS = {
    "outward":"Outward links",
    "range":"Internal ranges",
    "scope":"Amending instructions",
    "primary":"Subsections in other quotations",
    "wider":"Wider comparison",
    "ordinary":"Links out of quotations",
    "context":"Additional examples",
}
OUTCOMES = {
    "http":"Page unavailable",
    "prose":"Title in the address",
    "fragment":"Marker absent",
    "context":"Different provision",
    "local":"Read in this quotation",
    "other":"Another passage",
    "receiving":"Earlier law",
    "wrapper":"Whole insertion",
    "recorded":"Link supported",
}


def cite(link):
    path,fragment=urlsplit(link).path,urlsplit(link).fragment
    if path.endswith(".pdf"):
        return "PDF · page "+fragment.removeprefix("page=")
    return link.removeprefix(BASE)


def validate(row,pages):
    key=row["key"]
    order=row["index"]
    source=pages[key]
    out=row["group"]=="outward"
    title=source["title"]
    number=("Outward " if out else "Link ")+str(order)
    heading=title+" · "+row["place"]+" · "+number
    if not out:
        ref=source["rows"][order-1]
        require((ref["index"],ref["label"],ref["source_page"],"#"+ref["ref"])==
                (order,row["label"],row["provision"],row["href"]),heading)
        left,marked=ref["line"].split("⟦")
        label,right=marked.split("⟧")
        require(label==row["label"],"Recheck the marked wording for "+heading)
        row.update(left=left,right=right)
    anchor=("out-" if out else "ref-")+str(order)
    result=row["kind"]
    row.update(title=title,number=number,heading=heading,act=short_key(key),out=out,anchor=anchor,
               reader=reading_key(key)+".html#"+anchor,study="annotations.html#"+row["code"],
               description=OUTCOMES[result],group_title=GROUPS[row["group"]],
               original=urljoin(BASE+key,row["href"]).replace(" ","%20"),
               papers=[(url,cite(url)) for url in row["evidence"]])
    row["search"]=" ".join([heading,key,row["description"],row["group_title"],row["label"],row["reason"],
                            row["href"],row["code"],row.get("left",""),row.get("right",""),row.get("suggested") or ""])
    return row


def second_readings():
    with (LIMITS/"readings.tsv").open(newline="") as source:
        lines=list(csv.DictReader(source,delimiter="\t"))
    readings=read(LIMITS/"comparisons.json")["rows"]
    by_number={(line["act"],int(i)):line for line in lines for i in line["indices"].split(",")}
    require(len(lines)==49 and len(readings)==len(by_number)==69,"Check the second reading table")
    for row in readings:
        act,index=row["act"],row["index"]
        key=act+"/enacted"
        instruction=by_number.pop((act,index))
        require(instruction["reading"]==row["reading"] and instruction["pinpoint"]==row["pinpoint"]
                and row["pages"]==list(map(int,instruction["pages"].split(","))),
                "Check the reading at "+key+" "+str(index))
        position=row["read_address"]
        alt=position.get("prior_text")
        if position.get("id"):
            alt=BASE+key+"#"+position["id"]
        links=row["links"]
        result=links["2026-12-01"]
        pdf=row["pdf"].split("#")[0]
        sources=[pdf+"#page="+str(p) for p in row["pages"]]
        sources.extend([links["enacted"]["source"],result["source"]])
        yield dict(code="quote-"+short_key(act)+"-"+str(index),key=key,index=index,
                   href="#"+row["ref"],label=row["label"],provision=row["source"],source=BASE+key,
                   group=row["group"],kind=row["reading"],reason=instruction["reason"],place=row["pinpoint"],
                   suggested=alt,evidence=sources,later=result["status"])


@cache
def entries():
    pages=readouts()
    rows=[]
    for name,group in [("notes","outward"),("local","range")]:
        for row in read(OUTWARD/(name+".json")):
            row.update(group=group,place=address(row["provision"]))
            rows.append(validate(row,pages))
    for row in read(AREA/"company/ranges/local.json"):
        row.update(group="scope",place=address(row["provision"]))
        rows.append(validate(row,pages))
    rows.extend(validate(row,pages) for row in second_readings())
    require(Counter(r["group"] for r in rows)==dict(outward=30,range=4,scope=9,primary=11,wider=13,ordinary=25,context=20),
            "Follow-up classifications differ")
    require(len({r["reader"] for r in rows})==len({r["code"] for r in rows})==112,
            "The studies repeat an occurrence")
    return rows


def outnotes():
    outward=defaultdict(dict)
    for row in entries():
        if row["out"]:
            outward[row["key"]][row["index"]]=row
    return outward


def origins():
    for row in entries():
        # A malformed published href is material under examination, never a citation.
        sources=[row["source"],*row["evidence"]]
        if row["suggested"]:
            sources.append(row["suggested"])
        yield "annotations#"+row["code"],row["heading"],sources


def publish(pub):
    rows=entries()
    acts=sorted({(r["act"],r["title"]) for r in rows},key=lambda p:p[1])
    scope=list(GROUPS.items())
    scope.insert(1,("local","All ranges and instructions"))
    scope.insert(4,("quotes","All quotation readings"))
    options=[("group","Study",scope),("result","Reading",list(OUTCOMES.items())),("act","Act or Measure",acts)]
    for r in rows:
        pub.include("Reading note",r["study"],r["heading"],r["search"],r["description"])
    # Introduce a variety of examples before the repeated warnings on the same page.
    samples=["out-ukpga-12-19","out-ukpga-34-172","range-ukpga-18-1125","quote-asp-13-461","out-ukpga-8-53"]
    chosen={r["code"]:r for r in rows}
    order=[chosen[c] for c in samples]+sorted((r for r in rows if r["code"] not in samples),
          key=lambda r:(list(GROUPS).index(r["group"]),r["title"],r["index"]))
    pub.page("annotations",ROUTES["annotations"],"annotations",current="report",rows=order,options=options,
             description="See which references led to a different provision, which failed to open and which stood up to comparison.",
             index=("Evidence","Reading notes","Following links to another Act, the ends of a range and quoted amendments."))
