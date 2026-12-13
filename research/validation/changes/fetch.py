"""Optional fresh comparison. Never overwrite the edition's evidence."""

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "changes"))
from collect import download  # noqa: E402

# Time in force, control over the consent, corrective power and the Welsh
# words used where authorisation is actually conferred.
KEYS = (
    "ukpga/2023/32/section/96/2026-12-01",
    "asc/2024/3/section/141/2026-12-01",
    "asc/2024/3/section/141/2026-12-01/welsh",
    "asc/2024/3/section/144/2026-12-01",
    "asc/2024/3/section/144/2026-12-01/welsh",
    "asc/2024/3/section/147/enacted",
    "asc/2024/3/section/20/2026-12-01",
    "asc/2024/3/section/61/2026-12-01",
    "asc/2024/3/section/61/2026-12-01/welsh",
    "asc/2024/3/section/146/2026-12-01",
    "asc/2023/3/section/89/2026-12-01/welsh",
    "asc/2023/3/section/12/2026-12-01/welsh",
    "asc/2023/3/section/89/2026-12-01",
    "asc/2023/3/section/12/2026-12-01",
    "asc/2023/3/section/13/2026-12-01/welsh",
    "asc/2023/3/section/13/2026-12-01",
    "asc/2023/3/section/162/2026-12-01/welsh",
    "asc/2023/3/section/162/2026-12-01",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New local directory")
    destination = parser.parse_args().destination
    if destination.resolve() == HERE / "evidence":
        parser.error("Choose a new directory for the comparison.")
    destination.mkdir(exist_ok=False, parents=True)
    manifest = {}
    for index, key in enumerate(KEYS):
        if index:
            time.sleep(5)
        receipt = download(key, destination)
        manifest[key] = receipt
        (destination / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n"
        )
        print(key, receipt.get("failure", receipt["http"]), flush=True)
    if any("failure" in row for row in manifest.values()):
        raise SystemExit("Check capture failures before using this comparison.")


if __name__ == "__main__":
    main()
