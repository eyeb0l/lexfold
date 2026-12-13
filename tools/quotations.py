"""Inspect a marked reference without conflating the quotation and its host Act."""
from __future__ import annotations

from collections import Counter
from urllib.parse import urljoin, urlsplit

from library import RESEARCH, ROUTES, read, slug
from pointers import location, reading_key

STUDY=RESEARCH/"annual/blocks"
OUTCOMES={"disputed":"Disputed crossing","across":"Supported crossing","stays":"Stays inside"}
DATES=(("enacted","As enacted"),("2026-12-01","1 December 2026"))
VIEWS=(("whole","Whole Act"),("part","Individual provision"))
NAMES={"empty":"Empty address","plain":"Plain text","linked":"Working link"}
PAIRS={"exact":"With the paragraph","short":"Without the paragraph only","none":"No pair"}
EXAMPLES=("600eaff7","329550f8","23cd2877","606340f5","85ad6847","0575f894")


def place(url):
    return location("-".join(urlsplit(url).path.strip("/").split("/")[3:-1]))


def origins():
    for r in read(STUDY/"results.json")["rows"]:
        label=r["title"]+" · "+place(r["source"])+" · link "+str(r["index"])
        urls={r["pdf"],r["uri"]+"/data.xml"}
        for views in r["views"].values():
            urls.update(v["source"] for v in views.values())
        yield "quotations#mark-"+r["code"],label,sorted(urls)


def examples():
    by_code={r["code"]:r for r in read(STUDY/"results.json")["rows"]}
    gb,ni=(by_code[k] for k in EXAMPLES[:2])
    if gb["line"]!=ni["line"] or gb["target"]!=ni["target"]:
        raise ValueError("Review the opening example")
    line=gb["line"].replace("⟦","").replace("⟧","")
    opening, chosen, rest=line.partition("(5)")
    if chosen!="(5)" or "“relevant evidence”" not in rest:
        raise ValueError("Review the definition")
    contexts=[("Great Britain","Schedule 1","regulation 41",gb),
              ("Northern Ireland","Schedule 2","regulation 42",ni)]
    comparisons=[]
    for day,edition in DATES:
        for view,scope in VIEWS:
            examples=[]
            for country,schedule,regulation,row in contexts:
                hit=row["views"][day][view]
                href=urljoin(hit["source"],hit["href"]) if hit["status"]=="linked" else None
                if (href and hit["href"]!="#p00887") or hit["status"]=="empty":
                    raise ValueError("Check the Schedule 1 link")
                examples.append(dict(country=country,regulation=regulation,schedule=schedule,source=hit["source"],
                                     arrival=href,pdf=row["pdf"]+"#page="+str(row["found_on"][0])))
            comparisons.append(dict(day=day,edition=edition,view=view,scope=scope,rows=examples))
    return dict(opening=opening,mark=chosen,comparisons=comparisons)


def path(numbers):
    return "".join(n if k=="P1" else f"({n})" for k,n in numbers)


def entries():
    data=read(STUDY/"results.json")
    model=read(STUDY/"model/results.json")
    by_code={r["code"]:r for r in data["rows"]}
    if set(by_code)!=set(model["rows"]) or len(by_code)!=140:
        raise ValueError("Check the two quotation registers")
    pairs={}
    for pair in model["pairs"]:
        a,b=pair["agree"],pair["disagree"]
        if a in pairs or b in pairs or by_code[a]["target"]!=by_code[b]["target"]:
            raise ValueError("Check opposing pair")
        kind="exact" if pair["same_paragraph"] else "short"
        pairs[a],pairs[b]=(kind,b),(kind,a)
    for code,r in by_code.items():
        row=model["rows"][code]
        r["place"]=place(r["source"])
        r["reader"]=reading_key(r["act"])
        r["where"]=place(r["target_block"])
        r["from_no"]=path(row["source_path"])
        r["to_no"]=path(row["target_path"])
        r["read_no"]=path(row.get("read_path",[]))
        r["choice"]=OUTCOMES[r["classification"]]
        r["why"]=data["classes"][r["classification"]]
        r["pair"],peer=pairs.get(code,("none",None))
        r["peer"]=by_code[peer] if peer else None
        r["anchor"]="mark-"+code
        r["act_key"]=slug(r["act"])
        r["left"],marked=r["line"].split("⟦")
        label,r["right"]=marked.split("⟧")
        if label!=r["label"] or row["target"]!=r["target"] or row["agreement"]!=(r["classification"]!="disputed"):
            raise ValueError("Reconcile occurrence "+code)
        for views in r["views"].values():
            for v in views.values():
                v["link"]=urljoin(v["source"],v["href"]) if v["status"]=="linked" else None
        reasons=[a["target"]+" "+a["reason"] for a in r["answers"]]
        r["search"]=" ".join([code,r["title"],r["act"],r["place"],r["where"],r["label"],r["source_id"],
                             r["target"],r["choice"],r["line"].replace("⟦","").replace("⟧",""),
                             r["from_no"],r["to_no"],*reasons])
    if Counter(r["pair"] for r in by_code.values())!=dict(exact=62,short=12,none=66):
        raise ValueError("Check the 37 pairs")
    remainder=sorted((r for k,r in by_code.items() if k not in EXAMPLES),
                     key=lambda r:(list(OUTCOMES).index(r["classification"]),r["title"],r["index"]))
    return [by_code[k] for k in EXAMPLES]+remainder


def publish(pub,chapters):
    rows=entries()
    acts=sorted({(r["act_key"],r["title"]) for r in rows},key=lambda p:p[1])
    scope=[("result","Reading",list(OUTCOMES.items())),("act","Act",acts),("pair","Indistinguishable pair",list(PAIRS.items()))]
    for r in rows:
        pub.include("Quoted amendments","quotations.html#"+r["anchor"],
                    f'{r["title"]} · {r["place"]} · {r["label"]} · link {r["index"]}',
                    r["search"],r["choice"])
    pub.page("quotations",ROUTES["quotations"],"quotations",current="report",chapters=chapters,scope=scope,rows=rows,
             dates=DATES,views=VIEWS,status=NAMES,
             description="Check 140 references within amendments against the printed Acts, their electronic destinations and two readings.",
             index=("Evidence","Quoted amendments","Universal credit. Read each printed reference and follow the cross-references."))
