"""Acquire the extra statutory comparators for the study of a Scottish reference."""
from argparse import ArgumentParser
import importlib.util
import json
from pathlib import Path
import time

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("clml", HERE.parents[1]/"changes/collect.py")
CLML = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CLML)
EXTRA = (
    "ukpga/1971/77/section/3/2026-01-04",
    "ukpga/1971/77/section/3/2026-01-05",
    "ukpga/1995/46/section/210A/2025-12-02",
    "ukpga/1995/46/section/210A/2026-01-05",
    "ukpga/1995/46/section/210A/2026-12-01",
    "asp/2010/13/section/23/enacted",
    "asp/2010/13/section/202/enacted",
    "ssi/2010/413/made",
    "ukpga/2002/40/section/169/2024-12-31",
    "ukpga/2002/40/section/169/2025-01-01",
    "ukpga/2024/13/section/139/enacted",
    "ukpga/2024/13/schedule/9/paragraph/10/enacted",
    "uksi/2024/1226/made",
    "uksi/2014/407/rule/18/made",
    "uksi/1998/3132/rule/44.1/2025-01-01",
    "ukpga/2000/8/section/417/2025-01-01",
    "ukpga/1992/4/section/171/2025-01-01",
    "ukpga/1992/4/section/171ZJ/2025-01-01",
    "ukpga/1992/4/section/171ZS/2025-01-01",
)


def gather(folder, keys):
    folder.mkdir(exist_ok=True,parents=True)
    listing=folder/"manifest.json"
    data=json.loads(listing.read_text()) if listing.exists() else {}
    if not set(data) <= set(keys):
        raise ValueError("Unrelated observations")
    for key in keys:
        if key in data:
            continue
        if data:
            time.sleep(5)
        record=CLML.download(key,folder)
        data[key]=record
        temp=listing.with_suffix(".tmp")
        temp.write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
        temp.replace(listing)
        print(key,record["http"],record.get("failure","OK"),flush=True)
        if record["http"] in (403,429,503):
            raise SystemExit("Publisher restriction")


if __name__ == "__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    if args.folder.resolve()==(HERE/"evidence").resolve():
        parser.error("Preserve published captures. Use a temporary location.")
    gather(args.folder,EXTRA)
