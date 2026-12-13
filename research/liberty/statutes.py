"""Optional fresh copies of the statutory sources. Never overwrite the published set."""

import argparse
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "changes"))
from collect import download  # noqa: E402

LOCATORS = (
    "nia/2016/18/section/288/2026-12-01",
    "nia/2016/18/section/289/2026-12-01",
    "nia/2016/18/section/306/2026-12-01",
    "nisr/2019/163/2026-12-01",
    "ukpga/1998/47/section/24/2026-12-01",
    "ukpga/1998/47/schedule/10/paragraph/1/2026-12-01",
    "ukpga/1998/47/schedule/10/paragraph/34/2026-12-01",
    "ukpga/2005/4/section/41/2026-12-01",
    "ukpga/2005/9/section/64/2026-12-01",
    "nisr/2019/190/made",
    "nia/2016/18/section/306/enacted",
    "nia/2016/18/section/307/2026-12-01",
)


def capture(destination):
    destination = destination.resolve()
    if destination == HERE / "evidence":
        raise ValueError("Select a fresh directory for a new observation")
    destination.mkdir(parents=True)
    data = {}
    for key in LOCATORS:
        if data:
            time.sleep(5)
        data[key] = download(key, destination)
        (destination / "manifest.json").write_text(
            json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        print(key, data[key].get("failure", "captured"), flush=True)
        if data[key]["http"] in (429, 503):
            raise SystemExit("Publisher requested a pause")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    capture(parser.parse_args().destination)
