"""Collect public UKSC judgment pages into a separate directory for rechecking.

The publication keeps content digests and reading notes. The live copies stay
outside this checkout. Use --index to supply a previously saved public sitemap.
"""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import time
from xml.etree import ElementTree as ET

HOST = "https://supremecourt.uk/"
PREFIX = HOST+"cases/judgments/"
SITEMAP = HOST+"sitemap.xml"
SLUG = re.compile(r"uksc-[0-9]{4}-[0-9]{4}(?:-[a-z])?")
AGENT = "LexfoldResearch/1.0 (Supreme Court judgments; research, public HTML and PDF)"


def listing(raw):
    root = ET.fromstring(raw)
    locs = [x.text for x in root.iterfind("./{*}url/{*}loc") if x.text and x.text.startswith(PREFIX)]
    if not locs or len(locs) != len(set(locs)):
        raise ValueError("Empty or duplicated judgment list")
    keep = [u.removeprefix(PREFIX) for u in locs if SLUG.fullmatch(u.removeprefix(PREFIX))]
    return keep, [u for u in locs if u.removeprefix(PREFIX) not in keep]


def get(url, target):
    if url != SITEMAP and not (url.startswith(PREFIX) and SLUG.fullmatch(url[len(PREFIX):])):
        raise ValueError("Unexpected target")
    call = subprocess.run(["curl", "--silent", "--show-error", "--compressed", "--max-time", "40",
                           "--proto", "=https", "--user-agent", AGENT, "--write-out", "%{http_code}",
                           "--output", str(target), url], capture_output=True, text=True)
    row = dict(observed=datetime.now(timezone.utc).isoformat(timespec="seconds"), url=url,
               http=int(call.stdout or 0))
    if call.returncode or row["http"] != 200:
        row["failure"] = call.stderr.strip() or f"HTTP {row['http']}"
    else:
        row.update(sha256=sha256(target.read_bytes()).hexdigest(),file=target.name)
    return row


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--index", type=Path, help="An existing local copy of the Court sitemap")
    parser.add_argument("--retry", action="store_true", help="Try failed pages again, keeping previous observations")
    opts = parser.parse_args()
    dest = opts.destination.resolve()
    if dest.is_relative_to(Path(__file__).resolve().parents[2]):
        parser.error("Use a separate directory outside the publication")
    dest.mkdir(exist_ok=True, parents=True)
    log = dest/"observations.json"
    idx = dest/"sitemap.xml"
    if log.exists():
        entries = json.loads(log.read_text())
        if sha256(idx.read_bytes()).hexdigest() != entries["sitemap"]["sha256"]:
            raise ValueError("Different sitemap")
    else:
        if opts.index:
            idx.write_bytes(opts.index.read_bytes())
            receipt = dict(url=SITEMAP, sha256=sha256(idx.read_bytes()).hexdigest(),
                           file=idx.name, imported=True)
        else:
            receipt = get(SITEMAP, idx)
            if "failure" in receipt:
                raise RuntimeError(receipt)
        entries = dict(sitemap=receipt,pages={})
    keys, entries["excluded"] = listing(idx.read_bytes())
    pages = entries["pages"]
    if not set(pages) <= set(keys):
        raise ValueError("Unexpected receipt")
    for n, key in enumerate(keys,1):
        old = pages.get(key)
        if old and (not opts.retry or "failure" not in old):
            continue
        time.sleep(1.2)
        row = get(PREFIX+key, dest/(key+".html"))
        if old:
            row["previous"] = old
        pages[key] = row
        temp = dest/"receipts.tmp"
        temp.write_text(json.dumps(entries, indent=2)+"\n")
        temp.replace(log)
        print(n,len(keys),key,row.get("failure",row["http"]),flush=True)
        if row["http"] in (403,429):
            raise SystemExit("Stop on a publisher restriction")
    print(len(pages), "pages,",sum("failure" in r for r in pages.values()),"failures")


if __name__=="__main__":
    main()
