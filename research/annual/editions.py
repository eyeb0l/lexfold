"""Check the Scottish pairs against the publisher's HTML and the dated text."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import time

from register import HERE, SITE, require

BASE="asp/2025/4/"
DATES=("enacted","2026-12-01")
URLS={f"section-{s}-{date}.{kind}":SITE+BASE+f"section/{s}/{date}"+ext
      for date in DATES for s in [4,5] for kind,ext in (("html",""),("xml","/data.xml"))}
URLS["printed.pdf"]=SITE+BASE+"pdfs/asp_20250004_en.pdf"
PATH=HERE/"editions"


def acquire(folder,urls=None,*,purpose="Scottish elections provision comparison"):
    urls=URLS if urls is None else urls
    folder.mkdir(exist_ok=True,parents=True)
    book=folder/"manifest.json"
    log=json.loads(book.read_text()) if book.exists() else {}
    require(set(log)<=set(urls),"Unexpected editions")
    for name,url in urls.items():
        if name in log:
            continue
        if log:
            time.sleep(5)
        result=subprocess.run(["curl","--silent","--show-error","--max-time","55","--max-filesize","9000000",
                               "--proto","=https","--user-agent",f"LexfoldResearch/1.0 ({purpose})",
                               "--write-out","\n%{http_code}",url],capture_output=True)
        data,_,code=result.stdout.rpartition(b'\n')
        status=int(code or b"000")
        row=dict(url=url,http=status,observed=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        if result.returncode or status!=200:
            row["failure"]=result.stderr.decode() or "HTTP "+str(status)
        else:
            row.update(file=name+".gz",sha256=sha256(data).hexdigest())
            (folder/row["file"]).write_bytes(gzip.compress(data,mtime=0))
        log[name]=row
        print(name,row["http"],len(data),flush=True)
        book.write_text(json.dumps(log,indent=2,sort_keys=True)+"\n")
        if status in (403,429,503):
            raise SystemExit("Publisher restriction")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    if args.folder.resolve()==PATH.resolve():
        parser.error("Keep published evidence. Choose a separate folder.")
    acquire(args.folder)
