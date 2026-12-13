"""Bring the two readings together only after their independent records have been fixed."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import re
import sys

from survey import HERE, SITE, audit, require, collect, inputs
import printed
import views

DEST=HERE/"results.json"
REASONS={
    "stays":"The link and both readings stay in this quotation.",
    "across":"Both readings support moving to a different quotation.",
    "disputed":"The link leaves the quotation. Both readings stay inside.",
}


def check_clicks(comparison):
    receipts=audit.load_json(HERE/"clicks.json")
    require([b["engine"] for b in receipts["result"]]==["chrome","firefox","webkit"],"Review browser tests")
    expected=Counter(day+" "+scope for row in comparison["rows"]+comparison["illustration"] for day,views in row["editions"].items()
                     for scope,view in views.items() if view["status"]=="linked")
    for engine in receipts["result"]:
        require(engine["summary"]==dict(expected) and engine["successful"]==sum(expected.values())
                and engine["external"]==0,"Check browser tally")
    return sum(b["successful"] for b in receipts["result"])


def judge(moves, readings):
    if readings==("inside","inside"):
        return "disputed" if moves else "stays"
    if readings==("outside","outside") and moves:
        return "across"
    raise ValueError("Review an open or changed reading")


def marked_text(text, link):
    """Mark this occurrence in its complete XML Text, preserving printed spacing."""
    def emit(node):
        if node is link:
            yield "⟦"+audit.words(node)+"⟧"
            return
        yield node.text or ""
        for child in node:
            yield from emit(child)
            yield child.tail or ""
    marked=" ".join("".join(emit(text)).split())
    require(marked.count("⟦")==marked.count("⟧")==1 and
            marked.replace("⟦","").replace("⟧","")==audit.words(text),"Lost words in the marked passage")
    return marked


def assemble(pdf=False):
    page_index=printed.verify(pdf)
    rows,cases,first,second=printed.read()
    observed=views.verify()
    recordings=check_clicks(observed)
    comparable={(r["key"],r["index"]):r for r in observed["rows"]}
    supplementary={(r["key"],r["index"]):r for r in observed["illustration"]}
    original=audit.load_json(HERE.parent/"results.json")
    names={r["key"]:r["title"] for r in original["documents"]}
    old={(r["key"],r["index"]) for r in original["flags"]}
    require(not old.intersection(comparable),"Recheck old and new overlaps")
    require(len(old)==54 and len(comparable)==63,"Changed sample")
    documents={}
    for key,_,_,root in audit.collection():
        if any(key==d["key"] for d,_ in cases.values()):
            by_id={e.get("id"):e for e in root.iter() if e.get("id")}
            parents={c:p for p in root.iter() for c in p}
            links=[link for link in root.iter(audit.LINK)
                   if any(audit.name(n) in audit.REGIONS and audit.name(parents[n])=="Primary"
                          for n in audit.ancestors(link,parents))]
            lines={n:i for i,n in enumerate(root.iter(audit.LEG+"Text"),1)}
            documents[key]=(by_id,parents,links,lines)
    output=[]
    texts=set()
    for row in rows:
        code=row["code"]
        doc,r=cases[code]
        key=doc["key"]
        ref=r["target"]["id"]
        index=r["index"]
        recorded=r["block"]!=r["target"]["block"]
        pair=(first[code]["reading"],second[code]["reading"])
        verdict=judge(recorded,pair)
        location=(key,index)
        require(recorded==(location in comparable),"Link outside register")
        selected=comparable.get(location,supplementary.get(location))
        by_id,parents,links,lines=documents[key]
        link=links[index-1]
        require(link.get("Ref")==ref and audit.words(link)==r["label"],"Changed reference")
        text=next(p for p in audit.ancestors(link,parents) if p in lines)
        if verdict=="disputed":
            texts.add((key,lines[text]))
        target=doc["blocks"][str(r["target"]["block"])]
        dest=audit.words(by_id[ref])
        require(sha256(dest.encode()).hexdigest()==r["target"]["sha256"],"Destination words differ")
        require(r["label"] in row["paragraph"] and r["source"]["id"],"Missing label")
        if recorded:
            require(selected["ref"]==ref and selected["same_words"]==r["alternatives"][0]["equal"],"Different link")
            require(r["literal"] and r["literal"]["agrees"],"Changed printed label")
        output.append(dict(code=code,act=row["act"],title=names[key],index=index,
            uri=SITE+key,source_id=r["source"]["id"],source=doc["blocks"][str(r["block"])]["address"],
            paragraph=row["paragraph"],position=row["numbers_inside"],label=r["label"],line=marked_text(text,link),
            pdf=row["pdf"],found_on=page_index[code],answers=[first[code],second[code]],
            target=ref,target_block=target["address"],target_path=r["target"]["path"],
            local_id=r["alternatives"][0]["id"] if recorded else ref,
            classification=verdict,unit=lines[text],same_words=selected["same_words"] if recorded else None,
            views=selected["editions"] if selected else {}))
    output.sort(key=lambda r:(r["act"],r["index"]))
    counts=Counter(r["classification"] for r in output)
    require(counts==Counter(stays=77,across=4,disputed=59),"Reconcile manual readings")
    require(sum(r["same_words"] is True for r in output if r["classification"]=="disputed")==37,
            "Compare the text of the second candidate")
    id_counts=Counter(r["classification"] for r in output if r["local_id"] is None)
    require(id_counts==dict(disputed=54,across=3) and
            not any(r["local_id"] for r in output if r["same_words"]),"Review local identifiers")
    return dict(scope="Links in the two selected groups, 2025 as enacted. Boundary judgements are AI readings.",
                readings=printed.DIGESTS,classes=REASONS,counts=dict(counts),
                missing_local_id=dict(id_counts),
                distinct_texts_in_dispute=len(texts),earlier_overlap=0,browser_clicks=recordings,
                appearances=observed["counts"],rows=output)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record",action="store_true")
    cli.add_argument("--pdf",action="store_true")
    args=cli.parse_args()
    summary=assemble(args.pdf)
    if args.record:
        DEST.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    require(audit.load_json(DEST)==summary,"Saved register has changed")
    print(summary["counts"],"separate XML Text elements in dispute",summary["distinct_texts_in_dispute"])
    print(summary["appearances"],summary["browser_clicks"],"offline clicks in three browsers")


if __name__=="__main__":
    main()
