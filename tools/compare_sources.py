"""Capture short extracts of Crown legislative text for the seven draft comparisons."""

import gzip, hashlib, json, subprocess
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
# Select specific elements; the link opens the surrounding provision and annotations.
ITEMS = {
    "HOU-D1": (
        "ukpga/2019/4/schedule/2/paragraph/7/2025-01-01",
        "schedule-2-paragraph-7",
        "Original deeming rule",
    ),
    "PLN-D1": (
        "uksi/2001/24/article/2/made",
        "article-2",
        "Transfer of the recording function",
    ),
    "DR-INF-01": (
        "uksi/2004/3391/regulation/11/2025-01-01",
        "regulation-11-4",
        "Time for the authority to notify",
    ),
    "DR-CON-01": (
        "ukpga/2015/15/section/22/2025-01-01",
        "section-22-8",
        "When the waiting period begins and ends",
    ),
    "TX-D1": (
        "uksi/2008/838/regulation/2/made",
        "regulation-2",
        "Amendment of the monetary threshold",
    ),
    "CJ-D1": (
        "uksi/2011/88/rule/4/made",
        "article-4-p",
        "Instruction specifying the insertion point",
    ),
    "DR-SENT-01": (
        "ukpga/2020/17/section/2/2025-01-01",
        "section-2-3",
        "A subsequent deemed conviction",
    ),
}


def main():
    out = {}
    for key, (path, ident, label) in ITEMS.items():
        url = "https://www.legislation.gov.uk/" + path
        raw = subprocess.check_output(
            ["curl", "-fsSL", "--max-time", "25", url + "/data.xml"]
        )
        root = ET.fromstring(raw)
        node = root.find('.//*[@id="' + ident + '"]')
        if node is None:
            print(
                key,
                "missing",
                ident,
                [n.get("id") for n in root.iter() if n.get("id")][:25],
            )
            continue
        value = " ".join(" ".join(node.itertext()).split())
        out[key] = {
            "label": label,
            "source": url,
            "anchor": ident,
            "text": value,
            "xml_sha256": hashlib.sha256(raw).hexdigest(),
        }
    print(json.dumps(out, ensure_ascii=False, indent=1))
    (ROOT / "data/comparisons.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    main()
