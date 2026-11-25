"""Index field-level references. Cache descriptive metadata without treating titles as verification."""

import hashlib
import json
import re
import subprocess
import concurrent.futures
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def key(url):
    return hashlib.sha256(url.encode()).hexdigest()[:12]


def citations():
    usage = {}

    def add(url, where):
        if not url.startswith(("https://", "http://")):
            raise ValueError(url)
        usage.setdefault(url, set()).add(where)

    for file in sorted((ROOT / "research").glob("*/data.json")):
        d = json.loads(file.read_text())
        for group in ["areas", "dossiers", "drafts"]:
            for item in d[group]:
                for url in item["sources"]:
                    add(url, item.get("id") or item["name"])
    for file in sorted((ROOT / "research/chapters").glob("*.md")):
        for url in re.findall(r"\]\((https?://[^)\s]+)\)", file.read_text()):
            add(url, file.stem)
    for file in sorted((ROOT / "research/reviews").glob("*.json")):
        for item in json.loads(file.read_text()):
            for url in item.get("sources", []):
                add(url, item["id"] + " review")
    return usage


def metadata(url):
    parts = urlsplit(url)
    host = parts.hostname or ""
    path = parts.path.strip("/").split("/")
    if host.endswith("legislation.gov.uk") and len(path) >= 3 and path[1].isdigit():
        # Official document title from XML plus precise locator from the registered link.
        resource = (
            "https://www.legislation.gov.uk/"
            + "/".join(path[:3])
            + "/introduction/data.xml"
        )
        title = legtitle(resource) or " ".join(path[:3])
        loc = " / ".join(path[3:])
        return (title + (" · " + loc if loc else ""), "Legislative text")
    fallback = (
        unescape(path[-1] or path[-2] if len(path) > 1 else host)
        .replace("-", " ")
        .replace("_", " ")
        .strip()
    )
    if url.lower().endswith(".pdf"):
        return (fallback, "Document")
    try:
        out = subprocess.run(
            ["curl", "-fLsS", "--max-time", "15", "--max-filesize", "9000000", url],
            capture_output=True,
            check=True,
        ).stdout.decode("utf-8", "replace")
        m = re.search(r"<title[^>]*>(.*?)</title>", out, re.S | re.I)
        if m:
            fallback = " ".join(unescape(m[1]).split())
    except subprocess.SubprocessError:
        pass
    return fallback or host, "Publication"


from functools import lru_cache


@lru_cache(None)
def legtitle(url):
    try:
        b = subprocess.check_output(
            ["curl", "-fLsS", "--max-time", "12", url], stderr=subprocess.DEVNULL
        )
        return " ".join(
            (
                ET.fromstring(b).findtext(".//{http://purl.org/dc/elements/1.1/}title")
                or ""
            ).split()
        )
    except (ValueError, ET.ParseError, subprocess.SubprocessError):
        return ""


def main():
    file = ROOT / "data/sources.json"
    usage = citations()
    cache = {r["url"]: r for r in json.loads(file.read_text())} if file.exists() else {}
    needed = sorted(usage.keys() - cache.keys())
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        for url, (title, kind) in zip(needed, pool.map(metadata, needed)):
            cache[url] = dict(
                id=key(url),
                title=title,
                kind=kind,
                url=url,
                publisherHost=urlsplit(url).netloc,
            )
    overrides = {}
    for field in sorted((ROOT / "research").glob("*/data.json")):
        for item in json.loads(field.read_text()).get("sources", []):
            if isinstance(item, dict) and "pin" in item:
                overrides[item["url"]] = item["title"] + " · " + item["pin"]
    curated = {
        "hmz008": "The Drafters’ Dance: The Complexity of Drafting Legislation and the Limitations of Plain Language and Good Law Initiatives",
        "10607.htm": "Democracy Denied? · Delegated powers and disguised legislation",
        "SN07156.pdf": "House of Commons Library · Consolidation Bills",
        "2024-07-01.pdf": "New Zealand Legislation Act 2019 · version at 1 July 2024",
        "ic-296282-r4l3.pdf": "ICO decision IC-296282-R4L3 · outstanding internal review",
        "ic-320999-s0r4.pdf": "ICO decision IC-320999-S0R4 · Cardiff Council",
        "nilc_annual_report_2012-13.pdf": "Northern Ireland Law Commission annual report 2012–13",
        "1454.html": "Pantellerisco v Secretary of State for Work and Pensions [2021] EWCA Civ 1454",
        "lloyds-1.htm": "Office of Fair Trading v Lloyds TSB Bank plc · House of Lords judgment",
        "uksc_2011_0182_judgment_9be2bb232f.pdf": "R (Alvi) v Secretary of State for the Home Department [2012] UKSC 33",
        "49556_Cm_9059_Law_Commission_Accessible_WEB.pdf": "Statute Law Repeals · Twentieth Report, Cm 9059",
        "LordsChamber": "House of Lords · Guard Dogs Act, 20 June 1978",
    }
    for url in usage:
        row = cache[url]
        row["title"] = overrides.get(
            url, curated.get(urlsplit(url).path.split("/")[-1], row["title"])
        )
        if (
            "caselaw.nationalarchives.gov.uk" in url
            or "supremecourt.uk/" in url
            or "bailii.org/" in url
        ):
            row["kind"] = "Judgment or case record"
        if (
            "ico.org.uk/action-weve-taken/decision-notices/" in url
            or "/decision-notices/" in url
        ):
            row["kind"] = "Regulatory decision"
        if "legislation.gov.uk/ukpga/Geo6/" in url:
            row["kind"] = "Legislative text"
    rows = [dict(cache[url], usedBy=sorted(usage[url])) for url in sorted(usage)]
    file.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
    print(len(rows), "registered links")


if __name__ == "__main__":
    main()
