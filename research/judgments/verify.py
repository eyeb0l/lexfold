"""Offline audit and public tables for How useful is the word ‘overruled’?"""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
from datetime import date, datetime
import json
from hashlib import sha256
import re
from urllib.parse import urlsplit

from capture import HOST, PREFIX, SITEMAP, SLUG
from readers import compare, comparisons, outside, second
from masks import mask, read_index, sequence
from screen import HERE, RULES, SEARCH, require

LOCKS = {
    "absence/review.tsv": "c16a63bc6302fe2e0b73bbc6dbd22f8c27aa6ab7c3877e15d54e212ce1e895f7",
    "coding.tsv":"2ff276678d2a21118229cfc53e8b4db9d7523855f9e0eb0a162da0867b09338a",
    "second/decisions.tsv":"631945cdc468497f7d8b13f0dca389894f58606efbf1e4c02fee4f90e70cdbcd",
    "protocol.md": "a20ea34d647afcf43170eef537833bbc73a1b68e3d8d1dbc237b885464672419",
    "papers.json":"3fad63b93c727c2bc0d78603b25620400e4df416b4fbf4bf416c7241996ebd20",
    "readings.json":"944362053930f5179de49d67ea0646a7cf7ef0004116d3b79e3424467e0ec297",
    "masks.json.xz":"53983e218e496b780da2fe543b2b4b85c5b23154e12cd262f8a226fe99563655",
}
LABELS = {
    "decision":"Earlier proposition rejected",
    "same":"Same proceedings",
    "agreement":"Earlier rejection endorsed",
    "request":"Argument or invitation",
    "history":"Earlier treatment",
    "context":"Read beyond the match",
    "separate":"Separate opinion",
    "limit":"Earlier case confined",
    "other":"Different use of the words",
    "none":"No match",
}
FAMILIES = {"overrule":"Overrule","depart":"Depart from","disapprove":"Disapprove",
            "wrong":"Wrongly decided","follow":"Should no longer be followed"}
VARIANTS = {
    "2025-17":"A question mark differs.",
    "2025-29":"A six-word heading is absent from one version.",
    "2026-32":"Two passages have differences in wording.",
    "2026-39":"A colon is doubled in one version.",
}
LAST_NUMBER = {2024:43,2025:49,2026:41}
END = date(2026,12,1)
HASH = re.compile(r"[0-9a-f]{64}")
EXPECTED = [f"{year}-{n}" for year, maximum in LAST_NUMBER.items() for n in range(1,maximum+1)]
AFTER = {"2026-39","2026-40","2026-41"}


def read(name):
    def unique(pairs):
        result = {}
        for k,v in pairs:
            require(k not in result,f"Duplicate field {k}")
            result[k] = v
        return result
    return json.loads((HERE / name).read_text(),object_pairs_hook=unique)


def tsv(name,fields):
    with (HERE/name).open(newline="",encoding="utf-8") as fd:
        rows=csv.DictReader(fd,delimiter="\t",strict=True)
        require(rows.fieldnames==fields.split(),f"Changed columns in {name}")
        result={}
        for row in rows:
            key=row.pop("key")
            require(key in EXPECTED and key not in result, f"Unknown or repeated key {key}")
            require(None not in row and all(t and t.strip()==t for t in row.values()),f"Incomplete entry {key}")
            result[key]=row
    return result


def receipt(rec,url,name):
    when=datetime.fromisoformat(rec["observed"])
    require(rec.get("http")==200 and not rec.get("failure") and rec["url"]==url
            and rec["file"]==name and HASH.fullmatch(rec["sha256"]),f"Unverified receipt {name}")
    require(when.date()==date(2026,12,13) and when.utcoffset() is not None and not when.utcoffset(),
            f"Check UTC observation for {name}")


def validate_matches(doc,index,html):
    source=doc["sha256"]
    require(HASH.fullmatch(source) and source in index,"Missing search projection")
    reduced=index[source]
    require(isinstance(reduced,str) and reduced and mask(reduced)==reduced,
            "Unexpected vocabulary in search projection")
    count=doc["characters"]
    extent=doc["blocks" if html else "pages"]
    require(type(count) is int and type(extent) is int and 0<extent<=count,"Bad text dimensions")
    last_pos=-1
    last_block=0
    matches=[]
    for m in doc["matches"]:
        word=m["expression"]
        match=SEARCH.fullmatch(word)
        require(match and word==word.casefold() and match.lastgroup==m["family"],"Unknown search expression")
        block=m["block" if html else "page"]
        require(type(block) is int and max(last_block,1)<=block<=extent,"Match out of order or outside text")
        last_block=block
        if html:
            start=m["start"]
            require(type(start) is int and last_pos<start<=count-len(word) and HASH.fullmatch(m["sha256"]),
                    "Invalid HTML location")
            last_pos=start+len(word)-1
        matches.append((m["family"],mask(word)))
    require(sequence(reduced)==matches,"Search does not replay on the word index")


def groups(html,pdf,index):
    receipt(html["sitemap"],SITEMAP,"sitemap.xml")
    require(html["excluded"]==[PREFIX+"mock-case-id2"],"Unexplained exclusion")
    grouped=defaultdict(list)
    seen=set()
    used=set()
    for row in html["pages"]:
        slug=row["case"].lower().replace("/","-")
        require(SLUG.fullmatch(slug) and slug not in seen,"Case page missing or duplicated")
        seen.add(slug)
        receipt(row["receipt"],PREFIX+slug,slug+".html")
        match=re.fullmatch(r"\[(20\d{2})\] UKSC ([1-9]\d*)",row["citation"])
        require(match and date.fromisoformat(row["handed"]).year==int(match[1]),"Citation/date mismatch")
        key=match[1]+"-"+match[2]
        require((key in AFTER)==(date.fromisoformat(row["handed"])>END),"Outside date window")
        validate_matches(row,index,True)
        used.add(row["sha256"])
        grouped[key].append(row)
    require(len(seen)==166 and set(grouped)==set(EXPECTED),"Unexpected HTML coverage")
    require(set(pdf["documents"])=={v[0]["citation"] for v in grouped.values()},"Missing or extra PDFs")
    output={}
    for key in EXPECTED:
        entries=sorted(grouped[key],key=lambda r:r["receipt"]["url"])
        a=entries[0]
        cite=a["citation"]
        blocks=lambda d: [(m["family"],m["expression"],m["sha256"]) for m in d["matches"]]
        require(all(d["handed"]==a["handed"] and blocks(d)==blocks(a) for d in entries),
                f"Conflicting dates or matching passages at {key}")
        variant=len({d["sha256"] for d in entries})>1
        require(variant==(key in VARIANTS),f"Check variant at {key}")
        file=pdf["documents"][cite]
        entry=file["reading"]
        slug=a["receipt"]["file"].removesuffix(".html")
        receipt(file["case"],HOST+"cases/"+slug,slug+".html")
        url=file["document"]["url"]
        parsed=urlsplit(url)
        require(parsed.scheme=="https" and parsed.netloc in {"supremecourt.uk","www.supremecourt.uk"}
                and parsed.path.startswith("/uploads/") and parsed.path.endswith(".pdf"),"Unexpected PDF address")
        receipt(file["document"],url,slug+".pdf")
        require(entry["citations"]==[cite],"PDF cover mismatch")
        validate_matches(entry,index,False)
        used.add(entry["sha256"])
        words=lambda doc: [(m["family"],m["expression"]) for m in doc["matches"]]
        require(words(a)==words(entry),f"Searches differ in the two editions of {key}")
        output[key]=dict(key=key,citation=cite,handed=a["handed"],
                         html=[d["receipt"]["url"] for d in entries],pdf=url,
                         variant=VARIANTS.get(key),matches=entry["matches"])
    require(set(index)==used,"Unmatched search index records")
    return output


def code(cases,subjects,coding):
    require(set(subjects)==set(cases)-AFTER,"Subject list incomplete")
    require(set(coding)=={k for k,r in cases.items() if k not in AFTER and r["matches"]},
            "Each and only matching judgments require a reading")
    result=[]
    for key,subject in subjects.items():
        row=cases[key]
        item=coding.get(key,dict(group="none",hits="-",pinpoints="",reading=""))
        group=item["group"]
        require(group in LABELS and (group=="none")== (not row["matches"]),"Invalid reading")
        primary=group in {"decision","same","agreement"}
        selected=item["hits"]
        require((selected!="-")==primary,"Check representative matches")
        hits=[]
        if primary:
            require(re.fullmatch(r"[1-9]\d*(?:,[1-9]\d*)*",selected),"Non-numeric match reference")
            hits=list(map(int,selected.split(",")))
            require(sorted(set(hits))==hits and hits[-1]<=len(row["matches"]),"Bad match ordinal")
        if group!="none":
            require(item["pinpoints"] and item["reading"] and len(item["reading"])>20,
                    "A reading needs a reason and pinpoint")
        narrow=any(m["family"]=="overrule" for m in row["matches"])
        direct=group=="decision" and any(row["matches"][n-1]["family"]=="overrule" for n in hits)
        result.append(dict(**row,**subject,year=int(key[:4]),group=group,reading=item["reading"],
                           pinpoints=item["pinpoints"],evidence=hits,narrow=narrow,direct=direct))
    return sorted(result,key=lambda r:EXPECTED.index(r["key"]))


def validate_readings(rows,documents):
    """Check the recorded decisions and pin ranges without inferring a speaker from a word."""
    for row in rows:
        key=row["key"]
        if not row["matches"]:
            require(row["followup"]["page"]<=documents[row["citation"]]["reading"]["pages"],
                    f"Follow-up page outside PDF at {key}")
            continue
        # In this edition, h marks a question or other heading, not a conclusion.
        numbers=[int(re.match(r"h?(\d+)",m["pin"])[1]) for m in row["matches"]]
        require(numbers==sorted(numbers),f"Paragraphs out of order at {key}")
        require(not any(m["selected"] and m["pin"].startswith("h") for m in row["matches"]),
                f"Heading selected as evidence at {key}")
        if row["group"] in {"same","agreement"}:
            # Reconciliation fixed the identity of the two disagreements. It also
            # matters that the second reader counted each under *both* screens.
            require(row["second"]["narrow"] and row["second"]["wide"],
                    f"Check both disputed votes at {key}")


def count(rows):
    counts=Counter(m["family"] for r in rows for m in r["matches"])
    follow=Counter(r["followup"]["reading"] for r in rows if not r["matches"])
    return dict(judgments=len(rows),second=comparisons(rows),outside={k:follow[k] for k in ("yes","uncertain","none_found")},html=sum(len(r["html"]) for r in rows),
                variants=sum(bool(r["variant"]) for r in rows),
                matches=sum(counts.values()),families={k:counts[k] for k in FAMILIES},
                narrow=sum(r["narrow"] for r in rows),wider=sum(bool(r["matches"]) for r in rows),
                narrow_direct=sum(r["direct"] for r in rows),
                narrow_document=sum(r["narrow"] and r["group"]=="decision" for r in rows),
                wider_direct=sum(r["group"]=="decision" for r in rows),
                readings={k:sum(r["group"]==k for r in rows) for k in LABELS})


def build():
    for file,digest in LOCKS.items():
        require(sha256((HERE/file).read_bytes()).hexdigest()==digest, f"Changed {file}")
    require(FAMILIES.keys()==RULES.keys(),"Missing family")
    papers=read("papers.json")
    cases=groups(read("readings.json"),papers,read_index())
    records=code(cases,tsv("subjects.tsv","key short topic"),tsv("coding.tsv","key group hits pinpoints reading"))
    records=outside(compare(records,second()))
    validate_readings(records,papers["documents"])
    by_year={str(year):count([r for r in records if r["year"]==year]) for year in LAST_NUMBER}
    return dict(end=END.isoformat(),primary_year=2025,labels=LABELS,families=FAMILIES,
                totals=count(records),by_year=by_year,after_end=[cases[k] for k in sorted(AFTER)],records=records)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    data=build()
    if args.write:
        (HERE/"results.json").write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
    else:
        require(data==read("results.json"),"Different public results")
    for year,row in {**data["by_year"],"All":data["totals"]}.items():
        print(year,row)


if __name__=="__main__":
    main()
