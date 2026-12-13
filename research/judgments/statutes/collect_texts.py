"""Fetch the selected provisions and controls. Never replace the published controls."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"changes"))
from collect import download,DATES

CONTROLS=(
    "uksi/2004/339/made",
    "ukpga/2025/31/section/46/enacted",
    "uksi/2025/1318/regulation/2/made",
    "uksi/2004/3391/made",
    "ukpga/2025/25/enacted",
    "ukpga/1981/61/section/40A/2025-10-26",
    "ukpga/1981/61/section/40A/2025-10-27",
    "ukpga/2026/13/enacted",
    "ukpga/2023/55/schedule/8/paragraph/5/enacted",
    "ukpga/2023/55/schedule/17/paragraph/2/enacted",
    "asc/2024/3/schedule/3/paragraph/4/enacted",
    "uksi/2025/106/rule/9/made",
    "ukpga/2012/5/section/10/2026-04-05",
    "ukpga/2012/5/section/10/2026-04-06",
)


def load():
    with (HERE/"follow.tsv").open() as file:
        rows=list(csv.DictReader(file,delimiter="\t"))
    judgments=json.loads((HERE.parent/"results.json").read_text())["records"]
    dates={r["key"]:r["handed"] for r in judgments}
    for row in rows:
        row["date"]=dates[row["case"]]
    return rows


def targets():
    return sorted(set(CONTROLS)|{row["path"]+"/"+day for row in load() for day in (*DATES,row["date"])})


def main():
    args=ArgumentParser(description=__doc__)
    args.add_argument("directory",type=Path)
    args.add_argument("--retry",action="store_true")
    opts=args.parse_args()
    dest=opts.directory.resolve()
    if dest==(HERE/"evidence").resolve():
        args.error("Use a new folder")
    dest.mkdir(exist_ok=True,parents=True)
    path=dest/"manifest.json"
    manifest=json.loads(path.read_text()) if path.exists() else {}
    if not set(manifest)<=set(targets()):
        args.error("Unrelated captures")
    for i,key in enumerate(targets(),1):
        old=manifest.get(key)
        if old and (not opts.retry or not old.get("failure") or old["http"]==404):
            continue
        if manifest:
            time.sleep(5)
        record=download(key,dest)
        if old:
            record["previous"]=[*old.pop("previous",[]),old]
        manifest[key]=record
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
        tmp.replace(path)
        print(i,key,record.get("failure","OK"),flush=True)
        if record["http"] in (403,429,503):
            raise SystemExit("Stop on publisher restriction")


if __name__=="__main__":
    main()
