"""Supplementary controls for the conviction and surcharge examples. Re-fetch to a fresh directory."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "changes"))
from collect import download  # noqa: E402

LOCATORS = (
    "uksi/2020/1236/made",
    "ukpga/2020/9/section/5/2025-01-01",
    "uksi/2020/1081/made",
    "uksi/2020/310/made",
    "uksi/2019/985/made",
    "uksi/2022/584/made",
    "uksi/2012/1696/2025-01-01",
    "uksi/2012/1696/made",
    "ukpga/2020/17/section/42/2025-01-01",
    "ukpga/2020/17/section/43/2025-01-01",
    "ukpga/2020/17/section/416/2025-01-01",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    dest = parser.parse_args().destination
    if dest.resolve() == HERE / "evidence":
        parser.error(
            "Re-fetch into a new directory. Keep the published captures intact."
        )
    dest.mkdir(parents=True, exist_ok=False)
    manifest = {}
    for i, key in enumerate(LOCATORS):
        if i:
            time.sleep(5)
        receipt = download(key, dest)
        manifest[key] = receipt
        (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        print(key, receipt.get("failure", receipt["http"]), flush=True)
    if any("failure" in row for row in manifest.values()):
        raise SystemExit("Control capture incomplete")


if __name__ == "__main__":
    main()
