"""Read GOV.UK Content API records for the Immigration Rules statement series."""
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
from urllib.parse import urlparse

HERE=Path(__file__).resolve().parent
BASE="https://www.gov.uk"
INDEX="/government/collections/immigration-rules-statement-of-changes"
YEARS=(2024,2025,2026)
PAPER=re.compile(r"\b(HC|CP)\s+(\d+)\b",re.I)
EXCLUDED={"hc791"}


def require(ok,message):
    if not ok:
        raise ValueError(message)


def publications(index):
    require(index["base_path"]==INDEX,"Unexpected GOV.UK collection")
    selected=[]
    items={item['content_id']:item for item in index["links"]["documents"]}
    for year in YEARS:
        group,=[g for g in index["details"]["collection_groups"] if g["title"].endswith(str(year))]
        for token in reversed(group["documents"]):
            proposal=items[token]
            title=proposal["title"]
            key="".join(PAPER.search(title).groups()).lower()
            require(proposal["web_url"]==BASE+proposal["base_path"] and str(year) in title
                    and not proposal["withdrawn"],"Different statement "+title)
            selected.append(dict(year=year,key=key,title=title,path=proposal["base_path"],
                                 id=proposal["content_id"],included=key not in EXCLUDED))
    require(len({item["key"] for item in selected})==len(selected)==15,"Collection changed")
    return selected


def text_path(page):
    docs=page["details"]["attachments"]
    picks=[a["url"] for a in docs if a["url"].startswith("/") and
           "statement" in a["title"].lower() and not re.search("explanatory|memorandum|correction|annex",a["title"],re.I)]
    require(len(picks)==1,"Check accessible text manually "+str(picks))
    require(picks[0].startswith(page["base_path"]+"/"),"Off-page URL")
    return picks[0]


def observe(folder):
    folder.mkdir(exist_ok=True,parents=True)
    receipt=folder/"manifest.json"
    log=json.loads(receipt.read_text()) if receipt.exists() else {}
    def get(name,path):
        address=BASE+"/api/content"+path
        require(urlparse(address).hostname=="www.gov.uk","Unexpected host")
        out=folder/(name+".json.gz")
        if name in log:
            require(log[name]["url"]==address,"Revisit URL "+name)
            raw=gzip.decompress(out.read_bytes())
            require(sha256(raw).hexdigest()==log[name]["sha256"],"Digest "+name)
            return json.loads(raw)
        if log:
            time.sleep(1.5)
        result=subprocess.run(["curl","--fail","--silent","--show-error","--max-time","45",
                               "--max-filesize","12000000","--proto","=https","--user-agent",
                               "LexfoldResearch/1.0 (Statement of Changes implementation dates)",address],
                              check=True,capture_output=True)
        data=json.loads(result.stdout)
        require(data["base_path"]==path and data["locale"]=="en","Unmatched publication")
        out.write_bytes(gzip.compress(result.stdout,mtime=0))
        log[name]=dict(url=address,http=200,sha256=sha256(result.stdout).hexdigest(),file=out.name,
                       observed=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        stage=receipt.with_suffix(".new")
        stage.write_text(json.dumps(log,indent=2,sort_keys=True)+"\n")
        stage.replace(receipt)
        print(name,len(result.stdout),flush=True)
        return data
    for row in publications(get("collection",INDEX)):
        if row["included"]:
            page=get(row["key"],row["path"])
            get(row["key"]+"-text",text_path(page))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    if args.folder.resolve()==(HERE/"evidence").resolve():
        parser.error("Use a separate destination")
    observe(args.folder)
