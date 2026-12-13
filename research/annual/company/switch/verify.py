"""Join the two Bills, revisions, calculation steps and HMRC’s worked figures."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
import history

from guidance import load
from observed import act,check,digest,legal,manifest,serial,text,unique,words

HERE=Path(__file__).resolve().parent
OUT=HERE/"results.json"
SCHEDULE="schedule-2-paragraph-"
PERIOD="switch/evidence"
CTA="ukpga/2009/4/"
TRANS="procedure/transitions"
PREFIX="ukpga/2024/3/schedule/2/"
EDITS=[
    ("enacted",TRANS,"switch.xml"),
    ("2025-03-20",TRANS,"applicable.xml"),
    ("2025-11-25",PERIOD,"before-switch.xml"),
    ("2025-11-26",PERIOD,"date-switch.xml"),
    ("2026-03-17","index/display","7.xml"),
    ("2026-03-18",PERIOD,"assent-switch.xml"),
    ("2026-12-01",TRANS,"current.xml")
]
OLD=[
    ("15","1195","film","index/support","P15.xml"),
    ("15A","1216C","television","index/correction","P15A.xml"),
    ("15B","1217C","video games","index/support","P15B.xml"),
]


def triplet(schedule):
    entries=[]
    for i,(part,section,relief,folder,f) in enumerate(OLD,1):
        old=act(folder,f,CTA+"part/"+part+"/2026-12-01/data.xml")
        chapter=unique(old,"part-"+part+"-chapter-3")
        check("Relief under this Chapter (“"+relief+" tax relief”)" in text(unique(chapter,"section-"+section+"-2")),
              "Source of earlier relief "+relief)
        suffix="i"*i
        line,=legal(unique(schedule,SCHEDULE+"21-1-b-"+suffix))
        name=re.fullmatch(re.escape(relief)+r" tax relief under Chapter 3 of Part (\w+) of (?:CTA 2009|that Act),(?: or| and)?",line)
        check(name and name[1]==("15","15A","15")[i-1],"Legislative reference in 21(1)(b)("+suffix+")")
        before=unique(schedule,SCHEDULE+"18-6-a-"+suffix)
        check("Part "+part+" of CTA 2009" in text(before),"Paragraph 18 comparator")
        entries.append(dict(relief=relief,printed=name[1],actual=part,section=section,
                            match=part==name[1],source=manifest(folder)[f]["url"]))
    return entries


def copy_21(node):
    body=unique(node,SCHEDULE+"21")
    numbers=[text(s) for s in body.findall(".//{*}Pnumber")]
    check(numbers=="21 1 a b i ii iii c 2 3 4".split(),"Paragraph 21 divisions")
    lines=legal(body)
    check(len(lines)==10,"Paragraph 21 scope")
    for i,(step,historical) in enumerate([(1,"qualifying expenditure incurred to date"),(4,"amount taken as ‘E’")],3):
        line,=legal(unique(body,SCHEDULE+"21-"+str(i)))
        check(f"step {step} in section 1179CA(1)" in line and historical in line and "1217CG(1) or (2)" in line,
              "Step and its comparator")
    return lines


def version(row,baseline):
    date,folder,leaf=row
    page=act(folder,leaf,PREFIX+"part/5/"+date+"/data.xml")
    check(copy_21(page)==baseline,"Text of paragraph 21 changed at "+date)
    inserted=date!="enacted" and date>="2026-03-18"
    matches=page.findall('.//*[@id="'+SCHEDULE+'24A"]')
    check(len(matches)==int(inserted),"Publication of 24A on "+date)
    last="24A" if inserted else "24"
    check("19 to "+last+" (but not" in text(unique(page,SCHEDULE+"18-5")),"Notional periods "+date)
    if inserted:
        check("special video games relief" in text(unique(page,SCHEDULE+"24A-1")),"Separate prior-relief test")
        start,finish=legal(unique(page,SCHEDULE+"24A-2"))[-2:]
        check("before the opt-in period" in start and "not European expenditure" in start
              and "any later accounting period" in finish and "not UK expenditure" in finish,"Two filters")
    return dict(version=date,paragraph24A=inserted,paragraph18=last,
                internal_links=len(page.findall(".//{*}InternalLink")),
                url=manifest(folder)[leaf]["url"],valid=page.findtext(".//{*}valid"))


def rendered(page):
    number=unique(page,SCHEDULE+"21-1-b-iii")
    parent,=[p for p in page.findall(".//{*}p") if number in list(p)]
    check(text(number)=="(iii)" and text(list(parent)[1])==history.GAME+", and" and not parent.findall(".//{*}a"),
          "A change to the unlinked reference in the rendered sentence")
    return text(list(parent)[1])


def catalogue(page,title):
    check(page.findtext(".//{*}title")==title,"Wrong catalogue")
    group,=[n for n in page.findall(".//{*}div") if n.findtext("{*}h3")=="Associated Documents"]
    check("There are no associated documents for this legislation." in text(group)
          and not group.findall(".//{*}a") and not any("correction" in text(a).lower()
          or "corrig" in a.get("href","") for a in page.findall(".//{*}a")),"Check the correction list")


def changes():
    original=act(TRANS,"tabled.xml",PREFIX+"enacted/data.xml")
    check("Part 15, 15A or 15B" in text(unique(original,SCHEDULE+"20-1-a")),"Trade continuation")
    check("1179BB(3)" in text(unique(original,SCHEDULE+"20-5")) and
          "1217BA" in text(unique(original,SCHEDULE+"20-5")),"Profit calculation")
    lines=copy_21(original)
    releases=[version(r,lines) for r in EDITS]
    check([r["internal_links"] for r in releases]==[81]*5+[0]*2,"Recheck version markup")
    for edition,leaf in [("enacted","text.html"),("2026-12-01","section.html")]:
        page=act(PERIOD,leaf,PREFIX+"paragraph/21/"+edition)
        check(rendered(page)==lines[5],"Printed and rendered wording")
    for year,n,leaf in [(2024,3,"old.html"),(2026,11,"new.html")]:
        catalogue(act(PERIOD,leaf,f"ukpga/{year}/{n}/resources"),f"Finance Act {year}")
    later=act("index/comment","3.xml","ukpga/2026/11/section/32/enacted/data.xml")
    check("Schedule 2 to FA 2024" in text(unique(later,"section-32-1")) and
          "After paragraph 24 insert" in text(unique(later,"section-32-2")) and
          "for Step 2 there were substituted" in text(unique(later,"section-32-2")) and
          history.APPLIES in text(unique(later,"section-32-4")),"Modification, parent or operative date")
    return dict(parts=triplet(original),versions=releases,paragraph21=digest(serial(lines)))


def steps():
    at_switch=act(PERIOD,"at.xml",CTA+"part/14A/2025-11-26/data.xml")
    after=act("evidence","later.xml",CTA+"part/14A/2026-12-01/data.xml")
    for s in ("1179AB-1","1179BB-3","1179CA-1","1179CA-2","1179FN-1"):
        check(legal(unique(at_switch,"section-"+s))==legal(unique(after,"section-"+s)),"Ordinary operation "+s)
    operation=legal(unique(after,"section-1179CA-1"))
    indices=[operation.index(f"Step {i}") for i in range(1,6)]
    for i,needle in zip(indices,["relevant global expenditure","not UK expenditure","exceeds 80%",
                                "last entitled to, and claimed","relevant percentage"],strict=True):
        check(needle in operation[i+1],"Calculation step "+needle)
    check("used or consumed in the United Kingdom" in text(unique(after,"section-1179AB-1")),"UK test")
    check("34%" in text(unique(after,"section-1179FN-1")),"Games rate")
    before=act(PERIOD,"before.xml",CTA+"part/15B/2025-11-25/data.xml")
    for chapter in (before,act(PERIOD,"start.xml",CTA+"part/15B/2025-11-26/data.xml")):
        check("provided from within the United Kingdom or the European Economic Area" in
              text(unique(chapter,"section-1217AE-1")),"European test")
        check("1217DC (transfer of terminal losses" in text(unique(chapter,"section-1217E-1")),
              "Special relief includes a second route")
        for i in (1,2):
            provision=text(unique(chapter,"section-1217CG-"+str(i)))
            check("European expenditure" in provision and "80%" in provision and
                  ("qualifying expenditure incurred to date" in provision)==(i==2),"First and later deductions")
    return digest(serial(operation))


def company(reading):
    heading="Company B produces a video game across two accounting periods."
    check(reading.count(heading)==1,"Find exactly one company in the games example")
    intro,example=reading.split(heading)
    check("on or after 26 November 2025" in intro and "not UK expenditure" in intro,"Application date")
    figures=[int(n.replace(",","")) for n in re.findall(r"£([0-9]+(?:,[0-9]{3})*)(?![\dm]|,\d)",example)]
    check(figures==[1000000,900000,100000,1000000,600000,400000,1000000,1000000,2000000,400000,
                    100000,2000000,400000,100000,1500000],"Figures or their order")
    check(example.strip().endswith("Company B applies steps 3 to 5 as normal."),"End of published calculation")
    return dict(old_world=figures[0],old_europe=figures[1],old_uk=None,new_world=figures[3],new_uk=figures[4],
                first=figures[8],second=figures[-1])


def projection(facts):
    old=facts["old_world"]
    now=facts["new_world"]
    prior=min(facts["old_europe"],old*4//5)
    check(old%5==now%5==0,"Exact illustration")
    check(facts["first"]==old+now and facts["second"]==facts["old_europe"]+facts["new_uk"],
          "Published intermediate results")
    u=min(facts["second"],(old+now)*4//5)-prior
    v=min(facts["new_uk"],now*4//5)
    return dict(previous=prior,combined=u,current_only=v,combined_step5=u*34//100,current_step5=v*34//100)


def verify(pdf=False):
    check(digest((HERE/"protocol.md").read_bytes())=="f7684c3d644c88a17811bd80421ef208ee33b29df2de3f2c2921f6e9a5ce2f63","Plan")
    check(digest(history.OUT.read_bytes())=="84d41ad04611ef348f63ae22b2d85c6a0311ffa30b4f1c4db097d7cc27fe4eb5","Print record")
    history.record(pdf)
    data=changes()
    data["ordinary_steps"]=steps()
    guidance=load()
    check("Step 1 and Step 4 of section 1179CA" in guidance["crec092200"] and
          "Video games | 34%" in guidance["crec061300"] and
          all(s in guidance["lords"] for s in ("163. Paragraph 21","Step 1","‘E’","Step 4")),"Same two steps")
    facts=company(guidance["crec061100"])
    calc=projection(facts)
    case,=[r for r in json.loads((HERE/"model/cases.json").read_bytes())["cases"] if r["id"]=="company-b"]
    check(all(case[k]==facts[k] for k in ("old_world","new_world","old_uk","old_europe","new_uk")) and
          case["original"] is None and case["revised"]["both"]==calc["combined"] and
          case["revised"]["projected"]==calc["combined_step5"] and case["current_only"]==calc["current_only"],
          "The numerical model uses a different example")
    data.update(published=facts,derived=calc)
    return data


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    parser.add_argument("--pdf",action="store_true")
    args=parser.parse_args()
    result=serial(verify(args.pdf))
    if args.write:
        OUT.write_bytes(result)
    check(OUT.read_bytes()==result,"Check the comparison register")
    print("Three regimes, seven dated readings, two HTML pages and the worked example",digest(result))
