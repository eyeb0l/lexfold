"""Retain the ordinary (non-print-ready) PDF of each statement for comparison."""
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

from capture import HERE, publications, require

ARCHIVE="https://assets.publishing.service.gov.uk/media/6a63207ce2d191f0bc8b6e4c/Immigration_Rules_-_Archive_22-07-25.pdf"


def input_files(folder):
    index=json.loads(gzip.decompress((folder/"collection.json.gz").read_bytes()))
    for row in publications(index):
        if not row["included"]:
            continue
        detail=json.loads(gzip.decompress((folder/(row["key"]+".json.gz")).read_bytes()))
        source,=[a for a in detail["details"]["attachments"]
                 if a["url"].lower().endswith(".pdf") and re.search("statement",a["title"],re.I)
                 and not re.search("explanatory|memorandum|print[- ]ready|annex",a["title"],re.I)]
        yield row["key"],source["url"],source["file_size"]
    yield "archive",ARCHIVE,None


def observe(inputs,destination):
    destination.mkdir(exist_ok=True,parents=True)
    output=destination/"manifest.json"
    log=json.loads(output.read_text()) if output.exists() else {}
    for key,url,expected in input_files(inputs):
        require(urlsplit(url).hostname=="assets.publishing.service.gov.uk","Outside GOV.UK")
        path=destination/(key+".pdf.gz")
        if key in log:
            require(log[key]["url"]==url and sha256(gzip.decompress(path.read_bytes())).hexdigest()==log[key]["sha256"],"Check prior receipt "+key)
            continue
        if log:
            time.sleep(2)
        fetched=subprocess.run(["curl","--silent","--show-error","--fail","--max-time","90",
                                "--max-filesize","50000000","--proto","=https","--user-agent",
                                "LexfoldResearch/1.0 (Statements of Changes edition comparison)",url],
                               stdout=subprocess.PIPE,check=True)
        data=fetched.stdout
        require(data.startswith(b"%PDF") and (not expected or len(data)==expected),"Check PDF "+key)
        path.write_bytes(gzip.compress(data,mtime=0))
        log[key]=dict(url=url,http=200,observed=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                      file=path.name,bytes=len(data),sha256=sha256(data).hexdigest())
        other=output.with_suffix(".new")
        other.write_text(json.dumps(log,sort_keys=True,indent=2)+"\n")
        other.replace(output)
        print(key,len(data),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--inputs",type=Path,default=HERE/"evidence")
    opts=parser.parse_args()
    if opts.folder.resolve()==(HERE/"editions").resolve():
        parser.error("Use a separate destination")
    observe(opts.inputs,opts.folder)
