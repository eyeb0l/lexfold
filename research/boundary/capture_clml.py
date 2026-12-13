"""Retrieve new CLML observations into a separate directory. Never refresh in place."""

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent

ACT = "ukpga/2002/9"
DATES = ("2019-12-20", "2025-01-01", "2025-02-26", "2026-12-01")
KEYS = tuple(f"{ACT}/schedule/6/{d}" for d in DATES) + tuple(
    f"{ACT}/section/{n}/2025-02-26" for n in (60, 96, 98)
)


def main():
    sys.path.insert(0, str(HERE.parent / "changes"))
    try:
        from collect import download
    finally:
        sys.path.pop(0)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    dest = parser.parse_args().destination
    if dest.resolve() == HERE / "evidence":
        parser.error("Use an empty directory outside the published archive.")
    dest.mkdir(parents=True, exist_ok=False)
    manifest = {}
    for index, key in enumerate(KEYS):
        if index:
            time.sleep(5)
        receipt = download(key, dest)
        manifest[key] = receipt
        (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        print(key, receipt.get("failure", receipt["http"]), flush=True)
    if any("failure" in v for v in manifest.values()):
        raise SystemExit("Incomplete CLML observations")


if __name__ == "__main__":
    main()
