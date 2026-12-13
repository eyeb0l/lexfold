"""Which part did the draft, Bills and enacted print name?"""
from __future__ import annotations

import argparse
import gzip
import io
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from observed import act, check, digest, pdf_compare, serial, source, text, unique, words

OUT=HERE/"history.json"
GOV="https://www.gov.uk/government/publications/"
DRAFT=GOV+"reform-of-audio-visual-creative-tax-reliefs-to-expenditure-credits"
DOCS="https://assets.publishing.service.gov.uk/media/"
API="https://bills-api.parliament.uk/api/v1/"
COMMONS="https://publications.parliament.uk/pa/bills/cbill/"
ADDRESSES={
    "draft.html":DRAFT,
    "draft.pdf":DOCS+"64b662630ea2cb001315e478/Draft_legislation_-_audiovisual_creative_tax_reliefs_reform.pdf",
    "notes.odt":DOCS+"64b662730ea2cb000d15e464/Explanatory_note_-_audiovisual_creative_tax_reliefs_reform.odt",
    "introduced.json":API+"Bills/3514/Publications",
    "amendment.json":API+"Bills/4042/Publications",
    "print.pdf":API+"Publications/54172/Documents/4413/Download",
    "switch.pdf":API+"Publications/65354/Documents/8003/Download",
    "switch.xml":API+"Publications/65354/Documents/8004/Download",
}
PRINTS={
    "draft.pdf":([46],46,1,64),
    "print.pdf":([124],118,2,338),
    "Act 2024":([124],118,2,337),
    "switch.pdf":([55],39,None,560),
    "Act 2026":([55,56],39,None,560),
}
CHECKS={
    54172:("2024-02-06",["print.pdf"]),
    53143:("2023-11-29",[COMMONS+"58-04/0014/230014.pdf"]),
    65354:("2026-03-12",["switch.pdf","switch.xml"]),
    63806:("2025-12-04",[COMMONS+"59-01/0342/240342.pdf"]),
}
EARLY="Continuity between regimes: calculation of expenditure credit"
START="32 Transition from video games tax relief"
END="33 Special credit for visual"
APPLIES="any opt-in period commencing on or after 26 November 2025"
GAME="video games tax relief under Chapter 3 of Part 15 of that Act"
SHAPES={
    "draft.pdf":r"(?:46 Draft Finance Bill Measures|Draft Finance Bill Measures 46)",
    "print.pdf":r"(?:118 Finance Bill|Finance Bill 118)",
    "Act 2024":r"(?:118 Finance Act 2024|Finance Act 2024 [(]c. 3[)] 118)",
    "switch.pdf":r"(?:39 Finance [(]No. 2[)] Bill|Finance [(]No. 2[)] Bill 39)",
    "Act 2026":r"(?:39 Finance Act 2026|Finance Act 2026 [(]c. 11[)] 39)",
}


def original(label,page):
    pages,printed,schedule,count=PRINTS[label]
    check(re.search(SHAPES[label],page) and f"Schedule {schedule}" in page,"Wrong print "+label)
    intro,sep,tail=page.partition(EARLY+" 21 ")
    check(sep and tail.count(GAME)==1 and tail.count("1217CG")==tail.count("1179CA")==2,
          "Read paragraph 21 in "+label)
    found=re.findall(r"(film|television|video games) tax relief under Chapter 3 of Part (15[A-Z]?)\b",tail)
    check(found==[("film","15"),("television","15A"),("video games","15")],"Read the three references")
    check(tail.index("(iii) "+GAME)<tail.index("(c) both entitlements"),"Check (1)(b)(iii)")
    return dict(printed=printed,schedule=schedule,paragraph=21,parts=dict(found),references_to_1217CG=2)


def amendment(label,page,*following):
    check(re.search(SHAPES[label],page) and page.count(START)==1,"Print p 39 in "+label)
    _,body=page.split(START)
    check("24A" in body and "for Step 2" in body and "not European expenditure" in body
          and "not UK expenditure" in body,"Substitution in section 32")
    stop=following[0] if following else body
    condition,separator,_=stop.partition(END)
    check(separator and "(4) The amendments made by this section" in condition
          and APPLIES in condition and condition.index("(4) The amendments")<condition.index(APPLIES),
          "A date outside subsection (4) cannot prove application")
    return dict(printed=[39,40] if following else [39],provision=32,step=2,period_start="2025-11-26")


def print_facts(label,raw):
    pages,_,schedule,extent=PRINTS[label]
    def project(*readings):
        return (original if schedule else amendment)(label,*readings)
    row=pdf_compare(raw,pages,project)
    check(row["extent"]==extent,"Extent of "+label)
    return row


def act_prints():
    return {
        "Act 2024":print_facts("Act 2024",source("procedure/delivery","8.pdf")),
        "Act 2026":print_facts("Act 2026",source("switch/evidence","FA26.pdf")),
    }


def catalogue(raw):
    results={}
    for leaf in ("introduced.json","amendment.json"):
        for item in json.loads(raw[leaf])["publications"]:
            number=item["id"]
            if number not in CHECKS:
                continue
            date,keys=CHECKS[number]
            urls=["https://bills-api.parliament.uk"+f["downloadUrl"] for f in item["files"]]
            urls+=[c["url"] for c in item["links"]]
            check(item["displayDate"][:10]==date and sorted(urls)==sorted(ADDRESSES.get(k,k) for k in keys),
                  f"Changed print identity for {number}")
            check(str(number) not in results,"Duplicate print")
            results[str(number)]=dict(title=item["title"],display=date,urls=urls)
    check(len(results)==4,"Missing print")
    return results


def no_space(value):
    return re.sub(r"[\s()]","",value)


def lords(akn):
    section=unique(ET.fromstring(akn),"sec_32","eId")
    check(text(section.find("{*}heading"))=="Transition from video games tax relief","Clause 32 heading")
    # Work on an independent copy. CLML supplies (a) and (b) by ordered-list style.
    british=ET.fromstring(source("index/comment","3.xml"))
    item,=british.findall(".//{*}OrderedList")
    check(item.get("Type")=="alpha" and item.get("Decoration")=="parens" and len(item)==2,"List numbering")
    for k,c in zip("ab",list(item),strict=True):
        c.text=k+(c.text or "")
    records=[]
    for i in range(1,5):
        a=no_space(text(unique(section,f"sec_32__subsec_{i}","eId")))
        b=no_space(text(unique(british,f"section-32-{i}")))
        check(a==b and a.startswith(str(i)),f"Recheck Lords clause 32({i})")
        records.append(dict(subsection=i,characters=len(a),sha256=digest(a.encode())))
    return records


def paper(folder):
    receipts=json.loads((folder/"observations.json").read_bytes())
    raw={}
    for key,url in ADDRESSES.items():
        data=(folder/key).read_bytes()
        rec=receipts[key]
        check(rec["url"]==url and rec["http"]==200 and rec["file"]==key and rec["bytes"]==len(data)
              and rec["sha256"]==digest(data),"Check original "+key)
        raw[key]=data
    brief=raw["draft.html"].decode()
    check("18 July 2023" in brief and all('href="'+ADDRESSES[k]+'"' in brief for k in ("draft.pdf","notes.odt")),
          "Draft publication")
    with ZipFile(io.BytesIO(raw["notes.odt"])) as archive:
        notes=ET.fromstring(archive.read("content.xml"))
    passage,=[text(n) for n in notes.iter() if n.tag.endswith("}p") and text(n).startswith("Paragraph 21")]
    check(all(s in passage for s in ("cumulative calculation","AVEC/VGEC","Step 1","‘E’","Step 4")),
          "Summary of paragraph 21 in the draft notes")
    prints=act_prints()
    prints.update({k:print_facts(k,raw[k]) for k in PRINTS if k in raw})
    return dict(receipts={k:receipts[k] for k in ADDRESSES},prints=prints,index=catalogue(raw),
                clause32=lords(raw["switch.xml"]),draft_note=digest(passage.encode()))


def record(pdf=False):
    data=json.loads(OUT.read_bytes())
    check(set(data["receipts"])==ADDRESSES.keys() and set(data["prints"])==PRINTS.keys(),"Scope of comparison")
    for k,r in data["receipts"].items():
        check(r["url"]==ADDRESSES[k] and r["http"]==200 and r["file"]==k and len(r["sha256"])==64,"Receipt "+k)
    for k,(pages,printed,schedule,count) in PRINTS.items():
        row=data["prints"][k]
        if k in ADDRESSES:
            check(row["sha256"]==data["receipts"][k]["sha256"],"Different print "+k)
        check(row["pages"]==pages and row["extent"]==count,"Check print "+k)
        if schedule:
            check(row["projected"]==dict(printed=printed,schedule=schedule,paragraph=21,
                  parts={"film":"15","television":"15A","video games":"15"},references_to_1217CG=2),k)
        else:
            check(row["projected"]["period_start"]=="2025-11-26" and row["projected"]["step"]==2,k)
    for k,folder,leaf in [("Act 2024","procedure/delivery","8.pdf"),("Act 2026","switch/evidence","FA26.pdf")]:
        check(data["prints"][k]["sha256"]==digest(source(folder,leaf)),"Act printing "+k)
    if pdf:
        for k,current in act_prints().items():
            check(current==data["prints"][k],"Act PDF reading "+k)
    return data


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--originals",type=Path,help="Directory holding the eight recorded publisher files and observations.json")
    p.add_argument("--pdf",action="store_true",help="Read the two archived Acts in two PDF engines")
    p.add_argument("--record",action="store_true")
    args=p.parse_args()
    if args.record and not args.originals:
        p.error("Specify the original files")
    if args.originals:
        projected=serial(paper(args.originals))
        if args.record:
            OUT.write_bytes(projected)
        check(OUT.read_bytes()==projected,"Repeat print comparison")
    approved=record(args.pdf)
    print("Three earlier prints, two later prints, four Lords subsections",digest(OUT.read_bytes()))
