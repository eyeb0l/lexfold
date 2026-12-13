"""Read the conversion power, printed instruments and the guidance independently."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from observed import act, check, digest, manifest, pdf_compare, serial, source, text, unique, words
from guidance import Speech
from terms import compare as t

EVIDENCE = "conversion/evidence"
PRINT = "conversion/print"
FILE = HERE / "documents.json"
CTA = "ukpga/2009/4/"
FINANCE = "ukpga/2024/12/"
HMRC = "https://www.gov.uk/hmrc-internal-manuals/creative-industries-expenditure-credit-manual/crec021110"
GUIDE = "https://www.gov.uk/government/publications/drafting-bills-for-parliament/2024-03-19-drafting-guidance"
TREASURY = ("https://data.parliament.uk/DepositedPapers/Files/DEP2024-0509/"
            "FST_letter_to_Pauline_Latham_and_Christina_Rees.pdf")
COURT = "https://www.scotcourts.gov.uk/media/j0ym05jv/2005csih56-pacitti-jones-vclaire-obrien.pdf"
EXTERNAL = {"manual.html":HMRC,"manual.json":HMRC.replace("/hmrc-internal","/api/content/hmrc-internal"),
            "draft.html":GUIDE,"minister.pdf":TREASURY,"pacitti.pdf":COURT}
DATES = ["2025-03-19","2025-03-20","2025-04-29","2026-12-01"]


def series():
    earlier = act("index/support","s15.xml",FINANCE+"section/15/enacted/data.xml")
    provision = unique(earlier,"section-15")
    baseline = [t.paragraph(provision,str(i)) for i in range(1,10)]
    sample = {}
    for key,day in zip(("8","9","1","7"),DATES,strict=True):
        root = act(EVIDENCE,key+".xml",FINANCE+f"section/15/{day}/data.xml")
        section = unique(root,"section-15")
        values = [t.paragraph(section,str(i)) for i in range(1,10)]
        check(values[:7]+values[8:]==baseline[:7]+baseline[8:],"Change outside subsection (8)")
        old = day < "2025-03-20"
        check(values[7]==baseline[7] if old else re.fullmatch(r"\(8\)(?: \.)+",values[7]),
              "Check the date of omission")
        sample[day] = dict(former_eight=old, sha256=digest(serial(values)))
    clauses = t.instructions(act("../evidence",t.ACT))
    t.omit_clause(clauses)
    change = t.one(act("../evidence",t.ACT).iter(t.L+"DateOfEnactment"),"assent date")
    check(text(change)=="[20th March 2025]" and
          clauses[14].endswith("claims made on or after the day on which this Act is passed."),
          "Claims commencement")
    check(baseline[1].endswith("may not be made in reliance on those amendments before 1 April 2025.")
          and baseline[3].endswith("may not be made before the appointed day."), "Two different events")
    check("existing certificate was granted further to an application made before" in baseline[5]
          and baseline[5].endswith("application made within the period of 6 months beginning with that day."),
          "Application dates")
    check("granted in reliance on subsection (6)" in baseline[6]
          and baseline[6].endswith("in respect of any completed accounting period."), "Saving")
    check("1179DJ(8) and 1179FC(8)" in clauses[15] and "1179DJA" not in clauses[15],
          "Check extent of transitional benefit")
    return dict(original=baseline, dated=sample, amendments={str(i):clauses[i] for i in range(12,16)})


def conditions():
    appointment = act(EVIDENCE,"2.xml","uksi/2024/1010/made/data.xml")
    opening = text(unique(appointment,"regulation-2"))
    check("section 15(4)" in opening and opening.endswith("is 30th October 2024."),"Appointed day")
    check("England and Wales, Scotland and Northern Ireland" in text(unique(appointment,"regulation-1")),
          "Territorial scope")
    s5 = act(EVIDENCE,"3.xml","ukpga/1978/30/section/5/2024-10-30/data.xml")
    interpretation = text(unique(s5,"section-5"))
    schedule = act(EVIDENCE,"4.xml","ukpga/1978/30/schedule/1/2024-10-30/data.xml")
    month = t.one((text(x) for x in schedule.iter(t.L+"Text") if "calendar month" in text(x)), "month")
    check("unless the contrary intention appears" in interpretation and
          "“Month” means calendar month." in month, "Default construction")

    targets = {}
    for number,key in (("5","1179DJ"),("6","1179DJA")):
        root = act(EVIDENCE,number+".xml",CTA+f"section/{key}/2025-04-29/data.xml")
        item = t.visible(unique(root,"section-"+key))
        for d in ("assent","later"):
            destination = t.projection(act("evidence",d+".xml",CTA+"part/14A/"+t.DATES[d]+"/data.xml"))[0]
            check(item==t.visible(destination[key]),"Cross-check "+key)
        targets[key] = item
    low = targets["1179DJA"]
    check("the application for the certificate specifies" in low and
          "a certificate under section 1179DM has effect in relation to the film; and vice versa" in low and
          "A low-budget certificate may be surrendered" in low and
          "has effect on that day the return is submitted" in low, "Check low-budget test")
    check("on the day on which the production company’s company tax return is submitted" in
          targets["1179DJ"], "Check ordinary test")

    films = act(PRINT,"6.xml","ukpga/1985/21/schedule/1/2025-04-29/data.xml")
    company = t.one((n for n in films.iter(t.L+"P1") if t.num(n)=="2"), "application")
    issue = t.one((n for n in films.iter(t.L+"P1") if t.num(n)=="3"), "issue")
    check("The film production company may apply" in t.visible(company)
          and "he shall certify the film accordingly" in t.visible(issue),
          "Application and grant roles")
    normal = act(PRINT,"7.xml","uksi/2006/3281/made/data.xml")
    standard = text(unique(normal,"regulation-3"))
    check("other than a co-production film" in standard and "in writing to the Secretary of State" in standard,
          "Ordinary application")
    rules = act("index/support","lowfilm.xml","uksi/2024/1009/made/data.xml")
    laid = {sig:[n.attrib["Date"] for n in r.iter() if n.tag.endswith("}Laid")]
            for sig,r in (("1009",rules),("1010",appointment))}
    check(laid=={"1009":["2024-10-09"],"1010":[]} and
          text(t.one(rules.iter(t.L+"LaidDate"),"date laid"))=="Laid before Parliament 9th October 2024",
          "Check laying record")
    terms = text(unique(rules,"regulation-4"))
    check("The application must include or be accompanied by" in terms and
          "a statutory declaration" in terms and "a report prepared by" in terms and
          "statutory auditor" in terms,"Evidence and conditions")
    return dict(appointment=opening, interpretation=interpretation, month=month, ordinary=standard,
                rules=terms, laid=laid, destination={k:digest(x.encode()) for k,x in targets.items()},
                sections={t.num(x):digest(t.visible(x).encode()) for x in (company,issue)},
                attempts={k:v["http"] for k,v in manifest(PRINT).items() if v["http"]!=200})


def compact(x):
    return re.sub(r"\s+","",x)


def find_prints(*pages):
    def match(*readings):
        result=[]
        for value,markers in zip(readings,pages,strict=True):
            unit=compact(value)
            for marker in markers:
                check(compact(marker) in unit, "Check printed wording "+marker[:82])
            result.append(digest(serial(markers)))
        return result
    return match


def statute_prints(clauses,pdf):
    def section(a,b):
        passage = a[a.index("15 Section 14: commencement and transition"):]
        name = "Finance (No. 2) Act 2024 (c. 12)"
        footer = t.one((s for s in [name+" 11","11 "+name] if passage.endswith(s)), "Act footer")
        core = passage[passage.index("(1)"):-len(footer)]
        core += " "+b[:b.index("16 Increase in theatre tax credit")]
        check(compact(core)==compact(" ".join(clauses)), "Section 15 print")
        return digest(compact(core).encode())

    docs = [
        ("ukpga/2024/12/pdfs/ukpga_20240012_en.pdf",[15,16],section),
        ("uksi/2024/1010/pdfs/uksi_20241010_en.pdf",[1],find_prints([
            "conferred by section 15(5)","2. The day appointed for the purposes of section 15(4)",
            "may not be made) is 30th October 2024"])),
        ("uksi/2024/1009/pdfs/uksi_20241009_en.pdf",[1,2,3,4],find_prints(
            ["Laid before Parliament","9th October 2024","does not exceed £23,500,000."],
            ["The application must include or be accompanied by","a statutory declaration","a report prepared"],
            ["a statutory auditor under section 1212"],["Regulation 4(2)(a)","Particulars and Evidence"])),
        ("uksi/2024/1009/pdfs/uksiem_20241009_en_001.pdf",[3,4],find_prints(
            ["6.3 A separate instrument made under s.15(5) Finance (No. 2) Act 2024, which is not subject to parliamentary procedure",
             "certification as a low-budget film from 30 October 2024"],
            ["12.1 As the instrument is subject to negative resolution procedure"])),
        ("uksi/2006/3281/pdfs/uksi_20063281_en.pdf",[2],find_prints([
            "other than a co-production film, shall be made in writing to the Secretary of State",
            "5.—(1) The application shall be accompanied by a statutory declaration"])),
    ]
    result = {}
    for i,(locator,pages,project) in enumerate(docs,1):
        name=str(i)+".pdf"
        body=source(PRINT,name,locator)
        if pdf:
            record = pdf_compare(body,pages,project)
        else:
            record = json.loads(FILE.read_bytes())["prints"][name]
            check(record["sha256"]==digest(body) and record["pages"]==pages,"Changed print")
        result[name]=record
    return result


def page(raw):
    speech = Speech()
    speech.feed(raw)
    speech.close()
    return t.one(speech.blocks,"published text")


def texts(records,history,manual,guidance):
    detail = history["details"]
    check(history["base_path"]==HMRC.removeprefix("https://www.gov.uk")
          and history["document_type"]=="hmrc_manual_section" and detail["section_id"]=="CREC021110",
          "Manual identity")
    api = page('<main><div data-module="govspeak">'+detail["body"]+'</div></main>')
    check(api == manual, "Check GOV.UK text against the content API")
    start = manual.index("Certificate applications")
    end = manual.index("AVEC claims before 1 April 2025")
    passages = manual[start:end] + [x for x in manual[end:] if "1 May 2025" in x]
    key = t.one((x for x in guidance if "8.1.19 A period" in x),"drafting note")
    return dict(receipts=records, manual=passages, body_sha256=digest(serial(manual)),
                dates={k:history[k] for k in ("first_published_at","public_updated_at","updated_at")},
                drafting=key)


def external(folder):
    if folder:
        log=json.loads((folder/"observations.json").read_bytes())
        raw = {f:(folder/f).read_bytes() for f in EXTERNAL}
        records = {f:log[f] for f in raw}
        for f,body in raw.items():
            check(digest(body)==records[f]["sha256"] and len(body)==records[f]["bytes"],"Body "+f)
        details=texts(records,json.loads(raw["manual.json"]),page(raw["manual.html"].decode()),
                      page(raw["draft.html"].decode()))
        details["committee"]=log["jcsi.pdf"]
        details["treasury"]=pdf_compare(raw["minister.pdf"],[1,4],find_prints(
            ["POWERS CONTAINED IN FINANCE BILL 2023-24","16 May 2024"],
            ["Clause 15: Section 14: Commencement and transition",
             "applications to convert an existing standard film certificate into a low-budget certificate "
             "may only be made up to six months after that day. Any regulations made under this power would "
             "be subject to negative procedure."]))
        details["pacitti"]=pdf_compare(raw["pacitti.pdf"],[4,5],find_prints(
            ["the day on which the employee starts work is to be included in the reckoning",
             "three months beginning with the effective date of termination"],
            ["the period of twelve calendar months, which began with 8 April 2002, ended with 7 April 2003"]))
    else:
        details=json.loads(FILE.read_bytes())["external"]
    return validate(details)


def validate(details):
    for f,url in EXTERNAL.items():
        log=details["receipts"][f]
        check(log["url"]==url and log["file"]==f and log["http"]==200 and log["bytes"]>0
              and re.fullmatch("[0-9a-f]{64}",log["sha256"]), "Receipt for "+f)
    for k,name,pages in [("treasury","minister.pdf",[1,4]),("pacitti","pacitti.pdf",[4,5])]:
        check(details[k]["sha256"]==details["receipts"][name]["sha256"]
              and details[k]["pages"]==pages,"Check "+k)
    blocked=details["committee"]
    check(blocked["url"]=="https://committees.parliament.uk/publications/45511/documents/225524/default/" and
          blocked["http"]==403 and "sha256" not in blocked,"Committee report access")
    manual=details["manual"]
    check(len(manual)==5 and manual[1].endswith("opened on 30 October 2024.") and
          manual[2].startswith("Before 1 May 2025,") and
          "can contact the BFI to convert it into a low-budget certificate" in manual[2] and
          "From 1 May 2025," in manual[2] and
          "applies for and receives a regular film certificate" in manual[3]
          and "company applied for a regular certificate on or after 30 October 2024" in manual[4],
          "Read the guidance date again")
    check("8.1.19 A period expressed in months beginning with a day" in details["drafting"]
          and "immediately before" in details["drafting"] and "the end of 5 May." in details["drafting"],
          "Check interpretation")
    return details


def read(pdf=False,folder=None):
    data = series()
    return dict(series=data, conditions=conditions(), prints=statute_prints(data["original"],pdf),
                external=external(folder), addresses={f:manifest(f) for f in (EVIDENCE,PRINT)})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf",action="store_true")
    parser.add_argument("--originals",type=Path)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    check(not args.record or args.originals, "Record from the external originals")
    out=serial(read(args.pdf or bool(args.originals), args.originals))
    if args.record:
        FILE.write_bytes(out)
    check(FILE.read_bytes()==out,"Document comparison changed")
    print("Four revision dates, five statutory prints, appointment, application and grant, guidance and comparators")
