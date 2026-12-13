"""Extract the public guidance used in the certificate and transition checks."""
from __future__ import annotations

import argparse
from hashlib import sha256
import gzip
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
OUTPUT=HERE/"guidance.json.gz"
GUIDE=("support","direct24","direct25","crec081100","crec081300","crec082000",
       "crec010200","crec031300","crec033000","crec056300")
CALC=("crec061100","crec061200","crec061300","crec092100","crec092200","crec092300")
SUPPLEMENT=("policy","ct600p","crec083000","lords")
MANUAL="https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/"


def check(ok,note):
    if not ok:
        raise ValueError(note)


def digest(raw):
    return sha256(raw).hexdigest()


def serial(value):
    return (json.dumps(value,sort_keys=True,ensure_ascii=False,indent=2)+"\n").encode()


def words(value):
    return " ".join(value.split())


class Speech(HTMLParser):
    """Keep the publisher’s article text in reading order, including table cells."""
    BLOCK={"p","h1","h2","h3","h4","h5","h6","dt","dd","li","tr","div","blockquote","br"}
    IGNORE={"script","style","svg","noscript","button","aside","nav"}
    def __init__(self):
        super().__init__()
        self.main=False
        self.suppressed=[]
        self.level=0
        self.blocks=[]
        self.lines=[]
        self.line=[]
        self.headers=[]
        self.record=False
        self.heading=[]
        self.row=[]
        self.cell=None

    def flush(self):
        if self.cell is not None:
            self.cell.append(" ")
            return
        line=words("".join(self.line))
        if line:
            self.lines.append(line)
        self.line=[]

    def handle_starttag(self,tag,attrs):
        if tag=="main":
            self.main=True
        if not self.main:
            return
        if tag in self.IGNORE:
            self.suppressed.append(tag)
        if self.suppressed:
            return
        if tag in ("h1","h2"):
            self.record=True
        if tag=="div":
            if self.level:
                self.level+=1
            elif "govspeak" in dict(attrs).get("data-module","").split():
                self.level=1
        if self.level and tag in self.BLOCK:
            self.flush()
        if self.level and tag in {"th","td"}:
            check(self.cell is None,"Nested table")
            self.cell=[]

    def handle_endtag(self,tag):
        if not self.main:
            return
        if self.suppressed:
            if tag==self.suppressed[-1]:
                self.suppressed.pop()
            return
        if tag in ("h1","h2") and self.record:
            self.headers.append(words("".join(self.heading)))
            self.heading=[]
            self.record=False
        if self.level and tag in {"th","td"}:
            self.row.append(words("".join(self.cell)))
            self.cell=None
        if self.level and tag=="tr":
            self.line.append(" | ".join(self.row))
            self.row=[]
        if self.level and tag in self.BLOCK:
            self.flush()
        if tag=="div" and self.level:
            self.level-=1
            if not self.level:
                self.blocks.append(self.lines)
                self.lines=[]
        if tag=="main":
            self.main=False

    def handle_data(self,data):
        if self.suppressed:
            return
        if self.level:
            (self.line if self.cell is None else self.cell).append(data)
        if self.record:
            self.heading.append(data)

    def extract(self,raw):
        self.feed(raw.decode("utf-8"))
        self.close()
        check(not self.level and not self.main and not self.suppressed and self.blocks and all(self.blocks)
              and self.cell is None and not self.row,
              "Missing or incomplete guidance container")
        return self.blocks,[h for h in self.headers if "withdrawn" in h.lower()]


def article(key,raw,receipt):
    check(digest(raw)==receipt["sha256"] and receipt["http"]==200 and
          len(raw)==receipt.get("size",receipt.get("bytes")) and
          receipt.get("final",receipt["url"])==receipt["url"] and not receipt.get("curl_exit"),
          "Original file does not match "+key)
    check(receipt["url"].startswith("https://www.gov.uk/"),"Publisher "+key)
    if key.startswith("crec"):
        check(receipt["url"]==MANUAL+key,"Manual section "+key)
    blocks,withdrawn=Speech().extract(raw)
    check(len(blocks)==(2 if key=="direct24" else 1),"Editorial containers "+key)
    # The Lords explanatory notes contain many unrelated measures.
    if key=="lords":
        blocks=[[s for s in blocks[0] if re.search(r"[Pp]aragraph 21 links the cumulative calculation",s)]]
        check(len(blocks[0])==1,"Paragraph 163 in the Lords notes")
    if key=="policy":
        blocks=[blocks[0][:blocks[0].index("Further advice")]]
    title=words(unescape(re.search(r"<title[^>]*>(.*?)</title>",raw.decode(),re.S).group(1)))
    return dict(url=receipt["url"],sha256=receipt["sha256"],observed=receipt["observed"],
                title=receipt.get("title",title),bytes=len(raw),http=200,blocks=blocks,withdrawn=withdrawn)


def project(folder):
    findings={}
    for source,keys,different_names in [
        ("company/guide",GUIDE,False),("company/switch",CALC,False),("switch",SUPPLEMENT,True)
    ]:
        path=folder/source
        manifest=json.loads((path/"observations.json").read_bytes())
        for key in keys:
            leaf=key+".html"
            findings[key]=article(key,(path/leaf).read_bytes(),manifest[leaf if different_names else key])
    return findings


def verify(records):
    check(set(records)==set(GUIDE+CALC+SUPPLEMENT) and
          len({r["url"] for r in records.values()})==len(records),"Article register")
    for key,r in records.items():
        check(r["http"]==200 and r["observed"].startswith("2026-12-13T")
              and re.fullmatch(r"[\da-f]{64}",r["sha256"]) and r["blocks"] and all(r["blocks"]),key)
    check(records["direct24"]["withdrawn"]==["This statutory guidance was withdrawn on 15 April 2025"]
          and not records["direct25"]["withdrawn"],"Directions and replacement")
    return {k:"\n".join(line for block in rec["blocks"] for line in block) for k,rec in records.items()}


def load():
    raw=gzip.decompress(OUTPUT.read_bytes())
    records=json.loads(raw)
    check(raw==serial(records) and digest(raw)=="817e693a3908c38c893a44b20c8c4e8bd192bbf3c4bcf9c9662e989a96210bf8",
          "Check the public guidance against the earlier observations")
    return verify(records)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--originals",type=Path)
    p.add_argument("--record",action="store_true")
    args=p.parse_args()
    if args.record and not args.originals:
        p.error("--record requires the original files")
    if args.originals:
        data=project(args.originals)
        verify(data)
        if args.record:
            OUTPUT.write_bytes(gzip.compress(serial(data),mtime=0))
        check(gzip.decompress(OUTPUT.read_bytes())==serial(data),"Earlier guidance differs")
    texts=load()
    print(len(texts),"guidance texts",digest(gzip.decompress(OUTPUT.read_bytes())))
