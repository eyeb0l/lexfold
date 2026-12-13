"""Fetch a separate snapshot of the twelve Cabinet Office releases and controls.

Only the final quarterly CSV is retained in full. Earlier CSVs are projected
to the period and fields under study. Workbooks are read as ZIP containers.
No Office application, formula, script or link in a workbook is launched.
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import subprocess
import time
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
DATA = HERE / "evidence"
GOV = "https://www.gov.uk"
SERIES = "/government/statistics/freedom-of-information-statistics-"
ASSETS = "https://assets.publishing.service.gov.uk/media/"
TNA = "https://www.nationalarchives.gov.uk/freedom-of-information/performance-and-steps-for-improvement/"
MONTHS = (
    "january-to-march",
    "april-to-june",
    "july-to-september",
    "october-to-december",
)
QUARTERS = tuple(f"Q{i % 4 + 1} {2023 + i // 4}" for i in range(2, 14))
LABELS = {q: f"{MONTHS[int(q[1]) - 1]}-{q[-4:]}" for q in QUARTERS}
FIELDS = (
    "Quarter",
    "Government body",
    "Total requests received",
    "Requests Processed",
    "Requests on-hold or lapsed",
    "Requests still being processed",
    "Requests handled under EIRs",
    "Total requests received (excluding on-hold and lapsed)",
    "20-day deadline met",
    "Permitted extension to 20-day deadline",
    "Late response (i.e. 20-day deadline missed)",
    "Percentage of requests meeting 20-day deadline",
    'Percentage of requests "in time" (i.e. meeting deadline or with permitted extension)',
    "Total requests received (excluding on-hold and lapsed).1",
    "Requests where advice and assistance provided",
    "Requests where information not held",
    'Total "resolvable" requests',
    "Initial Outcome Granted in full",
    "Initial Outcome  Partially withheld",
    "Initial Outcome  Fully withheld",
    "Initial Outcome Response not yet provided",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items, key):
    items = list(items)
    require(len(items) == 1, f"Expected one {key}, found {len(items)}")
    return items[0]


def read_csv(raw):
    source = csv.reader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(source)
    require(tuple(header[: len(FIELDS)]) == FIELDS, "Changed CSV field names or order")
    for row in source:
        require(len(row) == len(header), f"Truncated CSV at record {source.line_num}")
        yield row


def clip_csv(raw, end):
    links = set(QUARTERS[: QUARTERS.index(end) + 1])
    out = StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(FIELDS)
    for row in read_csv(raw):
        if row[0] in links:
            writer.writerow(row[: len(FIELDS)])
    return out.getvalue().encode()


def spreadsheet(raw):
    with ZipFile(BytesIO(raw)) as archive:
        info = unique(
            (e for e in archive.infolist() if e.filename == "content.xml"),
            "content.xml",
        )
        require(info.file_size < 12_000_000, "Oversize workbook XML")
        return archive.read(info)


def scope(raw):
    article = json.loads(raw)["details"]["body"]
    table = unique(
        (
            s
            for s in re.findall(r"<table\b.*?</table>", article, re.S)
            if "Body included in monitoring by parent department" in s
        ),
        "scope table",
    )
    return table.encode()


def by_type(raw):
    # Capture exactly the two tables of 2025 observations in their supplied markup.
    tables = [
        t
        for t in re.findall(rb"<table\b.*?</table>", raw, re.S)
        if re.search(rb"<caption\b[^>]*>[^<]*\(2025\)", t)
    ]
    require(len(tables) == 2, "Check TNA performance table captions")
    return b"<tables>\n" + b"\n".join(tables) + b"\n</tables>\n"


def fetch(url):
    require(
        url.startswith((GOV + "/api/content" + SERIES, ASSETS)) or url == TNA,
        "Unexpected download host",
    )
    time.sleep(1)
    run = subprocess.run(
        [
            "curl",
            "--silent",
            "--show-error",
            "--fail",
            "--proto",
            "=https",
            "--max-time",
            "50",
            "--user-agent",
            "LexfoldResearch/1.0 (FOI statistics study)",
            url,
        ],
        stdout=subprocess.PIPE,
        check=True,
    )
    return run.stdout


def record(dest, filename, url, raw, kept):
    (dest / filename).write_bytes(gzip.compress(kept, mtime=0))
    return {
        "url": url,
        "observed": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "raw_bytes": len(raw),
        "raw_sha256": sha256(raw).hexdigest(),
        "file": filename,
        "sha256": sha256(kept).hexdigest(),
    }


def attachment(info, extension):
    item = unique(
        (a for a in info["details"]["attachments"] if a["url"].endswith(extension)),
        extension,
    )
    url = item["url"]
    require(url.startswith(ASSETS), f"Check attachment host {url}")
    raw = fetch(url)
    require(
        len(raw) == item["file_size"], f"Size differs from attachment record for {url}"
    )
    return url, raw


def release(dest, quarter):
    stem = LABELS[quarter] if quarter else "annual-2025"
    path = SERIES + stem
    prefix = quarter[-4:] + "-" + quarter[:2].lower() if quarter else "2025-annual"
    url = GOV + "/api/content" + path
    raw = fetch(url)
    info = json.loads(raw)
    require(
        info["base_path"] == path
        and info["title"].startswith("Freedom of Information statistics"),
        f"Wrong publication: {path}",
    )
    entry = {
        "page": GOV + path,
        "published": info["first_published_at"][:10],
        "updated": info["public_updated_at"][:10],
        "publication": record(dest, prefix + ".json.gz", url, raw, raw),
    }
    link, ods = attachment(info, ".ods")
    entry["workbook"] = record(dest, prefix + ".xml.gz", link, ods, spreadsheet(ods))
    if quarter is None:
        return entry
    link, data = attachment(info, ".csv")
    kept = data if quarter == QUARTERS[-1] else clip_csv(data, quarter)
    entry["data"] = record(dest, prefix + ".csv.gz", link, data, kept)
    bulletin = unique(
        (
            a["url"]
            for a in info["details"]["attachments"]
            if a["url"].startswith(path + "/")
        ),
        "bulletin",
    )
    link = GOV + "/api/content" + bulletin
    raw = fetch(link)
    require(json.loads(raw)["base_path"] == bulletin, "Check bulletin identity")
    entry["scope"] = record(dest, prefix + "-scope.xml.gz", link, raw, scope(raw))
    return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "destination", type=Path, help="A new directory outside this edition"
    )
    dest = parser.parse_args().destination.resolve()
    if dest == DATA or DATA in dest.parents:
        parser.error("Preserve the published captures. Fetch to a separate directory.")
    dest.mkdir(parents=True, exist_ok=False)
    manifest = {"quarterly": {}}
    for quarter in QUARTERS:
        manifest["quarterly"][quarter] = release(dest, quarter)
        print(quarter, "retrieved", flush=True)
    manifest["annual"] = release(dest, None)
    raw = fetch(TNA)
    manifest["types"] = record(dest, "tna-2025.xml.gz", TNA, raw, by_type(raw))
    (dest / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
