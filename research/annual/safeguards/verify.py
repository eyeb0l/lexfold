"""Cross-check the two Bills, their context and the Acts at the specified dates."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import closing
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import unicodedata
from xml.etree import ElementTree as ET

from bill_trace import HERE, INDEX, TARGET, body, check, screen, serialise, text
from guidance import KEYS, MARKS, RESULT, location

ANNUAL=HERE.parent
BASE="https://www.legislation.gov.uk/"
ENACTED="ukpga/2025/26/enacted"
LONG="Parts 1 to 7 or Chapter 1 of Part 9 of the Investigatory Powers Act 2016"
YEAR="8b42f0f8e6aa47c1f873a5cc3381fcdc1ba9d1f0bc9a3652100bba27dc1852b1"
PAGES={288:6,289:7,290:8,291:6,292:3}
BOOKS={
    "comparators":"2ccfb10d8a3c8c7620753a400358afa5f208509dcd5d53638df2954ff7f59f2f",
    "control":"fe2f60b581f9277bd1386a43a2ed1a40ebc8af2175db45f13c74a42091bbd09c",
    "evidence":"7b6bd9ff50a8186ffc47a0ff66af50ccec296c180ff3c332bc770c92cf9d5c9b",
    "notes":"2419fb163f1461410b6289ac0b823b0103ac29fbc4111861f3747ecc56808e5f",
    "print-notes":"dbc7d3624b96eb875620e81aea1dbad94ccb0da59ed35fe0109cc4392a8aead0",
    "earlier":"d176ff01867ab1cc23fb09cb1acb3722ca0a3c396130367777c281f74d4e30c1",
    "links":"86f3158390a32c2ae649fd6d449045fefd849c0b41c706700e702828b3266057",
    "retry":"9ece278672ea5533e06b3845772f2adf75ee902476b5e4b4849509a265e3ad65",
}


def seal(raw,digest,message):
    check(sha256(raw).hexdigest()==digest,"Check "+message)
    return raw


def source(record,folder):
    check(record["http"]==200 and "/" not in record["file"],"Invalid capture "+record["url"])
    return seal(gzip.decompress((folder/record["file"]).read_bytes()),record["sha256"],record["url"])


def previous(folder,url):
    record,=[v for v in json.loads((folder/"manifest.json").read_bytes()).values() if v["url"]==BASE+url]
    return source(record,folder)


def evidence():
    stored={}
    for name,digest in BOOKS.items():
        folder=HERE/name
        book=json.loads(seal((folder/"manifest.json").read_bytes(),digest,name))
        for leaf,r in book.items():
            if name=="evidence" and leaf=="notes.xml":
                check(r.get("http")==404 and "file" not in r,"Unexpected XML for the Notes")
                continue
            if name=="links" and leaf=="2.html":
                check(r.get("http")==0 and "timed out" in r["failure"],"Prior timeout")
                continue
            raw=source(r,folder)
            key=name+"/"+leaf.split(".")[0]
            if leaf.endswith(".xml"):
                root=ET.fromstring(raw)
                url=root.findtext(".//{http://purl.org/dc/elements/1.1/}identifier","").replace("http://","https://")
                check(url+"/data.xml"==r["url"],"Mismatched edition "+key)
                stored[key]=root
            elif leaf.endswith(".pdf"):
                check(raw.startswith(b"%PDF-"),"Expected PDF")
                stored[key]=raw
            else:
                check(r["url"]==r["effective"] and b"<html" in raw,"Check Notes and numbered pages")
                stored[key]=raw.decode()
    stored["assent"]=ET.fromstring(previous(ANNUAL/"evidence",ENACTED+"/data.xml"))
    stored["s145"]=ET.fromstring(previous(ANNUAL.parent/"changes/notices/evidence","ukpga/2025/26/section/145/2026-12-01/data.xml"))
    return stored


def unit(root,ref):
    found=root.findall('.//*[@id="'+ref+'"]')
    check(len(found)==1,f"Expected one {ref}")
    return found[0]


def verify_clause(root,version):
    para=unit(root,"section-132-4")
    check([body(unit(para,"section-132-4-"+k).find("{*}Pnumber")) for k in "ab"]==["a","b"],
          "Check the paragraph numbering")
    parts=[body(t) for t in para.findall(".//{*}Text")]
    check(len(parts)==3 and parts[-1]==TARGET,"Recheck section 132(4)")
    joined=" ".join(a+" "+b for a,b in zip(("(4)","(a)","(b)"),parts,strict=True))
    check(joined==version,"Change to the full restriction")
    b=unit(root,"section-132-4-b")
    marks=[body(a) for a in b.iter() if a.tag.split("}")[-1] in {"Citation","ExternalLink","InternalLink"}]
    check(marks==["Parts 1","7","Investigatory Powers Act 2016"],"Mark on the disputed words changed")
    return marks


def earlier(data):
    """Check the mechanical parallel before drawing any inference about drafting."""
    housing=body(unit(data["comparators/chapter"],"section-116-3").find("{*}P2para"))
    check(housing.count("under this section")==1,"Review section 116(3)")
    matches=[]
    for i,version in enumerate(("2023-11-28","2026-12-01","enacted"),1):
        root=data["earlier/"+str(i)]
        words=body(unit(root,"schedule-5-paragraph-16-3").find("{*}P2para"))
        check("give notice to a person" in body(unit(root,"schedule-5-paragraph-14")) and
              words==housing.replace("under this section","under this paragraph"),"Compare the notice powers")
        check("Investigatory Powers Act" not in body(root) and "data protection legislation" not in body(root),
              "Review the consumer comparison")
        matches.append(version)
    check("exercise any powers that a local housing authority may exercise" in
          body(unit(data["earlier/4"],"section-113-1-b")),"Other person exercising a power")
    return matches


def guidance(data):
    readings=json.loads(seal(RESULT.read_bytes(),
        "24a36e6ac05027950277bbe0ef9685684bc57c05b640ec3a5f1daa5bad391250","guide readings"))
    for paragraph,key,marker in zip(readings,KEYS,MARKS,strict=True):
        check(paragraph["url"]==location(key) and paragraph["heading"]==marker and
              paragraph["http"]==200,"Guide passage")
    speech=readings[1]
    root=data["comparators/chapter"]
    check(readings[0]["trading_standards"] and speech["ipa"] and not speech["part9"] and
          (speech["provided_under"],speech["limits"])==(116,117),"Check guidance summary")
    for n,words in (("115-4","in writing"),("116-1","fails to comply with a notice under section 115"),
                    ("117-1","in response to a notice under section 115"),("117-2","on behalf of that person"),
                    ("117-3","Perjury Act 1911"),("131-2","false or misleading in a material respect")):
        check(words in body(unit(root,"section-"+n)),"Enforcement step "+n)
    return readings


def section_names(data,choices):
    first=data["evidence/december"]
    names={group.find("{*}P1").get("id"):body(group.find("{*}Title"))
           for group in first.findall(".//{*}P1group")}
    check(all(names.get(k) for chapter in choices.values() for k in chapter),"Missing a section title")
    by_page={"links/1":("part-9-chapter-1","part-9-chapter-2","section-255-8","section-258A-8"),
             "links/4":("schedule-5-paragraph-16-3",),"notes/3":("section-132-4",),
             "notes/4":("section-145-5-d",),
             "retry/1":("section-115","section-116","section-117","section-131-1-b","section-132-4-b")}
    for page,ids in by_page.items():
        for name in ids:
            check(data[page].count(f'id="{name}"')==1,"Check the link to "+name)
    for name in names:
        pattern='id="'+name+'"'
        expected={"section-261":7,"section-262":5,"section-264":3}.get(name,1)
        after=data["links/1"].partition(pattern)[2]
        numbers=re.findall(r">([0-9]+[A-Z]?)</span>",after.partition("</h5>")[0])
        check(data["links/1"].count(pattern)==expected and after.startswith("></a><h5 ") and
              numbers[:1]==[name.removeprefix("section-")],
              "Check the first heading for "+name)
    nested='id="schedule-10-paragraph-31"><span class="LegP1No" id="schedule-10-paragraph-31">31</span>'
    check(nested in data["links/3"],"Pin for Schedule 10")
    return names


def schedule(root):
    hits=Counter()
    for el in root.findall(".//{*}P1"):
        name=el.get("id","")
        if not name.startswith("schedule-10-paragraph-"):
            continue
        for line in el.findall(".//{*}Text"):
            words=body(line)
            count=words.count(LONG)
            check(("Parts 1 to 7 or Chapter" in words)==bool(count),"Different chapter formula")
            if count:
                hits[name.removeprefix("schedule-10-paragraph-")]+=count
    check(hits.total()==body(unit(root,"schedule-10")).count(LONG),"Phrase spans two elements")
    return hits


def chapters(contents,statute):
    labels=[n.get("ContentRef") for n in contents.findall(".//{*}ContentsChapter")]
    check(len(labels)==len(set(labels))==10 and not any(a.endswith("-chapter-9") for a in labels),
          "Recheck the chapter list")
    candidates={c.get("id"):[n.get("id") for n in c.findall(".//{*}P1")]
                for c in statute.findall(".//{*}Chapter")}
    check(list(candidates)==[k for k in labels if k.startswith("part-9-")]==["part-9-chapter-1","part-9-chapter-2"],
          "Recheck Part 9")
    first,second=candidates.values()
    check(first[0]=="section-248" and first[-1]=="section-259" and second[0]=="section-260" and second[-1]=="section-272",
          "Part 9 chapter boundaries")
    check(len(first)==len(set(first))==15 and len(second)==len(set(second))==13 and not set(first)&set(second),
          "A section has moved or appeared twice")
    for s in ("section-255","section-258A"):
        check(s in first and "must not disclose the existence or contents" in body(unit(statute,s+"-8"))
              and "permission of the Secretary of State" in body(unit(statute,s+"-8"))
              and "civil proceedings" in body(unit(statute,s+"-10")),"Notice restriction "+s)
    check("relevant notice" in body(unit(statute,"section-255-1")) and
          "technical capability notice" in body(unit(statute,"section-255-1-b")) and
          "relevant operator" in body(unit(statute,"section-258A-8")) and
          "body corporate or a Scottish partnership" in body(unit(statute,"section-266-1")),
          "Check the scope of both Chapters")
    return candidates


def anchors(data):
    cases={
        "s145":{"145-5":"end of the period of two months","145-5-d":"Chapter 3 of Part 4"},
        "evidence/territory":{"144-1":"England and Wales only"},
        "comparators/chapter":{"115-1":"reasonably suspects","115-2-b":"determining the amount of a penalty",
                               "116-3":"court thinks it is reasonable","131-1-b":"other than section 115",
                               "132-5":"section 3 of that Act"},
        "comparators/other":{"87-4-b":"any other restriction on the disclosure of information"},
        "print-notes/section":{"71-2":"does not require or authorise","71-3-b":"any other restriction"},
        "print-notes/changes":{"143-2-a":"before this Act","143-2-b":"later in the same session"},
        "control/data":{"3-9":"The data protection legislation","3-4":"processing"},
    }
    for key,entries in cases.items():
        for number,phrase in entries.items():
            check(phrase in body(unit(data[key],"section-"+number)),f"{key} section {number}")
    for ref,phrase in (("115-1","give notice to any person"),("131-1-b","without reasonable excuse"),
                       ("132-4-a","the duty or power is to be taken into account")):
        check(phrase in body(unit(data["comparators/chapter"],"section-"+ref)),"Scope "+ref)
    comments=[body(n) for n in data["evidence/later"].findall(".//{*}Commentary")]
    check("S. 132 in force at 27.12.2025, see s. 145(5)(d)" in comments,"Commencement note")
    article=data["notes/1"].replace("&nbsp;"," ")
    section=article.split("Section 132: Investigatory powers: interpretation",1)[1].split("</ol>",1)[0]
    check("start='861.'" in section,"First note for section 132")
    bullet=text(re.findall(r"<li>(.*?)</li>",section,flags=re.S)[3])
    check("relevant parts of the Investigatory Powers Act 2016" in bullet and
          "Chapter 9" not in bullet and "Chapter 1 of Part 9" not in bullet,"Explanatory note")
    return bullet


def edition(rows):
    check(len(rows)==13 and len({r["key"] for r in rows})==5 and
          sum(bool(r["inserted"]) for r in rows)==7 and sum(not r["outward"] for r in rows)==11,
          "2025 comparison scope")
    check(Counter((r["chapter"],r["preposition"]) for r in rows)==
          {("1 of Part 9","of"):11,("1 of Part 9","to"):1,("9","of"):1},"2025 wording variants")
    exception,=[r for r in rows if r["chapter"]=="9"]
    check(exception["key"]==ENACTED and exception["line"]==TARGET and not exception["inserted"],
          "Counterexample moved")
    return rows


def compact(wording):
    return "".join(unicodedata.normalize("NFKC",wording).lower().split())


def count_print(pages):
    phrase=compact(LONG)
    hits={i+1:p.count(phrase) for i,p in enumerate(pages) if phrase in p}
    check(len(pages)==305 and hits==PAGES and "".join(pages).count(phrase)==30,
          f"Cross-check printed passages {hits}")
    return hits


def pdf_checks(data,note):
    import pypdf
    import pypdfium2
    raw=data["control/print"]
    p1=[compact(p.extract_text()) for p in pypdf.PdfReader(BytesIO(raw)).pages]
    count_print(p1)
    with closing(pypdfium2.PdfDocument(raw)) as doc:
        p2=[]
        for i in range(len(doc)):
            with closing(doc[i]) as page, closing(page.get_textpage()) as layer:
                p2.append(compact(layer.get_text_bounded()))
        count_print(p2)
    raw=data["print-notes/notes"]
    one=compact(pypdf.PdfReader(BytesIO(raw)).pages[115].extract_text())
    with closing(pypdfium2.PdfDocument(raw)) as doc, closing(doc[115]) as page, closing(page.get_textpage()) as layer:
        two=compact(layer.get_text_bounded())
    check(all(compact("864. "+note) in s for s in [one,two]),"Revisit the printed note on page 116")


def study(pdf=False):
    seal((HERE/"protocol.md").read_bytes(),"f6b4b948e51a69ddb6a5899d853315be22a85dd7deb413fa94fd905d599534fe","plan")
    trace=json.loads(seal(gzip.decompress(INDEX.read_bytes()),
        "7137395f33a41eb3f41b5e2d4777d3cd356381ff92d4d600124379c89acc0723","Parliamentary evidence"))
    registers=screen(trace)
    readings=json.loads(seal((ANNUAL/"display/outward/chapters.json").read_bytes(),YEAR,"2025 readings"))
    data=evidence()
    labels=[verify_clause(data[k],trace["new_clause"]) for k in ["assent","evidence/later","comparators/chapter"]]
    check(labels[0]==labels[1]==labels[2],"Published labels changed")
    choices=chapters(data["comparators/current"],data["evidence/december"])
    check(choices==chapters(data["comparators/current"],data["evidence/part9"]),"Section list changed")
    for i in ["255-8","255-10","258A-8","258A-10"]:
        check(body(unit(data["evidence/part9"],"section-"+i))==body(unit(data["evidence/december"],"section-"+i)),
              "Notice wording changed")
    start=schedule(data["comparators/amending"])
    end=schedule(data["comparators/amendments"])
    check((len(start),start.total(),len(end),end.total())==(24,30,22,28)
          and start-end==Counter({"25":1,"35":1}) and not end-start,"Schedule 10 choices")
    check(LONG in body(unit(data["control/audit"],"schedule-9-paragraph-3-3-b")),"Follow paragraph 31")
    note=anchors(data)
    if pdf:
        pdf_checks(data,note)
    return dict(**registers,part9=choices,earlier=earlier(data),titles=section_names(data,choices),
                guidance=guidance(data),precedent=dict(enacted=start,later=end,print=PAGES),
                annual=edition(readings),enacted_labels=labels[0],note=note)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf",action="store_true")
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    result=serialise(study(args.pdf))
    output=HERE/"results.json"
    if args.record:
        output.write_bytes(result)
    check(result==output.read_bytes(),"Saved table changed")
    print("Two Bills, seven prints, 13 comparisons in 2025, 30 in Schedule 10 as enacted")
