"""Compare the cited controls with one another and the territorial inventory."""
from __future__ import annotations

import gzip
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from capture import LOCATORS

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / "evidence"
HOST = "https://www.legislation.gov.uk/"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
DATE = "/2025-01-01"


def require(condition, why):
    if not condition:
        raise ValueError(why)


def load():
    manifest = json.loads((EVIDENCE/"manifest.json").read_text())
    require(set(LOCATORS)==set(manifest),"Missing or unrecorded control")
    require({r["file"] for r in manifest.values()} == {p.name for p in EVIDENCE.glob("*.gz")},"Mismatched files")
    inputs={}
    for key in LOCATORS:
        receipt=manifest[key]
        require(receipt["http"]==200 and receipt["url"]==HOST+key+"/data.xml","Control transport "+key)
        raw=gzip.decompress((EVIDENCE/receipt["file"]).read_bytes())
        require(sha256(raw).hexdigest()==receipt["sha256"],"Control digest "+key)
        node=ET.fromstring(raw)
        identity=node.findtext(".//{http://purl.org/dc/elements/1.1/}identifier","")
        require(node.tag==LEG+"Legislation" and identity.replace("http://","https://",1)==HOST+key,"Control identity "+key)
        inputs[key]=node
    return inputs


def text(n):
    return " ".join(" ".join(n.itertext()).split())


def part(n,identifier):
    matches=[p for p in n.iter() if p.get("id")==identifier]
    require(len(matches)==1, f"Expected exactly one {identifier}")
    return matches[0]


def contains(node, *phrases):
    for phrase in phrases:
        require(phrase in text(node),"Missing phrase "+phrase)


def branches(inputs,path,tag,rows):
    nodes=[n for n in inputs[path+DATE].iter(LEG+tag) if n.get("RestrictExtent")]
    result={n.get("RestrictExtent"):n for n in nodes}
    require(len(result)==len(nodes) and result.keys()=={b["label"] for b in rows[path]["branches"]}, "Version labels "+path)
    return result


def agenda(data,rows):
    inserts=[]
    for language in ("","/welsh"):
        schedule=data["asc/2021/1/schedule/4/enacted"+language]
        amendment=part(schedule,"schedule-4-paragraph-6")
        contains(amendment,"100B","“principal council”","“in England”")
        extra=part(schedule,"schedule-4-paragraph-7")
        contains(extra,"mewnosoder" if language else "insert")
        blocks=list(extra.iter(LEG+"BlockAmendment"))
        require(len(blocks)==1,"Missing inserted section")
        inserts.append(text(blocks[0]))
        contains(blocks[0],"100BA","principal council in Wales","electronically","at least three clear days")
        order=data["wsi/2021/354/made"+language]
        contains(part(order,"article-2"),"1 Mai 2021" if language else "1 May 2021")
        contains(part(order,"article-2-c"),"Atodlen 4" if language else "Schedule 4")
    require(inserts[0]==inserts[1],"Inserted English section differs between the two language editions")
    transition=data["wsi/2021/354/made"]
    contains(part(transition,"article-3-2"),"before 1 May 2021","meeting held on or after 1 May 2021")
    contains(part(transition,"article-3-3-b"),"Part 5A of the 1972 Act")
    versions=branches(data,"ukpga/1972/70/section/100B","P1group",rows)
    contains(part(versions["E"],"section-100B-1"),"inspection by members of the public at the offices of the council")
    contains(part(versions["E"],"section-100B-3"),"at least five clear days")
    # An old run of words can still be physically present inside a retained
    # repeal. Verify the insertion independently of the raw projected line.
    first=part(versions["W"],"section-100B-1")
    require(any(n.get("Extent")=="W" and text(n)=="in England" for n in first.iter(LEG+"Addition")),"Qualification missing")
    require(any("open to inspection" in text(n) and n.get("RetainText")=="true" for n in first.iter(LEG+"Repeal")),"Retained words missing")
    target=data["ukpga/1972/70/section/100BA"+DATE]
    group=target.find(".//"+LEG+"P1group")
    require(group.get("RestrictStartDate")=="2021-05-01","Section 100BA start")
    require(target.find(".//"+LEG+"Part").get("RestrictExtent")=="E+W","Part extent")
    contains(part(target,"section-100BA-1"),"principal council in Wales","electronically")
    contains(part(target,"section-100BA-3"),"at least three clear days","at the time it is convened")
    contains(part(target,"section-100BA-5"),"available to members")
    contains(part(data["uksi/2002/715/article/3/made"],"article-3"),"three clear days","substitute “five clear days”")


def other_examples(data,rows):
    key="ukpga/1990/43/section/150"
    versions=branches(data,key,"P1group",rows)
    for root in (data[key+"/enacted"],versions["S"]):
        contains(part(root,"section-150-1"),"police station which is nearest","police officer in charge")
    require("police" not in text(part(versions["E+W"],"section-150-1")),"Unexpected police route")
    contains(part(data["ukpga/2005/16/section/68"],"section-68-3"),"omit sub-paragraph (ii)","omit the words from “or the police officer”")
    contains(part(data["uksi/2008/956/article/2/made"],"article-2"),"6th April 2008","section 68","Part 6 of Schedule 5")
    key="ukpga/1988/50/schedule/17/paragraph/47"
    versions=branches(data,key,"P1",rows)
    long="sections 264(5), 270(3), 276 and 286(3)"
    short="section 270(3)"
    contains(versions["E+W+S"],long)
    contains(versions["E+W"],short)
    contains(part(data["ukpga/2004/34/schedule/15/paragraph/33/enacted"],"schedule-15-paragraph-33"),long,"substitute “"+short+"”")
    notes=list(data[key+DATE].iter(LEG+"Commentary"))
    require(any("6.4.2006 for E. and 16.6.2006 for W" in text(n) for n in notes),"Missing separate commencement note")


def check():
    data=load()
    rows={r["path"]:r for r in json.loads((HERE/"results.json").read_text())["rows"]}
    agenda(data,rows)
    other_examples(data,rows)
    print(f"Verified {len(data)} further primary texts for three case studies, including both languages of the Welsh amendments and order.")


if __name__=="__main__":
    check()
