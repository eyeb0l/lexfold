"""Compare HTML at the marked text, independently of its destination."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit

import survey
from survey import HERE, SITE, audit, require, inputs
import editions2025
from editions2025 import DATES
import whole
from pages import PrintedLinks
from rendered import provision

SEALS={
    "editions/manifest.json":"744e18fa3bc8d5b70575a83a2576680e2f42400d862abb8176d1fa4128258093",
    "whole/manifest.json":"fd60f4e34a1f0ba7c9c6a9dda2de6e11681a81bea2b7e18dfa99034f6126926e",
    "presentation.md":"364cefadc2eec1d3dd227bc6868c3c6cdb084c34cd01e6f73873dd35f1bcfb5a",
    "readings/passages.jsonl":"7751cb12d4c7b2058320fd2840aa5685f5050f47746aa1b86026f2d1b9d1c7ad",
}


def inventory():
    for filename,sha in SEALS.items():
        require(sha256((HERE/filename).read_bytes()).hexdigest()==sha,"Check "+filename)
    extra=editions2025.documents()
    resources={url: pair for url,pair in editions2025.existing() if url in extra}
    recorded=whole.requests()
    for folder,expected in ((editions2025.CAPTURES,editions2025.requested()),(whole.FOLDER,recorded)):
        log=audit.load_json(folder/"manifest.json")
        require(expected.keys()==log.keys(), "Unpaired entries at "+folder.name)
        require({name+".gz" for name in expected}=={p.name for p in folder.glob("*.gz")},"Unpaired captures")
        for name,url in expected.items():
            row=log[name]
            require(url==row["url"] and url not in resources, "Unexpected URL")
            resources[url]=folder,row
    require(resources.keys()==extra | set(recorded.values()),"Edition coverage")
    return resources


def body(raw):
    text=raw.decode("utf-8")
    start,end='<div id="viewLegContents"','<div class="contentFooter'
    require(text.count(start)==text.count(end)==1 and text.index(start)<text.index(end),
            "Check boundaries of the Act on screen")
    return text[text.index(start):text.index(end)]


def captures(resources):
    for url,(folder,r) in sorted(resources.items()):
        filename=r["file"]
        require(Path(filename).name==filename and filename.endswith(".gz"),"Invalid capture path")
        raw=audit.read_bytes(folder,r,url,filename)
        if url.endswith(".pdf"):
            require(raw.startswith(b"%PDF-"),"Expected printed Act")
            continue
        body(raw)
        yield url,raw


def view(page, row, day):
    # The inherited matcher seeks a unique left context, label and right
    # context within the source provision before inspecting any href.
    hit=page.compare(row,day)
    if hit["status"]=="same":
        require(hit["href"]=="#"+row["ref"],"Recheck a non-fragment destination")
        # Multiple references may use the same destination. Identify the
        # ordinal so the browser check can select each occurrence separately.
        slot=page.locate(row)
        all_to=[pos for pos,a in page.anchors.items() if a["href"]==hit["href"]]
        hit["occurrence"]=all_to.index(slot)
        hit["status"]="linked"
    return hit


def compare():
    data=survey.check()
    documents=inventory()
    pages={url:PrintedLinks(raw,url) for url,raw in captures(documents)}
    readings=[]
    illustration=[]
    for doc,(_,key,_,_,root) in zip(data["documents"],inputs(),strict=True):
        require(doc["key"]==key,"Changed order")
        selected=[c for c in doc["crossing"] if len(c["alternatives"])==1]
        if doc["group"]=="control" or not selected:
            continue
        observations=audit.observations(root)
        # One within-quotation counterpart for the worked example.
        # Keep it separate from all counts for the 63 crossings.
        extra=[c for c in doc["controls"] if key=="ukpga/2025/22/enacted" and c["index"]==28]
        for case in selected+extra:
            pos=case["index"]
            obs=dict(observations[pos-1],key=key)
            require(obs["index"]==pos and obs["label"]==case["label"]
                    and obs["ref"]==case["target"]["id"] and obs["source"]==case["source"],"Mismatched occurrence")
            section=provision(obs)
            item=dict(key=key,index=pos,ref=obs["ref"],label=obs["label"],left=obs["left"],right=obs["right"],
                      origin=obs["source"],destination=obs["target"]["address"],
                      same_words=case["alternatives"][0]["equal"] if case in selected else None,
                      path=case["target"]["path"],editions={})
            for day in DATES:
                part=pages[section+"/"+day]
                act=pages[SITE+key.removesuffix("/enacted")+"/"+day]
                item["editions"][day]=dict(whole=view(act,obs,day),part=view(part,obs,day))
            (illustration if case in extra else readings).append(item)
    counts={day:dict(Counter(" / ".join(r["editions"][day][v]["status"] for v in ("part","whole"))
                             for r in readings)) for day in DATES}
    require(len(readings)==63 and sum(r["same_words"] for r in readings)==37,"Sample changed")
    require(len(illustration)==1 and illustration[0]["ref"]=="p00887" and
            all(v["status"]=="linked" for d in illustration[0]["editions"].values() for v in d.values()),
            "Check the Great Britain counterpart")
    return dict(rows=readings,illustration=illustration,counts=counts,
                source_hashes={url:row["sha256"] for url,(_,row) in sorted(documents.items())})


def verify(record=False):
    out=HERE/"views.json"
    study=compare()
    if record:
        out.write_text(json.dumps(study,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    require(audit.load_json(out)==study,"Saved HTML readings differ")
    return study


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record",action="store_true")
    cli.add_argument("--extract",type=Path,help="An empty temporary directory for offline interaction tests")
    args=cli.parse_args()
    if args.extract:
        require(args.extract.is_dir() and not list(args.extract.iterdir()),"Choose an empty directory")
        for url,raw in captures(inventory()):
            (args.extract/(urlsplit(url).path.strip("/").replace("/","-")+".html")).write_text(body(raw))
    else:
        print(verify(args.record)["counts"])
