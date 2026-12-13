"""A passage through two Bills. Keep clause identity separate from its changing number."""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timedelta
import gzip
from hashlib import sha256
from html import unescape
from io import BytesIO
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
API = "https://bills-api.parliament.uk/api/v1/"
INDEX = HERE/"parliament.json.gz"
HEADER = "Investigatory powers: interpretation"
TARGET = "Parts 1 to 7 or Chapter 9 of the Investigatory Powers Act 2016."
BOUNDS = {
    # The bill before the House at each stage, not the eventual section number.
    # None denotes the stage where the provision was proposed as a new clause.
    17981: (3462,None,277), 18092: (3462,104,302),
    19000: (3764,129,95), 19256: (3764,129,86), 19515: (3764,132,339),
    19940: (3764,132,132), 20073: (3764,131,2),
}
MESSAGES = {20151:21,20182:18,20235:0}
PRINTS = {
    55325:(121,139), 57759:(132,164), 61028:(132,168), 62274:(131,170),
}
NOTES = {55327:(121,705,100),57760:(132,820,114)}
FURTHER = {55598:121,55659:121,55703:121,55738:121,55658:121,62316:131,62635:131,62854:131}
BLANK = {55598:[3],55325:[2,10,205],57759:[2,249],61028:[263],62854:[13]}
INTRODUCED = {53250:(104,111),56192:(129,341),56943:(129,151)}
PAPERS = {52940:(13,"renter_rm_pbc_1113"),53042:(14,"renters_day_pbc_1114"),
          52969:(15,"renters_rm_pbc_1115"),52998:(16,"renters_day_pbc_1116")}
PAPER_URL = "https://publications.parliament.uk/pa/bills/cbill/58-04/0004/amend/"
MANUAL = {
    53250:"https://publications.parliament.uk/pa/bills/cbill/58-04/0015/230015.pdf",
    56192:"https://publications.parliament.uk/pa/bills/cbill/59-01/0008/240008lp.pdf",
    56943:"https://publications.parliament.uk/pa/bills/cbill/59-01/0127/240127.pdf",
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def text(s):
    return " ".join(s.split())


def body(el):
    return text("".join(el.itertext()))


def serialise(d):
    return (json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()


def amendment_index(payload, stage, bill, count, skip):
    rows = payload["items"]
    check(payload["totalResults"] == count and len(rows) == min(100, count-skip),
          f"Incomplete returns at {stage}, after {skip}")
    records=[]
    for a in rows:
        if stage in MESSAGES:
            check(a["type"]=="Motion" and a["amendment"] is None, "Review the later messages")
            a=a["motion"]
            fields={"id":a["id"],"summary":text(a["summary"]+" "+a["matchingText"]),
                    "number":a["number"],"decision":a["decision"]}
        else:
            words=" ".join(a["summaryText"])
            fields={"id":a["amendmentId"],"clause":a["clause"],"decision":a["decision"],
                    "summary":text(unescape(re.sub("<[^>]+>", "",words))),
                    "number":a["marshalledListText"],"type":a["amendmentType"]}
        check(a["billStageId"]==stage and a["billId"]==bill,"Unexpected Bill or stage")
        records.append(fields)
    return records


def project_readings(r):
    check(r["billId"]==3462 and r["billStageId"]==17981 and r["amendmentId"]==10009476 and
          r["marshalledListText"]=="NC42" and r["decision"]=="Agreed","New clause identity")
    lines=r["amendmentLines"]
    i,=[i for i,line in enumerate(lines) if line["hangingIndentation"]=="(4)"]
    chosen=lines[i:i+4]
    check([(a["hangingIndentation"],a["indentation"]) for a in chosen]==[("(4)",1),("(a)",2),("(b)",2),("(5)",1)],
          "Missing or moved paragraph")
    check(chosen[2]["text"]==TARGET,"New clause wording")
    return " ".join(a["hangingIndentation"]+" "+a["text"] for a in chosen[:3])


def clauses(raw,number):
    doc=ET.fromstring(raw)
    section,=doc.findall(f'.//{{*}}section[@eId="sec_{number}"]')
    part,=section.findall(f'./{{*}}subsection[@eId="sec_{number}__subsec_4"]')
    para,=part.findall(f'.//*[@eId="sec_{number}__subsec_4__para_b"]')
    check(body(section.find("{*}heading"))==HEADER and body(para)=="(b) "+TARGET,
          f"Lords XML wording, clause {number}")
    return body(part)


def scan_print(pages,code):
    check([i+1 for i,t in enumerate(pages) if not t] == BLANK.get(code,[]), f"Blank PDF pages in {code}")
    combined=" ".join(pages)
    if code in PRINTS:
        n,page=PRINTS[code]
        check(combined.count(TARGET)==1 and TARGET in pages[page-1] and
              f"{n} {HEADER}" in " ".join(pages[page-2:page]),f"Bill scan {code}")
        return dict(clause=n,page=page,words=TARGET)
    if code in NOTES:
        n,pin,page=NOTES[code]
        extract="relevant parts of the Investigatory Powers Act 2016."
        check(f"Clause {n}: {HEADER}" in " ".join(pages[page-2:page]) and
              str(pin)+" Subsection (4)" in pages[page-1] and extract in pages[page-1] and
              combined.count(extract)==1 and TARGET not in combined, f"Explanatory Notes {code}")
        return dict(clause=n,paragraph=pin,page=page,words=extract)
    number=FURTHER[code]
    hits=[i+1 for i,w in enumerate(pages)
          if re.search(fr"clause\s+{number}\b|Investigatory|chapter\s+9\b",w,re.I)]
    check(not hits,f"Check amendment paper {code}, pages {hits}")
    return dict(clause=number,hits=hits)


def print_checks(raw,code):
    import pypdf
    import pypdfium2
    p1=[text(page.extract_text()) for page in pypdf.PdfReader(BytesIO(raw)).pages]
    p2=[]
    with closing(pypdfium2.PdfDocument(raw)) as doc:
        for i in range(len(doc)):
            with closing(doc[i]) as page, closing(page.get_textpage()) as layer:
                p2.append(text(layer.get_text_bounded()))
                if not p2[-1]:
                    # The reverse of a cover and a few intervening pages are empty.
                    # A page with a graphic but no machine text requires review.
                    with closing(page.render(scale=1)) as bitmap:
                        check(all(v==255 for v in bitmap.buffer), f"Non-white page {i+1} without text in {code}")
    a=scan_print(p1,code)
    check(len(p1)==len(p2) and a==scan_print(p2,code),f"Readers differ at {code}")
    return dict(pages=len(p1),blank=BLANK.get(code,[]),**a)


def project(directory):
    """Project a separate set of originals, retaining no contact details, logos or full PDFs."""
    manifest=json.loads((directory/"results.json").read_bytes())
    receipts={}
    def take(url):
        r=manifest[url]
        check(r["url"]==url and r["http"]==200 and "/" not in r["file"],"Invalid receipt "+url)
        data=(directory/r["file"]).read_bytes()
        check(len(data)==r["bytes"] and sha256(data).hexdigest()==r["sha256"],"Changed source "+url)
        receipts[url]=r
        return data
    def get(route):
        return json.loads(take(API+"Bills/"+route))
    lookup, stages, papers = {}, {}, {}
    for bill in (3462,3764):
        catalogue=get(f"{bill}/Publications")["publications"]
        for row in catalogue:
            code=row["id"]
            if bill==3462 and code in PAPERS:
                link,=row["links"]
                papers[str(code)]=dict(date=row["displayDate"][:10],url=link["url"],title=row["title"])
            if code in set(PRINTS)|set(NOTES)|set(FURTHER)|set(INTRODUCED):
                lookup[code]=row
        for stage in get(f"{bill}/Stages?Take=100")["items"]:
            if stage["id"] in set(BOUNDS)|set(MESSAGES):
                stages[stage["id"]]=dict(house=stage["house"],stage=stage["description"],
                                         dates=[r["date"][:10] for r in stage["stageSittings"]])
    regs={}
    for sid,(bill,clause,count) in {**BOUNDS,**{n:(3764,None,c) for n,c in MESSAGES.items()}}.items():
        kind="Amendments" if sid in BOUNDS else "PingPongItems"
        rows=[]
        for skip in range(0,max(count,1),100):
            route=f"{bill}/Stages/{sid}/{kind}?Take=100"+(f"&Skip={skip}" if skip else "")
            rows.extend(amendment_index(get(route),sid,bill,count,skip))
        regs[str(sid)]=dict(bill=bill,clause=clause,**stages[sid],rows=rows)
    base="3462/Stages/17981/Amendments"
    item,=get(base+"?AmendmentNumber=NC42")["items"]
    check(item["amendmentId"]==10009476,"Check NC42")
    clause=project_readings(get(base+"/10009476"))
    items={}
    for code,row in sorted(lookup.items()):
        leaf=dict(date=row["displayDate"][:10],title=row["title"])
        if code in MANUAL:
            url,=[r["url"] for r in row["links"]]
            check(url==MANUAL[code],"Commons print moved")
            # The API lists only links to these prints. Their reading is a separate observation.
            leaf.update(url=url,clause=INTRODUCED[code][0],page=INTRODUCED[code][1],method="external")
        else:
            doc,=[f for f in row["files"] if f["contentType"]=="application/pdf"]
            url="https://bills-api.parliament.uk"+doc["downloadUrl"]
            leaf.update(url=url,method="two extracts",**print_checks(take(url),code))
            if code in (57759,62274):
                doc,=[f for f in row["files"] if f["contentType"]=="text/xml"]
                xml="https://bills-api.parliament.uk"+doc["downloadUrl"]
                leaf.update(xml=xml,subsection=clauses(take(xml),leaf["clause"]))
        items[str(code)]=leaf
    check(set(receipts)==set(manifest),"Unaccounted original")
    return dict(receipts=receipts,items=items,registers=regs,new_clause=clause,papers=papers)


def screen(data):
    receipts=data["receipts"]
    check(len(receipts)==len({r["file"] for r in receipts.values()})==41
          and all(url.startswith(API) and r["http"]==200 and r["bytes"]>0
            and r["url"]==url and re.fullmatch("[a-f0-9]{64}",r["sha256"])
            and datetime.fromisoformat(r["observed"]).utcoffset()==timedelta() for url,r in receipts.items()),
          "Parliament receipts")
    regs=data["registers"]
    check(set(regs)=={str(n) for n in (*BOUNDS,*MESSAGES)},"Missing stage")
    hits=[]
    history=[]
    for sid,(bill,n,count) in BOUNDS.items():
        stage=regs[str(sid)]
        rows=stage["rows"]
        check(stage["bill"]==bill and stage["clause"]==n and len(rows)==len({r["id"] for r in rows})==count,
              f"Wrong amendment frame {sid}")
        direct=[r["id"] for r in rows if n and (r["clause"]==n or re.search(fr"\bclause\s+{n}\b",r["summary"],re.I))]
        phrases=[r for r in rows if re.search(r"investigatory powers|chapter 9\b|data protection legislation|"
                                              r"process(ing)? (of )?information",r["summary"],re.I)]
        hits.extend(r["id"] for r in phrases)
        check(not direct,f"Inspect amendments to clause {n} at {sid}")
        history.append(dict(stage=sid,bill=bill,house=stage["house"],name=stage["stage"],
                            clause=n,count=count,direct=direct,terms=[r["id"] for r in phrases]))
    check(set(hits)=={10009476,10009432,10009439,10009351} and len(hits)==4,"Reassess amendment summaries")
    first,=[r for r in regs["17981"]["rows"] if r["id"]==10009476]
    check(first["number"]=="NC42" and first["decision"]=="Agreed" and HEADER in first["summary"],"NC42 record")
    for sid,count in MESSAGES.items():
        messages=regs[str(sid)]
        rows=messages["rows"]
        check(messages["bill"]==3764 and messages["clause"] is None and
              len(rows)==len({r["id"] for r in rows})==count and
              all(not re.search(r"investigatory powers|chapter 9\b|data protection legislation|clause 131\b",
                                r["summary"],re.I) for r in rows),f"Review motions {sid}")
    items=data["items"]
    check(set(items)=={str(k) for k in (*PRINTS,*FURTHER,*NOTES,*INTRODUCED)},"Print scope")
    files=set()
    for code in (*PRINTS,*FURTHER,*NOTES):
        r=items[str(code)]
        prefix=API+f"Publications/{code}/Documents/"
        check(r["method"]=="two extracts" and r["url"].startswith(prefix) and r["url"] in receipts
              and r["pages"]>=r.get("page",1) and r["blank"]==BLANK.get(code,[]),"Paper evidence")
        files.add(r["url"])
        if code in (57759,62274):
            check(r["xml"].startswith(prefix) and r["xml"] in receipts,"XML evidence")
            files.add(r["xml"])
    check(len(files)==16 and files=={url for url in receipts if url.startswith(API+"Publications/")},
          "Publication identifiers")
    check(data["new_clause"].endswith("(b) "+TARGET),"Different cross-reference")
    check(set(data["papers"])==set(map(str,PAPERS)),"First amendment papers")
    for code,(day,slug) in PAPERS.items():
        paper=data["papers"][str(code)]
        check(paper["date"]==f"2023-11-{day}" and paper["url"]==PAPER_URL+slug+".pdf",
              "Check the amendment date")
    for code,(n,p) in PRINTS.items():
        r=items[str(code)]
        check(r["url"] in receipts and (r["clause"],r["page"],r["words"])==(n,p,TARGET),"Printed clause")
        if code in {57759,62274}:
            check(r["xml"] in receipts and r["subsection"]==data["new_clause"],"The entire subsection differs")
    for code,(n,pin,p) in NOTES.items():
        r=items[str(code)]
        check((r["clause"],r["paragraph"],r["page"])==(n,pin,p) and
              r["words"]=="relevant parts of the Investigatory Powers Act 2016.","Notes pin")
    for code,n in FURTHER.items():
        r=items[str(code)]
        check(r["clause"]==n and r["hits"]==[] and r["pages"]>=1,"Amendment paper")
    for code,(n,p) in INTRODUCED.items():
        r=items[str(code)]
        check(r["method"]=="external" and (r["clause"],r["page"],r["url"])==(n,p,MANUAL[code]),
              "Manual witness")
    return dict(stages=history,motions=MESSAGES,amendments=sum(row["count"] for row in history),
                preceding_papers=data["papers"],
                prints=[dict(id=code,**items[str(code)]) for code in (53250,55325,56192,56943,57759,61028,62274)])


def compare(originals,expected):
    """A different observation date is expected. Report byte drift even if fields agree."""
    for field in ("items","registers","new_clause","papers"):
        check(originals[field]==expected[field],"Different projection for "+field)
    previous,now=expected["receipts"],originals["receipts"]
    check(set(previous)==set(now),"The catalogue supplied different links")
    return sorted(url for url,r in now.items() if r["sha256"]!=previous[url]["sha256"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, help="Repeat extraction from an existing set of downloads")
    parser.add_argument("--record",action="store_true",help="Save projection after checking all original downloads")
    args=parser.parse_args()
    if args.record and not args.originals:
        parser.error("--record requires --originals")
    saved=gzip.decompress(INDEX.read_bytes()) if not args.record else None
    evidence=project(args.originals) if args.originals else json.loads(saved)
    summary=screen(evidence)
    raw=serialise(evidence)
    if args.record:
        INDEX.write_bytes(gzip.compress(raw,mtime=0))
    elif args.originals:
        drift=compare(evidence,json.loads(saved))
        check(not drift,"Fields agree but bytes differ: "+", ".join(drift))
    else:
        check(saved==raw,"Parliament projection changed")
    print(summary["amendments"],"amendments,",sum(MESSAGES.values()),"motion summaries,",len(summary["prints"]),"Bill prints")
