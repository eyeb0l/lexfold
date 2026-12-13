"""Read the change labels and the clauses which name them. Refuse silent repairs."""
from __future__ import annotations
from collections import Counter
from datetime import date
import html
import re

from capture import require

# Preserve punctuation in the primary key. A second, explicit reconciliation is
# recorded for each variant. In the HC 733 list AP SW15 is an endpoint.
VARIANTS = {
    "hc590": {"APPINNF1":"APPINFF1", "APPFMSE5":"APPFM-SE5","11B.1":"11B1","11B.2":"11B2"},
    "hc217": {"INTRO1":"APPINTRO1"},
    "hc334": {"INTRO1":"APPINTRO1"},
    "hc733": {"APPVTS1":"VTS1","APSW15":"APPSW15"},
    "hc1333": {"SU1.1":"SUI.1", **{"APPHMAF"+str(i):"HMAF"+str(i) for i in range(1,8)},
               **{"APPAFI"+str(i):"AFI"+str(i) for i in range(1,5)}},
    "hc1691": {"SUI"+str(i):"SUI."+str(i) for i in range(1,4)},
    "hc259": {"AF(GHK)2":"APPAF(GHK)2"},
    "hc584": {"APPSUI1":"SUI1","APPSUI2":"SUI2"},
}
MONTHS=("January","February","March","April","May","June","July","August","September","October","November","December")
DAY = re.compile(r"\b(\d{1,2}) ("+"|".join(MONTHS)+r") (20\d\d)\b")
TIME = re.compile(r"at (\d\d):?(\d\d) *(GMT|BST)?(?= *on )")
IMPL = re.compile(r'<h([23]) id="implementation">Implementation</h\1>')
REVIEW = re.compile(r'<h[23] id="review">Review</h[23]>')
# Several HTML paragraphs contain multiple APP labels. Non-APP labels are
# accepted only at the beginning of a line. The heading alone is insufficient
# for bare numbers such as 3.2 at an accidental line break.
LABEL = re.compile(r'(?:^|(?<= ))(APP\s*[A-Z()\-]+(?:\s+[A-Z()\-]+)?\s*\d+|'
                   r'^(?:INTRO\s*\d+|[0-9]{1,2}[A-Z]?\.\d{1,2}|11B\d+|SUI\.?\d+|(?:HMAF|AFI|VTS)\d+))'
                   r'(?=\.(?!\d)| |$)')
VERBS = re.compile(r"^(?:In|For|After|Delete|Before|At|Insert|Omit|Renumber)\b")
SEPARATOR=re.compile(r" (and|to) ",re.I)


def compact(text):
    return re.sub(r"\s+","",text)


def to_date(stamp):
    m=DAY.search(stamp)
    require(m, "No date in "+stamp[:90])
    return date(int(m[3]), MONTHS.index(m[2])+1,int(m[1])).isoformat()


def lines(text):
    text=re.sub(r"<br\s*/?>","\n",text)
    plain=html.unescape(re.sub("<[^>]+>","",text))
    return [" ".join(t.split()) for t in plain.splitlines() if t.strip()]


def sections(body):
    heading,=IMPL.finditer(body)
    after,=REVIEW.finditer(body)
    require(heading.end()<after.start(),"Implementation / review order")
    return lines(body[heading.end():after.start()]), lines(body[after.start():])


def labels(lines_with_pages):
    found=[]
    for i,(page,text) in enumerate(lines_with_pages):
        for m in LABEL.finditer(text):
            if m[1][0].isdigit():
                rest=text[m.end():].lstrip(". ")
                if not rest and i+1<len(lines_with_pages):
                    rest=lines_with_pages[i+1][1]
                if not VERBS.match(rest):
                    continue
            found.append((compact(m[1]),m[1],page))
    counts=Counter(code for code,_,_ in found)
    require(found and all(v==1 for v in counts.values()),"Repeated or missing change label: "+str(counts.most_common(2)))
    return found


def pdf_rows(pages):
    lines_with_pages=[]
    for page_no,page in enumerate(pages,1):
        for row in page.splitlines():
            clean=" ".join(row.split())
            if clean and not re.fullmatch(r"(?:\d+|Page \d+ of \d+)",clean):
                lines_with_pages.append((page_no,clean))
    start,=[i for i,(_,t) in enumerate(lines_with_pages) if t=="Implementation"]
    stop,=[i for i,(_,t) in enumerate(lines_with_pages) if t=="Review" and i>start]
    return lines_with_pages[start+1:stop],lines_with_pages[stop:]


def concordance(body,pages):
    """Keep page numbers and literal labels from the two publications."""
    rules,after=sections(body)
    instructions,amendments=pdf_rows(pages)
    source=compact("".join(rules))
    printed=compact("".join(v for _,v in instructions)).translate(str.maketrans("","","•\uf0b7\u00ad"))
    require(source==printed,"PDF and HTML Implementation sections differ")
    visible=labels([(None,line) for line in after])
    paper=labels(amendments)
    require([c for c,_,_ in visible]==[c for c,_,_ in paper],
            "PDF and HTML change identifiers differ")
    return rules, [(c,label,p) for (c,label,_),(_,_,p) in zip(visible,paper,strict=True)],sorted({i for i,_ in instructions})


def number(code):
    m=re.fullmatch(r"([A-Z0-9().\-]*[A-Z.\)])([0-9]+)",code)
    require(m,"Unrecognised identifier "+code)
    return m[1],int(m[2])


def expand(text,aliases):
    bits=SEPARATOR.split(text)
    require(len(bits) in {1,3},"Unparsed list: "+text)
    names=[compact(v) for v in bits[::2]]
    if len(names)==1:
        number(names[0])
        return names,"single",False
    start,end=names
    a,lo=number(aliases.get(start,start))
    b,hi=number(aliases.get(end,end))
    require(a==b and lo<hi,"Mixed or unsorted identifiers "+text)
    connector=bits[1].lower()
    if connector=="to":
        prefix,_=number(start)
        return [start,*[prefix+str(i) for i in range(lo+1,hi)],end],connector,False
    return [start,end],connector,hi>lo+1


def instruction(key,text,order):
    if key=="cp1373":
        require("Treaty between" in text and "enters into force" in text,"Check treaty trigger")
        day=None
    else:
        day=to_date(text)
    time=TIME.search(text)
    if "effect at" in text:
        require(time, "Read time in "+key)
    if time:
        require(int(time[1])<24 and int(time[2])<60, "Invalid clock in "+key)
    return dict(order=order,heading=text,date=day,clock=time[1]+":"+time[2] if time else None,
                zone=time[3] if time else None,scope=("other" if text.startswith("All other")
                    else "all" if text.startswith("The changes in this Statement") else "list"),
                lists=[],changes=[])


def groups(key,implementation):
    groups=[]
    for line in implementation:
        if "shall take effect" in line:
            groups.append(instruction(key,line,len(groups)+1))
        elif key=="hc556" and line.startswith(("However, where","Applications submitted")):
            require(len(groups)==1 and not groups[0]["lists"],"HC 556 exception moved")
            groups[0]["heading"]+=" "+line
        else:
            require(groups and groups[-1]["scope"]=="list","Orphan list in "+key)
            marks,join,gap=expand(line,VARIANTS.get(key,{}))
            groups[-1]["lists"].append(dict(text=line,labels=marks,join=join,gap=gap))
    for g in groups:
        require(bool(g["lists"])==(g["scope"]=="list"),"Empty implementation group")
        head=g["heading"].lower()
        g["saving_language"]="rules in force on" in head or "rules in force at" in head
        g["certificate"]="certificate of sponsorship" in head
        g["linked_family"]="partner or dependent child" in head
        g["without_certificate"]="does not require a certificate" in head
    return groups


def match(key,rules,actual):
    clauses=groups(key,rules)
    allowed=VARIANTS.get(key,{})
    seen=set()
    allocated={}
    literal={c for c,_,_ in actual}
    fallback=None
    for g in clauses:
        if g["scope"]!="list":
            require(not fallback and ((g["scope"]=="all" and len(clauses)==1) or g==clauses[-1]),"Ambiguous remainder")
            fallback=g
        for row in g["lists"]:
            for raw in row["labels"]:
                code=allowed.get(raw,raw)
                require(code in literal and code not in allocated,"No unique label for "+raw+" in "+key)
                if code!=raw:
                    require(raw not in literal,"Ambiguous variant "+raw)
                    seen.add(raw)
                allocated[code]=(g,"variant" if raw!=code else "literal",raw)
    require(seen==set(allowed),"Revisit variant register for "+key)
    records=[]
    for code,label,page in actual:
        clause,how,listed=allocated.get(code,(fallback,fallback["scope"] if fallback else "unnamed",None))
        if clause:
            clause["changes"].append(code)
        records.append(dict(code=code,label=label,page=page,block=clause["order"] if clause else None,
                            match=how,listed=listed))
    require(all(g["changes"] for g in clauses),"Empty clause")
    counts=Counter(x["match"] for x in records)
    counts.update(changes=len(records),blocks=len(clauses),listed=len(allocated))
    counts.update(item["join"] for g in clauses for item in g["lists"])
    counts["nonadjacent"]=sum(x["gap"] for g in clauses for x in g["lists"])
    return dict(blocks=clauses,records=records,counts=dict(counts))
