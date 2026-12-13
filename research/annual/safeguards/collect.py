"""Revisit only the 41 Bills API addresses in the published projection, outside the study."""
import argparse
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import time

from bill_trace import INDEX, HERE, check, screen, serialise


def fetch(url):
    cmd=["curl","--silent","--show-error","--max-time","45","--max-filesize","15000000",
         "--proto","=https","--user-agent","LexfoldResearch/1.0 (history of a statutory cross-reference)",
         "--write-out","\n%{http_code}",url]
    raw,status=subprocess.check_output(cmd).rsplit(b"\n",1)
    check(status==b"200",f"Response {status!r} for {url}")
    return raw


def revisit(out):
    check(not out.is_relative_to(HERE),"Use a separate folder outside the study")
    expected=json.loads(gzip.decompress(INDEX.read_bytes()))
    screen(expected)
    out.mkdir(parents=True,exist_ok=True)
    index=out/"results.json"
    log=json.loads(index.read_bytes()) if index.exists() else {}
    check(set(log)<=set(expected["receipts"]),"Unexpected files in results")
    for url,was in expected["receipts"].items():
        name=was["file"]
        check(Path(name).name==name and name not in (".","..",""),"Filename")
        dest=out/name
        if url in log:
            check(sha256(dest.read_bytes()).hexdigest()==log[url]["sha256"],"Changed file "+name)
            continue
        if log:
            time.sleep(3.2)
        raw=fetch(url)
        with dest.open("xb") as f:
            f.write(raw)
        log[url]=dict(was,observed=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                      sha256=sha256(raw).hexdigest(),bytes=len(raw))
        index.write_bytes(serialise(log))
        print(name,"unchanged" if log[url]["sha256"]==was["sha256"] else "different",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    revisit(parser.parse_args().folder.resolve())
