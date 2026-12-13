"""Optional fresh capture of the extra legislation consumed by this study."""

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from changes.collect import download

SOURCES = (
    "ukpga/2019/4/2025-01-01",
    "ukpga/2019/4/2026-12-01",
    "uksi/2019/857/regulation/3/made",
    "ukpga/1990/9/section/8/enacted",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="A new, empty directory")
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=False)
    manifest = args.destination / "manifest.json"
    rows = {}
    for key in SOURCES:
        if rows:
            time.sleep(5)
        rows[key] = download(key, args.destination)
        manifest.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
        print(key, rows[key].get("failure", "OK"), flush=True)
    return int(any("failure" in row for row in rows.values()))


if __name__ == "__main__":
    sys.exit(main())
