"""Index Court HTML into non-identifying search receipts. Keep full reasons local."""
from __future__ import annotations

import argparse
from datetime import date
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unicodedata

from capture import listing, PREFIX

HERE = Path(__file__).resolve().parent
MONTHS = "January February March April May June July August September October November December".split()
# Ordered alternatives. A match belongs to a single family.
RULES = {
    "overrule": r"overrul(?:e|es|ed|ing)",
    "disapprove": r"disapprov(?:e|es|ed|ing)",
    "wrong": "wrongly decided",
    "follow": "should (?:no longer|not) be followed",
    "depart": r"depart(?:s|ed|ing)? (?:[\w’'-]+ ){0,3}from",
}
SEARCH = re.compile(r"\b(?:" + "|".join(f"(?P<{k}>{v})" for k, v in RULES.items()) + r")\b", re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def norm(raw):
    return " ".join(unicodedata.normalize("NFKC", raw).replace("\u00ad","").split())


class Reader(HTMLParser):
    """Read text in document order following the Judgment details heading."""
    BLOCKS = {"p","h1","h2","h3","h4","h5","h6","div","li","ul","ol","tr","td","table","blockquote","br"}
    LABELS = {"case-id","judgment-date","neutral-citation-number"}
    IGNORE = {"script","style","noscript","svg","template"}

    def __init__(self):
        super().__init__()
        self.article = self.reading = False
        self.ignored = self.key = self.heading = None
        self.values = {}
        self.lines = []
        self.buf = []
        self.starts = self.stops = 0

    def flush(self):
        value = norm("".join(self.buf))
        if value:
            self.lines.append(value)
        self.buf.clear()

    def handle_starttag(self, tag, attrs):
        if tag=="article":
            self.article = True
        if not self.article:
            return
        if self.ignored:
            return
        if tag in self.IGNORE:
            self.ignored = tag
            return
        ident = dict(attrs).get("id")
        if self.reading:
            if tag in self.BLOCKS:
                self.flush()
            return
        if tag == "p" and ident in self.LABELS:
            require(ident not in self.values,"Duplicate field "+ident)
            self.key = (tag,ident)
            self.values[ident] = ""
        if ident=="judgment-details" and tag=="h3":
            self.heading = tag

    def handle_data(self, data):
        if not self.article or self.ignored:
            return
        if self.key:
            self.values[self.key[1]] += data
        if self.reading:
            self.buf.append(data)

    def handle_endtag(self, tag):
        if not self.article:
            return
        if self.ignored:
            if tag == self.ignored:
                self.ignored = None
            return
        if self.key and tag == self.key[0]:
            self.key = None
        if self.reading and tag in self.BLOCKS:
            self.flush()
        if self.heading == tag:
            self.starts += 1
            self.reading = True
            self.heading = None
        if tag == "article":
            self.flush()
            self.stops += 1
            self.article = self.reading = False


def body(raw):
    parser = Reader()
    parser.feed(raw.decode("utf-8"))
    parser.close()
    meta = {k:norm(v) for k,v in parser.values.items()}
    require(parser.starts == parser.stops == 1 and len(parser.lines)>2, f"Check markup {meta}")
    require(meta.keys()==Reader.LABELS,f"Incomplete header {meta}")
    return meta, parser.lines


def projection(raw):
    fields, lines = body(raw)
    day, month, year = fields["judgment-date"].split()
    handed = date(int(year),MONTHS.index(month)+1,int(day))
    citation = fields["neutral-citation-number"]
    case = fields["case-id"]
    text = " ".join(lines)
    matches = []
    offset = line = 0
    for m in SEARCH.finditer(text):
        while offset + len(lines[line]) <= m.start():
            offset += len(lines[line]) + 1
            line += 1
        matches.append(dict(family=m.lastgroup, expression=m.group().casefold(), block=line+1,
                            start=m.start(),sha256=digest(lines[line])))
    return dict(citation=citation, case=case, handed=handed.isoformat(),
                characters=len(text), blocks=len(lines),sha256=digest(text), matches=matches), lines


def inspect(folder, context=False):
    log = json.loads((folder/"observations.json").read_text())
    idx = (folder/"sitemap.xml").read_bytes()
    require(sha256(idx).hexdigest()==log["sitemap"]["sha256"],"Sitemap changed")
    slugs, exclusions = listing(idx)
    require(log["excluded"]==exclusions,"Missing exclusions")
    require(set(slugs)==set(log["pages"]),"Unfinished collection")
    data = dict(sitemap=log["sitemap"], excluded=exclusions, pages=[])
    for slug in slugs:
        rec = log["pages"][slug]
        require(rec["url"]==PREFIX+slug,"Wrong address")
        if "failure" in rec:
            data["pages"].append(dict(receipt=rec))
            continue
        require(rec["http"]==200 and rec["file"]==slug+".html","Unexpected response")
        raw = (folder/(slug+".html")).read_bytes()
        require(sha256(raw).hexdigest()==rec["sha256"],"Different bytes returned")
        row, lines = projection(raw)
        if context:
            for hit in row["matches"]:
                n = hit["block"]
                print(slug,row["citation"],n,hit["expression"],lines[n-1],sep="\t")
        data["pages"].append(dict(receipt=rec,**row))
    return data


def content(data):
    """Compare identity and extracted content, independently of request times and site furniture."""
    return {r["receipt"]["url"]:{k:v for k,v in r.items() if k!="receipt"} for r in data["pages"]}


def compare_edition(data,frozen):
    # A fresh sitemap will grow. Permit later additions, never omissions.
    old=content(frozen)
    new=content(data)
    require(len(old)==len(frozen["pages"]) and len(new)==len(data["pages"]),"Duplicate page")
    missing=old.keys()-new.keys()
    different=[u for u in old.keys()&new.keys() if old[u]!=new[u]]
    require(not missing and not different, f"Missing {sorted(missing)}. Different {different}")
    return sorted(new.keys()-old.keys())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--context",action="store_true",help="Print matching blocks for private inspection")
    parser.add_argument("--save",type=Path)
    args=parser.parse_args()
    data = inspect(args.folder, args.context)
    if args.save:
        args.save.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
    elif not args.context:
        extra=compare_edition(data,json.loads((HERE/"readings.json").read_text()))
        print(f"Matched {len(data['pages'])-len(extra)} original public pages with {len(extra)} later additions")


if __name__ == "__main__":
    main()
