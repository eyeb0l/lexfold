"""Capture fresh paired CLML responses. The published edition is immutable by default."""

import argparse
import gzip
import hashlib
import json
import re
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
HOST = "https://www.legislation.gov.uk/"
DATES = ("2025-01-01", "2026-12-01")
FIELDS = ("housing", "information", "work", "institutions")
# Additional texts for checking the case notes and controls. Never sample observations.
CONTROLS = (
    "ukpga/2026/24/enacted",
    "ukpga/2026/24/schedule/paragraph/4/2026-12-01",
    "ukpga/2023/32/section/33C/2026-12-01",
    "ukpga/2023/32/section/33D/2026-12-01",
    "ukpga/2023/32/section/33E/2026-12-01",
    "ukpga/2023/32/section/33F/2026-12-01",
    "ukpga/2023/32/schedule/9/2026-12-01",
    "ukpga/2000/11/section/5/2026-12-01",
    "ukpga/2000/11/section/7/2026-12-01",
    "ukpga/2011/23/schedule/3/2026-12-01",
    "ukpga/2015/6/schedule/4/2026-12-01",
    "asc/2024/3/section/20/enacted",
    "asc/2024/3/section/20/enacted/welsh",
    "asc/2024/3/section/20/2026-12-01/welsh",
    "asc/2024/3/schedule/3/paragraph/15/enacted",
    "asc/2024/3/schedule/3/paragraph/15/enacted/welsh",
    "asc/2024/3/schedule/3/paragraph/15/2026-12-01/welsh",
    "asc/2023/3/section/11/2026-12-01",
    "asc/2023/3/section/11/2026-12-01/welsh",
    "asc/2023/3/section/88/2026-12-01/welsh",
    "asc/2023/3/section/161/2026-12-01",
    "asc/2023/3/section/161/2026-12-01/welsh",
    "wsi/2025/698/article/3/made",
    "wsi/2025/1160/article/5/made",
    "uksi/2026/325/made",
    "wsi/2022/250/regulation/4/made",
    "uksi/2026/437/regulation/2/made",
    "uksi/2024/959/regulation/2/made",
    "ukpga/2025/26/section/26/enacted",
    "ukpga/2025/26/schedule/6/paragraph/11/enacted",
    "uksi/2026/421/regulation/2/made",
    "ukpga/2025/18/section/78/enacted",
    "uksi/2024/1303/made",
    "ukpga/2023/54/section/119/enacted",
    "ukpga/2023/54/schedule/11/paragraph/5/enacted",
    "uksi/2024/716/schedule/2026-12-01",
    "uksi/2024/716/regulation/6/2026-12-01",
    "uksi/2015/102/regulation/26/2025-02-23",
    "uksi/2015/102/regulation/33/2025-02-23",
    "uksi/2015/102/regulation/34/2025-02-23",
    "uksi/2015/102/regulation/51/2025-02-23",
    "uksi/2015/102/schedule/4A/2025-02-23",
    "uksi/2025/1337/made",
    "uksi/2026/297/made",
    "ukpga/2025/18/section/88/enacted",
    "ukpga/2025/18/section/88/2026-12-01",
    "uksi/2025/996/made",
    "ukpga/2018/12/section/78A/2026-12-01",
    "ukpga/2018/12/section/45/2026-12-01",
    "asp/2002/13/section/38/2025-01-01",
    "asp/2002/13/section/38/2026-12-01",
    "ssi/2004/520/regulation/11/2025-01-01",
    "ssi/2004/520/regulation/11/2026-12-01",
    "uksi/2005/2042/regulation/45/2025-01-01",
    "uksi/2005/2042/regulation/45/2026-12-01",
    "ssi/2005/494/regulation/39/2025-01-01",
    "ssi/2005/494/regulation/39/2026-12-01",
    "ukpga/2025/18/section/70/enacted",
    "uksi/2026/82/made",
    "ukpga/2018/12/section/45/2025-01-01",
    "uksi/2026/360/made",
    "uksi/2026/746/made",
    "uksi/2026/360/regulation/1/2026-12-01",
)
AGENT = "LexfoldResearch/1.0 (UK legislation; paired point-in-time XML comparison)"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"


def sample():
    """Take the union first, retaining every citation owner without reweighting."""
    owners = {}
    for field in FIELDS:
        source = HERE.parent / field / "data.json"
        fields = json.loads(source.read_text(encoding="utf-8"))
        for kind in ("drafts", "dossiers", "areas"):
            for row in fields[kind]:
                for url in row["sources"]:
                    if not (url.startswith(HOST) and url.endswith("/" + DATES[0])):
                        continue
                    key = url.removeprefix(HOST).rsplit("/", 1)[0]
                    if not re.fullmatch(r"[a-z]+/\d+/\d+/(?:[a-z]+/[\w.]+/?)+", key):
                        raise ValueError(f"Unexpected locator: {url}")
                    uses = owners.setdefault(key, {"drafts": [], "dossiers": [], "areas": []})
                    owner = row["name" if kind == "areas" else "id"]
                    if owner not in uses[kind]:
                        uses[kind].append(owner)
    return {k: {name: sorted(v) for name, v in uses.items()}
            for k, uses in sorted(owners.items())}


def download(key, destination):
    """Record identities and XML digests, including failures instead of silent omission."""
    url = HOST + key + "/data.xml"
    with tempfile.TemporaryDirectory() as td:
        target = Path(td) / "response"
        request = subprocess.run(
            ["curl", "--silent", "--show-error", "--location", "--max-redirs", "4",
             "--proto", "=https", "--max-time", "50", "--user-agent", AGENT,
             "--output", str(target), "--write-out", "%{http_code} %{url_effective}", url],
            capture_output=True, text=True, check=False,
        )
        observed = datetime.now(timezone.utc).isoformat(timespec="seconds")
        code, _, final = request.stdout.strip().partition(" ")
        receipt = {"url": url, "observed": observed, "http": int(code or 0)}
        if final and final != url:
            receipt["resolved"] = final
        if request.returncode:
            return {**receipt, "failure": f"curl exited {request.returncode}"}
        if code != "200":
            return {**receipt, "failure": f"HTTP {code}"}
        raw = target.read_bytes()
        try:
            root = ET.fromstring(raw)
        except ET.ParseError:
            return {**receipt, "failure": "Unparseable XML"}
        if root.tag != LEG + "Legislation":
            return {**receipt, "failure": "Unexpected XML format"}
        name = key.replace("/", "-") + ".xml.gz"
        (destination / name).write_bytes(gzip.compress(raw, mtime=0))
        return {**receipt, "file": name, "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New directory or unfinished capture")
    parser.add_argument("--controls", action="store_true", help="Case study checks only")
    parser.add_argument("--retry-failed", action="store_true",
                        help="Retry failed requests once, retaining previous receipts")
    parsed = parser.parse_args()
    capture = parsed.destination.resolve()
    if capture in (HERE / "evidence", HERE / "controls"):
        parser.error("Use a separate directory for a new observation.")
    capture.mkdir(exist_ok=True, parents=True)
    manifest = capture / "manifest.json"
    data = json.loads(manifest.read_text()) if manifest.exists() else {}
    owners = sample()
    keys = [f"{k}/{d}" for k in sorted(owners, key=lambda k: (not owners[k]["drafts"], k))
            for d in DATES]
    if parsed.controls:
        keys = CONTROLS
    if set(data) - set(keys):
        parser.error("Destination has evidence outside this study.")
    for n, key in enumerate(keys, 1):
        previous = data.get(key)
        if previous and not (parsed.retry_failed and previous.get("failure")):
            continue
        if data:
            # https://www.legislation.gov.uk/robots.txt when this edition was gathered.
            time.sleep(5)
        data[key] = download(key, capture)
        if previous:
            history = previous.pop("previous", [])
            data[key]["previous"] = [*history, previous]
        temporary = manifest.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
        temporary.replace(manifest)
        print(n, len(keys), key, data[key].get("failure", "captured"), flush=True)
        if data[key]["http"] in (429, 503):
            raise SystemExit("Collection stopped in response to publisher status.")


if __name__ == "__main__":
    main()
