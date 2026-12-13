"""Repeat one observation outside the edition. No network access on import."""

import argparse
import gzip
import json
import subprocess
import sys
import time
import zlib
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
HISTORY = (
    "ukpga/1971/80/section/1/2025-01-01",
    "ukpga/1971/80/schedule/1/2025-01-01",
    "uksi/2008/2178/made",
    "uksi/2009/3390/made",
    "uksi/2011/88/made",
    "uksi/1998/3132/rule/6.26/2011-04-05",
    "uksi/1998/3132/rule/6.26/2011-04-06",
    "ukpga/1971/80/section/1/2026-12-01",
    "ukpga/1971/80/schedule/1/2026-12-01",
)
MOJ = "https://www.justice.gov.uk/courts/procedure-rules/civil/rules/part06"
ICO = "https://ico.org.uk/"
GAZETTE = ("4617989", "4631590", "4889639", "4918073", "5040417")
PUBLISHERS = {
    "calendar.json": "https://www.gov.uk/bank-holidays.json",
    "part6.html": MOJ,
    "practice.html": MOJ + "/pd_part06a",
    "guidance.html": ICO
    + "for-organisations/foi/freedom-of-information-and-environmental-information-regulations/time-limits-for-compliance-under-the-eir/",
    **{n + ".xhtml": "https://www.thegazette.co.uk/notice/" + n + "/data.xml" for n in GAZETTE},
    "bromley.stream": ICO + "media2/d5whc2qc/ic-429026-b0v0.pdf",
    "yorkshire.stream": ICO + "media2/e1ppnevm/ic-398998-f5b2.pdf",
}
HEADING = b'<h3 class="wp-block-heading"><a name="'
SLICES = {
    "part6.html": (HEADING + b'6.26"', HEADING + b'6.27"'),
    "practice.html": (HEADING + b'4.1"', HEADING + b'Annex"'),
    "guidance.html": (b'<h3><a id="working">', b'<h3><a id="non-working">'),
}
# Offsets and deflated lengths of the specific page streams inspected in the PDFs.
PAGES = {"bromley.stream": (5, 22227, 2318), "yorkshire.stream": (4, 22684, 3221)}


def publication(key, destination):
    url = PUBLISHERS[key]
    raw = subprocess.check_output(
        [
            "curl",
            "--fail",
            "--silent",
            "--show-error",
            "--proto",
            "=https",
            "--max-time",
            "40",
            "--max-filesize",
            "5000000",
            "--user-agent",
            "LexfoldResearch/1.0 (statutory clocks)",
            url,
        ]
    )
    receipt = {
        "url": url,
        "observed": datetime.now(UTC).isoformat(timespec="seconds"),
        "bytes": len(raw),
        "sha256": sha256(raw).hexdigest(),
    }
    part = raw
    if key in PAGES:
        page, start, length = PAGES[key]
        if not raw.startswith(b"%PDF"):
            raise ValueError(url + " did not return a PDF")
        part = zlib.decompress(raw[start : start + length])
        receipt.update(page=page, offset=start, length=length)
    elif key in SLICES:
        opening, closing = SLICES[key]
        if raw.count(opening) != 1 or raw.count(closing) != 1:
            raise ValueError(url + " has changed its markup")
        start, end = raw.index(opening), raw.index(closing)
        part = raw[start:end]
        receipt.update(offset=start, length=len(part))
    receipt.update(
        file=key + ".gz", fragment_bytes=len(part), fragment_sha256=sha256(part).hexdigest()
    )
    (destination / receipt["file"]).write_bytes(gzip.compress(part, mtime=0))
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New directory for a repeat observation")
    parser.add_argument(
        "--publications",
        action="store_true",
        help="Calendar and publication controls instead of legislation",
    )
    args = parser.parse_args()
    destination = args.destination.resolve()
    destination.mkdir(exist_ok=False, parents=True)
    name, items, get, delay = "publications", PUBLISHERS, publication, 1
    if not args.publications:
        sys.path.insert(0, str(HERE.parents[1] / "changes"))
        from collect import download

        name, items, get, delay = "manifest", HISTORY, download, 5
    receipts = {}
    for i, key in enumerate(items):
        if i:
            time.sleep(delay)
        receipts[key] = get(key, destination)
        print(key, receipts[key].get("failure", "OK"), flush=True)
        (destination / (name + ".json")).write_text(json.dumps(receipts, indent=2) + "\n")
    if any("failure" in row for row in receipts.values()):
        raise SystemExit("At least one control was unavailable. Inspect the receipts.")


if __name__ == "__main__":
    main()
