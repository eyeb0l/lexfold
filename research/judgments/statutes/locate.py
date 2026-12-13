"""Link the court editions to the existing title inventory, with a CPR control."""
from __future__ import annotations
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter
from itertools import accumulate
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent))
from screen import body,digest,require
from paper import pages,pdf_text

CPR=re.compile(r"(?<!\w)(?:Civil Procedure Rules|CPR)(?!\w)",re.I)


def inventory():
    docs=json.loads((ROOT/"data/analysis.json").read_text())["summary"]
    lookup={d["title"].removeprefix("The ").lower():d["id"] for d in docs}
    require(len(lookup)==len(docs)==61,"Check the title frame")
    titles=re.compile(r"(?<!\w)(?:"+"|".join(re.escape(t) for t in sorted(lookup,key=len,reverse=True))+r")(?!\w)",re.I)
    return titles,lookup


def search(lines,pattern,lookup=None):
    joined=" ".join(lines)
    offsets=[0,*accumulate(len(l)+1 for l in lines)]
    output=[]
    for match in pattern.finditer(joined):
        where=bisect_right(offsets,match.start())
        end=bisect_right(offsets,match.end()-1)
        value=match[0].lower()
        output.append(dict(target=lookup[value] if lookup else value,first=where,last=end,
                           start=match.start(),sha256=digest(" ".join(lines[where-1:end]))))
    within=Counter((lookup[m[0].lower()] if lookup else m[0].lower()) for line in lines for m in pattern.finditer(line))
    require(within==Counter(m["target"] for m in output if m["first"]==m["last"]),"Block search differs")
    return output


def scan(html,pdf):
    pattern,titles=inventory()
    records=json.loads((HERE.parent/"results.json").read_text())["records"]
    readings=json.loads((HERE.parent/"readings.json").read_text())["pages"]
    papers=json.loads((HERE.parent/"papers.json").read_text())["documents"]
    pages_by_url={r["receipt"]["url"]:r for r in readings}

    data={}
    for row in records:
        key=row["key"]
        def inspect(lines,record):
            require(digest(" ".join(lines))==record["sha256"],"Court text changed")
            entry={"digest":record["sha256"],"titles":search(lines,pattern,titles)}
            if row["year"]==2025:
                entry["procedure"]=search(lines,CPR)
            return entry

        versions=[]
        for link in row["html"]:
            rec=pages_by_url[link]
            meta,lines=body(pages(html,rec["receipt"]).read_bytes())
            require(meta["neutral-citation-number"]==row["citation"],"Different judgment")
            versions.append(inspect(lines,rec))
        paper=papers[row["citation"]]
        checks=inspect(pdf_text(pages(pdf,paper["document"])),paper["reading"])
        data[key]={"html":versions,"pdf":checks}
    return data


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("html",type=Path)
    parser.add_argument("pdf",type=Path)
    parser.add_argument("--save",type=Path)
    opts=parser.parse_args()
    results=scan(opts.html,opts.pdf)
    if opts.save:
        opts.save.write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
    else:
        require(results==json.loads((HERE/"matches.json").read_text()),"Title matches differ")
    for key,docs in results.items():
        for test in ("titles","procedure"):
            versions=[[m["target"] for m in record.get(test,[])] for record in docs["html"]+[docs["pdf"]]]
            if versions[0] or any(versions):
                same=all(data==versions[0] for data in versions)
                print(key,test,*Counter(versions[0]).items(),"same" if same else "REVIEW "+str(versions))


if __name__=="__main__":
    main()
