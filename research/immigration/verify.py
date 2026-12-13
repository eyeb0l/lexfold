"""Rebuild the implementation index and compare the two formats of each paper."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from capture import BASE,INDEX,HERE,PAPER,publications,require,text_path
from controls import exercise,extract,raw
from editions import input_files
from lists import concordance,match,to_date

LOCKS={
    "protocol.md":"295d57711aa2d04fd8fb81a8e7115ffb55e6299cb1e305864f89d98106cf2cbf",
    "evidence/manifest.json":"4d1aa282925dfe3a1c07e193b3d5473894feaa80fe34018b6a4cdbec2720588b",
    "editions/manifest.json":"4103f408adc11e8fe1a3005a09b9f4ef80b4df1178744e84b6eaccdfb5f03039",
    "controls/manifest.json":"e199899fce3be2e9cd246dd517a337a2405718b4548cf4a92971f7f8fa27b49d",
    "controls/practice.json":"b14b32c31d67f55881f8f3b41dc80ac02b685c871dba47c3a085a35800484c86",
    "controls/pages.json.gz":"1f684b9c07b08859758d09aefcd76f6545472c74ee5e4ab3335b39147af6aef4",
}
EXPECTED={"hc590": ["APPIA2","APPIA3"],"hc217":["APPHMAF"+str(i) for i in range(2,8)],"hc584":["APPVDA5"]}


def totals(rows):
    total=Counter()
    for row in rows:
        total.update(row["counts"])
        total["statements"]+=1
        total["intra_day"]+=int(any(b["clock"] for b in row["blocks"]))
        total["treaty"]+=int(any(not b["date"] for b in row["blocks"]))
        total["certificate"]+=int(any(b["certificate"] for b in row["blocks"]))
        dates=set()
        for b in row["blocks"]:
            if b["date"]:
                dates.add(b["date"])
        total["same_day_different_lists"]+=int(any(
            len({b["saving_language"] for b in row["blocks"] if b["date"]==day})>1 for day in dates))
    return dict(total)


def verify_assignments(results):
    statements={p["key"]:p for p in results}
    require(len(statements)==len(results)==14,"Check statement coverage")
    unexplained={}
    for r in results:
        missing=[x["code"] for x in r["records"] if x["block"] is None]
        require(len(missing)==r["counts"].get("unnamed",0),"Check assignment gaps")
        require(all(x["block"] is None or 1<=x["block"]<=len(r["blocks"]) for x in r["records"]),
                "Check group numbers")
        if missing:
            unexplained[r["key"]]=missing
    require(unexplained==EXPECTED,"Review assignment gaps")
    def clause(key,mark):
        paper=statements[key]
        entry,=[x for x in paper["records"] if x["code"]==mark]
        return paper["blocks"][entry["block"]-1]
    for i in range(1,6):
        selection=clause("hc836","APPPL"+str(i))
        require(selection["date"]=="2025-07-29" and selection["saving_language"]==(i==5),
                "Check Private Life groups")
    require(clause("hc836","APPCR1")==clause("hc836","APPPL5"),
            "Check the Continuous Residence instruction")
    require(clause("hc590","APPEL2")==clause("hc590","APPEL7")==clause("hc590","APPIA1")
            and clause("hc590","APPIA1")["date"]=="2024-05-16","IA and English Language groups")
    require(sum(b["date"]=="2026-10-08" for b in statements["hc584"]["blocks"])==2,
            "Check the October dates")
    groups=[(r["key"],(b["linked_family"],b["without_certificate"]))
            for r in results for b in r["blocks"] if b["certificate"]]
    types=dict(groups)
    require(len(groups)==len(types),"More than one certificate clause in a statement")
    require(types==dict(hc590=(True,False),hc217=(True,False),hc733=(False,True),hc997=(False,True),
                        hc1333=(False,False),hc1691=(False,True)),"Check certificate wording")


def rebuild(originals=None):
    for name,digest in LOCKS.items():
        require(sha256((HERE/name).read_bytes()).hexdigest()==digest,"Recheck "+name)
    folder=HERE/"evidence"
    docs=HERE/"editions"
    html=json.loads((folder/"manifest.json").read_text())
    pdf=json.loads((docs/"manifest.json").read_text())
    def load(key,address):
        data=json.loads(raw(html[key],folder,BASE+"/api/content"+address))
        require(data["base_path"]==address and not data.get("withdrawn_notice") and data["locale"]=="en","Check "+key)
        return data
    items=publications(load("collection",INDEX))
    captures={k:(link,size) for k,link,size in input_files(folder)}
    require(set(captures)==set(pdf),"Statement coverage")
    result=[]
    primary={}
    for row in items:
        k=row["key"]
        date=to_date(row["title"])
        require((date<="2026-12-01")==row["included"],"Review publication date")
        if not row["included"]:
            continue
        page=load(k,row["path"])
        primary[k]=page
        path=text_path(page)
        body=load(k+"-text",path)
        require(page["content_id"]==row["id"] and "".join(PAPER.search(body["title"]).groups()).lower()==k,
                "Check paper identifier "+k)
        link,size=captures[k]
        blob=raw(pdf[k],docs,link)
        require(len(blob)==size,"Unexpected length")
        layout=extract(blob)
        record,=[d for d in page["details"]["attachments"] if d["url"]==link]
        require(layout["count"]==record["number_of_pages"],"Page count changed")
        rules,changes,pages=concordance(body["details"]["body"],layout["pages"].values())
        comparisons=match(k,rules,changes)
        result.append(dict(key=k,year=row["year"],title=row["title"],date=date,url=BASE+row["path"],
            text=BASE+path,pdf=link,implementation_pages=pages,pdf_sha256=pdf[k]["sha256"],
            html_content_sha256=html[k+"-text"]["sha256"],observed=html[k+"-text"]["observed"],
            change_history=page["details"]["change_history"],published_update=body["public_updated_at"],
            **comparisons))
    verify_assignments(result)
    output=dict(index=BASE+INDEX,scope="Statements on the Home Office list for 2024 to 1 December 2026",
                excluded=[dict(title=r["title"],url=BASE+r["path"]) for r in items if not r["included"]],
                receipts=LOCKS,totals=totals(result),
                years={str(year):totals([p for p in result if p["year"]==year]) for year in (2024,2025,2026)},
                papers=result,followup=exercise(primary,originals))
    return output


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true")
    p.add_argument("--originals",type=Path,help="Directory captured with applied.py, for page-by-page verification.")
    args=p.parse_args()
    result=rebuild(args.originals)
    output=HERE/"results.json"
    if args.write:
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    else:
        require(json.loads(output.read_text())==result,"Different results")
    print(result["totals"])
