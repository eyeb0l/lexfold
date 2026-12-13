"""Which expenditure totals did the regulations and public instructions describe?"""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime
import gzip
from html import unescape
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from guidance import MANUAL, Speech, article, load
from observed import act,check,digest,legal,serial,text,unique,words

FILE=HERE/"versions.json.gz"
REGISTER=HERE/"fields.json"
DESCRIPTION=HERE/"description.json.gz"
TRANS="procedure/transitions"
EVIDENCE="procedure/evidence"
ARCHIVE="https://webarchive.nationalarchives.gov.uk/ukgwa/"
REQUESTS=("20251015","20251126","20260319","20260721","20260929")
PAGES=("crec081400","crec061100","crec092200")
RELEVANT=("crec054300","crec091000","vgdc50050","public")
KEYS=("CP3","QE5","QE4","QE8","QE9")
RELEASES={
    "crec061100":("20 March 2026","Added section 'transitional video games'"),
    "crec081400":("9 April 2026","expanded guidance on breakdown of production expenditure")
}


def description():
    raw=gzip.decompress(DESCRIPTION.read_bytes())
    check(digest(raw)=="f7b9e0c38cf6f8cd5d4551669e7584f8e23d79a56f5a32b455c8bf78ce47a10a",
          "Check the additional information instructions")
    return json.loads(raw)["blocks"][0]


def release_note(raw):
    sections=re.split(r'<h3\b[^>]*>',raw.decode())
    found={}
    for section in sections[1:]:
        heading,sep,body=section.partition("</h3>")
        for key,(day,phrase) in RELEASES.items():
            clear=lambda v:words(unescape(re.sub(r"<[^>]*>"," ",v)))
            if clear(heading)!=day+" published amendments":
                continue
            check(sep and key not in found,"Missing date or duplicate change log")
            links=re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>[^<]*</a>\s*</p>\s*<p[^>]*>(.*?)</p>',
                             body,re.S)
            detail,=[clear(v) for href,v in links if "https://www.gov.uk"+href==MANUAL+key]
            check(phrase in detail,"Wrong page or amendment on "+day)
            found[key]=dict(date=day,summary=detail)
    check(found.keys()==RELEASES.keys(),"Manual dates")
    return found


def project(folder):
    index=json.loads((folder/"observations.json").read_bytes())
    def get(key):
        p=folder/(key+".html")
        raw=p.read_bytes()
        record=index[p.name]
        check(record["http"]==200 and digest(raw)==record["sha256"] and len(raw)==record["bytes"],
              "Guidance receipt "+p.name)
        return raw,record
    check(article("crec081400",*get("crec081400"))["blocks"]==[description()],"Check QE9")
    docs={key:article(key,*get(key)) for key in RELEVANT}
    raw,updates=get("updates")
    check(updates["url"]==MANUAL+"updates","Manual amendments")
    notes=release_note(raw)
    versions=folder/"versions"
    rows=json.loads((versions/"visits.json").read_bytes())
    texts={}
    for key,rec in rows.items():
        day,page=key.split("-")
        check(day in REQUESTS and page in PAGES,"Unexpected history")
        path=versions/rec["file"]
        raw=path.read_bytes()
        check(len(raw)==rec["bytes"] and digest(raw)==rec["sha256"],"Check historical response "+key)
        (body,),_=Speech().extract(raw)
        sha=digest(serial(body))
        texts[sha]=body
        rec["article"]=sha
    return dict(requests=rows,texts=texts,guidance=docs,amendments=notes,updates=updates)


def extract(lines,word):
    phrase,=[s for s in lines if word in s]
    return phrase


def reported(lines):
    start=lines.index("Total relevant global expenditure to date")
    stop=lines.index("Amount of expenditure credit for the period")
    names=[s.split("box ")[-1].removesuffix(".") for s in lines[:stop] if "template in box" in s]
    check(names==list(KEYS),"Cell labels")
    check("Total UK relevant global expenditure to date" in lines and
          "used or consumed in the UK" in extract(lines,"This is the amount of total relevant global expenditure"),
          "QE4 is cumulative UK")
    check("additional deductions made for all periods" in extract(lines,"combined value of additional deductions"),
          "QE8 where the previous claim was a deduction")
    check("UK relevant global expenditure" in extract(lines,"The form calculates qualifying expenditure"),
          "QE9 calculation")
    check(not any("european" in s.lower() for s in lines),"An additional description of European expenditure")
    check("for each production" in extract(lines,"a computation showing how the amount"),
          "The separate supporting calculation matters")
    return digest(serial(lines[start:stop]))


def chronology(data):
    rows=data["requests"]
    check(set(rows)=={day+"-"+page for day in REQUESTS for page in PAGES},"Inadequate archive coverage")
    grouped=defaultdict(list)
    for key,r in sorted(rows.items()):
        day,manual=key.split("-")
        instant=datetime.fromisoformat(r["memento"])
        stamp=instant.strftime("%Y%m%d%H%M%S")
        check(r["source"]==MANUAL+manual and r["http"]==200 and r["code"]==307
              and r["request"]==ARCHIVE+day+"id_/"+r["source"]
              and r["url"]==ARCHIVE+stamp+"id_/"+r["source"]
              and r["file"]==manual+"-"+stamp+".html" and len(r["sha256"])==64,"Archival date "+key)
        p=data["texts"][r["article"]]
        check(r["article"]==digest(serial(p)),"Article changed "+key)
        grouped[manual].append((stamp,p,r["url"]))
    check(len({r["url"] for r in rows.values()})==15 and
          set(data["texts"])=={r["article"] for r in rows.values()},"Distinct mementos and article versions")
    guidance=load()
    periods=[]
    for page,section in grouped.items():
        current=description() if page=="crec081400" else guidance[page].splitlines()
        ordered=sorted(section)
        check(ordered[-1][1]==current,"Compare with the December retrieval "+page)
        for stamp,body,url in ordered:
            if page=="crec081400":
                check(reported(body)==reported(current),"Expenditure fields changed")
            elif page=="crec061100":
                check(("Transitional video games" in body)==(stamp[:8]>="20260320"),"Published switch example")
            else:
                check(body==current and "Step 1 and Step 4" in " ".join(body),"Continuity explanation")
            periods.append(dict(section=page,date=stamp[:8],matches_december=body==current,url=url))
    check(len(data["texts"])==5,"Unexpected number of distinct sections")
    return periods


def require_sequence(items,needles):
    check(len(items)==len(needles) and all(needle in item for item,needle in zip(items,needles,strict=True)),
          "Fields or ordering changed")


def fields(root):
    row,=[tr for tr in root.findall(".//{*}tr") if "relevant global expenditure" in text(tr)
          and "Complete for every individual production" in text(tr)]
    parent=row.find(".//{*}OrderedList")
    check(parent.get("Type")=="alpha" and parent.findall("{*}ListItem")[2].get("NumberOverride")=="ba",
          "The inserted letter ba changes the ordinal positions")
    parts={}
    for key in ("i","j"):
        entry,=[n for n in parent.findall("{*}ListItem") if n.get("NumberOverride")==key]
        order=entry.find(".//{*}OrderedList")
        check(order.get("Type")=="roman","Field numbering")
        parts[key]=[text(n) for n in order.findall("{*}ListItem")]
    require_sequence(parts["i"],["for all accounting periods","to which the claim relates","includes UK expenditure",
                                 "amount of qualifying expenditure to date","total expenditure credit claimed"])
    check("additional deduction" in parts["i"][3] and "European" not in " ".join(parts["i"]),
          "Earlier deduction and reported fields")
    check("United Kingdom and/or the European Economic Area" in parts["j"][3] and
          "claim for relief relates to that expenditure" in parts["j"][3],"The earlier regime")
    return parts["i"],parts["j"][3]


def law():
    first=act(EVIDENCE,"first.xml")
    second=act(EVIDENCE,"second.xml")
    check("on or after 15th April 2025" in text(unique(first,"regulation-1-2")),"First claim date")
    check("1st April 2026" in text(unique(second,"regulation-1-1"))
          and "on or after 6th April 2026" in text(unique(second,"regulation-1-2")),"Later claim date")
    original=fields(act(EVIDENCE,"amended.xml"))
    later=fields(act(EVIDENCE,"december.xml"))
    check(original==later,"Check Table 1 under both versions")
    check(all(words(w) in words(" ".join(unique(first,"regulation-6").itertext())) for w in original[0]),
          "Table differs from the inserting instruction")
    trade=act(TRANS,"tabled.xml")
    check("on or after 1 April 2025" in text(unique(trade,"schedule-2-paragraph-17")),"Eligible earlier trade")
    return digest(serial(original))


def inspect(data):
    check(digest((HERE/"protocol.md").read_bytes())=="81c3ab971162626d08becb3ac5949e926b3b59bdc5b5781ac4919659b88fca7c",
          "Inputs fixed before the proof")
    notes=data["amendments"]
    for name,(day,phrase) in RELEASES.items():
        check(notes[name]["date"]==day and phrase in notes[name]["summary"],"Check the change log")
    guide={k:" ".join(v["blocks"][0]) for k,v in data["guidance"].items()}
    check("used or consumed where they are performed" in guide["crec054300"] and
          "performed in Poland" in guide["crec054300"] and
          "location where goods or services come from" in guide["vgdc50050"],"Cost location examples")
    check("entered the production phase" in guide["crec091000"] and
          "on or after 6 April 2026, you must include the CT600P" in guide["public"],"Switch timeline")
    return dict(sources=chronology(data),regulation=law(),named_fields=KEYS,
                expenditure_lines=reported(description()),amendments=notes)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--originals",type=Path)
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    if args.record and not args.originals:
        parser.error("Use --record with original files")
    if args.originals:
        data=project(args.originals)
        inspect(data)
        if args.record:
            FILE.write_bytes(gzip.compress(serial(data),mtime=0))
        check(gzip.decompress(FILE.read_bytes())==serial(data),"Earlier captures differ")
    raw=gzip.decompress(FILE.read_bytes())
    check(digest(raw)=="3ee5ea3636b27d307b0171af6c41d3459a1c719a14e51abf61379bbd701dcd01","Earlier articles or receipts")
    findings=serial(inspect(json.loads(raw)))
    if args.write:
        REGISTER.write_bytes(findings)
    check(REGISTER.read_bytes()==findings,"Compare the fields register")
    print("15 historical articles, three sections, two amendments, two versions of Table 1",digest(raw))


if __name__=="__main__":
    main()
