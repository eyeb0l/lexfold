"""Check cited Scottish, competition and court-rule references, then rerun the list census."""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import datetime
import gzip
import importlib.util
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from collect import EXTRA
from ordinals import ITEM, NS, NUMERALS, ORDERED, require, scan, roman
from parliament import documents

HERE = Path(__file__).resolve().parent
MINISTER = HERE / "minister"
ANNUAL=HERE.parents[1]/"annual"
SPEC=importlib.util.spec_from_file_location("feeds",ANNUAL/"register.py")
FEEDS=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FEEDS)
BASE = HERE.parents[1] / "judgments/statutes/evidence"
HOST = "https://www.legislation.gov.uk/"
DC = "{http://purl.org/dc/elements/1.1/}"
LOCKS = {
    ANNUAL/"registers/manifest.json":"cc4d9298d30aa22163210dd139fac6a9e58940bb4bb578d4ec4284b5f5520abb",
    HERE/"protocol.md":"3e93727e8192b743407a781f775fa43953d11ebb9795360863665217a836ec87",
    HERE/"parliament/manifest.json":"51a79297a64562de34f83b48831195a3346673b9a01741307881470949de6f68",
    HERE/"evidence/manifest.json":"191ac125b09c248acc725417f14e34d61b088dc85fdca524cd27be63ac23e73e",
    MINISTER/"manifest.json":"bdbfb419a5e9f7bd41619ea6434556588f01cbe9877b794c1f1db808a944b16b",
    BASE/"manifest.json":"c0efd62f32b281b85f5d076f885ccf9138afade3db81bfde54f8c174b2556234",
}
FROM_CASES = (
    "ukpga/1971/77/section/3/2026-12-01",
    "ukpga/2025/31/section/46/enacted",
    "uksi/2025/1318/regulation/2/made",
)
DATES = ("2025-12-02","2026-01-05","2026-12-01")
EARLY = "ukpga/1971/77/section/3/"
CANDIDATE = "ukpga/1995/46/section/210A/"
DECISIONS = "ukpga/2002/40/section/169/"
TITLES = ["Criminal Procedure (Scotland) Act "+year for year in ("1995","2010")]


def single(items, where):
    selected=list(items)
    require(len(selected)==1,f"Found {len(selected)} matches for {where}")
    return selected[0]


def content(node):
    return " ".join("".join(node.itertext()).split())


def part(root, address):
    return single(root.findall(f".//*[@id='{address}']"),address)


def numbered(root, address):
    node=part(root,address)
    require(content(single(node.findall(NS+"Pnumber"),address))==address.rsplit("-",1)[1],
            "Printed number differs at "+address)
    return node


def words(node):
    return content(single(node.iter(NS+"Text"),"text at "+node.get("id","insert")))


def label_sequence(lst):
    return [n.get("NumberOverride") for n in lst.findall(ITEM)]


def definitions(root, starts):
    return single((i for i in root.iter(ITEM) if content(i).startswith(starts)),starts)


def roll(root):
    return single((n for n in root.iter(ORDERED) if n.get("Type")=="roman"),"Roman list")


def as_inserted(root, identifier, label):
    block=single(numbered(root,identifier).iter(NS+"BlockAmendment"),"block in "+identifier)
    require(content(single(block.iter(NS+"Pnumber"),identifier))==label,"Wrong incoming label")
    return content(single(block.iter(NS+"Text"),"instruction "+identifier))


def read_bytes(directory, filename, url, row):
    require(row["url"]==url and row["http"]==200 and not row.get("failure")
            and row["file"]==filename,"Invalid receipt for "+filename)
    require(datetime.fromisoformat(row["observed"]).utcoffset() is not None,"Observation without timezone")
    raw=gzip.decompress((directory/filename).read_bytes())
    require(sha256(raw).hexdigest()==row["sha256"],"Changed capture "+filename)
    return raw


def read_capture(directory, key, row, filename=None):
    raw=read_bytes(directory,filename or key.replace("/","-")+".xml.gz",HOST+key+"/data.xml",row)
    root=ET.fromstring(raw)
    base=HOST.replace("https:","http:")
    code="/".join(key.split("/")[:3])
    require(root.tag==NS+"Legislation" and root.get("IdURI")==base+"id/"+code
            and root.get("DocumentURI")==base+code+"/"+key.rsplit("/",1)[1]
            and content(single(root.iter(DC+"identifier"),"identifier "+key))==base+key,
            "Wrong locator "+key)
    return root


def material():
    for path,digest in LOCKS.items():
        require(sha256(path.read_bytes()).hexdigest()==digest,"Input changed "+path.name)
    sources={}
    for directory,keys in [(HERE/"evidence",EXTRA),(BASE,FROM_CASES)]:
        manifest=json.loads((directory/"manifest.json").read_text())
        if keys==EXTRA:
            require(set(manifest)==set(keys),"Wrong comparator set")
        for key in keys:
            sources[key]=read_capture(directory,key,manifest[key])
    return sources


def title_check():
    lists=FEEDS.registers()
    relevant={key:lists[key] for key in FEEDS.COMPARISONS}
    titles={entry["id"]:entry["titles"][0] for entries in relevant.values() for entry in entries}
    require(TITLES[1] not in titles.values(),"Exact 2010 match found")
    require([key for key,value in titles.items() if value==TITLES[0]]==["ukpga/1995/46"],
            "Missing or ambiguous identifier for the 1995 title")
    related={key:value for key,value in titles.items() if "Criminal" in value and "2010" in value}
    require(set(related)=={"asp/2010/13","asp/2010/15"},"Check the neighbouring Act")
    directory=ANNUAL/"evidence"
    other="asp/2010/15/enacted"
    row=json.loads((directory/"manifest.json").read_text())[other]
    require(row["sha256"]=="6c6856b36292037ab3e8d53e35802857290af1e65e9e1bab5a0e5305524d60e4",
            "Unexpected short title control")
    rival=read_capture(directory,other,row)
    require(rival.findtext(".//"+DC+"title")==titles["asp/2010/15"]
            and "210A" not in content(rival),"Additional candidate")
    return dict(series={s:len(records) for s,records in relevant.items()},alternative=titles["asp/2010/15"],
                matches={t:[key for key in titles if titles[key]==t] for t in TITLES})


def reference(src):
    before=part(src[EARLY+"2026-01-04"],"section-3")
    require(not any(n.get("id") in ("section-3-1A","section-3-1B") for n in before.iter())
            and "210A(10)" not in content(before),"Earlier reference")
    enacted=numbered(src[FROM_CASES[1]],"section-46-2-b")
    block=single(enacted.iter(NS+"BlockAmendment"),"insertions in section 46")
    incoming=block.findall(NS+"P2")
    require("after subsection (1) insert—" in content(enacted)
            and [content(single(n.findall(NS+"Pnumber"),"incoming subsection"))
                 for n in incoming]==["1A","1B"],"Insertion point or subsections")
    reg=src[FROM_CASES[2]]
    require("come into force on 5th January 2026" in content(numbered(reg,"regulation-2"))
            and words(numbered(reg,"regulation-2-f"))=="section 46 (conditions on leave and bail).",
            "Commencement of section 46")
    for date in DATES[1:]:
        section=numbered(src[EARLY+date],"section-3")
        inserted,abroad=(numbered(section,"section-3-"+x) for x in ("1A","1B"))
        # Compare both whole subsections. Whitespace around the CLML markup differs.
        for draft,dated in zip(incoming,(inserted,abroad),strict=True):
            require("".join(content(draft).split())=="".join(content(dated).split()),
                    "Inserted subsection changed")
        require("only if the Secretary of State considers that" in content(inserted) and
                "an act punishable under the law in force in a country or territory outside the United Kingdom"
                " constitutes an offence under that law however it is described in that law" in words(abroad),
                "Foreign conduct test")
        for letter,title in zip(("d","e"),TITLES,strict=True):
            branch=numbered(inserted,"section-3-1A-"+letter)
            provision=numbered(branch,"section-3-1A-"+letter+"-ii")
            require(title in words(provision) and content(inserted).count(title)==1,
                    "Title differs in paragraph "+letter)
            if letter=="d":
                require("section 210A of the "+title in words(provision),"Domestic reference")
            else:
                require("is suspected of having committed, an offence outside the United Kingdom"
                        in words(numbered(branch,"section-3-1A-e-i")) and
                        "within paragraph (c) or (d) (other than an offence within paragraph (xxviii)"
                        " of the definition of “sexual offence” in section 210A(10) of the "+title
                        in words(provision),"Exclusion or paragraph reference")
    return dict(earlier="2026-01-04",present=list(DATES[1:]),titles=TITLES)


def bill_paragraphs(src, directory=HERE/"parliament"):
    """After documents() authenticates the files, follow the actual paragraphs past renumbering."""
    amendment=json.loads(gzip.decompress((directory/"amendment.json.gz").read_bytes()))
    lead=single((s for s in amendment["sponsors"] if s["isLead"]),"lead sponsor")
    require(lead["name"]=="Lord Hanson of Flint" and lead["house"]=="Lords","Amendment sponsor")
    branches={}
    current=None
    for line in amendment["amendmentLines"]:
        depth=line["indentation"]
        label=line["hangingIndentation"]
        if depth<=5:
            current=label if depth==5 else None
        elif depth==6 and current in ("(d)","(e)") and label=="(ii)":
            require(current not in branches,"Duplicate amendment paragraph")
            branches[current]=line["text"]
    report=ET.fromstring(gzip.decompress((directory/"63460.xml.gz").read_bytes()))
    clause=single(report.findall(".//{*}section[@eId='sec_47']"),"HL Bill 146 clause")
    prefix="sec_47__subsec_2__para_b__qstr__subsec_1A"
    sub=single(clause.findall(f".//{{*}}subsection[@eId='{prefix}']"),"Bill insertion")
    require(clause.findtext("{*}num")=="47" and sub.findtext("{*}num")=="(1A)","Bill numbers")
    for letter in ("d","e"):
        label=f"({letter})"
        base=prefix+"__para_"+letter
        para=single(sub.findall(f"{{*}}level[@eId='{base}']"),"Bill paragraph "+label)
        ii=single(para.findall(f"{{*}}level[@eId='{base}__subpara_ii']"),"Bill subparagraph "+label)
        source=words(numbered(src[EARLY+"2026-01-05"],"section-3-1A-"+letter+"-ii"))
        require(para.findtext("{*}num")==label and ii.findtext("{*}num")=="(ii)"
                and content(single(ii.findall("{*}content"),"Report text"))==branches.get(label)==source,
                "Amendment, Bill or inserted wording differs in "+label+"(ii)")


def candidate(src):
    direction=src["asp/2010/13/section/23/enacted"]
    meaning=src["asp/2010/13/section/202/enacted"]
    require("section 210A of the 1995 Act" in content(part(direction,"section-23"))
            and "the 1995 Act” means the "+TITLES[0]+" (c.46)" in content(part(meaning,"section-202")),
            "Wrong instruction or defined Act")
    require("in subsection (10), at the end of the definition of “sexual offence”" in
            content(part(direction,"section-23-a")),"Wrong definition")
    instruction=as_inserted(direction,"section-23-a","xxviii")
    limit=as_inserted(direction,"section-23-b","12")
    require("where the court determines" in instruction and "a significant sexual aspect" in instruction,
            "Different test")
    require("An extended sentence may be passed by reference to paragraph (xxviii) only if" in limit
            and "subject to the notification requirements of Part 2 of that Act" in limit,
            "Sentencing qualification")
    commencement=src["ssi/2010/413/made"]
    row=single(([content(x) for x in tr] for tr in part(commencement,"schedule").iter()
              if tr.tag.endswith("}tr") and content(tr).startswith("Section 23")),"SSI row")
    require("“the Act” means the Criminal Justice and Licensing (Scotland) Act 2010"
            in content(numbered(commencement,"article-1-2")) and
            "it is to be taken to have been committed on the first of those days"
            in words(numbered(commencement,"article-1-3")) and
            "come into force on the corresponding date specified in column 3 of the Schedule"
            in words(numbered(commencement,"article-2-1")) and
            "column 4 of the Schedule, the corresponding provision specified in column 1 of the Schedule"
            " only comes into force for that purpose" in words(numbered(commencement,"article-2-2"))
            and row[:2]==["Section 23","Extended sentences for certain sexual offences"] and row[2:]==[
            "13th December 2010","For all purposes in respect of offences committed on or after the date specified in column 3"],
            "Scope of Scottish commencement")
    extra=[]
    for date in DATES:
        root=src[CANDIDATE+date]
        require(TITLES[0] in root.findtext(".//"+DC+"title",""),"Wrong candidate title")
        owner=numbered(root,"section-210A-10")
        require(words(numbered(root,"section-210A-12"))==limit,"Sentence and definition are separate")
        lst=roll(definitions(owner,"“ sexual offence ” means"))
        labels=label_sequence(lst)
        expected=[roman(i) for i in range(1,29)]
        expected.insert(3,"iiia")
        expected.insert(5,"iva")
        require(labels==expected,"Scottish reference sequence")
        at_label=single((n for n in lst.findall(ITEM) if n.get("NumberOverride")=="xxviii"),"Scottish label")
        at_rank=lst.findall(ITEM)[NUMERALS["xxviii"]-1]
        require(at_label is not at_rank and at_rank.get("NumberOverride")=="xxvi"
                and "an offence under section 12 of that Act" in content(at_rank),"Position control")
        require(instruction.replace("’","'")==content(at_label).replace("’","'"),"Instruction text differs")
        extra.append(dict(date=date,labels=labels,position=labels.index("xxviii")+1,at_28=at_rank.get("NumberOverride"),
                          labelled=content(at_label),by_position=content(at_rank)))
    return dict(insertion=instruction,commencement=row,readings=extra,
                counts=[NUMERALS.get(label) for label in labels],
                option_texts=[content(n) for n in lst.findall(ITEM)])


def minister_list(root, branches):
    # A second (iv) occurs in a further list under the XML's (b)(ii).
    # Check its immediate introduction before attributing that decision to anyone.
    require(label_sequence(branches)==["a","b","c"] and "(ba)" not in content(branches),
            "Review the outer decision labels")
    b=branches.findall(ITEM)[1]
    require("in the case of the appropriate Minister (other than the Secretary of State acting alone)"
            in words(single(b.findall(NS+"Para"),"introduction to (b)")),"Qualification of paragraph (b)")
    direct=single(b.findall(ORDERED),"direct list under (b)")
    require(label_sequence(direct)==["i","ii"],"Direct minister list")
    ii=direct.findall(ITEM)[1]
    introduction=single((q for q in ii.findall(NS+"Para") if q.find(ORDERED) is not None),
                        "nested Secretary of State list")
    lead=single(introduction.findall(NS+"Text"),"introduction to Secretary of State list")
    require(content(lead)=="in the case of the Secretary of State, any decision by the Secretary of State—",
            "Attribution of the second (iv)")
    change=single(lead.iter(NS+"Addition"),"inserted introduction")
    require("Sch. 10 para. 29(c)" in content(part(root,change.attrib["CommentaryRef"])),
            "Secretary of State annotation")
    further=roll(introduction)
    require(label_sequence(further)==["i","ii","iii","iv"] and
            content(further.findall(ITEM)[3])=="to vary under section 140B a reference made under section 140A(6).",
            "Destination of the second (iv)")
    return content(lead),[(n.get("NumberOverride"),content(n)) for n in further.findall(ITEM)]


def minister_sources(directory=MINISTER):
    manifest=json.loads((directory/"manifest.json").read_text())
    keys={"para29.xml":"ukpga/2013/24/schedule/10/paragraph/29/enacted",
          "article2.xml":"uksi/2014/416/article/2/made",
          "section169dec.xml":DECISIONS+"2026-12-01"}
    require(set(manifest)==set(keys)|{"s169b.xml","s169ba.xml","err.pdf","section169.html"},
            "Missing or extra minister controls")
    for label in ("b","ba"):
        receipt=manifest["s169"+label+".xml"]
        require(receipt["http"]==404 and receipt["failure"]=="HTTP 404" and
                receipt["url"]==HOST+DECISIONS+"6/"+label+"/2025-01-01/data.xml"
                and not ({"file","sha256"} & receipt.keys()),"Unsupported route receipt")
    raw=read_bytes(directory,"err.pdf.gz",HOST+"ukpga/2013/24/pdfs/ukpga_20130024_en.pdf",manifest["err.pdf"])
    require(raw.startswith(b"%PDF-"),"Wrong printed control")
    html=read_bytes(directory,"section169.html.gz",HOST+DECISIONS+"2025-01-01",manifest["section169.html"])
    files={name:read_capture(directory,key,manifest[name],name+".gz") for name,key in keys.items()}
    files["section169.html"]=ET.fromstring(html)
    return files


def minister_html(html):
    canonical=single(html.findall(".//{*}link[@rel='canonical']"),"canonical link")
    alternate=single(html.findall(".//{*}link[@rel='alternate'][@type='application/xml']"),"XML link")
    require(html.tag=="{http://www.w3.org/1999/xhtml}html" and
            canonical.get("href")==HOST+DECISIONS.rstrip("/") and
            alternate.get("href")=="/"+DECISIONS+"2025-01-01/data.xml","Wrong section 169 page")
    alpha=single(html.findall(".//*[@class='LegAlphaList']"),"HTML decision list")
    require([content(item[0]) for item in alpha]==["(a)","(b)","(c)"] and
            "(ba)" not in content(alpha),"HTML outer labels")
    require("(other than the Secretary of State acting alone)" in content(alpha[1]),
            "HTML qualification of paragraph (b)")
    direct=single(alpha[1].findall("./{*}div/{*}div[@class='LegRomanList']"),"HTML list (b)")
    require([content(item[0]) for item in direct]==["(i)","(ii)"],"HTML direct list under (b)")
    lead=single(direct[1].findall("./{*}p/{*}span[@class='LegAddition']"),"HTML introduction")
    nested=single(direct[1].findall("./{*}div/{*}div[@class='LegRomanList']"),"HTML nested list")
    return content(lead),[(content(item[0]),content(single(item[1].findall("./{*}span[@class='LegAddition']"),
                                                             "HTML added words"))) for item in nested]


def compare_minister(src, files):
    paragraph=numbered(files["para29.xml"],"schedule-10-paragraph-29")
    instruction=numbered(paragraph,"schedule-10-paragraph-29-c")
    preceding=content(numbered(paragraph,"schedule-10-paragraph-29-b"))
    require("In section 169 (certain duties of relevant authorities to consult: Part 4), in subsection (6)"
            in content(paragraph) and "in the definition of “relevant decision”, in paragraph (b)" in preceding and
            "(other than the Secretary of State acting alone)" in preceding and
            "also in that definition, after paragraph (b) insert—" in content(instruction),
            "Origin of the Secretary of State insertion")
    incoming=single(instruction.findall(".//{*}BlockAmendment/{*}P3"),"inserted (ba)")
    require(content(single(incoming.findall(NS+"Pnumber"),"new paragraph label"))=="ba","Incoming (ba)")
    intro=content(single(incoming.findall("./{*}P3para/{*}Text"),"inserted introduction"))
    items=[(content(single(p.findall(NS+"Pnumber"),"inserted number")),words(p))
           for p in incoming.findall("./{*}P3para/{*}P4")]
    order=files["article2.xml"]
    require("come into force on 1st April 2014" in content(numbered(order,"article-2-1")) and
            "Schedules 5 to 13" in content(numbered(order,"article-2-1-d")) and
            "transitional provisions and savings" in content(numbered(order,"article-2-2")),
            "Commencement and savings for Schedule 10")
    for root in (src[DECISIONS+"2024-12-31"],src[DECISIONS+"2025-01-01"],files["section169dec.xml"]):
        definition=definitions(numbered(root,"section-169-6"),"“relevant decision”")
        branches=single(definition.findall(ORDERED),"decision branches")
        require(minister_list(root,branches)==(intro,items),"Inserted and revised minister passages differ")
    require(minister_html(files["section169.html"])==(intro,[("("+k+")",text) for k,text in items]),
            "Inserted and HTML minister passages differ")


def printed_minister():
    """Optional extraction of the three relevant printed instructions, after the digest check."""
    from io import BytesIO
    from pypdf import PdfReader

    doc=PdfReader(BytesIO(gzip.decompress((MINISTER/"err.pdf.gz").read_bytes())))
    require(len(doc.pages)==292,"Wrong printed edition")
    for page,schedule,paragraph,phrases in [
        (160,5,199,["(d) also in that definition, omit paragraph (c) and the word “and” preceding it."]),
        (235,10,29,["(c) also in that definition, after paragraph (b) insert—"
                    "“(ba) in the case of the Secretary of State, any decision by the Secretary of State—",
                    "(iv) to vary under section 140B a reference made under section 140A(6)."]),
        (248,12,13,["(a) in paragraph (a), for sub-paragraph (i) substitute—",
                    "(ia) as to whether to accept undertakings under section 154",
                    "(b) in paragraph (b)(i), omit “as to whether”."]),
    ]:
        # pypdf inserts spaces within some words in this print.
        text="".join(doc.pages[page-1].extract_text().split())
        intro=f"{paragraph}Insection169("
        require(f"Schedule{schedule}—" in text and text.count(intro)==1 and
                all("".join(s.split()) in text.partition(intro)[2] for s in phrases),
                "Review Enterprise and Regulatory Reform Act print page "+str(page))


def enterprise(src):
    # Paragraph 10(3) says only “after that sub-paragraph”. Resolve its antecedent in (2).
    schedule=numbered(src["ukpga/2024/13/schedule/9/paragraph/10/enacted"],"schedule-9-paragraph-10")
    section=numbered(src["ukpga/2024/13/section/139/enacted"],"section-139")
    target="In section 169 (certain duties of relevant authorities to consult: Part 4), in subsection (6), "
    definition="paragraph (a) of the definition of “relevant decision”"
    require(words(numbered(schedule,"schedule-9-paragraph-10-1"))==
            target+definition+" is amended as follows." and
            words(numbered(schedule,"schedule-9-paragraph-10-2"))==
            "Omit the “and” at the end of sub-paragraph (iii)." and
            "after that sub-paragraph insert—" in content(numbered(schedule,"schedule-9-paragraph-10-3")),
            "Schedule 9 target or insertion point")
    require(target+"in "+definition+", after sub-paragraph (iv) (inserted by paragraph 10(3) of Schedule 9)"
            " insert—" in content(numbered(section,"section-139-6")),"Section 139 target or insertion point")
    inserted=[as_inserted(schedule,"schedule-9-paragraph-10-3","iv"),as_inserted(section,"section-139-6","v")]
    require(inserted==["to accept undertakings or make orders under section 161C; and",
                       "to take action under section 162A(5); and"],"CMA destinations")
    commencement=src["uksi/2024/1226/made"]
    for address,phrase in {
        "regulation-1-2":"“the commencement date” means 1st January 2025",
        "regulation-2-1":"come into force on the commencement date, subject to any saving or transitional provision",
        "regulation-2-2":"Parts 1 (digital markets) and 2 (competition)",
        "regulation-2-12":"Schedule 8 (acceptance of undertakings",
        "regulation-2-13":"Schedule 9 (final undertakings and orders",
        "schedule-paragraph-9-2":"Paragraphs 8, 9, 10, 13 and 15 of Schedule 8 to the Act have no effect",
        "schedule-paragraph-10":"where a report has been published under section 136 of EA 2002 before the commencement date",
        "schedule-paragraph-11-1-a":"any enforcement order made before the commencement date",
        "schedule-paragraph-11-1-c":"any undertaking accepted before the commencement date",
        "schedule-paragraph-20-1":"This Schedule applies in relation to enactments as applied by other enactments",
    }.items():
        require(phrase in content(numbered(commencement,address)),"Check "+address)
    reads=[]
    for date,undertakings in [
        ("2024-12-31","under section 154 instead of making any reference under section 131"),
        ("2025-01-01","in lieu of a reference under section 154A"),
    ]:
        root=src[DECISIONS+date]
        item=numbered(root,"section-169-6")
        defined=definitions(item,"“relevant decision”")
        branches=single(defined.findall(ORDERED),"relevant decision branches")
        branch=single((x for x in branches.findall(ITEM) if x.get("NumberOverride")=="a"
                     and content(x).startswith("in the case of the CMA")),"CMA")
        lst=roll(branch)
        labels=label_sequence(lst)
        require(labels==["i","ia","ii","iii"]+(["iv","v"] if date=="2025-01-01" else []),
                "Numbering of CMA decisions")
        ia=lst.findall(ITEM)[1]
        require(content(ia)=="as to whether to accept undertakings "+undertakings+";","CMA text at (ia)")
        if date=="2025-01-01":
            # The 2025 substitution is nested inside the earlier 2014 one.
            change=single((n for n in ia.iter(NS+"Substitution") if n.text==undertakings),
                          "New words in (ia)")
            note=part(root,change.attrib["CommentaryRef"])
            require("Sch. 8 para. 14" in content(note) and "regs. 1(2), 2(1)(12)" in content(note),
                    "Annotation at (ia)")
        outcomes=[dict(label=x,there=labels[NUMERALS[x]-1]) for x in labels if x in NUMERALS
                  and labels[NUMERALS[x]-1]!=x]
        reads.append(dict(date=date,labels=labels,differences=outcomes,
                          counts=[NUMERALS.get(label) for label in labels],
                option_texts=[content(n) for n in lst.findall(ITEM)]))
    require([content(n) for n in lst.findall(ITEM)[-2:]]==inserted,"Two instructions in order")
    return reads


def controls(src,records):
    extra=src["uksi/2014/407/rule/18/made"]
    changed=as_inserted(extra,"rule-18-b","iiia")
    require("after sub-subparagraph (iii)" in content(part(extra,"rule-18-b")),"Court insertion")
    rule=src["uksi/1998/3132/rule/44.1/2025-01-01"]
    courts=roll(definitions(part(rule,"rule-44.1-1"),"“authorised court officer”"))
    require(label_sequence(courts)==[None,None,None,"iiia",None] and
            changed==content(courts.findall(ITEM)[3]) and "High Court" in changed,"Rule 44.1 control")
    # Check the six affected lists again using smaller, separately downloaded
    # fragments, without calling the scanner's tree walker.
    flagged=[r for r in records if not r["quoted"] and any(a["status"]!="same" for a in r["labels"])]
    affected={r["owner"]:r for r in flagged}
    require(len(flagged)==len(affected)==6,"Unexpected set of controls")
    for office,row in affected.items():
        ref=office.rsplit("/",1)[0]+"/2025-01-01"
        separate=part(src[ref],row["anchor"])
        tags=[None]*row["size"]
        for item in row["labels"]:
            tags[item["position"]-1]=item["label"]
        single((n for n in separate.iter(ORDERED) if n.get("Type")=="roman"
                and [x.get("NumberOverride") for x in n if x.tag==ITEM]==tags),
               "control "+office)
    return sorted(affected)


def classify(records):
    items=[item for r in records if not r["quoted"] for item in r["labels"]]
    normal=[re.sub(r"^\(([ivxlcdm]+)\)$",r"\1",v["label"]) for v in items]
    same=sum(x==e["from_one"] for x,e in zip(normal,items,strict=True))
    irregular=[x for x in normal if x not in NUMERALS]
    wrong=[(x,e["there"]) for x,e in zip(normal,items,strict=True) if x in NUMERALS and x!=e["from_one"]]
    return dict(explicit_starts=sum("Start" in r["attributes"] for r in records),
                matches_after_removing_parentheses=same,irregular=sorted(irregular),
                wrong_destinations=[dict(label=x,there=y) for x,y in wrong])


def report():
    src=material()
    bills=documents()
    require([(r["mentions"],r["target"]) for r in bills if r["mentions"] is not None]==[
        ({"1995":1,"2010":0},0),({"1995":1,"2010":0},0),({"1995":2,"2010":1},1)],
        "Bill sequence differs")
    clauses=reference(src)
    bill_paragraphs(src)
    fixture=candidate(src)
    competition=enterprise(src)
    compare_minister(src,minister_sources())
    stats=scan()
    verified=controls(src,stats["lists"])
    sensitivity=classify(stats["lists"])
    require(sensitivity["wrong_destinations"]==competition[1]["differences"],"Different wrong destinations")
    return dict(bills=bills,titles=title_check(),reference=clauses,candidate=fixture,enterprise=competition,
                controls=verified,sensitivity=sensitivity,**stats)


def run():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    parser.add_argument("--pdf",action="store_true",help="Also check the 2013 print with pypdf")
    args=parser.parse_args()
    data=report()
    if args.pdf:
        printed_minister()
    output=HERE/"results.json"
    rendered=json.dumps(data,indent=2,ensure_ascii=False)+"\n"
    if args.write:
        output.write_text(rendered)
    else:
        require(output.read_text()==rendered,"Published results differ")
    print(data["main"],data["sensitivity"])


if __name__=="__main__":
    run()
