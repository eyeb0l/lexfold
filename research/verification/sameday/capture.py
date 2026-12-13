"""Optional new observations, stored outside either measurement."""
from datetime import datetime, timezone
import gzip
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import time
from urllib.parse import urljoin

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = "https://www.legislation.gov.uk/"


def collect(out):
    if out.resolve().is_relative_to(ROOT):
        raise ValueError("Choose a fresh destination outside the publication")
    out.mkdir(parents=True, exist_ok=True)
    file = out / "manifest.json"
    records = json.loads(file.read_text()) if file.exists() else {}
    for item in json.loads((ROOT / "data/analysis.json").read_bytes())["summary"]:
        name = item["id"].replace("/", "-") + ".xml"
        url = BASE + item["id"] + "/2025-01-01/data.xml"
        if item["source"] != url:
            raise ValueError("Pinned collection changed")
        if name in records:
            if records[name]["url"] != url:
                raise ValueError("Previous record belongs to another address")
            continue
        chain = []
        for _ in range(4):
            if chain or records:
                time.sleep(5.1)
            if not url.startswith(BASE):
                raise ValueError("Unexpected redirect")
            reply = subprocess.run([
                "curl", "--silent", "--show-error", "--max-time", "100", "--max-filesize", "48000000",
                "--proto", "=https", "--user-agent", "LexfoldResearch/1.0 (same date comparison)",
                "--write-out", "\n%{http_code}\n%{redirect_url}", url], capture_output=True)
            raw, code, redirect = reply.stdout.rsplit(b"\n", 2)
            status = int(code)
            stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
            chain.append({"url": url, "http": status, "observed": stamp})
            if status in (403, 429, 503):
                raise SystemExit("Publisher restriction")
            if not redirect or not 300 <= status < 400:
                break
            url = urljoin(url, redirect.decode())
        else:
            raise ValueError("Too many redirects")
        row = dict(url=item["source"], effective=url, http=status, observed=stamp, chain=chain)
        if reply.returncode or status != 200:
            row["failure"] = reply.stderr.decode() or "HTTP " + str(status)
        else:
            digest = sha256(raw).hexdigest()
            row.update(sha256=digest, bytes=len(raw))
            if digest != item["sha256"]:
                row["file"] = name + ".gz"
                (out / row["file"]).write_bytes(gzip.compress(raw, mtime=0))
            else:
                row["reuse"] = "data/raw/" + name + ".gz"
        records[name] = row
        file.write_text(json.dumps(records, indent=2, sort_keys=True) + "\n")
        print(len(records), name, status, row.get("failure", "same" if "reuse" in row else "different"),
              flush=True)


if __name__ == "__main__":
    collect(Path(sys.argv[1]))
