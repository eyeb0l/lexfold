"""Repeat each boundary comparison from locally held official responses."""
import argparse
from collections import Counter
from datetime import date, datetime, timedelta
import re

from compare import (DATA, DATE, HERE, LEG, Body, annotation, candidate_text,
                     compact, digest, document, provision_id, read, require, serial)

FOLDER = HERE / "boundaries"
MANIFEST = "084bb65b2849900f500e53be119d3fcb6b9a44fd4034a4ac563e86ced94ba076"
FIRST = "ukpga/1971/77/schedule/4A/paragraph/11"


def check_attempts(entry):
    trace = entry["attempts"]
    require(trace and trace[-1]=={k:entry[k] for k in ("url","http","observed")}
            and all(x["url"]==entry["url"] and x["http"] in (500,502,504) for x in trace[:-1]),
            "Check status and identity of retries")
    times = [datetime.fromisoformat(row["observed"]) for row in trace]
    require(all(t.utcoffset()==timedelta(0) for t in times) and sorted(set(times))==times,
            "Times are not strictly increasing in UTC")


def archive():
    raw=(FOLDER/"manifest.json").read_bytes()
    require(digest(raw)==MANIFEST,"Boundary receipts changed")
    records=read(FOLDER/"manifest.json")
    by_url={}
    for key,entry in records.items():
        check_attempts(entry)
        if entry["http"]==404:
            require(entry["url"]==LEG+FIRST+"/2016-05-30" and "file" not in entry
                    and "sha256" not in entry,"Unexpected missing version")
        else:
            require(entry["http"]==200 and entry["file"]==key+".gz","Missing response body")
        require(entry["url"] not in by_url,"Shared boundary response")
        by_url[entry["url"]]=(key,entry)
    require({f.name for f in FOLDER.glob("*.gz")}==
            {r["file"] for r in records.values() if "file" in r},"Body inventory")
    return by_url


def selection(records,passages):
    groups={}
    for row in records:
        if not (row.get("past") or row.get("future")):
            continue
        n=row["n"]
        hit=passages[n-1]
        require(row["title"]==hit["snippet"][1] and row["anchor"]==hit["anchor"],"Wrong excerpt")
        end=bool(row.get("past"))
        day,=row["past"] if end else row["future"]
        require((day<=DATE)==end and not (row.get("past") and row.get("future")),
                "Ambiguous boundary")
        group=groups.setdefault((hit["origin"],day,end),[])
        require(n not in group,"Repeated selection")
        group.append(n)
    return groups


def observe(anchor,entry,rows,before):
    moment=entry["url"].rsplit("/",1)[1]
    kind="before" if before else "on"
    seen=dict(date=moment,http=entry["http"],url=entry["url"],record=anchor)
    if entry["http"]==404:
        return dict(seen,match="unavailable",warnings=[])
    page,canonical=document(candidate_text(entry,FOLDER),entry["url"])
    require(canonical, "Reconsider canonical at " + moment)
    body=Body(page,provision_id(entry["url"]))
    results=[body.compare(hit) for hit in rows]
    require(all(r["match"]==results[0]["match"] and r["warnings"]==results[0]["warnings"]
                for r in results), "Divergent excerpts on "+kind+" page")
    result=results[0]
    if result["match"]=="absent":
        require(re.fullmatch(r"[0-9]*[.]{3,}",body.text),"Unexpected text in place of dots")
        seen["repeal_notes"]=annotation(page)
    if entry["url"]==LEG+FIRST+"/2016-05-31":
        note,=[compact("".join(el.itertext())) for el in page.iter() if el.get("class")=="LegCommentaryText"]
        require("Sch.4Ainserted(31.5.2016)" in note and "2016/603,reg.2(d)" in note,
                "Insertion note changed")
        seen["insertion"]=True
    return dict(seen,match=result["match"],warnings=result["warnings"])


def check_outcome(row):
    before,on=row["before"],row["on"]
    if row["origin"]==FIRST:
        require(row["type"]=="end" and before["http"]==404 and on.get("insertion")
                and before["match"]=="unavailable" and on["match"]=="pin"
                and row["baseline"]=="pin","Check missing edition and later insertion")
        return "insertion"
    if row["type"]=="end":
        require(before["match"]=="pin" and on["match"]=="absent" and row["baseline"]=="absent"
                and not before["warnings"] and not on["warnings"] and on.get("repeal_notes"),
                "Check the last earlier text and the repeal note")
        return "dots"
    expected=date.fromisoformat(on["date"]).strftime("Valid from %d/%m/%Y")
    require(row["type"]=="start" and before["match"]==on["match"]==row["baseline"]=="pin"
            and before["warnings"]==[expected] and not on["warnings"],
            "Review the later start and its heading")
    return "heading"


def review():
    observed=archive()
    passages=read(DATA/"passages.json")["passages"]
    records=read(HERE/"results.json")["records"]
    groups=selection(records,passages)
    rows=[]
    for (path,day,end),indices in sorted(groups.items()):
        base=LEG+path+"/"
        prior=(date.fromisoformat(day)-timedelta(days=1)).isoformat()
        hits=[passages[i-1] for i in indices]
        status,={records[i-1]["match"] for i in indices}
        row=dict(origin=path,type="end" if end else "start",numbers=indices,baseline=status,
                 before=observe(*observed.pop(base+prior),hits,True),
                 on=observe(*observed.pop(base+day),hits,False))
        row["outcome"]=check_outcome(row)
        rows.append(row)
    require(not observed, "Unexamined dates")
    counts=Counter(row["outcome"] for row in rows)
    mentions=Counter(row["outcome"] for row in rows for _ in row["numbers"])
    return dict(manifest=MANIFEST, pages=len(rows)*2, provisions=counts,
                mentions=mentions,records=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    result=review()
    target=HERE/"dates.json"
    if args.write:
        target.write_bytes(serial(result))
    require(serial(result)==target.read_bytes(),"Revisit the two-day comparisons")
    print(result["pages"],"requests for dated pages",dict(result["provisions"]))
