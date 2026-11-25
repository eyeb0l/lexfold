"""Check registered source transport and document identity. Does not certify legal propositions."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html import unescape
import json
import re
import subprocess
import threading
import argparse
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from sources import ROOT, citations

LOCKS = {}
RESULT = ROOT / "docs/source-access.json"


def get(url):
    # Curl writes transport metadata after content. Never execute a response.
    result = subprocess.run(
        [
            "curl",
            "-sSL",
            "--max-time",
            "18",
            "--max-redirs",
            "6",
            "--max-filesize",
            "36000000",
            "-w",
            "\n%{json}",
            url,
        ],
        capture_output=True,
    )
    body, _, tail = result.stdout.rpartition(b"\n")
    try:
        info = json.loads(tail)
    except ValueError:
        info = {}
    return body, dict(
        http=info.get("http_code", 0),
        final=info.get("url_effective", url),
        curl_exit=result.returncode,
    )


def clean_title(page):
    match = re.search(r"<title\b[^>]*>(.*?)</title\s*>", page, re.I | re.S)
    if not match:
        return ""
    return " ".join(unescape(re.sub("<[^>]*>", " ", match[1])).split())


def verify(url):
    parsed = urlsplit(url)
    with LOCKS[parsed.netloc]:
        body, info = get(url)
        row = dict(url=url, http=info["http"], status="accessible")
        if info["final"] != url:
            row["resolved_url"] = info["final"]
        if info["curl_exit"]:
            row["curl_exit"] = info["curl_exit"]
        page = body.decode("utf-8", "replace") if not body.startswith(b"%PDF") else ""
        title = clean_title(page)
        if title:
            row["title"] = title[:350]
        if (
            info["http"] >= 400
            or info["curl_exit"]
            or info["http"] == 0
            or not body.strip()
        ):
            row["status"] = "transport-restricted-or-unavailable"
        elif re.search(
            "Just a moment|Page not found|Oh noes|Access denied|Security check|blocked",
            title,
            re.I,
        ):
            row["status"] = "interstitial"
        elif parsed.path.endswith(".pdf"):
            row["status"] = (
                "pdf-signature-verified"
                if body.startswith(b"%PDF")
                else "inspect-format"
            )
        if (
            parsed.hostname == "www.legislation.gov.uk"
            and row["status"] == "accessible"
        ):
            if parsed.path.endswith("data.feed"):
                atom = ET.fromstring(body)
                row["identity"] = atom.findtext("{*}id") or atom.findtext("{*}title")
                return row
            if parsed.path.endswith("/data.xml"):
                xml = body
            else:
                xml, _ = get(url.rstrip("/") + "/data.xml")
            try:
                root = ET.fromstring(xml)
            except ET.ParseError:
                row["status"] = "verify-xml-manually"
                return row
            identity = (
                root.findtext(".//{http://purl.org/dc/elements/1.1/}identifier") or ""
            )
            row["xml_identifier"] = identity
            found = urlsplit(identity).path.rstrip("/")
            expected = parsed.path.removesuffix("/data.xml").rstrip("/")
            if found == expected:
                row["status"] = "xml-locator-matched"
            elif found == expected + "/contents" or found + "/contents" == expected:
                row["status"] = "xml-contents-locator-matched"
            else:
                row["status"] = "inspect-xml-identity"
        return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--sync",
        action="store_true",
        help="Check newly cited URLs, keeping earlier audit timestamps for retained URLs",
    )
    incremental = parser.parse_args().sync
    prior = {}
    if RESULT.exists():
        prior = {r["url"]: r for r in json.loads(RESULT.read_text()).get("sources", [])}
    citations_at_start = citations()
    for u in citations_at_start:
        LOCKS.setdefault(urlsplit(u).netloc, threading.BoundedSemaphore(2))
    with ThreadPoolExecutor(max_workers=6) as executor:
        to_check = (
            sorted(citations_at_start.keys() - prior.keys())
            if incremental
            else sorted(citations_at_start)
        )
        checked = list(executor.map(verify, to_check))
    checked_now = datetime.now(timezone.utc).isoformat()
    for row in checked:
        row["checked_utc"] = checked_now
    rows = checked + (
        [prior[u] for u in sorted(citations_at_start.keys() & prior.keys())]
        if incremental
        else []
    )
    rows.sort(key=lambda r: r["url"])
    for r in rows:
        if r["status"] not in (
            "xml-locator-matched",
            "xml-contents-locator-matched",
            "accessible",
            "pdf-signature-verified",
        ):
            print(
                r["status"],
                r["http"],
                r["url"],
                r.get("xml_identifier", ""),
                flush=True,
            )
    for r in rows:
        if "judgement" in prior.get(r["url"], {}):
            r["judgement"] = prior[r["url"]]["judgement"]
    result = dict(
        checked_utc=datetime.now(timezone.utc).isoformat(),
        scope="Distinct URLs from citations(). Direct GET; dated legislation checked against CLML dc:identifier, except where a review judgement records an alternative. Transport and identity do not certify legal effect. Editorial judgements describe the inspected audit and need review if rerun.",
        distinct_urls=len(rows),
        sources=rows,
    )
    RESULT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
