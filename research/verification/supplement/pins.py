"""The direct locator, a corresponding Bill print and a catalogue of corrections."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import closing
import csv
import gzip
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import subprocess
import time
from xml.etree import ElementTree as ET


HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"transport"
CACHE=HERE/"bill.json"
OUTPUT=HERE.parent/"reviews.json"
NZ="https://www.legislation.govt.nz/act/public/"
HISTORICAL=NZ+"2019/58/en/2024-07-01.pdf"
OUTCOMES={
    "indexed-text":"Indexed text",
    "indexed-extract":"Indexed extract",
    "archived-text":"Archived text",
    "alternative-text":"Alternative text",
    "same-print":"Same print via Parliament",
    "fresh-catalogue":"Publisher’s catalogue",
    "adjacent-editions":"Surrounding editions",
}
API="https://bills-api.parliament.uk/api/v1/"
CAT=API+"Bills/3825/Publications"
PDF=API+"Publications/56527/Documents/5211/Download"
HTML=API+"Publications/56527/Documents/5212/Download"
BILL="https://bills.parliament.uk/publications/56527/documents/5211"
INDEX="https://www.legislation.gov.uk/ukpga/2025/31/resources"
TITLE="Border Security, Asylum and Immigration Act 2025"
SEARCH="based on a reasonable and proportionate search for the personal data and other information"
DATE="The amendments made by this section are to be treated as having come into force on 1 January 2024."
HEAD="78 Searches in response to data subjects’ requests"
PRINT="Data (Use and Access) Bill [HL]"


def check(ok,note):
    if not ok:
        raise ValueError(note)


def serialise(value):
    return (json.dumps(value,indent=2,ensure_ascii=False,sort_keys=True)+"\n").encode()


def read(path,digest):
    raw=path.read_bytes()
    check(sha256(raw).hexdigest()==digest,"Check "+str(path))
    return json.loads(raw)


def words(value):
    return " ".join(value.split())


def catalogue():
    folder=HERE/"resources"
    rows=read(folder/"manifest.json","d31e68dc48b767b1c5093fe3c1966e6895bccbfe4f9b5ebd5a21fe662085ab84")
    for leaf,row in rows.items():
        check(row["effective"]==row["url"],"Unexpected redirect")
        if leaf=="2.html":
            check(row["http"]==404 and "file" not in row,"Other resource address")
            continue
        raw=gzip.decompress((folder/row["file"]).read_bytes())
        check(row["http"]==200 and sha256(raw).hexdigest()==row["sha256"],"Recheck resource "+leaf)
        doc=ET.fromstring(raw)
        check(doc.findtext(".//{*}title")==TITLE,"Different Act")
        headings=[words("".join(n.itertext())) for n in doc.findall(".//{*}h2")]
        groups=[node for node in doc.findall(".//{*}div") if node.findtext("{*}h3")=="Associated Documents"]
        page="More resources for the "+TITLE in headings
        if leaf=="3.html":
            check(not page and not groups,"Main text mistaken for the catalogue")
            continue
        check(page and len(groups)==1 and row["url"] in (INDEX,INDEX+"/2026-12-01"),"Publisher catalogue")
        links=[(words("".join(a.itertext())),a.get("href")) for a in groups[0].findall(".//{*}a")]
        check(links==[("Explanatory Note","/ukpga/2025/31/pdfs/ukpgaen_20250031_en.pdf")],"Associated documents changed")
        check(not any("correction" in words("".join(a.itertext())).lower() or "corrig" in a.get("href","").lower()
                      for a in doc.findall(".//{*}a")),"Look for a separate correction")
    return rows["1.html"]


def provision(html,first,following,number):
    check(html.count('id="'+first+'"')==html.count('id="'+following+'"')==1,"Repeated or absent Bill address")
    chunk=html.split('id="'+first+'"',1)[1].split('id="'+following+'"',1)[0]
    check(set(re.findall('data-page="(.*?)"',chunk))=={str(number)},"HTML printed page "+first)
    return words(unescape(re.sub("<[^>]*>","",chunk.split(">",1)[1].rsplit("<",1)[0])))


def printed(one,two):
    check(HEAD in one and "In Article 15 of the UK GDPR" in one and
          ("91 "+PRINT in one or PRINT+" 91" in one),"Clause starts on printed page 91")
    check((PRINT+" 92" in two or "92 "+PRINT in two) and "(a) after paragraph 1 insert" in two,
          "Paragraph (a) is on printed page 92")
    opening,rest=two.split("(b) in paragraph 3,",1)
    check(SEARCH in opening and rest.count(SEARCH)==2 and rest.count("(5) "+DATE)==1
          and rest.index("(5) "+DATE)<rest.index("79 Data subjects’ rights"),"Check the extent of clause 78")
    return dict(start=101,provision=102,printed=[91,92],matches=two.count(SEARCH))


def project(folder,receipts):
    import pypdf
    import pypdfium2
    check(set(receipts)=={CAT,PDF,HTML},"Document scope")
    def content(url):
        rec=receipts[url]
        raw=(folder/rec["file"]).read_bytes()
        check(rec["url"]==url and rec["http"]==200 and len(raw)==rec["bytes"] and
              sha256(raw).hexdigest()==rec["sha256"],"Check the downloaded file "+url)
        return raw
    item,=[r for r in json.loads(content(CAT))["publications"] if r["id"]==56527]
    check(item["title"]=="HL Bill 40 (as introduced)" and item["displayDate"][:10]=="2024-10-23","Print identity")
    formats={f["contentType"]:"https://bills-api.parliament.uk"+f["downloadUrl"] for f in item["files"]}
    check(formats=={"application/pdf":PDF,"text/html":HTML},"Print files")
    html=content(HTML).decode("utf-8-sig")
    a=provision(html,"sec_78","sec_78__subsec_1__para_a",91)
    b=provision(html,"sec_78__subsec_1__para_a","sec_78__subsec_1__para_b",92)
    c=provision(html,"sec_78__subsec_5","sec_79",92)
    check(a.startswith(HEAD) and SEARCH in b and c=="(5) "+DATE,"Clause HTML")
    filename=folder/receipts[PDF]["file"]
    content(PDF)
    pdf=pypdf.PdfReader(filename)
    extract=printed(*(words(pdf.pages[i].extract_text()) for i in (100,101)))
    other=[]
    with closing(pypdfium2.PdfDocument(filename)) as doc:
        check(len(doc)==len(pdf.pages)==262,"Bill extent")
        for i in (100,101):
            with closing(doc[i]) as pg, closing(pg.get_textpage()) as layer:
                other.append(words(layer.get_text_bounded()))
    check(extract==printed(*other),"The PDF readings differ")
    return dict(receipts=receipts,title=item["title"],date=item["displayDate"][:10],pages=262,
                head=HEAD,search=SEARCH,commencement=DATE,comparison=extract)


def fetch(folder,receipts):
    folder.mkdir(parents=True,exist_ok=True)
    for i,(url,row) in enumerate(receipts.items()):
        check(url in {CAT,PDF,HTML} and Path(row["file"]).name==row["file"],"Unexpected receipt")
        if i:
            time.sleep(3.2)
        raw,status=subprocess.check_output([
            "curl","--silent","--show-error","--max-time","55","--max-filesize","18000000",
            "--proto","=https","--user-agent","LexfoldResearch/1.0 (individual pinpoint comparison)",
            "--write-out","\n%{http_code}",url]).rsplit(b"\n",1)
        check(status==b"200","HTTP response for "+url)
        with (folder/row["file"]).open("xb") as f:
            f.write(raw)


def cases():
    frozen=read(PRIOR/"frozen.json","f41a014124e716dc85eeb045ec5c3decb09837eb4c45115102328d55070d5194")["sources"]
    follow=read(PRIOR/"readings.json","cd93e1fcf48ce611186be734934215ff2e0473fde50796c547e313659b70c8ed")
    check(len(frozen)==len({r["url"] for r in frozen})==52 and
          Counter(r["status"] for r in frozen)=={"transport-restricted-or-unavailable":48,"inspect-xml-identity":4},
          "Transport sample")
    for r,s in zip(frozen,follow,strict=True):
        check(r["url"]==s["url"] and s["judgement"] and s["evidence"],"Unpaired reading")
    return follow


def continuity():
    path=HERE.parent/"new-zealand/comparison.tsv"
    check(sha256(path.read_bytes()).hexdigest()=="910b3fa5a1c95d59f1be616a517b34f3a7da8485d1b6e820ba02b738ef728d78",
          "Compare both New Zealand editions again")
    with path.open() as f:
        data=list(csv.DictReader(f,delimiter="\t"))
    check([(int(r["section"]),int(r["characters"])) for r in data]==[(96,3228),(97,491),(98,965),(99,344)]
          and len({r["sha256_both_editions"] for r in data})==4,"Section lengths or hashes")
    return dict(outcome="adjacent-editions",
        judgement="The July PDF was unavailable. The 1 July amendment concerned Schedule 4. "
                  "In the official text on either side, June 2024 and November 2025, sections 96–99 "
                  "match, including the four certifiers in section 98. The procedure changed on 2 November 2026.",
        evidence=[
            dict(url=NZ+"2019/0058/108.0/versions.aspx",label="Official history of the editions"),
            dict(url=NZ+"2024/9/en/latest/",label="1 July change, sections 2 and 14 and Schedule 3"),
            dict(url=NZ+"2019/58/en/2024-06-30.pdf#page=47",label="June 2024, sections 96–99"),
            dict(url=NZ+"2019/58/en/2025-11-13.pdf#page=47",label="November 2025, sections 96–99"),
            dict(url=NZ+"2026/7/en/2026-03-16B.pdf#page=25",label="2026 reform, sections 40–42")])


def findings(record):
    doc=catalogue()
    check(record["comparison"]==dict(start=101,provision=102,printed=[91,92],matches=3)
          and record["date"]=="2024-10-23" and record["pages"]==262 and record["head"]==HEAD
          and record["search"]==SEARCH and record["commencement"]==DATE,"Unexpected Bill projection")
    return {
        BILL:dict(outcome="same-print",
            judgement="Parliament’s document service supplied both formats of HL Bill 40 as introduced on "
                      "23 October 2024. Two PDF readers place the start of clause 78 on printed page 91. "
                      "Page 92 contains the proposed search standard and the date of 1 January 2024 in "
                      "subsection (5). These are PDF pages 101 and 102. The HTML gives the same page breaks.",
            evidence=[dict(url=PDF+"#page=101",label="HL Bill 40, printed pp 91–92"),
                      dict(url=HTML+"#sec_78",label="HTML with print pagination"),
                      dict(url=CAT,label="Parliament’s catalogue, publication 56527")],
            sha256=record["receipts"][PDF]["sha256"]),
        INDEX:dict(outcome="fresh-catalogue",
            judgement="A new request retrieved the publisher’s own catalogue. The only associated document "
                      "listed on 13 December 2026 was the explanatory note. Neither this page nor the dated "
                      "listing linked a correction slip. That leaves the two years in section 46 unresolved.",
            evidence=[dict(url=INDEX,label="Publisher’s list of associated documents"),
                      dict(url=INDEX+"/2026-12-01",label="Dated listing, 1 December 2026"),
                      dict(url=INDEX.removesuffix("resources")+"pdfs/ukpga_20250031_en.pdf#page=50",
                           label="Compare the printed section, PDF page 50")],
            sha256=doc["sha256"]),
        HISTORICAL:continuity(),
    }


def assemble(record):
    first=cases()
    extra=json.loads((HERE/"further.json").read_bytes())
    supplements=findings(record)
    result=[]
    for index,original in enumerate(first+extra):
        url=original["url"]
        row=original.copy()
        if update:=supplements.pop(url,None):
            row.update(update,earlier={k:original[k] for k in ("outcome","judgement","evidence")})
        check(row["outcome"] in OUTCOMES and row["judgement"].strip() and row["evidence"]
              and all(e["url"].startswith("https://") and e["label"].strip() for e in row["evidence"]),
              "Reading or locator missing at "+url)
        result.append(dict(row,label=OUTCOMES[row["outcome"]],date="2026-12-13",
                           selection="original" if index<len(first) else "later"))
    check(not supplements and len({r["url"] for r in result})==len(result),"Supplement or unique address")
    check(sum(r["selection"]=="original" for r in result)==52,"Original sample")
    return sorted(result,key=lambda row:row["url"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--originals",type=Path)
    parser.add_argument("--fetch",type=Path)
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--write",action="store_true",help="Publish the checked readings")
    args=parser.parse_args()
    if args.record:
        if not args.originals or args.fetch:
            parser.error("Initial recording requires the original receipts")
        CACHE.write_bytes(serialise(project(args.originals,json.loads((args.originals/"results.json").read_bytes()))))
    record=read(CACHE,"5183a534b698f3c837bad06a7502b2b4d04aeb601d436c4654f2445222e08a99")
    if args.fetch:
        fetch(args.fetch,record["receipts"])
    if args.originals or args.fetch:
        check(project(args.originals or args.fetch,record["receipts"])==record,"Repeat projection")
    reviews=assemble(record)
    if args.write:
        OUTPUT.write_bytes(serialise(reviews))
    check(serialise(reviews)==OUTPUT.read_bytes(),"Run with --write to rebuild the follow-up readings")
    print(len(reviews),"readings",dict(Counter(r["outcome"] for r in reviews)))
