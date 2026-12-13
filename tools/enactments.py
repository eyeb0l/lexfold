"""Publish the as-enacted reading room from the checked HTML and XML registers."""
from __future__ import annotations

from collections import defaultdict

import annotations
from act_text import BASE, formulae, readouts, require, sources, transform
from library import ROUTES, read
from pointers import AREA, flag_id, reading_key, text_id

SERIES = {
    "ukpga": "UK Public General Act",
    "asp": "Act of the Scottish Parliament",
    "nia": "Act of the Northern Ireland Assembly",
    "asc": "Act of Senedd Cymru",
    "ukla": "UK Local Act",
    "ukcm": "Church Measure",
}
LANGUAGES = {"en":"English","cy":"Cymraeg"}


def example():
    book=readouts()["ukpga/2025/32/enacted"]
    marks=book["rows"][14:17]
    require([(r["index"],r["label"],r["ref"],r["ids"]) for r in marks]==[
        (15,"2","p00166",0),(16,"(8)","p00232",1),(17,"(9)","p00245",1)],
        "Revisit the Dogs Act")
    require(len({r["line"].replace("⟦","").replace("⟧","") for r in marks})==1
            and [s["ref"] for s in book["additions"]]==["p00166"],"Revisit Schedule paragraph 1")
    return [dict(label=r["label"],ref=r["ref"],order=r["index"],linked=r["ids"],
                 destination="Section 2" if i==0 else "Subsection "+r["label"])
            for i,r in enumerate(marks)]


def readings(pages):
    """Join only on edition, occurrence and destination. A label can recur."""
    notes=defaultdict(dict)

    def add(key,i,destination,href,reading):
        require(i not in notes[key] and pages[key]["rows"][i-1]["ref"]==destination,
                "Reconcile the reference study for "+key+" "+str(i))
        notes[key][i]=(href,reading)

    for r in read(AREA/"results.json")["flags"]:
        add(r["key"],r["index"],r["ref"],"pointers.html#"+flag_id(r),"flagged")
    for r in read(AREA/"blocks/results.json")["rows"]:
        add(r["uri"].removeprefix(BASE),r["index"],r["target"],"quotations.html#mark-"+r["code"],r["classification"])
    for r in annotations.entries():
        if not r["out"]:
            add(r["key"],r["index"],r["href"][1:],r["study"],r["kind"])
    require(sum(map(len,notes.values()))==276,"Missing a link between the studies")
    return notes


def record(d,book,notes):
    source=d["key"]
    key=reading_key(source)
    act=book["act"]
    lang=book["language"]
    series=book["series"]
    other=None
    if series=="asc":
        other=("English",key.removesuffix("-cy")) if lang=="cy" else ("Cymraeg",key+"-cy")
    require(d["title"]==book["title"] and BASE+source==book["url"],"Check title or language")
    numbers=d["summary"]["by_id"]
    count=len(d["rows"])
    missing=numbers.get("absent",0)
    repeated=numbers.get("repeated",0)
    first=next((r["index"] for r in d["rows"] if not r["ids"]),None)
    require(sum(t["hits"] for t in d["additions"])==missing,"Wrong number of restorations")
    terms=" ".join((book["title"],act,SERIES[series],LANGUAGES[lang],"Welsh" if lang=="cy" else ""))
    facets=["present" if count else "none"]
    if missing:
        facets.append("restored")
    if repeated:
        facets.append("repeated")
    if notes:
        facets.append("studied")
    return dict(key=key,title=d["title"],series=series,category=SERIES[series],act=act,lang=lang,
                alternate=other,official=book["url"],xml=book["xml"],inventory="pointers.html#"+text_id(book),
                links=count,restored=missing,positions=len(d["additions"]),repeated=repeated,first=first,
                search=terms,studies=len(notes),facets="|".join(facets))


def publish(pub):
    pages=readouts()
    files=sources(pages)
    images=formulae()
    used=set()
    catalogue={d["key"]:d for book in ("results.json","primary/results.json")
               for d in read(AREA/book)["documents"]}
    require(set(catalogue)==set(pages),"Reader and inventory differ")
    notes=readings(pages)
    warnings=annotations.outnotes()
    items=[]
    for source,d in pages.items():
        item=record(d,catalogue[source],notes[source])
        body=transform(d,files,images,notes[source],warnings[source])
        item["warnings"]=list(warnings[source].values())
        item["outward"]=body["outward"]
        if item["outward"]:
            item["facets"]+="|external"
        if item["warnings"]:
            item["facets"]+="|warning"
        used.update(body.pop("art"))
        items.append(item)
        pub.page(item["key"],item["title"],"act",current="report",body_class="read-act",scripts=("statute",),
                 item=item,body=body,description=item["title"]+". Unofficial reading copy as enacted, with links to the original.",
                 index=("As enacted",item["category"],item["search"]))
    require(used=={p for p,_ in images.values()},"Formula images differ")
    require(sum(a["outward"] for a in items)==6040,"Revisit the outward references")
    require([sum(a[k] for a in items) for k in ("links","restored","positions","repeated")]==[19976,2040,515,751],
            "Reader measures have changed")
    options=[
        ("series","Series",list(SERIES.items())),
        ("language","Language",list(LANGUAGES.items())),
        ("links","Links",[("present","Internal links"),("none","No internal links"),("restored","Restored address"),
                                  ("repeated","Repeated address"),("studied","With commentary"),
                                  ("external","Outward links"),("warning","Outward warnings")]),
    ]
    pub.page("acts",ROUTES["acts"],"acts",current="report",items=items,options=options,
             description="Read 68 Acts and Measures of 2025 offline, including both languages of the five Senedd Acts.",
             index=("Reading room","As enacted","Legislation, primary law, internal links and quoted amendments"))
