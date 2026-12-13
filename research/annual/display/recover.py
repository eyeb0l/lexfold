"""Find the place a fragment would address if the printed number had its XML id."""
from __future__ import annotations

import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
import re
from xml.etree import ElementTree as ET

import alignment
from alignment import (
    HERE, SITE, L, X, BLOCK, audit, compact, inputs, documents, page, load_json, require,
)

RESULT=HERE/"recovery.json"
NUMBER=re.compile(r"Leg(?:P1|SN1)No(?:C[0-9A-Za-z]+)?$")


def xml_numbers(root,parents):
    for n in root.iter(L+"P1"):
        if any(audit.name(p) in audit.REGIONS and audit.name(parents[p])=="Primary"
               for p in audit.ancestors(n,parents)):
            yield n


def rendered_span(n,parents):
    """The outermost span for a number, including two special layouts."""
    container=parents[n]
    style=container.get("class","")
    if ("LegSP2Container" in style and len(container)>=2 and container[0] is n
            and "LegSN2No" in container[1].get("class","")):
        return "schedule" if n.get("class") else "unlabelled"
    if style=="LegP1GroupTitleFirst LegAmend2" and len(container)>=2 and container[1] is n:
        return "embedded"
    if any(NUMBER.fullmatch(c) for c in n.get("class","").split()):
        if not any(any(NUMBER.fullmatch(c) for c in x.get("class","").split())
                   for x in audit.ancestors(n,parents) if x.tag==X+"span"):
            return "number"
    return None


def align_numbers(root,body):
    parents={child:p for p in root.iter() for child in p}
    displayed={child:p for p in body.iter() for child in p}
    source=list(xml_numbers(root,parents))
    locations=[]
    counts=Counter()
    for index,node in enumerate(body.iter(X+"span")):
        role=rendered_span(node,displayed)
        if not role:
            continue
        if not audit.words(node):
            require(displayed[node].tag==X+"h4" and "LegP1NoC1Amend" in node.get("class",""),
                    "Check an unnumbered heading")
            counts["empty"]+=1
            continue
        counts[role]+=1
        locations.append((node,index))
    require(len(source)==len(locations),"Different count of numbered provisions")
    result=[]
    for pos,(unit,(node,index)) in enumerate(zip(source,locations,strict=True),1):
        number=compact(audit.words(node)).removeprefix("“").removesuffix(".")
        require(number and number==compact(audit.number(unit)),"Numbers diverge at "+str(pos))
        result.append((unit,node,index,pos))
    return result,dict(counts),parents,displayed


def reconstruct(root,raw,url,hits):
    tree,body,_=page(raw,url)
    pairs,stats,parents,displayed=align_numbers(root,body)
    allids=Counter(e.get("id") for e in tree.iter() if e.get("id"))
    rows=[]
    for unit,node,index,pos in pairs:
        ref=unit.get("id")
        if not ref or ref in allids:
            continue
        trail=list(audit.ancestors(unit,parents))
        block=next((p for p in trail if p.tag==BLOCK),None)
        title=audit.words(parents[unit].find(L+"Title"))
        require(parents[unit].tag==L+"P1group" and title and block is not None
                and block.get("Context")=="main","A missing identifier has different context")
        heading=displayed[node]
        require(len(heading)==2 and heading[0] is node and heading.tag in {X+"h3",X+"h4",X+"h5",X+"h6"}
                and "Amend" in node.get("class","") and not node.get("id"),"Review the proposed number span")
        require(compact(title)==compact(audit.words(heading[1])),"Different heading text")
        origin=audit.location(trail)
        landing=next((p.get("id") for p in trail if allids[p.get("id")]==1),None)
        first=next((audit.words(n) for n in unit.iter(L+"Text") if audit.words(n)),None)
        rows.append(dict(ref=ref,position=pos,span=index,style=node.get("class"),number=audit.number(unit),
                         display=audit.words(node),title=title,landmark=landing,opening=first,
                         address=origin["address"],hits=hits[ref]))
    refs=Counter(r["ref"] for r in rows)
    require(not refs or max(refs.values())==1,"Two repairs for one fragment")
    require({r["ref"]:r["hits"] for r in rows if r["hits"]}==dict(hits),"Unresolved destination")
    return dict(numbers=len(pairs),formats=stats,targets=rows)


def run(align):
    documents_by_key={u.removeprefix(SITE):(rec,raw) for u,_,rec,raw in documents()}
    studies={d["key"]:d for d in align["documents"]}
    reports=[]
    for group,key,_,_,root in inputs():
        if group=="control":
            continue
        source=studies.pop(key)
        observation,raw=documents_by_key.pop(key)
        require(source["page"]==observation["sha256"],"Inconsistent HTML")
        hits=Counter(r["ref"] for r in source["rows"] if r["ids"]==0)
        recovered=reconstruct(root,raw,SITE+key,hits)
        reports.append(dict(key=key,**recovered))
    require(not documents_by_key and not studies,"Missing text")
    all_rows=[r for d in reports for r in d["targets"]]
    summary=dict(texts=len(reports),numbers=sum(d["numbers"] for d in reports),
                 forms=dict(sum((Counter(d["formats"]) for d in reports),Counter())),
                 missing=len(all_rows),targeted=sum(r["hits"]>0 for r in all_rows),
                 links=sum(r["hits"] for r in all_rows),titles=len({r["title"] for r in all_rows}))
    return dict(summary=summary,documents=reports)


def check(record=False):
    result=run(alignment.check())
    if record:
        RESULT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    require(result==load_json(RESULT),"Review the position record")
    return result


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record",action="store_true")
    print(check(cli.parse_args().record)["summary"])
