"""Read the small legislative archive without fetching anything or executing its HTML."""
from __future__ import annotations

from hashlib import sha256
from html import unescape
from pathlib import Path
import gzip
import json
import re
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent / "statutes"
MANIFEST = "7146865b50157a838a8141ca0d8cd25c676bab299d3f4770ce5c57390734b149"


def condition(text):
    """Isolate the extra condition in article 5(2) of the dated print, excluding the F1 marker."""
    if "Point in Time (06/03/2025)" not in text:
        raise ValueError("Check the date of the Order")
    intros = re.findall(r'<p class="LegP2ParaText">(.*?)</p>', text, re.S)
    two, three = [" ".join(unescape(re.sub(r"<[^>]*>", "", s)).split())
                  for s in intros[:2]]
    prefix, comma, extra = two.removeprefix("(2 )F1 ").partition(", ")
    if (not comma or not extra.startswith("where a question ")
            or not extra.endswith("judicial authority—")
            or three != "(3) " + prefix + ",—"):
        raise ValueError("Check the introductory words to article 5(2) and (3)")
    part = extra.removesuffix("—")
    if len(part.split()) != 32 or text.count(part) != 1:
        raise ValueError("Check the scope of the question condition")
    return "".join(char for char in part if char.isalnum())


def archive(sources):
    manifest = (HERE / "manifest.json").read_bytes()
    if sha256(manifest).hexdigest() != MANIFEST:
        raise ValueError("Legislative manifest changed")
    receipts = json.loads(manifest)
    inputs = {v["receipt"]: v["url"] for v in sources.values() if v["access"] == "receipt"}
    if inputs != {k: v["url"] for k, v in receipts.items()}:
        raise ValueError("Check legislative source URLs")
    content = {}
    for key, receipt in receipts.items():
        data = gzip.decompress((HERE / receipt["file"]).read_bytes())
        if not (receipt["http"] == 200 and receipt["url"] == receipt["effective"]
                and receipt["file"] == key + ".gz"
                and sha256(data).hexdigest() == receipt["sha256"]):
            raise ValueError(f"Damaged legislative receipt for {key}")
        if key.endswith(".html"):
            content[key] = data.decode("utf-8")
        elif not data.startswith(b"%PDF-"):
            raise ValueError(f"Not a PDF for {key}")
    if urlsplit(sources["ni-made"]["url"]).path not in content["2.html"]:
        raise ValueError("The as-made page does not link to the scan")
    for key, anchor, phrase in (("4.html", "section-13-1", "substantial ground"),
                                ("5.html", "section-55-1", "revoke the order"),
                                ("8.html", "section-6-2", "treated as taking place")):
        section = content[key].partition(f'id="{anchor}"')[2].partition("</p>")[0]
        if phrase not in section:
            raise ValueError(f"Check {anchor}")
    return condition(content["1.html"])
