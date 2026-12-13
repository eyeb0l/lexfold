"""Compare the two readings, preserving the decisions made before comparison."""
from __future__ import annotations
from collections import Counter
import csv
import re

from screen import HERE, require

# Correct paragraph references and attributions without altering either vote.
NOTES = {
  "2024-19":("Discussion of the history of malicious falsehood",
             "Lord Hamblen and Lord Burrows, dissenting, quote Bowen LJ on evidence of loss and adherence to earlier rules."),
  "2024-20":("207","Lord Sales, dissenting, describes how the Court of Appeal approached a High Court finding in the same case."),
  "2025-22":("26, quoting 41","Lady Simler quotes paragraph 41 of Etridge (No 2) on O’Brien’s innovation in constructive notice."),
  "2026-5":("64–69, 136, 142–143, 150(i) and (iii), 152, 163–165, 205",
            "Lord Reed rejects Croke’s exclusion of young children from lost-years damages. Lord Stephens agrees. Lord Briggs joins both sets of reasons. Lord Burrows reaches the same result and hopes a future court will reconsider Pickett. Lady Rose dissents."),
  "2026-25":("32, quoting 64, then 67, 75–76, 179–181, 225–226, 358",
             "The question is whether legislation or a court may depart from rules of international law. The reasons include a quotation from the court below and two dissents."),
}
DIFFERENCES = {"2024-40":"same","2026-37":"agreement"}


def second():
    with (HERE/"second/decisions.tsv").open(newline="") as file:
        items={}
        for row in csv.DictReader(file,delimiter="\t",strict=True):
            name=row["citation"]
            require(name not in items and name.startswith("["+row["year"]+"] UKSC "),"Check second reading")
            items[name]=row
    return items


def compare(rows,readings):
    require(set(readings)=={r["citation"] for r in rows if r["matches"]},"Unpaired second reading")
    comparisons={}
    for r in rows:
        if not r["matches"]:
            continue
        key=r["key"]
        other=readings[r["citation"]]
        require(other["reviewed_context"] in {"yes","no","uncertain"} and other["reason"],"Unclear context")
        require(other["narrow_direct"] in {"yes","no"} and other["wide_direct"] in {"yes","no"},
                "Unknown direct classification")
        narrow=other["narrow_direct"]=="yes"
        wide=other["wide_direct"]=="yes"
        require(not narrow or (wide and r["narrow"]),"Invalid narrow vote")
        require(not wide or other["reviewed_context"]=="yes","Direct vote missing from context")
        if (narrow,wide)!=(r["direct"],r["group"]=="decision"):
            comparisons[key]=r["group"]
        pins=other["match_pins"].split(",")
        require(len(pins)==len(r["matches"]),"Missing pinpoints")
        hits=[]
        for i,(m,pin) in enumerate(zip(r["matches"],pins,strict=True),1):
            family,_,ref=pin.partition("@")
            require(family==m["family"] and re.fullmatch(r"h?[1-9]\d*(?:\([A-Za-z0-9]+\))?",ref),
                    "Unmatched pinpoint")
            hits.append(dict(**m,pin=ref,selected=i in r["evidence"]))
        r["matches"]=hits
        r["second"]=dict(narrow=narrow,wide=wide,context=other["reviewed_context"],reason=other["reason"])
        if key in NOTES:
            r["pinpoints"],r["reading"]=NOTES[key]
    require(comparisons==DIFFERENCES,"Reconcile differences before publication")
    return rows


def comparisons(rows):
    screened=[r for r in rows if r["matches"]]
    differences=[r["key"] for r in screened if r["group"] in {"same","agreement"}]
    context=Counter(r["second"]["context"] for r in screened)
    return dict(differences=differences,narrow=sum(r["second"]["narrow"] for r in screened),
                wide=sum(r["second"]["wide"] for r in screened),
                context={k:context[k] for k in ("yes","uncertain","no")})


def outside(rows):
    """Later, targeted review of the full set of non-matching judgments."""
    rest={d["citation"]:d for d in rows if not d["matches"]}
    with (HERE/"absence/review.tsv").open(newline="") as fp:
        for row in csv.DictReader(fp,delimiter="\t",strict=True):
            name=row.pop("citation")
            require(name in rest,"No unmatched judgment for "+name)
            data=rest.pop(name)
            require(row.pop("court_html") in data["html"],"Different court page")
            doc,sep,page=row.pop("court_pdf").partition("#page=")
            require(doc==data["pdf"] and sep and page.isdecimal() and int(page)>0,
                    "Different court PDF or invalid page")
            require(row["reading"] in {"yes","none_found","uncertain"} and all(row.values()),
                    "Missing follow-up finding")
            data["followup"]=dict(**row,page=int(page))
    require(not rest,"Some no-match judgments were not checked")
    return rows
