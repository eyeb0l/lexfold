"""Supplementary controls for the three examples. Re-fetch to a fresh directory."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent / "changes"))
from collect import download  # noqa: E402

LOCATORS = (
    "asc/2021/1/schedule/4/enacted",
    "asc/2021/1/schedule/4/enacted/welsh",
    "wsi/2021/354/made",
    "wsi/2021/354/made/welsh",
    "ukpga/1972/70/section/100B/2025-01-01",
    "ukpga/1972/70/section/100BA/2025-01-01",
    "uksi/2002/715/article/3/made",
    "ukpga/1990/43/section/150/enacted",
    "ukpga/1990/43/section/150/2025-01-01",
    "ukpga/2005/16/section/68",
    "uksi/2008/956/article/2/made",
    "ukpga/1988/50/schedule/17/paragraph/47/2025-01-01",
    "ukpga/2004/34/schedule/15/paragraph/33/enacted",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination",type=Path)
    dest = parser.parse_args().destination
    if dest.resolve() == HERE/"evidence":
        parser.error("Re-fetch into a new directory. Keep the published captures intact.")
    dest.mkdir(parents=True,exist_ok=False)
    manifest = {}
    for i,key in enumerate(LOCATORS):
        if i:
            time.sleep(5)
        receipt = download(key,dest)
        manifest[key]=receipt
        (dest/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
        print(key,receipt.get("failure",receipt["http"]),flush=True)
    if any("failure" in row for row in manifest.values()):
        raise SystemExit("Control capture incomplete")


if __name__=="__main__":
    main()
