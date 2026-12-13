"""Assemble and recheck the short-title registers for a defined set of years and series."""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import time
from xml.etree import ElementTree as ET

HERE=Path(__file__).resolve().parent
ACTS=("ukpga","asp","nia","asc")
FRAME=tuple(group+"/2025" for group in ACTS)
COMPARISONS=("ukpga/2010","asp/2010","ukpga/1995")
SITE="https://www.legislation.gov.uk/"
AGENT="LexfoldResearch/1.0 (Annual short titles and internal references in UK legislation)"
ATOM="{http://www.w3.org/2005/Atom}"
LEG="{http://www.legislation.gov.uk/namespaces/legislation}"
OPEN="{http://a9.com/-/spec/opensearch/1.1/}"


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def register_url(key):
    return SITE+key+"/data.feed?results-count=100"


def parse(data,key):
    root=ET.fromstring(data)
    require(root.tag==ATOM+"feed" and len(root.findall(ATOM+"id"))==1 and
            root.findtext(ATOM+"id")==register_url(key).partition("?")[0].replace("https:","http:"),
            "Wrong year feed "+key)
    require(all([e.text for e in root.findall(k)]==["1"] for k in
                (LEG+"page",LEG+"morePages",OPEN+"startIndex")) and
            root.find(ATOM+"link[@rel='next']") is None,"Unexamined feed pages "+key)
    query,=root.findall(OPEN+"Query")
    series,year=key.split("/")
    require(query.get(LEG+"type")==series and query.get(LEG+"year")==year,"Query mismatch")
    facet,=root.findall(".//"+LEG+"facetType")
    require(facet.get("href")==register_url(key).replace("https:","http:"),"Different series "+key)
    year_total,=root.findall(".//"+LEG+f"facetYear[@year='{year}']")
    count=int(facet.get("value",""))
    require(year_total.get("total")==year_total.get("value")==str(count) and
            [e.text for e in root.findall(OPEN+"totalResults")]==[str(count)],"Facet disagreement")
    records={}
    for row in root.findall(ATOM+"entry"):
        identity,=row.findall(ATOM+"id")
        prefix="http://www.legislation.gov.uk/id/"+key+"/"
        suffix=(identity.text or "").removeprefix(prefix)
        require(suffix.isdecimal() and identity.text==prefix+str(int(suffix)),
                "Mismatched entry identifier")
        n=int(suffix)
        require(n not in records,"Duplicate number")
        title_nodes = row.findall(ATOM+"title")
        if series == "asc":
            title_nodes = row.findall(ATOM+"title/{*}div/{*}span")
            require([t.get("{http://www.w3.org/XML/1998/namespace}lang") for t in title_nodes] == ["en", "cy"],
                    "Missing Welsh parallel title")
        titles=[" ".join("".join(t.itertext()).split()) for t in title_nodes]
        require(len(titles) == (2 if series == "asc" else 1) and all(titles),"Missing titles")
        records[n]=dict(id=key+"/"+str(n),titles=titles)
    require(len(records)==count and set(records)==set(range(1,count+1)),"Check missing numbers "+key)
    return [row for n,row in sorted(records.items())]


def acquire(folder,keys):
    folder.mkdir(parents=True,exist_ok=True)
    log=folder/"manifest.json"
    manifest=json.loads(log.read_text()) if log.exists() else {}
    require(set(manifest)<=set(keys),"Check destination")
    for key in keys:
        if key in manifest:
            continue
        if manifest:
            time.sleep(5)
        url=register_url(key)
        request=subprocess.run(["curl","--fail","--silent","--show-error","--max-time","55",
                                "-A",AGENT,url],capture_output=True,check=True)
        store(folder,manifest,key,request.stdout,datetime.now(timezone.utc).isoformat(timespec="seconds"))


def store(folder,manifest,key,data,when):
    folder.mkdir(parents=True,exist_ok=True)
    name=key.replace("/","-")+".atom.gz"
    require(key not in manifest,"Refusing to replace an entry")
    (folder/name).write_bytes(gzip.compress(data,mtime=0))
    manifest[key]=dict(url=register_url(key),file=name,observed=when,http=200,sha256=sha256(data).hexdigest())
    (folder/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    print(key,len(data),flush=True)


def registers(folder=HERE/"registers",keys=FRAME+COMPARISONS):
    manifest=json.loads((folder/"manifest.json").read_text())
    require(set(manifest)==set(keys),"Wrong set of feeds")
    registers={}
    for key in keys:
        item=manifest[key]
        require(item["url"]==register_url(key) and item["file"]==key.replace("/","-")+".atom.gz" and
                item["http"]==200 and datetime.fromisoformat(item["observed"]).utcoffset() is not None,
                "Unmatched title register")
        raw=gzip.decompress((folder/item["file"]).read_bytes())
        require(item["sha256"]==sha256(raw).hexdigest(),"Corrupt feed")
        registers[key]=parse(raw,key)
    return registers


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--fetch",type=Path)
    args=parser.parse_args()
    if args.fetch:
        if args.fetch.resolve()==(HERE/"registers").resolve():
            parser.error("Preserve the originals. Choose a new folder.")
        acquire(args.fetch,FRAME+COMPARISONS)
    for key,entries in registers(args.fetch or HERE/"registers").items():
        print(key,len(entries),entries[-1])
