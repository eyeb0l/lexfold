"""Cross-check the masked interpretations against the text of each printed enactment."""
from __future__ import annotations

from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import BytesIO
import json
import re

from survey import audit, LEG, HERE, require
import panel
from views import inventory, SEALS

DIGESTS = {
    "print.tsv":"e00e1fcf4cb93677fb94e39395f0c9faf393a3aec431f5757b594ce51eaef302",
    "second.tsv":"a74956c98b579cca8cf88fc6ecf4eb7da38065b4cbe2963813f96d1a6342b214",
    "print.md":"6a5e4c881ac6e569ca156966a20ed8ffcc59381679efbaa931aa69e202297a02",
    "second.md":"25fc68d188337e428146692ab38813455047d4c063160f0c5a0147e335d720ad",
}
FIELDS = ["code","reading","pages","target","reason"]


def answers(name,codes):
    with (panel.PATH/(name+".tsv")).open(encoding="utf-8",newline="") as f:
        table=csv.DictReader(f,delimiter="\t")
        require(table.fieldnames==FIELDS,"Unexpected headings")
        rows=list(table)
    require([r["code"] for r in rows]==codes,"Missing, duplicate or reordered answer")
    for r in rows:
        require(r["reading"] in ("inside","outside","uncertain") and r["target"] and r["reason"],"Incomplete reading")
        require(re.fullmatch("[1-9][0-9]*(?:,[1-9][0-9]*)*",r["pages"]),"Wrong pages")
        r["pages"]=[int(v) for v in r["pages"].split(",")]
        require(len(set(r["pages"]))==len(r["pages"]),"Repeated page")
    return {r["code"]:r for r in rows}


def read():
    for name,seal in DIGESTS.items():
        require(sha256((panel.PATH/name).read_bytes()).hexdigest()==seal,"Changed interpretation "+name)
    rows,lookup=panel.confirm()
    codes=[r["code"] for r in rows]
    one,two=answers("print",codes),answers("second",codes)
    return rows,lookup,one,two


def sources(lookup):
    selected={(d["key"],case["index"]):code for code,(d,case) in lookup.items()}
    result={}
    for key,_,_,root in audit.collection():
        if not any(k==key for k,_ in selected):
            continue
        parents={c:p for p in root.iter() for c in p}
        index=0
        for n in root.iter(audit.LINK):
            trail=list(audit.ancestors(n,parents))
            if not any(audit.name(e) in audit.REGIONS and audit.name(parents[e])=="Primary" for e in trail):
                continue
            index+=1
            code=selected.get((key,index))
            if code:
                line=next(e for e in trail if e.tag==LEG+"Text")
                require(audit.words(n)==lookup[code][1]["label"],"Different mark")
                result[code]=audit.words(line)
    require(lookup.keys()==result.keys(),"Matched lines")
    return result


def flatten(line):
    return re.sub(r"[\s\u00ad]","",line)


def texts(by_pdf):
    from pypdf import PdfReader
    from pypdfium2 import PdfDocument
    directory=inventory()
    for url,pages in sorted(by_pdf.items()):
        where,record=directory[url]
        raw=audit.read_bytes(where,record,url,record["file"])
        p=PdfReader(BytesIO(raw))
        with PdfDocument(raw) as engine:
            require(len(p.pages)==len(engine),"Different length "+url)
            for page in sorted(pages):
                require(0<page<=len(engine),"Missing printed page")
                leaf=engine[page-1]
                try:
                    text=leaf.get_textpage()
                    try:
                        other=text.get_text_bounded()
                    finally:
                        text.close()
                finally:
                    leaf.close()
                yield url,page,(flatten(p.pages[page-1].extract_text()),flatten(other))


def inspect():
    rows,lookup,one,two=read()
    evidence=sources(lookup)
    by_pdf=defaultdict(set)
    for r in rows:
        for table in (one,two):
            by_pdf[r["pdf"]].update(table[r["code"]]["pages"])
    pages={(u,i):pair for u,i,pair in texts(by_pdf)}
    found={}
    for r in rows:
        code=r["code"]
        line=flatten(evidence[code])
        hits=[]
        for table in (one,two):
            hits.append([[p for p in table[code]["pages"] if line in pages[r["pdf"],p][engine]] for engine in (0,1)])
        found[code]={"act":r["act"],"line":evidence[code],"seen":hits}
    return {"pages":len(pages),"texts":len(by_pdf),"same_extractions":sum(a==b for a,b in pages.values()),
            "hits":found}


def verify(pdf=False):
    receipt=panel.PATH/"pages.json"
    require(sha256(receipt.read_bytes()).hexdigest()=="4d8378d1cdc38dbd80063c72893d5b86073155332b0d440053fa982968de1271","Page checks changed")
    saved=audit.load_json(receipt)
    if pdf:
        require(saved==inspect(),"Check both print extractions")
    rows,lookup,one,two=read()
    copies=sources(lookup)
    require(saved["hits"].keys()==lookup.keys(),"Incorrect set of checked passages")
    result={}
    for row in rows:
        code=row["code"]
        hit=saved["hits"][code]
        require(hit["line"]==copies[code] and hit["act"]==row["act"],"Changed quotation")
        common=set(one[code]["pages"])
        for seen,reader in zip(hit["seen"],(one,two),strict=True):
            require(len(seen)==2,"Both text extractions required")
            for found in seen:
                require(found and set(found)<=set(reader[code]["pages"]),"Text not on a cited page")
                common.intersection_update(found)
        require(common,"No common file page for "+code)
        result[code]=sorted(common)
    require({k:v for k,v in result.items() if len(v)!=1}=={"c46ff467":[248,249]},
            "Review multiple matching pages")
    return result


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf",action="store_true",help="Re-extract the eighty selected PDF pages")
    traces=verify(parser.parse_args().pdf)
    print("A common text match in both printed readings",len(traces),Counter(map(len,traces.values())))
