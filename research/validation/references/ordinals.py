"""Where would reading a Roman subparagraph as a list position send a researcher?"""
from __future__ import annotations

from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

DATA = Path(__file__).resolve().parents[3]/"data"
# Bind every source, including instruments that disappear from the list ledger.
FRAME_DIGEST = "f46d5657426dac2d651aa576bfb88fd9849e3ce33b3fd1895ffc97e9ff46540f"
SITE = "http://www.legislation.gov.uk/"
NS = "{http://www.legislation.gov.uk/namespaces/legislation}"
INDIRECT = {NS+"BlockAmendment", NS+"BlockExtract"}
BODY = {NS+"Body", NS+"Schedules"}
ORDERED = NS+"OrderedList"
ITEM = NS+"ListItem"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def roman(n):
    if type(n) is not int or not 0 < n < 4000:
        raise ValueError("Out of range")
    parts = []
    for base, digits in [(1000, "m"), (900, "cm"), (500, "d"), (400,"cd"), (100,"c"), (90,"xc"),
                         (50,"l"), (40,"xl"), (10,"x"), (9,"ix"), (5,"v"), (4,"iv"), (1,"i")]:
        digit, n = divmod(n, base)
        parts.append(digit*digits)
    return "".join(parts)


NUMERALS = {roman(n):n for n in range(1,4000)}
require(len(NUMERALS)==3999,"Duplicate Roman label")


def locate(root, name):
    count=0
    def descend(node, in_body=False, quoted=False, address="", anchor=""):
        nonlocal count
        quoted = quoted or node.tag in INDIRECT
        in_body = in_body or node.tag in BODY
        if in_body and not quoted:
            anchor=node.get("id") or anchor
            identifier=node.get("IdURI","")
            if "/id/"+name+"/" in identifier:
                address=identifier.partition("/id/")[-1]
        if in_body and node.tag==ORDERED and node.get("Type")=="roman":
            count+=1
            yield one_list(node,name,count,quoted,address,anchor)
        for child in node:
            descend_needed = child.tag.startswith(NS) or in_body
            if descend_needed:
                yield from descend(child,in_body,quoted,address,anchor)
    for component in root:
        if component.tag in (NS+"Primary", NS+"Secondary", NS+"EARetained"):
            yield from descend(component)


def one_list(node, name, index, quoted, address, anchor):
    items=[n for n in node if n.tag==ITEM]
    raw=[item.get("NumberOverride") for item in items]
    entries=[]
    start=int(node.get("Start", "1"))
    for i,item in enumerate(items,1):
        label=raw[i-1]
        if label is None:
            continue
        target=NUMERALS.get(label)
        status = "not_numeral" if target is None else "same" if target==i else "absent" if target>len(items) else "different"
        entries.append(dict(position=i,label=label,from_one=roman(i),from_start=roman(i+start-1),
                            proposed=target,there=raw[target-1] if target and target<=len(raw) else None,status=status))
    return dict(instrument=name,index=index,quoted=quoted,owner=address,anchor=anchor,start=start,
                attributes=node.attrib, size=len(items),labels=entries)


def summary(rows):
    labels=[v for row in rows for v in row["labels"]]
    compared=[row for row in rows if row["labels"]]
    misses=[row for row in rows if any(v["label"]!=v["from_one"] for v in row["labels"])]
    different=[row for row in rows if any(v["status"]=="different" for v in row["labels"])]
    return dict(
        lists=len(rows),instruments=len({r["instrument"] for r in rows}),
        starts=dict(sorted(Counter(str(r["start"]) for r in rows).items())),
        children=sum(r["size"] for r in rows),labels=len(labels),
        labelled_lists=len(compared),labelled_instruments=len({r["instrument"] for r in compared}),
        matches=sum(x["label"]==x["from_one"] for x in labels),
        mismatches=sum(x["label"]!=x["from_one"] for x in labels),
        mismatches_from_start=sum(x["label"]!=x["from_start"] for x in labels),
        affected_lists=len(misses),affected_instruments=len({r["instrument"] for r in misses}),
        wrong_lists=len(different),wrong_instruments=len({r["instrument"] for r in different}),
        destinations=dict(sorted(Counter(e["status"] for e in labels).items())),
    )


def check_frame(series):
    require(len({r["id"] for r in series})==len(series)==61,"Fixed collection")
    pairs = "".join(sorted(f"{r['id']} {r['sha256']}\n" for r in series))
    require(sha256(pairs.encode("ascii")).hexdigest()==FRAME_DIGEST,"Changed instrument inventory")


def instrument(row, raw):
    code=row["id"]
    require(sha256(raw).hexdigest()==row["sha256"],"Changed capture "+code)
    root=ET.fromstring(raw)
    dated=code+"/2025-01-01"
    require(root.tag==NS+"Legislation" and root.get("IdURI")==SITE+"id/"+code
            and root.get("DocumentURI")==SITE+dated
            and row["source"]=="https://www.legislation.gov.uk/"+dated+"/data.xml",
            "Wrong instrument or version "+code)
    require(root.find(NS+"Primary") is not None or root.find(NS+"Secondary") is not None, "Review format")
    return root


def scan():
    all_lists=[]
    series=json.loads((DATA/"analysis.json").read_text())["summary"]
    check_frame(series)
    for r in series:
        code=r["id"]
        raw=gzip.decompress((DATA/"raw"/(code.replace("/","-")+".xml.gz")).read_bytes())
        root=instrument(r,raw)
        all_lists.extend(locate(root,code))
    return dict(main=summary([x for x in all_lists if not x["quoted"]]),
                quotes=summary([x for x in all_lists if x["quoted"]]),
                including_quotes=summary(all_lists),lists=all_lists)


if __name__=="__main__":
    result=scan()
    for key in ("main","quotes","including_quotes"):
        print(key,result[key])
    print(Counter(a for r in result["lists"] for a in r["attributes"]))
    print(Counter(item["label"] for r in result["lists"] for item in r["labels"]
                  if item["status"]=="not_numeral").most_common(25))
    seen=set()
    for r in result["lists"]:
        if r["quoted"] or r["instrument"] in seen:
            continue
        for item in r["labels"]:
            if item["status"]=="different":
                print(r["instrument"],r["index"],r["owner"],r["anchor"],item)
                seen.add(r["instrument"])
                break
