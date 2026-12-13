"""Acquire the enumerated 2025 texts with five seconds between requests."""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import time

from register import FRAME, HERE, registers, require

SPEC=importlib.util.spec_from_file_location("legislative_captures",HERE.parent/"changes/collect.py")
CLML=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CLML)
PREVIOUS=HERE.parent/"judgments/statutes/evidence"
KNOWN="ukpga/2025/25/enacted"
ADJACENT="asp/2010/15/enacted"


def keys():
    titles=registers()
    for feed in FRAME:
        for row in titles[feed]:
            yield row["id"]+"/enacted"
            if feed.startswith("asc/"):
                yield row["id"]+"/enacted/welsh"


def collect(folder,retry=False):
    folder.mkdir(exist_ok=True,parents=True)
    filename=folder/"manifest.json"
    seen=json.loads(filename.read_text()) if filename.exists() else {}
    requested=[ADJACENT,*keys()]
    require(set(seen)<=set(requested),"Unexpected captures in destination")
    for key in requested:
        old=seen.get(key)
        if old and not (retry and old["http"] in {0,500,502,504}):
            continue
        if key==KNOWN:
            record=json.loads((PREVIOUS/"manifest.json").read_text())[key]
            shutil.copyfile(PREVIOUS/record["file"],folder/record["file"])
        else:
            if seen:
                time.sleep(5)
            record=CLML.download(key,folder)
        if old:
            record["previous_attempt"]=old
        seen[key]=record
        stage=filename.with_suffix(".tmp")
        stage.write_text(json.dumps(seen,indent=2,sort_keys=True)+"\n")
        stage.replace(filename)
        print(key,record["http"],record.get("failure","ok"),flush=True)
        if record["http"] in (403,429,503):
            raise SystemExit("Publisher restriction")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--retry",action="store_true",help="Retry earlier transport errors")
    args=parser.parse_args()
    if args.folder.resolve()==(HERE/"evidence").resolve():
        parser.error("Use a separate destination")
    collect(args.folder,args.retry)
