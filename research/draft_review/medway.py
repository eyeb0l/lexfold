"""Optional new observation of the Commissioner's notice. Never used by the offline tests."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess

URL = "https://ico.org.uk/media2/migrated/decision-notices/2013760/fer0655721.pdf"


def receipt():
    import pypdf

    raw = subprocess.check_output([
        "curl", "--fail", "--silent", "--show-error", "--max-time", "40", "--proto", "=https",
        "--max-filesize", "4000000", "--user-agent", "LexfoldResearch/1.0 (draft comparisons)", URL,
    ])
    reader = pypdf.PdfReader(BytesIO(raw))
    front = " ".join(reader.pages[0].extract_text().split())
    for term in ("FER0655721", "20 March 2017", "Medway Council"):
        if term not in front:
            raise ValueError("Check the notice identity")
    page = " ".join(reader.pages[3].extract_text().split())
    matches = re.findall(r" (24\. In this case,.*? 25\. As the Council.*?regulation 11\(4\)\.) ", page)
    if len(matches) != 1:
        raise ValueError("Reinspect the wording on page 4")
    passage = matches[0]
    return dict(url=URL, observed=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                sha256=sha256(raw).hexdigest(), bytes=len(raw), pypdf=pypdf.__version__,
                page=4, normalised_page_sha256=sha256(page.encode()).hexdigest(),
                paragraphs="24–25", extract=passage, extract_sha256=sha256(passage.encode()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New JSON file in an existing directory")
    args = parser.parse_args()
    data = receipt()
    with args.destination.open("x", encoding="utf-8") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=2)
        fp.write("\n")
