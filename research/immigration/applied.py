"""Capture adjacent official archive editions and the four explanatory memoranda."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import urlsplit

from capture import HERE, BASE, require

SERIES="/government/collections/archive-immigration-rules"
DATES={
    "ia-before":"11 April 2024 to 15 May 2024",
    "ia-after":"16 May 2024 to 5 June 2024",
    "af-before":"10 September 2024 to 7 October 2024",
    "af-after":"8 October 2024 to 8 October 2024",
    "pl-before":"22 July 2025 to 28 July 2025",
    "pl-after":"29 July 2025 to 3 August 2025",
    "vda-before":"3 August 2026 to 7 October 2026",
    "vda-after":"8 October 2026 to 28 October 2026",
}
MEMOS=("hc590","hc217","hc836","hc584")


def select(index):
    require(index["base_path"]==SERIES,"Wrong archive index")
    for key,when in DATES.items():
        doc,=[v for v in index["links"]["documents"] if v["title"]=="Immigration Rules archive: "+when]
        require(not doc["withdrawn"], "Withdrawn edition")
        yield key,doc["base_path"]


def pdf(page):
    doc,=[d for d in page["details"]["attachments"] if d["url"].lower().endswith(".pdf")]
    require(urlsplit(doc["url"]).hostname=="assets.publishing.service.gov.uk","Unrecognised host")
    return doc


def memo(doc):
    path,=[a["url"] for a in doc["details"]["attachments"] if a["url"].startswith("/")
           and "explanatory memorandum" in a["title"].lower()]
    require(path.startswith(doc["base_path"]+"/"),"Memo belongs to another paper")
    return path


def observe(inputs,editions,destination):
    destination.mkdir(exist_ok=True,parents=True)
    output=destination/"manifest.json"
    log=json.loads(output.read_text()) if output.exists() else {}
    def get(key,link,size=None):
        binary=size is not None
        url=link if binary else BASE+"/api/content"+link
        path=destination/(key+(".pdf.gz" if binary else ".json.gz"))
        if key in log:
            raw=gzip.decompress(path.read_bytes())
            require(log[key]["url"]==url and sha256(raw).hexdigest()==log[key]["sha256"],"Check "+key)
        else:
            if log:
                time.sleep(2)
            raw=subprocess.run(["curl","--silent","--show-error","--fail","--max-time","100",
                                "--max-filesize","45000000","--proto","=https","--user-agent",
                                "LexfoldResearch/1.0 (Archive edition comparison)",url],
                               stdout=subprocess.PIPE,check=True).stdout
            if binary:
                require(raw.startswith(b"%PDF") and len(raw)==size,"Check PDF "+key)
            else:
                require(json.loads(raw)["base_path"]==link,"Check index "+key)
            path.write_bytes(gzip.compress(raw,mtime=0))
            log[key]=dict(url=url,http=200,observed=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                          file=path.name,bytes=len(raw),sha256=sha256(raw).hexdigest())
            other=output.with_suffix(".new")
            other.write_text(json.dumps(log,sort_keys=True,indent=2)+"\n")
            other.replace(output)
            print(key,len(raw),flush=True)
        if not binary:
            return json.loads(raw)
    index=get("archive",SERIES)
    for key in MEMOS:
        statement=json.loads(gzip.decompress((inputs/(key+".json.gz")).read_bytes()))
        get(key+"-memo",memo(statement))
    for key,path in select(index):
        doc=pdf(get(key,path))
        if key=="pl-before":
            require(doc["url"]==json.loads((editions/"manifest.json").read_text())["archive"]["url"],"Archive changed")
        else:
            get(key+"-pdf",doc["url"],doc["file_size"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    opts=parser.parse_args()
    if opts.folder.resolve()==(HERE/"controls").resolve():
        parser.error("Use a separate destination")
    observe(HERE/"evidence",HERE/"editions",opts.folder)
