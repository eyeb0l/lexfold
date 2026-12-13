"""Join the dated address census, the observed XML routes and the reading notes."""
from __future__ import annotations

import csv
from functools import cache
from urllib.parse import urlsplit

from act_text import require
from library import RESEARCH, ROUTES, read

HOME = RESEARCH / "verification"
AREA = HOME / "retrieval"
TITLES = {
    "ukpga/1971/77": "Immigration Act 1971",
    "ukpga/1988/50": "Housing Act 1988",
    "ukpga/1988/52": "Road Traffic Act 1988",
    "ukpga/1990/43": "Environmental Protection Act 1990",
    "ukpga/2006/46": "Companies Act 2006",
    "ukpga/2007/3": "Income Tax Act 2007",
    "ukpga/2020/17": "Sentencing Act 2020",
    "uksi/1998/3132": "Civil Procedure Rules 1998",
    "uksi/2013/376": "Universal Credit Regulations 2013",
}
NEXT = {
    "one": "Back to itself", "two": "Two-link loop", "six": "Six-link loop",
    "no link": "Sequence ends", "outside": "Leaves the text",
}
PLACES = {
    "schedule-2-paragraph-aa": ("Ground 7B (aa)", "Ground 14 (aa)"),
    "regulation-110-a": ("Step 1(a)", "Step 3(a)"),
    "regulation-110-b": ("Step 1(b)", "Step 3(b)"),
    "rule-2.1-5-2": ("Row 5", "Row 6", "Row 7"),
}
RELATED = {
    "section-25-2A-b": ("twin", "The Gibraltar example"),
    "rule-73.3-8": ("service", "Serving the creditor abroad"),
    "section-207-4": ("narrow", "The sentencing example"),
}


def place(item):
    first, *rest = item["numbers"]
    return first + "".join("("+n+")" for n in rest)


def short(address):
    return "/".join(urlsplit(address).path.strip("/").split("/")[3:]).removesuffix("/2025-01-01/data.xml").removesuffix("/2025-01-01")


def motion(group, further):
    walk = group["navigation"]
    route = walk["path"]
    stop = walk["stop"]
    if stop == "limit":
        require(further["chain"][:-1]==route and further["back_to_start"], "Check the longer walk")
        route = further["chain"] + [further["next"]]
        stop = "six"
    elif stop == "cycle":
        stop = {1:"one",2:"two"}[walk["period"]]
        route = route + [walk["next"]]
    return stop, [short(r) for r in route]


def passages(group, case, key):
    items = case["occurrences"]
    narrow = group["routes"]["DocumentURI"]
    require(narrow["received"]==1 and narrow["context_matches"]==[[1]], "Revisit narrow reply at "+key)
    require([(p["DocumentURI"],p["number"],p["id"]) for p in items] ==
            [(group["address"],p["number"],p["id"]) for p in group["original"]], "Revisit labels at "+key)
    labels = PLACES.get(key, [place(p) for p in items])
    require(len(labels)==len(items), "Number of labels at "+key)
    passages = []
    for label, p in zip(labels,group["original"],strict=True):
        lines = []
        mark = ""
        for block in p["lines"]:
            if "mark" in block:
                require(not mark, "Two marks without a line of text at "+key)
                mark="("+block["mark"]+")"
            else:
                lines.append((block["depth"], mark, block["words"]))
                mark=""
        require(lines and not mark, "Incomplete line at "+key)
        passages.append({"lines":lines,"label":label,"text":" ".join(t for _,_,t in lines)})
    return passages


def links(group):
    seen = set()
    labels = {"DocumentURI":"Narrow request", "parent":"Enclosing text", "p1":"Whole provision",
              "neighbour":"Comparison", "context-1":"First context", "context-2":"Second context"}
    for role, observed in group["routes"].items():
        address = observed["url"]
        if address in seen or observed["status"]!=200:
            continue
        yield (labels[role], short(address), address)
        seen.add(address)


@cache
def entries():
    study = read(AREA/"results.json")
    census = read(HOME/"repeated/results.json")
    cases = {c["occurrences"][0]["DocumentURI"]:c for c in census["cases"]}
    groups = {g["original"][0]["id"]:g for g in study["inner"]+study["outer"]}
    rows = []
    with (AREA/"readings.tsv").open(newline="",encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            key = r["id"]
            group = groups.pop(key)
            case = cases.pop(group["address"])
            title = TITLES[case["instrument"]]
            code = key.lower().replace(".","-")
            name = title + " · " + r["place"]
            outcome, steps = motion(group, study["follow_up"])
            examples = passages(group,case,key)
            failed = [short(v["url"]) for v in group["routes"].values() if v["status"]==404]
            r.update(code=code, title=title, act=case["instrument"].replace("/","-"),
                     headline=r["topic"]+" · "+name, items_shown=examples, address=short(group["address"]),
                     group="inner" if "parent" in group["routes"] else "outer",
                     label="same" if case["same_number"] else "different",
                     ambiguous=group["routes"]["DocumentURI"]["outcome"]=="ambiguous",
                     motion=outcome, walk=steps, direction=NEXT[outcome], links=list(links(group)),
                     failed=failed, related=RELATED.get(key))
            r["search"]=" ".join([r["headline"],key,group["address"],r["note"],*failed,
                                  *(i["label"]+" "+i["text"] for i in examples)])
            rows.append(r)
    require(not cases and not groups and len({r["code"] for r in rows})==23
            and sum(len(r["items_shown"]) for r in rows)==48, "Check all shared addresses")
    return rows


def origins():
    for r in entries():
        yield "shared#"+r["code"],r["headline"],[url for _,_,url in r["links"]]


def publish(pub):
    rows = entries()
    choices = sorted([(k.replace("/","-"),v) for k,v in TITLES.items()],key=lambda p:p[1])
    options=[("act","Legislation",choices),
             ("label","Printed marks",[("same","Same mark"),("different","Different marks")]),
             ("group","Context",[("inner","One containing provision"),("outer","Other arrangements")]),
             ("motion","Next link",[(k.replace(" ","-"),v) for k,v in NEXT.items()])]
    for r in rows:
        pub.include("Shared address","shared.html#"+r["code"],r["headline"],r["search"],r["note"])
    pub.page("shared",ROUTES["shared"],"shared",current="report",rows=rows,options=options,
             description="Compare the numbered entries behind 23 repeated XML addresses on 1 January 2025.",
             index=("Evidence","Shared addresses","What the narrower requests returned and where their next links led."))
