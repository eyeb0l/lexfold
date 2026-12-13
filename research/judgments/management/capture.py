"""Record the whole chapter, including provisions outside the chosen examples."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "changes"))
try:
    from collect import download
finally:
    sys.path.pop(0)

DATES = ("2020-03-23", "2022-01-21", "2025-01-01", "2026-12-01")
CHAPTER = "ukpga/2002/15/part/2/chapter/1"


def acquire(directory):
    if HERE / "evidence" == directory.resolve():
        raise ValueError("Keep the original research capture")
    directory.mkdir(exist_ok=True, parents=True)
    manifest = directory / "manifest.json"
    data = json.loads(manifest.read_text()) if manifest.exists() else {}
    for date in DATES:
        key = CHAPTER + "/" + date
        if key in data:
            continue
        time.sleep(6)
        data[key] = download(key, directory)
        print(key, data[key].get("failure", "captured"), flush=True)
        tmp = manifest.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
        tmp.replace(manifest)
        if data[key]["http"] in {403, 429, 503}:
            raise SystemExit("Publisher deferral")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    acquire(parser.parse_args().destination)
