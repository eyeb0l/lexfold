"""Acquire the named CLML controls to a separate folder, pacing requests."""
from argparse import ArgumentParser
from pathlib import Path
import json
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from collect import download
finally:
    sys.path.pop(0)


def acquire(destination, paths, retry=False):
    destination.mkdir(parents=True,exist_ok=True)
    manifest = destination / "manifest.json"
    data = json.loads(manifest.read_text()) if manifest.exists() else {}
    for path in paths:
        if not re.fullmatch(r"[a-z]+/\d+/\d+/(?:[\w.-]+/)*(enacted|made|\d{4}-\d\d-\d\d)(?:/welsh)?",path):
            raise ValueError("Check locator "+path)
        existing = data.get(path)
        if existing and (not retry or "failure" not in existing):
            continue
        time.sleep(5)
        row = download(path, destination)
        if existing:
            history = existing.pop("previous",[])
            row["previous"] = [*history, existing]
        data[path] = row
        tmp = manifest.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, sort_keys=True)+"\n")
        tmp.replace(manifest)
        print(path,row.get("failure","captured"),flush=True)
        if row["http"] in (429,503):
            raise SystemExit("Publisher deferral")


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("directory",type=Path)
    cli.add_argument("--retry",action="store_true",help="Retry failed requests once, retaining history.")
    args=cli.parse_args()
    frozen=HERE/"evidence"
    if args.directory.resolve() == frozen.resolve():
        cli.error("Choose a separate directory to check a new edition.")
    acquire(args.directory,list(json.loads((frozen/"manifest.json").read_bytes())),args.retry)
