"""Check the occurrence-level commitments from native clicks on the archived pages."""
from __future__ import annotations

import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path

from assets import HERE, load_json, require

ARCHIVE=HERE/"clicks.json.gz"
SUMMARY=HERE/"browsers.json"
FRAMES={
    "desk":("all","screen","original",1360),
    "restored":("missing","screen","repair",1360),
    "plain":("missing","bare","original",1360),
    "plain-restored":("missing","bare","repair",1360),
    "phone":("missing","screen","original",390),
    "phone-restored":("missing","screen","repair",390),
    "print":("headings","screen","original",1360),
}
ENGINES=("chrome","firefox","webkit")
ERRORS={
    "chrome":"Unexpected token ';'",
    "firefox":"missing ) after condition",
    "webkit":"Unexpected token ';'. Expected ')' to end an 'if' condition.",
}
KEYS={p+"-"+b:(p,b) for p in FRAMES for b in ENGINES}


def unpack(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def kind(row):
    if row["ids"]==1:
        return "unique"
    if not row["ids"]:
        return "missing"
    return "nested" if row["positions"]==1 else "several"


def trace(rows,repair):
    # The value commits, in order, to the actual link index, requested hash,
    # resulting :target id (or absence) and DOM ordinal among matching nodes.
    h=sha256()
    for row in rows:
        ref=row["ref"]
        first=repair or row["ids"]>0
        h.update(f'{row["index"]}\t{ref}\t{ref if first else "-"}\t{int(first)}\n'.encode())
    return h.hexdigest()


def selected(documents,headings,frame):
    for doc in documents:
        key=doc["key"]
        marks=doc["rows"]
        if frame=="missing":
            marks=[r for r in marks if not r["ids"]]
        if frame=="headings":
            marks=[r for r in marks if r["ref"] in headings[key]]
            require(Counter(r["ref"] for r in marks)=={k:v["hits"] for k,v in headings[key].items()},
                    "Check the marker set")
        if marks or frame=="all":
            yield doc,marks


def example(report,row,repair):
    ref,target,ordinal,visible,moved,box=report
    require(ref==row["ref"] and type(visible)==bool and type(moved)==bool,"Unexpected click example")
    if row["ids"] or repair:
        require(target==ref and ordinal==1 and box and len(box)==6,"Expected a first element")
        if repair:
            require(box[0]=="SPAN" and "Amend" in box[1] and visible,"Check the restored number")
        if not visible:
            require(box[0:2]==["A","LegAnchorID"] and box[2]==box[3] and box[4]==box[5],
                    "A printed destination is out of view")
    else:
        require(target is None and ordinal==0 and not visible and box is None,"Unexpected destination")


def document_report(line,doc,rows,repair,frame,mode,engine):
    key=doc["key"]
    stats=Counter(line["status"])
    require(line["key"]==key and len(rows)==line["activated"]==stats.total(),"Incomplete click list for "+key)
    require(line["trace"]==trace(rows,repair),"Changed click sequence for "+key)
    require(line["load"]["links"]==len(doc["rows"]),"Changed link count")
    require(line["load"]["added"]==(len({r["ref"] for r in rows}) if repair else 0),"Check intervention")
    if mode=="bare":
        require(line["load"]["assets"]==0 and line["scripts"]==[],"Unexpected assets in the control")
    else:
        require(line["load"]["assets"] in (20,21,22) and line["scripts"]==[ERRORS[engine]],"Check presentation resources")
    index={r["index"]:r for r in rows}
    predicted=Counter()
    for r in rows:
        expected="first-in-view" if repair or r["ids"] else "absent-still"
        predicted[kind(r)+" "+expected]+=1
    types=set(map(kind,rows))
    for label,i,*data in line["examples"]:
        require(i in index and label in types and kind(index[i])==label,"Incorrect example")
        types.remove(label)
        example(data,index[i],repair)
    require(not types,"Missing example type")
    changed=set()
    for i,*data in line["unusual"]:
        require(i in index and i not in changed,"Bad exception index")
        changed.add(i)
        row=index[i]
        example(data,row,repair)
        if row["ids"]:
            require(not data[3] and engine=="webkit" and row["ids"]==1,"Review the off-screen destination")
            predicted["unique first-in-view"]-=1
            predicted["unique first-outside"]+=1
        else:
            require(not repair and data[4] and mode=="bare" and engine=="firefox","Review the scroll observation")
            predicted["missing absent-still"]-=1
            predicted["missing absent-moved"]+=1
    require(stats==predicted and all(n>0 for n in stats.values()),"Status/exception mismatch "+key)
    if frame=="headings":
        reading=Counter(line["print"])
        require(reading.total()==len(rows) and sum(v for k,v in reading.items() if k.startswith("marker out "))==len(changed),
                "Check the corresponding print")
        require(not line.get("printExceptions") and set(reading)<={"marker in hit","marker out hit"},
                "Inspect an obscured heading "+key)
    else:
        require("print" not in line and "printExceptions" not in line,"Unexpected heading test")
    return stats


def run_report(raw,documents,headings,name,engine):
    frame,mode,variant,width=FRAMES[name]
    require((raw["engine"],raw["universe"],raw["mode"],raw["variant"])==(engine,frame,mode,variant),"Wrong run")
    require(raw["viewport"]=={"width":width,"height":844 if width==390 else 920},"Wrong viewport")
    schedule=list(selected(documents,headings,frame))
    require(len(raw["results"])==len(schedule),"Missing document")
    counts=Counter()
    printed=Counter()
    for line,(doc,rows) in zip(raw["results"],schedule,strict=True):
        counts.update(document_report(line,doc,rows,variant=="repair",frame,mode,engine))
        printed.update(line.get("print",{}))
    result=dict(documents=len(schedule),clicks=counts.total(),observations=dict(counts))
    if printed:
        result["first_character"]=dict(printed)
    return result


def summarise(records):
    require(records.keys()==KEYS.keys(),"Missing a replay or unknown replay")
    documents=unpack(HERE/"alignment.json.gz")["documents"]
    headings=unpack(HERE/"headings.json.gz")
    engines={}
    phases={}
    for key,(name,engine) in KEYS.items():
        raw=records[key]
        version={k:raw[k] for k in ("version","playwright","platform","arch")}
        require(version==engines.setdefault(engine,version),"Different builds in a comparison")
        result=run_report(raw,documents,headings,name,engine)
        phases.setdefault(name,dict(variant=raw["variant"],frame=raw["universe"],mode=raw["mode"],
                                    viewport=raw["viewport"],runs={}))["runs"][engine]=result
    return dict(engines=engines,phases=phases,
                activations=sum(r["clicks"] for x in phases.values() for r in x["runs"].values()),
                script_messages=ERRORS)


def save(directory):
    records={name:load_json(directory/(name+".json")) for name in KEYS}
    result=summarise(records)
    ARCHIVE.write_bytes(gzip.compress(json.dumps(records,sort_keys=True,separators=(",",":")).encode(),mtime=0))
    SUMMARY.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record",type=Path,metavar="DIRECTORY")
    directory=cli.parse_args().record
    if directory:
        save(directory)
    result=summarise(unpack(ARCHIVE))
    require(result==load_json(SUMMARY),"The saved browser summary has changed")
    print(len(KEYS),"runs,",result["activations"],"activations")
