"""Compare the public HTML screen with the court's own PDF edition.

Supply a fresh private directory. No full judgment is copied to the publication.
The optional replay uses pypdfium2 and its PDFium text extraction engine.
"""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import datetime, timezone
from html.parser import HTMLParser
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import urljoin, urlsplit

from screen import HERE, SEARCH, digest, require, norm
from capture import HOST, AGENT, SLUG

COURT = "supremecourt.uk"


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets=[]
        self.link=None
        self.label=[]

    def handle_starttag(self,tag,attrs):
        if tag=="a":
            self.link = dict(attrs).get("href")
            self.label=[]

    def handle_data(self,text):
        if self.link:
            self.label.append(text)

    def handle_endtag(self,tag):
        if tag=="a" and self.link:
            if re.match(r"^(?:pdf\s*)?judgment\s*\(pdf\)", norm(" ".join(self.label)), re.I):
                self.targets.append(urljoin(HOST,self.link))
            self.link=None


def extract_link(raw):
    links = Links()
    links.feed(raw.decode())
    links.close()
    return list(dict.fromkeys(links.targets))


def fetch(url, path):
    target=urlsplit(url)
    require(target.scheme=="https" and target.netloc in {COURT, "www."+COURT}
            and (target.path.startswith("/uploads/") or target.path.startswith("/cases/")),
            "Only court files are in scope")
    time.sleep(1.3)
    call = subprocess.run(["curl","--silent","--show-error","--compressed","--max-time","75",
                           "--proto","=https","--user-agent",AGENT,"--write-out","%{http_code}",
                           "--output",str(path),url],capture_output=True,text=True)
    now=datetime.now(timezone.utc).isoformat(timespec="seconds")
    rec=dict(url=url,http=int(call.stdout or 0),observed=now)
    if call.returncode or rec["http"]!=200:
        rec["failure"] = call.stderr.strip() or f"HTTP {rec['http']}"
        if rec["http"] in {403, 429}:
            raise SystemExit(f"Publisher restriction at {url}")
    else:
        rec.update(file=path.name,sha256=sha256(path.read_bytes()).hexdigest())
    return rec


def pages(folder, rec):
    path = folder/rec["file"]
    require(path.parent==folder and sha256(path.read_bytes()).hexdigest()==rec["sha256"],
            f"Wrong file or digest: {path.name}")
    return path


def pdf_text(path):
    import pypdfium2 as pdfium

    with path.open("rb") as src:
        require(src.read(4)==b"%PDF","Missing PDF header")
    texts=[]
    with pdfium.PdfDocument(path) as doc:
        for page in doc:
            textpage = page.get_textpage()
            try:
                text = textpage.get_text_bounded()
                # Remove page numbers. Join split words only at physical line ends.
                text = re.sub(r"(?m)^\s*Page\s+\d+\s*$"," ",text)
                text = re.sub(r"(?<=\w)-[ \t]*\r?\n[ \t]*(?=[a-z])","",text)
                texts.append(norm(text))
            finally:
                textpage.close()
                page.close()
    return texts


def scan(path):
    blocks=pdf_text(path)
    text=" ".join(blocks)
    citations = re.findall(r"\[\s*(20\d\d)\s*\]\s*UKSC\s*(\d+)\b"," ".join(blocks[:1]))
    own=[f"[{y}] UKSC {n}" for y,n in citations]
    out=[]
    offset=page=0
    for hit in SEARCH.finditer(text):
        while offset+len(blocks[page])<=hit.start():
            offset+=len(blocks[page])+1
            page+=1
        out.append(dict(family=hit.lastgroup,expression=hit.group().casefold(),page=page+1))
    return dict(citations=own,sha256=digest(text),pages=len(blocks),characters=len(text),matches=out)


def work(folder, collect=False, retry=False):
    import pypdfium2 as pdfium

    filename=folder/"proofs.json"
    store=json.loads(filename.read_text()) if filename.exists() else {}
    records = json.loads((HERE/"readings.json").read_text())["pages"]
    chosen={}
    for row in sorted(records, key=lambda r:r["receipt"]["url"]):
        chosen.setdefault(row["citation"],row)
    log={}
    for n,(key,record) in enumerate(chosen.items(),1):
        slug=record["receipt"]["url"].split("/")[-1]
        require(SLUG.fullmatch(slug),"Invalid case identifier")
        entry=store.setdefault(key,{})
        if collect and ("case" not in entry or (retry and "failure" in entry["case"])):
            entry["case"]=fetch(HOST+"cases/"+slug, folder/(slug+".html"))
        if "failure" in entry["case"]:
            print(n, key, "case unavailable",flush=True)
        else:
            links=extract_link(pages(folder,entry["case"]).read_bytes())
            if len(links)==1:
                if collect and ("document" not in entry or (retry and "failure" in entry["document"])):
                    entry["document"]=fetch(links[0],folder/(slug+".pdf"))
                require(entry["document"]["url"]==links[0],"Case link changed")
                if "failure" not in entry["document"]:
                    raw = pages(folder,entry["document"])
                    reading=scan(raw)
                    observed = [m["expression"] for m in reading["matches"]]
                    expected = [m["expression"] for m in record["matches"]]
                    identity=key in reading["citations"]
                    print(n,key,len(observed),len(expected),"same" if observed==expected else "DIFFERENT",
                          "" if identity else "CHECK COVER",flush=True)
                    log[key]=dict(reading=reading,**entry)
                else:
                    print(n, key, "PDF unavailable",flush=True)
            else:
                print(n, key, "check link",links,flush=True)
        if collect:
            tmp=folder/"record.tmp"
            tmp.write_text(json.dumps(store,indent=2)+"\n")
            tmp.replace(filename)
        if key not in log:
            log[key]=entry
    return dict(version=str(pdfium.PYPDFIUM_INFO),engine=str(pdfium.PDFIUM_INFO),documents=log)


def compare_editions(data,frozen):
    require((data["version"],data["engine"])==(frozen["version"],frozen["engine"]),"Different text engine")
    require(set(data["documents"])==set(frozen["documents"]),"Different set of citations")
    for cite,old in frozen["documents"].items():
        current=data["documents"][cite]
        for kind in ("case","document"):
            require(current.get(kind,{}).get("url")==old[kind]["url"] and current[kind]["http"]==200,
                    "Different publisher link or response for "+cite)
        require(current["document"]["sha256"]==old["document"]["sha256"],"Different PDF bytes for "+cite)
        require(current.get("reading")==old["reading"],"Different PDF text for "+cite)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--collect",action="store_true")
    parser.add_argument("--retry",action="store_true")
    parser.add_argument("--save",type=Path)
    opts=parser.parse_args()
    folder=opts.folder.resolve()
    if folder.is_relative_to(HERE.parents[1]):
        parser.error("Use a fresh directory outside Lexfold")
    folder.mkdir(exist_ok=True,parents=True)
    result=work(folder,opts.collect,opts.retry)
    if opts.save:
        opts.save.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    else:
        compare_editions(result,json.loads((HERE/"papers.json").read_text()))


if __name__=="__main__":
    main()
