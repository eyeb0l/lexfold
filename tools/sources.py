"""Build the citation register offline. Network observations live in source_access.py."""
from __future__ import annotations

import argparse
import hashlib
import json
import re

import implementation
from urllib.parse import urlsplit, urldefrag, unquote

from library import ROOT, RESEARCH, chapter_files, read, reassessments, draft_reviews, draft_baselines
from publisher import full_date, md
from pointers import origins
import quotations
import annotations
import direction_reader
import report_entries
import notices
import shared
from receipts import observations


def key(url):
    return hashlib.sha256(url.encode()).hexdigest()[:12]


def cited_links(text):
    for token in md.parse(text):
        for item in token.children or ():
            if item.type == "link_open":
                link = item.attrGet("href")
                if link.startswith(("http://","https://")):
                    yield link


def citations():
    """Keep individual pinpoints in the reading pages. Index each document once."""
    usage = {}
    def add(url, where):
        if not url.startswith(("https://", "http://")):
            raise ValueError(url)
        usage.setdefault(urldefrag(url).url, set()).add(where)
    for file in sorted(RESEARCH.glob("*/data.json")):
        d = read(file)
        for group in ["areas", "dossiers", "drafts"]:
            for item in d[group]:
                for url in item["sources"]:
                    add(url, item.get("id") or item["name"])
    for key,note in (reassessments() | draft_reviews()).items():
        for source in note["sources"]:
            add(source["url"],key+" reassessment")
    for key,comparison in draft_baselines().items():
        for source in comparison["extracts"] + comparison["later_sources"]:
            add(source["url"],key+" source law")
    for chapter, _, _, file in chapter_files():
        for url in cited_links(file.read_text()):
            add(url,chapter)
    for file in sorted((RESEARCH/"reviews").glob("*.json")):
        for item in read(file):
            for url in item["sources"]:
                add(url, item["id"] + " review")
    authority = read(RESEARCH/"authority/records.json")
    for h in authority["histories"]:
        for event in h["events"]:
            for passage in event["evidence"]:
                add(passage["href"],"histories#"+event["id"])
    for study in read(RESEARCH/"formal/results.json")["studies"]:
        for source in study["sources"]:
            add(source["url"],"rules#"+study["id"])
    for row in read(RESEARCH/"changes/results.json")["rows"]:
        for date in ("before_url","after_url"):
            add(row[date],"comparison#"+row["id"])
    for item in read(RESEARCH/"verification/intervals/destinations/results.json")["rows"]:
        add(item["host"], "van")
        add(item["enacted"]["url"], "van")
    for row in read(RESEARCH/"judgments/results.json")["records"]:
        for address in [*row["html"],row["pdf"]]:
            add(address,"decisions#uksc-"+row["key"])
    for row in read(RESEARCH/"judgments/whole/review/results.json")["records"]:
        if row.get("additional"):
            add(row["additional"],"readings#"+row["id"])
    documents=read(RESEARCH/"judgments/papers.json")["documents"]
    for citation in read(RESEARCH/"judgments/whole/editions/context/observations.json")["dates"]:
        add(documents[citation]["case"]["url"],"editions")
    for row in read(RESEARCH/"judgments/whole/editions/context/sources.json").values():
        add(row["url"],"editions")
    for row in read(RESEARCH/"judgments/statutes/results.json")["records"]:
        origin="authorities#"+row["id"]
        for link in (row["pdf"],row["html"]):
            add(link,origin)
        for step in row["provisions"]:
            for s in step["texts"] + step["instructions"]:
                add(s["url"],origin)
    for origin,_,urls in origins():
        for link in urls:
            add(link,origin)
    for module in (quotations, annotations, shared, implementation, direction_reader, report_entries, notices):
        for origin,_,urls in module.origins():
            for link in urls:
                add(link,origin)
    return usage


def legislation_locator(url):
    """Spell out provision and date, preserving the source's original case."""
    path = urlsplit(url).path.strip("/").split("/")
    if len(path)<3 or "pdfs" in path:
        return ""
    if path[1].isdigit():
        fields = path[3:]
    elif (len(path)>=4 and path[0]=="ukpga" and re.fullmatch(r"[A-Z][A-Za-z0-9]+",path[1])
          and re.fullmatch(r"[0-9]+(?:-[0-9]+)*",path[2]) and path[3].isdigit()):
        # A regnal citation has another path component, e.g. 15 & 16 Geo. 6
        # and 1 Eliz. 2 c. 52 (Prison Act 1952).
        fields = path[4:]
    else:
        return ""
    extra=[]
    if fields and fields[-1]=="data.xml":
        extra.append("XML")
        fields.pop()
    if fields and fields[-1] in {"welsh","english"}:
        extra.insert(0,fields.pop().capitalize()+" text")
    if fields and re.fullmatch(r"\d{4}-\d\d-\d\d",fields[-1]):
        extra.insert(0,full_date(fields.pop()))
    if fields and fields[-1] in {"enacted","made"}:
        extra.insert(0,"as "+fields.pop())
    return " · ".join(([" ".join(fields)] if fields else [])+extra)


def registry():
    usage = citations()
    source_file=ROOT/"data/sources.json"
    prior={r["url"]:r for r in read(source_file)} if source_file.exists() else {}
    access={r["url"]:r for r in read(ROOT/"docs/source-access.json")["sources"]}
    access.update(observations())
    crossrefs={r["url"]:r for r in read(RESEARCH/"authority/records.json")["sources"].values()}
    curated=read(ROOT/"data/source-titles.json")
    descriptions = {}
    for note in (reassessments() | draft_reviews()).values():
        for source in note["sources"]:
            descriptions.setdefault(urldefrag(source["url"]).url,source["title"])
    for url in sorted(usage):
        old=prior.get(url,{})
        receipt=access.get(url,{})
        kind=old.get("kind","Publication")
        parsed=urlsplit(url)
        host=parsed.hostname
        pdf=parsed.path.lower().endswith(".pdf")
        title=old.get("title") or descriptions.get(url) or receipt.get("title","")
        if (pdf or receipt.get("status")=="pdf-signature-verified") and kind=="Publication":
            kind="Document"
        if host=="www.legislation.gov.uk" and not pdf:
            loc=legislation_locator(url)
            if loc:
                kind="Legislative text"
                instrument=receipt.get("instrument_title") or title.split(" · ")[0]
                if instrument:
                    title=instrument+" · "+loc
        if url in crossrefs:
            citation=crossrefs[url]
            title=citation["title"]
            if citation["kind"]=="judgment":
                kind="Judgment or case record"
        if host in ("caselaw.nationalarchives.gov.uk","supremecourt.uk","www.bailii.org","www.judiciaryni.uk"):
            kind="Judgment or case record"
        if parsed.path=="/sitemap.xml":
            kind="Publication index"
        if url in curated:
            title,kind=curated[url]
        if not title or re.match(r"^\s*(?:just a moment|attention required|access denied|forbidden\b|bad gateway\b)",title,re.I):
            raise ValueError(f"Supply a descriptive source title for {unquote(url)}")
        yield dict(id=key(url),title=title,kind=kind,url=url,publisherHost=host,usedBy=sorted(usage[url]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the register needs updating")
    check=parser.parse_args().check
    output=ROOT/"data/sources.json"
    rows=list(registry())
    if check:
        if rows!=read(output):
            raise ValueError("Citations changed. Run tools/sources.py")
    else:
        output.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n")
    print(len(rows),"registered sources")


if __name__=="__main__":
    main()
