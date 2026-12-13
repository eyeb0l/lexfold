"""Cross-check publications around four dates, keeping the cited pages of the archives."""
from __future__ import annotations
from collections import Counter
import gzip
from hashlib import sha256
import html
import json
from pathlib import Path
import re
import subprocess
from datetime import datetime, timezone
import time

from applied import DATES, SERIES, MEMOS, memo, pdf, select
from capture import BASE,HERE,require

SITE=HERE/"controls"
UPDATES=BASE+"/guidance/immigration-rules/updates"
GUIDE="https://assets.publishing.service.gov.uk/media/69ce44b040178298997eef96/Sponsor-an-International-Agreement-worker-04-26-v1.0.pdf"
PAGES={
    "ia-before": [1207],
    "ia-after": [1208,1209],
    "af-before": [321,323,325,326,329,330],
    "af-after": [313,315,317,318,321,322],
    "vda-before": [1322,1323],
    "vda-after": [1312,1313,1314],
    "pl-before": [8,25,32,1353,1354,1355],
    "pl-after": [1353,1354,1355,1356],
}
EVENTS={
    "ia":("16 May 2024","Temporary Work - International Agreement","590"),
    "af":("8 October 2024","Appendix HM Armed Forces","217"),
    "pl":("29 July 2025","Private Life","836"),
    "vda":("8 October 2026","Victim of Domestic Abuse","584"),
}


def practice(destination):
    """GOV.UK's HTML change history and a sponsor guide current at observation."""
    destination.mkdir(exist_ok=True,parents=True)
    log={}
    for name,link in [("updates.html",UPDATES),("guide.pdf",GUIDE)]:
        path=destination/(name+".gz")
        out=subprocess.run(["curl","--fail","--silent","--show-error","--max-time","50",
                            "--max-filesize","8000000","--proto","=https","--user-agent",
                            "LexfoldResearch/1.0 (Statements of Changes control)",link],
                           check=True,stdout=subprocess.PIPE)
        raw=out.stdout
        require(raw.startswith(b"%PDF") if name.endswith(".pdf") else b"<html" in raw,"Check "+name)
        path.write_bytes(gzip.compress(raw,mtime=0))
        log[name]=dict(url=link,file=path.name,http=200,sha256=sha256(raw).hexdigest(),bytes=len(raw),
                       observed=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        time.sleep(1.5)
    (destination/"practice.json").write_text(json.dumps(log,indent=2)+"\n")


def raw(row,folder,link):
    require(row["url"]==link and row["http"]==200 and Path(row["file"]).name==row["file"],"Wrong record for "+link)
    result=gzip.decompress((folder/row["file"]).read_bytes())
    require(sha256(result).hexdigest()==row["sha256"] and len(result)==row.get("bytes",len(result)),"Changed bytes for "+link)
    return result


def extract(data,wanted=None):
    import pypdfium2 as pdfium
    require(data.startswith(b"%PDF"),"Expected PDF")
    doc=pdfium.PdfDocument(data)
    try:
        count=len(doc)
        pages={}
        for i in (wanted or range(1,count+1)):
            require(0<i<=count,"PDF too short")
            page=doc[i-1]
            handle=page.get_textpage()
            try:
                pages[str(i)]=handle.get_text_bounded().replace("\r\n","\n").replace("\r","\n")
            finally:
                handle.close()
                page.close()
        return dict(count=count,pages=pages,sha256=sha256(data).hexdigest())
    finally:
        doc.close()


def archive_data(folder):
    records=json.loads((folder/"manifest.json").read_text())
    primary=json.loads((HERE/"editions/manifest.json").read_text())
    index=json.loads(raw(records["archive"],folder,BASE+"/api/content"+SERIES))
    for key,address in select(index):
        page=json.loads(raw(records[key],folder,BASE+"/api/content"+address))
        require(page["base_path"]==address,"Check archive page")
        attachment=pdf(page)
        if key=="pl-before":
            row=primary["archive"]
        else:
            row=records[key+"-pdf"]
        require(row["url"]==attachment["url"] and row["bytes"]==attachment["file_size"],"Check attachment "+key)
        yield key,address,row,attachment


def plates(folder,practice_folder):
    """Run only with the seven additional original PDFs downloaded by applied.py."""
    images={}
    for key,_,row,doc in archive_data(folder):
        directory=HERE/"editions" if key=="pl-before" else folder
        data=raw(row,directory,doc["url"])
        images[key]=extract(data,PAGES[key])
    practice=json.loads((practice_folder/"practice.json").read_text())
    images["guide"]=extract(raw(practice["guide.pdf"],practice_folder,GUIDE),[1,14])
    return images


def extract_page(image,i):
    t=image["pages"][str(i)].splitlines()
    require(t[0].strip() in {str(i),f"Page {i} of {image['count']}"},"Check printed page number "+str(i))
    return " ".join(" ".join(t[1:]).split())


def passage(text,left,right):
    require(text.count(left)==1,"Ambiguous start "+left)
    s=text.split(left,1)[1]
    require(right in s,"No ending "+right)
    return left+s.split(right,1)[0]


def controls(texts):
    checks=[]
    def check(key,article,pages,prior,next_,old,new):
        before=texts[key+"-before"]
        after=texts[key+"-after"]
        require(old in before and new not in before and new in after and old not in after,"Versions not separated for "+article)
        checks.append(dict(change=article,rule=pages,before=prior,after=next_,old=old,new=new))
    check("ia","HC 590 · APP IA2","IA 7.10–7.12",[1207],[1208,1209],
          "National Minimum Wage Regulations 2015. Employee of an overseas government","IA 7.10. Where the application is for permission to stay")
    require("IA 7.11. Where the application is for entry clearance" in texts["ia-after"]
            and "IA 7.12. The applicant must show" in texts["ia-after"],"Private servants additions")
    check("ia","HC 590 · APP IA3","IA 8.1A",[1207],[1209],
          "with the overseas government or international organisation. IA 8.2.","IA 8.1A. Where the applicant is")
    check("af","HC 217 · APP HMAF2","AF 12.1",[323],[315],"AF 12.1. The applicant must be the partner of a person (P)",
          "AF 12.1. The applicant must be the partner of a person where that person")
    check("af","HC 217 · APP HMAF3","AF 17.1(a)",[325],[317],
          "(a) (in the case of dependant partner applications)","(a) (in the case of dependent partner applications)")
    check("af","HC 217 · APP HMAF4","AF 17.1(c)",[325],[317],
          "as a dependant partner or child has been made","as a dependent partner or child has been made")
    check("af","HC 217 · APP HMAF5","AF 25.1",[329],[321],
          "AF 25.1. The applicant must be the partner of a person (P)","AF 25.1. The applicant must be the partner of a person where")
    check("af","HC 217 · APP HMAF6","AF 27.1",[329],[321,322],
          "60 months with permission under this Appendix as the partner","60 months with permission under this Appendix, or previous Appendix Armed Forces,")
    check("af","HC 217 · APP HMAF7","AF 27.3",[330],[322],
          "date of application. Continuous residence requirement for settlement as partner or child","AF 27.3. If the applicant is a child")
    check("vda","HC 584 · APP VDA5","VDA 4.3",[1323],[1314],
          "VDA 4.3. If the applicant is applying from outside the UK, they must have been abandoned outside the UK.",
          "(b) before they were abandoned outside the UK, have been physically present in the UK.")
    check("pl","HC 836 · APP PL5","PL 15.1",[1354],[1355],
          "for the qualifying period for settlement English language requirement",
          "for the qualifying period for settlement, unless they are a child born in the UK")
    return checks


def exercise(primary,snapshots=None):
    records=json.loads((SITE/"manifest.json").read_text())
    practice=json.loads((SITE/"practice.json").read_text())
    images=json.loads(gzip.decompress((SITE/"pages.json.gz").read_bytes()))
    if snapshots:
        require(plates(snapshots,SITE)==images,"An original archive page changed")
    memos={}
    for key in MEMOS:
        link=memo(primary[key])
        card=json.loads(raw(records[key+"-memo"],SITE,BASE+"/api/content"+link))
        require(card["base_path"]==link,"Check memorandum "+key)
        memos[key]=dict(url=BASE+link,title=card["title"],updated=card["public_updated_at"])
        text=" ".join(html.unescape(re.sub("<[^>]+>","",card["details"]["body"])).split())
        for phrase in {
                "hc590":["5.45 An update is being made to Appendix Temporary Work","Introduce an English language requirement"],
                "hc217":["5.34 The remaining changes to Appendix HM Armed Forces","as detailed in the implementation section"],
                "hc584":["6.3 The changes to Appendix T2","All other changes will come into effect on 8 October 2026"],
                "hc836":["5.7 A concession introduced in October 2021","5.9 Changes are also being made to allow children"]}[key]:
            require(phrase in text,"Check explanatory material for "+key)
    history=raw(practice["updates.html"],SITE,UPDATES).decode("utf-8")
    raw(practice["guide.pdf"],SITE,GUIDE)
    require(practice["guide.pdf"]["sha256"]==images["guide"]["sha256"],"Check guide")
    require("applications for entry clearance submitted on or after 16 May 2024" in " ".join(
            images["guide"]["pages"]["14"].split()),"Check guide timing")
    events=[]
    for key,(day,appendix,hc) in EVENTS.items():
        anchor=day+" published amendments"
        require(anchor in history,"No history heading on "+day)
        group=history.rpartition(anchor)[2].partition("</div>")[0]
        plain=" ".join(html.unescape(re.sub("<[^>]+>","",group)).split())
        require(re.search(re.escape(appendix)+r" [^<>]{1,70}?HC "+hc+r"\b",plain,re.I),"Update missing on "+day)
        events.append(dict(appendix=appendix,date=day,paper="HC "+hc))
    editions={}
    texts={}
    for key,link,row,doc in archive_data(SITE):
        image=images[key]
        require(image["sha256"]==row["sha256"] and image["count"]==doc.get("number_of_pages",image["count"]),
                "Inconsistent archive "+key)
        require([int(i) for i in image["pages"]]==PAGES[key],"Page selection")
        texts[key]=" ".join(extract_page(image,i) for i in PAGES[key])
        editions[key]=dict(label=DATES[key],url=BASE+link,pdf=row["url"],pages=PAGES[key],
                           pages_in_file=image["count"],sha256=image["sha256"],observed=row["observed"])
    for phrase in ("unless the contrary intention appears, the following definitions apply",
                   "Permission to stay” has the same meaning as leave to remain",
                   "Settlement” means indefinite leave to enter or remain",
                   "PL 18.2. If the requirements for settlement are not met"):
        require(phrase in texts["pl-before"],"Check interpretation "+phrase)
    require("PL 14.1A. A child applicant" in texts["pl-after"] and "PL 14.1A." not in texts["pl-before"],
            "Private Life insertion changed")
    return dict(archive=BASE+SERIES,editions=editions,memos=memos,dates=events,updates=UPDATES,guide=GUIDE,
                comparisons=controls(texts))
