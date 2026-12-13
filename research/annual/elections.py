"""Compare the numbered cross-references in three adjoining provisions.

Retrieve nothing here. The standard-library check validates six PDFs and a
single-page extract of the minutes. The annual --pdf check tests the printed
marks with two independent text extraction libraries. Page numbers always
count from 1 in the original publication, including any cover.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
import gzip
from hashlib import sha256
from io import BytesIO
import re
from xml.etree import ElementTree as ET

from audit import (DC, LEG, SITE, REGISTRY, load_json, read_bytes, require,
                   observations, identify, words)
from bills import BILLS, PATH as PAPERS
from editions import PATH, URLS, DATES

LAW="asp/2025/4"
KEY=LAW+"/enacted"
NAME="Scottish Elections (Representation and Reform) Act 2025"
GATE = "in during any excepted period"
CLAUSES = ("2ZA","2ZB","2ZC")
VALUES = {
    "stage3": ["(ii)", "(iii) or (iv)", "(ii)"],
    "passed": ["(ii)", "(iv) or (iv)", "(i)"],
    "printed": ["(ii)", "(iii) or (iv)", "(ii)"],
}
HEADINGS = {
    "introduced": (22,23,28,29),
    "stage2": (34,34,40,41),
    "passed": (38,39,44,45),
    "printed": (42,43,48,49),
}
PAGES = {"stage3":(2,3,4), "passed":(6,7,8), "printed":(10,11,12)}
POSITIONS = {
    "34": ("2ZA","3","MPs"),
    "35": ("2ZB","4","members of the House of Lords"),
    "36": ("2ZC","5","councillors"),
}
MINUTES_HASH = "ec41a0289f54a72d02bd22dc080069606a1d4176257de8addd5ccae73756cda6"
MINUTES_FILE = "minutes-page-2-extract.pdf.gz"
MINUTES_TITLE = "Page 2 extract - Scottish Parliament, Minutes of Proceedings, 17 December 2024"
MINUTES_LABEL = "Extract - original page 2"
MINUTES_WRITER = "pypdf 6.16.1"
MINUTES_PAGE = 2


def minutes_bytes(root, item):
    """Keep the digest of the HTTP response separate from that of the extract."""
    source, extract = item["source"], item["extract"]
    require(source["sha256"] == MINUTES_HASH and source["file"] == "minutes.pdf.gz"
            and source["url"] == BILLS["minutes.pdf"] and source["http"] == 200
            and not source.get("failure")
            and datetime.fromisoformat(source["observed"]).utcoffset() is not None,
            "Wrong original minutes receipt")
    require(extract["file"] == MINUTES_FILE and extract["source_page"] == MINUTES_PAGE
            and extract["label"] == MINUTES_TITLE and extract["writer"] == MINUTES_WRITER,
            "Wrong minutes extract description")
    raw = gzip.decompress((root / MINUTES_FILE).read_bytes())
    require(sha256(raw).hexdigest() == extract["sha256"], "Minutes extract digest mismatch")
    return raw


def make_minutes_extract(original):
    """Copy just the indicated page into a new file with a new document tree."""
    require(sha256(original).hexdigest() == MINUTES_HASH, "Different original minutes")
    import pypdf
    require("pypdf " + pypdf.__version__ == MINUTES_WRITER, "Use " + MINUTES_WRITER)
    out = BytesIO()
    with pypdf.PdfReader(BytesIO(original)) as reader, pypdf.PdfWriter() as writer:
        page = reader.pages[MINUTES_PAGE - 1]
        examine("minutes", MINUTES_PAGE, page.extract_text())
        writer.add_page(page, excluded_keys=["/StructParents"])
        writer.add_metadata({
            "/Title": MINUTES_TITLE,
            "/Subject": "Contains information licensed under the Scottish Parliament Copyright Licence. "
                        "https://www.parliament.scot/about/copyright",
        })
        writer.set_page_label(0, 0, prefix=MINUTES_LABEL)
        writer.write(out)
    return out.getvalue()


def check_minutes_pdf(reader):
    """The original's first page has an image. Even unused images are excluded."""
    require(len(reader.pages) == 1 and reader.metadata.title == MINUTES_TITLE
            and reader.page_labels == [MINUTES_LABEL], "Wrong minutes PDF label or page count")
    require(set(reader.pages[0]["/Resources"]) == {"/Font"} and not reader.pages[0].images,
            "Unexpected minutes page resources")
    # The extract is a fresh PDF with a contiguous object table.
    for number in range(1, reader.trailer["/Size"]):
        obj = reader.get_object(number)
        require(isinstance(obj, dict) and obj.get("/Subtype") != "/Image",
                "Unexpected object in minutes extract")


def documents():
    files={}
    for root, urls in [(PAPERS,BILLS),(PATH,{"printed.pdf":URLS["printed.pdf"]})]:
        book=load_json(root/"manifest.json")
        for filename,url in urls.items():
            r=book[filename]
            b = minutes_bytes(root,r) if filename=="minutes.pdf" else read_bytes(root,r,url,filename+".gz")
            require(b.startswith(b"%PDF") and b"%%EOF" in b[-512:],"Truncated "+filename)
            files[filename.removesuffix(".pdf")]=(r,b)
    return files


def conditions():
    checks=defaultdict(lambda:defaultdict(list))
    for edition,pages in PAGES.items():
        for i,page in enumerate(pages):
            tail=VALUES[edition][i]
            phrase=GATE+("s" if i==1 else "")+" provided in accordance with subsection (2)(b)"+tail+", and"
            checks[edition][page].append(phrase)
    for i,(amendment,(block,law,subject)) in enumerate(POSITIONS.items()):
        checks["stage3"][i+1].extend([amendment+" Before section 2A",
                                       "disqualification of "+subject])
        # In the Bill as passed the new provisions retained lettered numbers.
        checks["passed"][i+6].append(block+" Scottish Parliament: disqualification of "+subject)
        checks["printed"][i+10].append(law+" Scottish Parliament: disqualification of "+subject)
    checks["minutes"][MINUTES_PAGE].extend(["Scottish Elections (Representation and Reform) Bill",
                                  "amendments were agreed to (without division): 34, 35, 36,"])
    checks["printing"][1].extend([
        "printing changes after the Bill as passed (SP Bill 42B)",
        "2ZB 3 35 “subsection (2)(b)(iv) or (iv)” changed to “subsection (2)(b)(iii) or (iv)”",
        "2ZC 4 29 “(2)(b)(i)” changed to “(2)(b)(ii)”",
        "Parts 4ZA and 4A combined to be Part 6",
    ])
    for stage,(a,b,c,d) in HEADINGS.items():
        part,definitions,guidance=(8,48,58) if stage=="printed" else (6,31,41)
        checks[stage][a].extend([
            # The introduced Bill prints a line number between the two headings.
            f"Part {part} " + ("15 " if stage=="introduced" else "") +
            "Information to be included with certain electronic material",
            f"{definitions} Key definitions",
            "The following definitions have effect for the purposes of this Part",
        ])
        checks[stage][b].append("amend this section so as to modify the definition")
        checks[stage][c].extend([f"{guidance} Guidance","the operation of this Part"])
        checks[stage][d].append("In this section “the 40-day period”, in relation to draft guidance")
    return checks


def compact(text):
    return re.sub(r"\s+", "", text).casefold()


def examine(stage, number, actual):
    for marker in conditions()[stage][number]:
        require(compact(marker) in compact(actual), f"Read {stage} p. {number} again, {marker}")


def replay(files):
    import pypdf
    import pypdfium2 as pdfium
    for name,pages in conditions().items():
        raw=files[name][1]
        with pypdf.PdfReader(BytesIO(raw)) as reader, pdfium.PdfDocument(raw) as pdf:
            require(len(reader.pages)==len(pdf),"Different page totals for "+name)
            if name=="minutes":
                check_minutes_pdf(reader)
            for page in pages:
                index=page-(MINUTES_PAGE if name=="minutes" else 1)
                require(0<=index<len(pdf), f"Missing {name} p. {page}")
                examine(name,page,reader.pages[index].extract_text())
                sheet=pdf[index]
                text=sheet.get_textpage()
                try:
                    examine(name,page,text.get_text_range())
                finally:
                    text.close()
                    sheet.close()
    return {"pypdf":pypdf.__version__,"pypdfium2":str(pdfium.PYPDFIUM_INFO),
            "pdfium":str(pdfium.PDFIUM_INFO)}


def extract(root,section):
    ref=f"section-{section}-2"
    paragraphs=root.findall(".//*[@id='"+ref+"-c-i']")
    require(len(paragraphs)==1,"Missing source or collision "+ref)
    pointers=list(paragraphs[0].iter(LEG+"InternalLink"))
    require([words(n) for n in pointers[:2]]==["subsection (2)","(b)"],"Unexpected opening")
    require([n.get("Ref") for n in pointers[:2]]==[ref, ref+"-b"],"Wrong stem")
    labels=[]
    landings=[]
    for link in pointers[2:]:
        visible=words(link)
        anchor=link.get("Ref")
        targets=root.findall(".//*[@id='"+anchor+"']")
        require(len(targets)==1 and targets[0].tag==LEG+"P4", "Missing unique destination")
        number=words(targets[0].find(LEG+"Pnumber"))
        require(anchor==ref+"-b-"+number, "Unexpected provision")
        named=root.findall(".//*[@id='"+ref+"-b-"+visible.strip("()")+"']")
        require(len(named)==1 and words(named[0].find(LEG+"Pnumber"))==visible.strip("()"),
                "Literal number not independently present")
        labels.append(visible)
        landings.append("("+number+")")
    return " or ".join(labels)," or ".join(landings)


def check(root, sections):
    readings=[]
    for i,(amendment,(clause,section,subject)) in enumerate(POSITIONS.items()):
        label, landing=extract(root,section)
        require(label==VALUES["printed"][i] and landing==VALUES["passed"][i],"Different readings "+clause)
        if section in {"4","5"}:
            for date in DATES:
                view=sections[f"section-{section}-{date}.xml"]
                require(extract(view,section)==(label,landing), "Different dated comparison "+section)
        readings.append(dict(amendment=amendment,clause=clause,section=section,subject=subject,
                             amendment_text=VALUES["stage3"][i],bill_text=VALUES["passed"][i],
                             print_text=VALUES["printed"][i],xml_text=label,xml_points_to=landing,
                             pages={name:seq[i] for name,seq in PAGES.items()}))
    terms=observations(root)
    # Trace every "this section" and "this Part" in the enacted Part. Do
    # not construct the nine old-number results by dropping the four controls.
    part=[t for t in terms if "self" in t and
          re.match(r"section-(?:4[7-9]|5[0-9]|6[01])(?:-|$)", t["source"]["id"])]
    pairs=[(t["source"]["id"],t["label"],t["ref"],t["self"]["local"]) for t in part]
    counts=defaultdict(list)
    for t0,_,ref,local in pairs:
        counts[(ref,local)].append(t0)
    require({key:len(items) for key,items in counts.items()}=={
        ("part-6","part-8"):4, ("section-31","section-48"):1, ("section-41","section-58"):4,
        ("part-8","part-8"):2, ("section-57","section-57"):2}, "Check the control group in Part 8")
    return readings,pairs


def trace(pdf=False):
    files=documents()
    metadata=load_json(REGISTRY/"manifest.json")[KEY]
    raw=read_bytes(REGISTRY,metadata,SITE+KEY+"/data.xml",KEY.replace("/","-")+".xml.gz")
    root=identify(raw,KEY,NAME)
    log=load_json(PATH/"manifest.json")
    require(set(log)==set(URLS),"Unknown Scottish edition")
    sections={}
    for file,url in URLS.items():
        if file.endswith(".xml"):
            xml=ET.fromstring(read_bytes(PATH,log[file],url,file+".gz"))
            expected=url.removesuffix("/data.xml").replace("https:", "http:")
            require(xml.findtext(".//"+DC+"identifier")==expected and
                    xml.find(".//"+LEG+"P1").get("DocumentURI")==expected and
                    xml.get("DocumentURI")==re.sub(r"/section/[45]/", "/", expected),
                    "Different Scottish XML identity "+file)
            sections[file]=xml
    readings,part=check(root,sections)
    meta={"documents":{k:r for k,(r,_) in files.items()},"references":readings,
          "headings":HEADINGS,"part8":part,"page_checks":{k:sorted(v) for k,v in conditions().items()}}
    if pdf:
        print("Printed marks checked",replay(files))
    return meta


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Reproduce the minutes extract from the published original.")
    parser.add_argument("original", type=Path, help="Full, uncompressed seven-page PDF")
    parser.add_argument("--output", type=Path, help="Save the verified uncompressed page to a new PDF")
    args = parser.parse_args()
    derived = make_minutes_extract(args.original.read_bytes())
    item = load_json(PAPERS / "manifest.json")["minutes.pdf"]
    require(derived == minutes_bytes(PAPERS, item), "Regenerated minutes extract changed")
    if args.output:
        with args.output.open("xb") as stream:
            stream.write(derived)
    print("Original minutes and page 2 extract match both recorded digests.")
