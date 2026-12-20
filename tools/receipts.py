"""Checked XML already obtained during a study can also support its source entry.

A full archive is required here: a manifest or a quotation alone is insufficient.
No inference of commencement or legal applicability is made from locator equality.
"""
from __future__ import annotations

import gzip
import json
import hashlib
from urllib.parse import urldefrag, urlsplit
from xml.etree import ElementTree as ET

from library import ROOT, RESEARCH, read

DC = "{http://purl.org/dc/elements/1.1/}"
OUTWARD = sorted((RESEARCH/"annual/display/outward").glob("*/manifest.json"))
SAFEGUARDS = RESEARCH/"annual/safeguards"
COMPANY = RESEARCH/"annual/company"
COMPANY_PAGES = sorted(f for f in COMPANY.glob("*/*/manifest.json") if f.parent.name!="bills")
ELECTRONIC = COMPANY / "procedure/electronic/evidence"
COMPANY_PAGES.append(ELECTRONIC / "manifest.json")
TWIN = RESEARCH/"verification/twin"
PASSAGES = [TWIN/d/"manifest.json" for d in ("evidence","edition","control","context")]
PASSAGES.extend(RESEARCH/"verification"/subdir/"manifest.json" for subdir in (
    "pinpoints/laws","retrieval/evidence","retrieval/outer","retrieval/navigation",
    "retrieval/continuation","retrieval/civil","service/evidence","sameday/controls",
    "sameday/notes/evidence","sameday/substitution/evidence","sameday/transition/evidence",
    "sameday/interval/construction/evidence","detached/evidence","territorial/evidence","territorial/scan/evidence"
))
SUPPLEMENTS = sorted(SAFEGUARDS.glob("*/manifest.json")) + COMPANY_PAGES + PASSAGES


def files():
    for name in ("changes/evidence","changes/controls","changes/versions/evidence",
                 "changes/versions/deposits/evidence","validation/changes/evidence","territories/evidence","formal/evidence",
                 "models/convictions/evidence","models/clocks/evidence","models/place/evidence",
                 "boundary/evidence","liberty/evidence","judgments/management/evidence",
                 "judgments/management/holdings/evidence","judgments/management/capacity/evidence",
                 "judgments/whole/earlier/checks/statutes","judgments/whole/earlier/checks/vat",
                 "judgments/statutes/evidence","reassessment/information",
                 "reassessment/housing","validation/references/evidence","annual/evidence","annual/primary/evidence",
                 "annual/partials/evidence",
                 "reassessment/institutions/evidence","annual/editions",
                 "validation/bilingual/evidence","draft_review/evidence","draft_review/baselines/evidence",
                 "changes/notices/evidence","changes/notices/procurement/evidence","annual/blocks/limits/controls","annual/blocks/supporters/evidence",
                 "annual/company/evidence",*(m.parent.relative_to(RESEARCH) for m in OUTWARD+SUPPLEMENTS),
                 "validation/bilingual/controls","annual/printing/controls","validation/references/minister"):
        directory=RESEARCH/name
        # Some dated Companies Act requests returned text whose edition
        # had already ended. They are diagnostic observations only.
        rejected = (read(directory.parent/"record.json")["legislation"]["outside"]
                    if name == "judgments/management/capacity/evidence" else {})
        for key, row in read(directory/"manifest.json").items():
            if key in rejected:
                continue
            if row.get("file","").endswith(".xml.gz") and row["url"].endswith("/data.xml"):
                yield (row.get("resolved") or row["url"]).removesuffix("/data.xml"), directory/row["file"], row["observed"],row["sha256"]
    # Re-use the second dated copy here. The two saved versions remain separately
    # identified in the comparison and the atlas keeps its first text.
    again=RESEARCH/"verification/sameday/evidence"
    for row in read(again/"manifest.json").values():
        path=again/row["file"] if "file" in row else ROOT/row["reuse"]
        yield row["url"].removesuffix("/data.xml"),path,row["observed"],row["sha256"]
    directory=RESEARCH/"authority/evidence"
    receipts=read(directory/"receipts.json")
    for key,digest in receipts["xml"].items():
        yield receipts["sources"][key]["url"],directory/(key+".xml.gz"),receipts["observed"],digest


def archived():
    result={}
    for url, path, observed, digest in files():
        raw=gzip.decompress(path.read_bytes())
        if hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError(f"Archived XML changed: {path}")
        root=ET.fromstring(raw)
        identifier=root.findtext(".//"+DC+"identifier","")
        parsed=urlsplit(identifier)
        if (parsed.hostname!="www.legislation.gov.uk" or parsed.path!=urlsplit(url).path
            or root.tag not in {"{http://www.legislation.gov.uk/namespaces/legislation}"+name for name in ("Legislation","EN")}):
            raise ValueError(f"Recorded locator mismatch: {url} returned {identifier}")
        title=" ".join(root.findtext(".//"+DC+"title","").split())
        row=dict(url=url,status="archived-xml-matched",http=200,
                 xml_identifier=identifier,checked_utc=observed,sha256=digest,
                 archive=path.relative_to(ROOT).as_posix(),instrument_title=title)
        if url not in result or observed>result[url]["checked_utc"]:
            result[url]=row
            result[url+"/data.xml"]=dict(row,url=url+"/data.xml")
    return result

def company_pages(add):
    """Register only the responses obtained for the company studies."""
    def unpack(path):
        return json.loads(gzip.decompress((COMPANY/path).read_bytes()))

    sources=read(COMPANY/"conversion/documents.json")["external"]["receipts"]
    for name,label in [("manual.html","HMRC · CREC021110 · Independent films"),
                       ("minister.pdf","HM Treasury · Finance Bill powers · 16 May 2024"),
                       ("pacitti.pdf","Pacitti Jones v O’Brien [2005] CSIH 56"),
                       ("draft.html","Office of the Parliamentary Counsel · Drafting guidance")]:
        add(sources[name],label,name.endswith(".pdf"))
    fields=unpack("switch/inputs/versions.json.gz")
    for row in [*unpack("guidance.json.gz").values(),*fields["guidance"].values(),
                unpack("switch/inputs/description.json.gz")]:
        add(row,row["title"])
    add(fields["updates"],"HMRC · Changes to the Creative Industries Expenditure Credit Manual")
    for row in fields["requests"].values():
        section=row["source"].split("/")[-1].upper()
        add(row,f"HMRC · {section} · UK Government Web Archive · {row['memento'][:10]}")
    for subdir in ("referee", "procedure/objection"):
        directory=COMPANY/subdir/"evidence"
        for name, row in read(directory/"manifest.json").items():
            stored=gzip.decompress((directory/row["file"]).read_bytes())
            if hashlib.sha256(stored).hexdigest()!=row["sha256"]:
                raise ValueError("Archived filing evidence has changed "+name)
            reference=row["source"].split("/")[-1]
            if reference.startswith("crec"):
                label="HMRC · "+reference.upper()
            elif reference=="support-your-claim-for-creative-industry-tax-reliefs":
                label="HMRC · Supporting a claim for creative industry tax reliefs"
            elif name.startswith("publication-"):
                label="HMRC · Directions under regulations 3 and 10"
            elif name.startswith("direct"):
                label="HMRC · Creative industry tax relief directions"
            else:
                label="HMRC · General directions on company tax returns"
            add(dict(row,sha256=row["response_sha256"]),label+" · UK Government Web Archive · "+row["memento"][:10])
    history=read(COMPANY/"switch/history.json")["receipts"]
    for name,label in [
        ("draft.pdf","Creative tax reliefs · July 2023 draft"),
        ("print.pdf","Finance Bill · HL Bill 45 · 6 February 2024"),
        ("switch.pdf","Finance Bill · Lords print · 12 March 2026"),
    ]:
        add(history[name],label,True)
    for directory,leaf,title in [
        ("identifiers/panels","appointment.pdf","SI 2023/1382 · Commencement and savings"),
        ("identifiers/panels","power.pdf","SI 2023/779 · Power to make regulations"),
        ("identifiers/panels","explanatory.pdf","SI 2023/1273 · Explanatory memorandum"),
        ("identifiers/panels","copy.pdf","SI 2023/1273 · Panel remuneration and reports"),
        ("identifiers/print","panels.pdf","Financial Services and Markets Act 2023 · Print edition"),
        ("identifiers/print","address.pdf","Digital Markets, Competition and Consumers Act 2024 · Print edition"),
        ("procedure/delivery","8.pdf","Finance Act 2024"),
        ("switch/evidence","FA26.pdf","Finance Act 2026"),
        ("procedure/electronic/evidence","2003-282.pdf","SI 2003/282 · Electronic communications"),
        ("procedure/electronic/evidence","2009-3218.pdf","SI 2009/3218 · Electronic filing"),
        ("procedure/electronic/evidence","2023-813.pdf","SI 2023/813 · R&D claims"),
        ("procedure/electronic/evidence","2024-950.pdf","SI 2024/950 · R&D relief"),
        ("procedure/electronic/evidence","2025-172.pdf","SI 2025/172 · Electronic delivery"),
        ("procedure/electronic/evidence","memorandum25.pdf","SI 2025/383 · Explanatory memorandum"),
        ("procedure/evidence","made.pdf","SI 2024/320 · Creative sector claims"),
        ("procedure/evidence","first.pdf","SI 2025/383 · Additional information"),
        ("procedure/evidence","second.pdf","SI 2026/249 · Additional information"),
        ("conversion/print","1.pdf","Finance (No. 2) Act 2024 · As enacted"),
        ("conversion/print","2.pdf","SI 2024/1010 · Appointed day for low-budget applications"),
        ("conversion/print","3.pdf","SI 2024/1009 · Certification as a low-budget film"),
        ("conversion/print","4.pdf","SI 2024/1009 · Explanatory memorandum"),
        ("conversion/print","5.pdf","SI 2006/3281 · Films certification"),
        ("index/slips","first.pdf","Finance Act 2025 · First correction slip"),
        ("index/slips","second.pdf","Finance Act 2025 · Second correction slip"),
        ("index/correction","slip.pdf","SI 2024/1009 · Correction slip"),
    ]:
        row=read(COMPANY/directory/"manifest.json")[leaf]
        data=gzip.decompress((COMPANY/directory/row["file"]).read_bytes())
        if not data.startswith(b"%PDF") or hashlib.sha256(data).hexdigest()!=row["sha256"]:
            raise ValueError("Check company study PDF "+leaf)
        add(row,title,True)


def passage_pages(add):
    appeals=read(TWIN/"appeal.json")
    for name,record in appeals["files"].items():
        label="R v Mohamed and others · "+appeals["citation"]
        add(record,label+(" · Second copy" if name=="second.pdf" else ""),True)
    changes=RESEARCH/"verification/territorial/evidence"
    table=read(changes/"manifest.json")
    for side,law in (("gb","SI 2013/630"),("ni","SR 2016/236")):
        row=table[side+"-changes-3.html"]
        raw=gzip.decompress((changes/row["file"]).read_bytes())
        if b"<table" not in raw or hashlib.sha256(raw).hexdigest()!=row["sha256"]:
            raise ValueError("Check changes table for "+law)
        add(row,"Changes made by "+law+" · Page 3")
    for subdir,filename,title in [
        ("twin/evidence","instrument.pdf","Immigration, Nationality and Asylum (EU Exit) Regulations 2019 · As made"),
        ("twin/print","draft.pdf","Immigration, Nationality and Asylum (EU Exit) Regulations 2019 · Draft"),
        ("twin/context","citizen-start.pdf","British Overseas Territories Act 2002 · Commencement order"),
        ("twin/context","omits.pdf","Immigration and Social Security Co-ordination (EU Withdrawal) Act 2020 · Consequential regulations"),
        ("pinpoints/print","rules.pdf","Civil Procedure (Amendment) Rules 2023 · As made"),
        ("retrieval/civil","insertion.pdf","Civil Procedure (Amendment No. 2) Rules 2022 · As made"),
        ("sameday/controls","start.pdf","Sentencing Act 2026 (Commencement No. 7) Regulations 2026"),
        ("sameday/substitution/evidence","change.pdf","Nationality and Borders Act 2022 · As enacted"),
        ("sameday/substitution/evidence","insert.pdf","Terrorist Offenders (Restriction of Early Release) Act 2020 · As enacted"),
        ("sameday/substitution/evidence","start.pdf","Nationality and Borders Act 2022 · SI 2022/590"),
        ("sameday/substitution/evidence","2008-change.pdf","Criminal Justice and Immigration Act 2008 · As enacted"),
        ("sameday/substitution/evidence","2015-change.pdf","Criminal Justice and Courts Act 2015 · As enacted"),
        ("sameday/transition/evidence","notes.pdf","Nationality and Borders Act 2022 · Explanatory notes"),
        ("territorial/evidence","gb.pdf","Universal Credit · Consequential amendments · SI 2013/630"),
        ("territorial/evidence","rule.pdf","Universal Credit · Consequential amendments · SR 2016/236"),
        ("territorial/evidence","rule-note.pdf","Universal Credit · SR 2016/236 · Explanatory memorandum"),
        ("territorial/evidence","slip.pdf","Income Tax (Earnings and Pensions) Act 2003 · Correction slip"),
        ("territorial/evidence","rule-slip.pdf","SR 2016/236 · Correction slip"),
        ("territorial/evidence","final-order.pdf","Welfare reform · SR 2022/132 · Commencement No. 16"),
        ("territorial/evidence","trigger-slip.pdf","SR 2016/216 · Correction slip"),
        ("territorial/evidence","order-slip.pdf","SR 2017/190 · Correction slip"),
        ("territorial/evidence","claims-slip.pdf","SR 2016/220 · Correction slip"),
        ("territorial/scan/evidence","slip.pdf","Finance Act 2004 · Correction slip"),
    ]:
        folder=RESEARCH/"verification"/subdir
        row=read(folder/"manifest.json")[filename]
        data=gzip.decompress((folder/row["file"]).read_bytes())
        if hashlib.sha256(data).hexdigest()!=row["sha256"] or not data.startswith(b"%PDF"):
            raise ValueError("Check printed text "+filename)
        add(row,title,True)
    interval=RESEARCH/"verification/sameday/interval"
    for record in read(interval/"guidance/receipts.json").values():
        label="Early Removal Scheme · PSI 04/2013"
        if "memento" in record:
            label+=" · UK Government Web Archive · "+record["memento"][:10]
        add(record,label,record["file"].endswith(".pdf"))
    for name,record in read(interval/"construction/framework-receipts.json").items():
        add(record,record["description"],name.endswith(".pdf"))
    cases=RESEARCH/"judgments/assent/orders"
    for name,record in read(cases/"receipts.json").items():
        label=("AXA" if name.startswith("axa") else "Franked Investment Income · "+name[4:8])
        add(record,label+(" · Press summary" if "summary" in name else " · Judgment"),True)
    add(read(cases/"bank.json")["receipt"],"Royal Bank of Canada · Press summary",True)


def published_pages():
    """Reuse dated direct responses without claiming a copy of the full text is included."""
    pages={}
    def add(record,label,pdf=False):
        if record.get("http")!=200 or record.get("failure") or len(record["sha256"])!=64:
            raise ValueError("Check edition observation "+record["url"])
        pages[record["url"]]=dict(url=record["url"],http=record["http"],
            checked_utc=record["observed"],sha256=record["sha256"],
            status="pdf-signature-verified" if pdf else "accessible",title=label)
    from direction_reader import LANGUAGES
    reports=read(RESEARCH/"judgments/whole/follow/reports/receipts.json")
    add(reports["work"],"Swiss International Air Lines · Publications Office catalogue")
    for key,entry in reports["reports"].items():
        case={"61981CJ0052":"Faust v Commission","61998CJ0446":"Fazenda Pública","62020CJ0709":"CG"}.get(
            entry["work"],"Swiss International Air Lines")
        title=case+" · "+LANGUAGES[entry["language"]]
        add(entry["pdf"],title+" report",True)
        if "xhtml" in entry:
            add(entry["xhtml"],title+" web edition")
    tenders=read(RESEARCH/"reassessment/work/releases/receipts.json")
    for key in ("manual","policy","releases"):
        add(tenders[key],tenders[key]["title"])
    for key,item in tenders["packages"].items():
        add(item,"Find a Tender · Procurement ocds-h6vhtk-"+key+" · Releases")
    for key,item in tenders["notices"].items():
        add(item,"Find a Tender · Notice "+key+" · Release")
    publications=read(RESEARCH/"changes/versions/publications.json")
    for key in ("av-digital","av-digital-em"):
        add(publications[key],publications[key]["title"],True)
    # Match the sources used to assess discrepancies between Court editions.
    whole=RESEARCH/"judgments/whole"
    for key,item in read(RESEARCH/"judgments/management/holdings/documents.json").items():
        if key not in {"avon", "a1"}:
            add(item,item["title"]+" · "+item["citation"],True)
    for item in read(RESEARCH/"judgments/management/capacity/documents.json").values():
        if "same_as" not in item:
            add(item,item["title"]+" · "+item["citation"],True)
    earlier=read(whole/"earlier/review/results.json")
    def judgment(key,title):
        source=earlier["sources"][key]
        add(source,title,"pages" in source)
    for item in earlier["records"]:
        if "review" in item:
            note=item["review"]
            judgment(item["id"],note["name"]+" "+note["citation"])
            if other:=note.get("related"):
                judgment(other["source"],other["decision"])
        elif order:=item["outstanding"].get("order"):
            judgment(item["id"],order["citation"])
    checks=read(whole/"earlier/checks/sources.json")
    vat=read(whole/"earlier/checks/vat/manifest.json")
    add(vat["printed"],"Value Added Tax (General) (Amendment) Regulations 1989 · SI 1989/1132",True)
    add(vat["1993/856"],"Value Added Tax (General) (Amendment) (No. 3) Regulations 1993 · SI 1993/856")
    for key,label in {
        "ilaw-moo": "Mooyer [2002] Lloyd’s Rep IR 45 · Report entry",
        "v-cr": "Croke v Wiseman · 15 October 1981 · Transcript preview only",
        "nz28": "New Zealand Law Journal · 5 February 1929 · Leading English cases",
        "tna-ch": "The National Archives · Chancery Division records since 1875",
        "clunis-ecthr": "Clunis v United Kingdom · 45049/98 · Admissibility decision",
        "croke-r": "JR v Sheffield Teaching Hospitals NHS Foundation Trust [2017] EWHC 1245 (QB)",
        "croke-totham": "Totham v King’s College Hospital NHS Foundation Trust [2015] EWHC 97 (QB)",
        "rice-ind": "The Independent · Law report summaries · 18 April 1994",
        "rice-ut": "HMRC v Prudential Assurance Company Ltd [2023] UKUT 54 (TCC)",
        "rice-ca": "Prudential Assurance Company Ltd v HMRC [2024] EWCA Civ 300",
        "rice-1983": "Value Added Tax Act 1983 · As enacted",
        "rice-legacy": "Value Added Tax (General) Regulations 1985 · SI 1985/886 · As made",
        "rice-nz-clean": "New Zealand Inland Revenue · GST on immigration services · Expired draft INS0110",
        "noga-hc": "King Crude Carriers SA v Ridgebury November LLC [2023] EWHC 3220 (Comm)",
        "noga-ca": "King Crude Carriers SA v Ridgebury November LLC [2024] EWCA Civ 719",
        "burnden": "Burnden Holdings (UK) Ltd v Fielding [2019] EWHC 1566 (Ch)",
        "pri-ca": "THG plc v Zedra Trust Company (Jersey) Ltd [2024] EWCA Civ 158",
        "pri-hk-alt": "Securities and Futures Commission v Lu Ruifeng [2022] HKCA 326 · Third-party text",
    }.items():
        add(checks[key],label,"pages" in checks[key])
    for controls in (whole/"editions/context", whole/"contribution"):
        statutes=read(controls/"statutes/manifest.json")
        for item in read(controls/"sources.json").values():
            if "receipt" not in item:
                continue
            key=item["receipt"]
            record=statutes.pop(key)
            if record["url"]!=item["url"] or record["file"]!=key+".gz":
                raise ValueError("Unmatched Court comparison "+key)
            raw=gzip.decompress((controls/"statutes"/record["file"]).read_bytes())
            pdf=key.endswith(".pdf")
            if (hashlib.sha256(raw).hexdigest()!=record["sha256"] or
                (not raw.startswith(b"%PDF-") if pdf else ET.fromstring(raw).tag!="{http://www.w3.org/1999/xhtml}html")):
                raise ValueError("Check Court comparison "+key)
            add(record,item["title"],pdf)
        if statutes:
            raise ValueError("Unused Court comparison")
    for witness in read(whole/"follow/witnesses.json").values():
        add(witness,witness["title"],True)
    for entry in read(whole/"contribution/other-copy.json").values():
        add(entry,"URS Corporation Ltd v BDW Trading Ltd · Further PDF copy",True)
    # The atlas has both an XML corpus and the pages a reader opens.
    # Check the actual HTML for the latter, including its one shared capture.
    reading=RESEARCH/"verification/pinpoints/reading"
    for folder in (reading/"evidence",reading/"boundaries",reading/"canonical/nisr",
                   RESEARCH/"verification/intervals/display/evidence",
                   RESEARCH/"verification/intervals/destinations/evidence"):
        for record in read(folder/"manifest.json").values():
            if record["http"]!=200:
                continue
            path=ROOT/record["shared"] if "shared" in record else folder/record["file"]
            if not path.resolve().is_relative_to(RESEARCH.resolve()):
                raise ValueError("Atlas capture outside the archive")
            raw=gzip.decompress(path.read_bytes())
            document=ET.fromstring(raw)
            if document.tag!="{http://www.w3.org/1999/xhtml}html" or hashlib.sha256(raw).hexdigest()!=record["sha256"]:
                raise ValueError("Check the atlas capture "+record["url"])
            add(record," ".join(document.findtext(".//{*}title","").split()))
    company_pages(add)
    restriction=read(COMPANY/"conversion/documents.json")["external"]["committee"]
    url=restriction["url"]
    if restriction["http"]!=403:
        raise ValueError("Review the direct access record for the third report")
    pages[url]=dict(url=url,http=403,status="transport-restricted-or-unavailable",
                    checked_utc=restriction["observed"])
    passage_pages(add)
    for doc in read(RESEARCH/"liberty/evidence/documents.json").values():
        add(doc,doc["title"],doc["file"].endswith(".pdf"))
    for doc in read(SAFEGUARDS/"guidance.json"):
        add(doc,doc["title"])
    bills=json.loads(gzip.decompress((SAFEGUARDS/"parliament.json.gz").read_bytes()))
    for code,item in bills["items"].items():
        if item["method"]=="external":
            continue
        label="Renters (Reform) Bill" if item["date"]<"2024-07-04" else "Renters’ Rights Bill"
        add(bills["receipts"][item["url"]],label+" · "+item["title"],True)
    for folder,leaf,title in [
        ("control","print.pdf","Investigatory Powers Act 2016 · Print edition"),
        ("print-notes","notes.pdf","Renters’ Rights Act 2025 · Explanatory notes"),
    ]:
        entry=read(SAFEGUARDS/folder/"manifest.json")[leaf]
        data=gzip.decompress((SAFEGUARDS/folder/entry["file"]).read_bytes())
        if not data.startswith(b"%PDF") or hashlib.sha256(data).hexdigest()!=entry["sha256"]:
            raise ValueError("Check printed source "+leaf)
        add(entry,title,True)
    frame=read(RESEARCH/"judgments/readings.json")
    add(frame["sitemap"],"UK Supreme Court · Sitemap")
    names={d["citation"]:d["short"] for d in read(RESEARCH/"judgments/results.json")["records"]}
    for row in frame["pages"]:
        cite=row["citation"]
        title=(names.get(cite,"Judgment")+" "+cite)
        add(row["receipt"],title+" · "+row["case"])
    for cite,doc in read(RESEARCH/"judgments/papers.json")["documents"].items():
        title=names.get(cite,"Judgment")+" "+cite
        add(doc["document"],title+" · PDF",True)
        add(doc["case"],title+" · Case details")
    board=read(RESEARCH/"forum/results.json")["sources"]
    add(board["index"],"Judicial Committee of the Privy Council · Sitemap")
    for filing,doc in board["documents"].items():
        add(doc,"",doc["file"].endswith(".pdf"))
    for doc in board["html"]:
        add(doc,doc["citation"]+" · "+doc["case"])
    work=read(RESEARCH/"reassessment/work.json")
    for key,record in read(RESEARCH/"reassessment/work/observations.json").items():
        code,source=key.split("/")
        item=work[code]["sources"][int(source)-1]
        if record["url"]!=urldefrag(item["url"]).url:
            raise ValueError("Unmatched observation "+key)
        add(record,item["title"],urlsplit(record["url"]).path.lower().endswith(".pdf"))
    titles={(d["act"],d["language"]):d["title"] for name in ["annual","annual/primary"]
            for d in read(RESEARCH/name/"results.json")["documents"]}
    titles["ukpga/2015/5","en"]="National Insurance Contributions Act 2015"
    printed={}
    for (act,lang),title in titles.items():
        if lang=="en":
            series,year,n=act.split("/")
            printed[f"/{act}/pdfs/{series}_{year}{int(n):04d}_en.pdf"]=title+" · Print edition"
    printed["/nisr/2008/280/pdfs/nisr_20080280_en.pdf"]="The Employment and Support Allowance Regulations (Northern Ireland) 2008 · Print edition"
    for manifest in [*OUTWARD,RESEARCH/"annual/display/receiving/manifest.json",*COMPANY_PAGES,*PASSAGES]:
        for name,record in read(manifest).items():
            if record["http"]!=200 or not name.endswith(".html"):
                continue
            raw=gzip.decompress((manifest.parent/record["file"]).read_bytes())
            root=ET.fromstring(raw)
            if root.tag!="{http://www.w3.org/1999/xhtml}html" or hashlib.sha256(raw).hexdigest()!=record["sha256"]:
                raise ValueError("Check the outward evidence "+name)
            title=" ".join(root.findtext(".//{*}title","").split())
            add(record,title)
            effective=record.get("effective",record["url"])
            if effective!=record["url"]:
                pages[record["url"]]["resolved_url"]=effective
    for directory in (RESEARCH/p for p in ("annual/editions","annual/titles/slips","annual/bills",
                      "annual/printing/evidence","annual/printing/controls","validation/bilingual/controls",
                      "annual/rendered","annual/partials/evidence","annual/blocks/whole","annual/blocks/editions",
                      "annual/blocks/limits/evidence","changes/notices/contributions/pages",
                      "changes/notices/procurement/evidence",
                      "annual/display/evidence","annual/display/retry","annual/display/printed",
                      "annual/display/comparison-print")):
        for name,record in read(directory/"manifest.json").items():
            if record.get("failure"):
                continue
            if directory==RESEARCH/"annual/bills" and name=="minutes.pdf":
                # The access record identifies the seven-page response. The
                # public archive contains only page 2, with its own digest.
                source,extract=record["source"],record["extract"]
                raw=gzip.decompress((directory/"minutes-page-2-extract.pdf.gz").read_bytes())
                if (extract["file"]!="minutes-page-2-extract.pdf.gz" or extract["source_page"]!=2
                        or not raw.startswith(b"%PDF") or hashlib.sha256(raw).hexdigest()!=extract["sha256"]
                        or source["sha256"]==extract["sha256"]):
                    raise ValueError("Check Scottish minutes and page 2 extract")
                add(source,"Scottish Parliament · Minutes of Proceedings · 17 December 2024",True)
                continue
            if name.endswith(".html"):
                raw=gzip.decompress((directory/record["file"]).read_bytes())
                act="/".join(urlsplit(record["url"]).path.strip("/").split("/")[:3])
                if b"<html" not in raw or hashlib.sha256(raw).hexdigest()!=record["sha256"]:
                    raise ValueError("Corrupt archived HTML "+name)
                lang="cy" if record["url"].endswith("/welsh") else "en"
                add(record,titles[act,lang])
                continue
            if not name.endswith(".pdf"):
                continue
            raw=gzip.decompress((directory/record["file"]).read_bytes())
            if not raw.startswith(b"%PDF") or hashlib.sha256(raw).hexdigest()!=record["sha256"]:
                raise ValueError("Corrupt archived PDF "+name)
            add(record,printed.get(urlsplit(record["url"]).path,""),True)
    for name,record in read(RESEARCH/"validation/references/minister/manifest.json").items():
        if name.endswith((".pdf",".html")) and record.get("http")==200:
            payload=gzip.decompress((RESEARCH/"validation/references/minister"/record["file"]).read_bytes())
            if hashlib.sha256(payload).hexdigest()!=record["sha256"]:
                raise ValueError("Check minister control")
            add(record,"Enterprise Act 2002" if name.endswith(".html") else "Enterprise and Regulatory Reform Act 2013",name.endswith(".pdf"))
    folder=RESEARCH/"immigration"
    findings=read(folder/"results.json")
    papers={p["key"]:p["title"] for p in findings["papers"]}
    for name,record in read(folder/"editions/manifest.json").items():
        payload=gzip.decompress((folder/"editions"/record["file"]).read_bytes())
        if not payload.startswith(b"%PDF") or hashlib.sha256(payload).hexdigest()!=record["sha256"]:
            raise ValueError("Check statement "+name)
        add(record,papers[name]+" · PDF" if name!="archive" else "Immigration Rules · 22 to 28 July 2025",True)
    for edition in findings["followup"]["editions"].values():
        record=dict(url=edition["pdf"],sha256=edition["sha256"],observed=edition["observed"],http=200)
        add(record,"Immigration Rules · "+edition["label"],True)
    for name,record in read(folder/"controls/practice.json").items():
        if name.endswith(".pdf"):
            add(record,"Sponsor an International Agreement worker · April 2026",True)
        else:
            add(record,"Immigration Rules · Published amendments")
    return pages


def consultations():
    """A published text can be read without a direct HTTP check by the project."""
    readings = read(RESEARCH/"verification/reviews.json")
    return {r["url"]:dict(url=r["url"],status="reading-only",http=None,title=r["title"],
                          checked_utc=r["date"]) for r in readings if r.get("reading_only")}


def observations():
    return {**archived(),**published_pages(),**consultations()}
