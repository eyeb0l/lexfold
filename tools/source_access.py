"""Check registered source transport and document identity. Does not certify legal propositions."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html import unescape
import json
import re
import subprocess
import time
import hashlib
import threading
import argparse
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from sources import ROOT, citations
from receipts import observations, consultations

LOCKS = {}
DELAYS = {"www.legislation.gov.uk": 5, "ico.org.uk": 6}
LAST_REQUEST = {}
RESULT = ROOT / "docs/source-access.json"


def get(url):
    host = urlsplit(url).hostname
    if host in DELAYS:
        due = LAST_REQUEST.get(host, 0.0) + DELAYS[host] - time.monotonic()
        if due > 0:
            time.sleep(due)
    # Curl writes transport metadata after content. Never execute a response.
    result = subprocess.run(
        [
            "curl",
            "-sSL", "--proto", "=https", "--user-agent",
            "LexfoldResearch/1.0 (citation validation of published UK legal research)",
            "--max-time",
            "48",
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
    if host in DELAYS:
        LAST_REQUEST[host] = time.monotonic()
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
        if row["status"] in {"accessible","pdf-signature-verified"}:
            row["sha256"]=hashlib.sha256(body).hexdigest()
        if (
            parsed.hostname == "www.legislation.gov.uk" and re.match(r"^/[a-z]+/\d+/",parsed.path)
            and row["status"] == "accessible"
        ):
            if parsed.path.endswith("data.feed"):
                atom = ET.fromstring(body)
                row["identity"] = atom.findtext("{*}id") or atom.findtext("{*}title")
                return row
            if parsed.path.endswith("/data.xml"):
                xml = body
            else:
                xml_url=parsed._replace(path=parsed.path.rstrip("/")+"/data.xml",query="",fragment="")
                xml, _ = get(xml_url.geturl())
            try:
                root = ET.fromstring(xml)
            except ET.ParseError:
                row["status"] = "verify-xml-manually"
                return row
            identity = (
                root.findtext(".//{http://purl.org/dc/elements/1.1/}identifier") or ""
            )
            row["xml_identifier"] = identity
            row["instrument_title"]=" ".join(root.findtext(".//{http://purl.org/dc/elements/1.1/}title", "").split())
            found = urlsplit(identity).path.rstrip("/")
            expected = parsed.path.removesuffix("/data.xml").rstrip("/")
            if found == expected:
                row["status"] = "xml-locator-matched"
            elif found == expected + "/contents" or found + "/contents" == expected:
                row["status"] = "xml-contents-locator-matched"
            else:
                row["status"] = "inspect-xml-identity"
        return row


def request(url):
    row=verify(url)
    row["checked_utc"]=datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(row["http"],row["status"],url,flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync",action="store_true",help="Reuse archived XML and earlier checks for retained URLs")
    parser.add_argument("--offline",action="store_true",help="Use existing observations only. Never issue network requests.")
    args=parser.parse_args()
    prior={}
    if RESULT.exists():
        prior={r["url"]:r for r in json.loads(RESULT.read_text())["sources"]}
    usage=citations()
    keep=consultations()
    if args.sync or args.offline:
        keep.update(prior)
        keep.update(observations())
    to_check=sorted(usage.keys()-keep.keys())
    if args.offline and to_check:
        raise SystemExit(f"Missing receipts for {len(to_check)} sources, starting with {to_check[0]}")
    for u in to_check:
        host=urlsplit(u).netloc
        LOCKS.setdefault(host,threading.BoundedSemaphore(1 if host in DELAYS else 2))
    # Keep other publishers moving while the single legislative queue is paced.
    to_check.sort(key=lambda u:urlsplit(u).hostname=="www.legislation.gov.uk")
    with ThreadPoolExecutor(max_workers=5) as executor:
        for row in executor.map(request,to_check):
            keep[row["url"]]=row
    rows=[keep[u] for u in sorted(usage)]
    for r in rows:
        old=prior.get(r["url"],{})
        if (old.get("judgement") and old["status"]==r["status"]
                and old.get("xml_identifier")==r.get("xml_identifier")
                and old.get("resolved_url")==r.get("resolved_url")):
            r["judgement"]=old["judgement"]
    result = dict(
        checked_utc=max(r["checked_utc"] for r in rows),
        scope=("Distinct citation addresses without fragments. Each row has its own date. "
               "Archived matches use the XML response at the stated path, verified against its digest and dc:identifier. "
               "Reading-only entries identify a consulted text without a direct HTTP check. The Supreme Court study retains projected data and digests, without the full reasons. XML checks are identified separately. "
               "An accessible locator does not establish legal effect or which version was in force."),
        distinct_urls=len(rows), sources=rows,
    )
    RESULT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    print(f"Checked {len(rows)} source entries. Made {len(to_check)} new checks.")


if __name__=="__main__":
    main()
