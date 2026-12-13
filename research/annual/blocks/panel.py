"""Present the marked words and source passages without recorded link destinations."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from survey import HERE, BLOCK, LEVELS, audit, check, inputs, require

PATH = HERE/"readings"
SAMPLE = "2025-inside-quote-v1"


def prompt(key, root, case, blocks, links, parents):
    index = case["index"]
    source = blocks[case["block"]-1]
    mark=links[index-1]
    ancestors=list(audit.ancestors(mark,parents))
    require(next(n for n in ancestors if n.tag==BLOCK) is source,"Wrong source")
    require(audit.words(mark)==case["label"],"Display label mismatch")
    def inline(node):
        if node is mark:
            yield "⟦"+audit.words(node)+"⟧"
        elif node.text:
            yield node.text
        if node is not mark:
            for c in node:
                yield from inline(c)
                if c.tail:
                    yield c.tail
    def public_text(node):
        return " ".join(" ".join(inline(node)).split())
    # Keep the paragraph which contains the reference. Preserve earlier
    # labels where needed to distinguish two instructions on the same page.
    inside=ancestors[:ancestors.index(source)]
    numbered=[n for n in inside if n.tag in LEVELS]
    unit=numbered[0] if numbered else ancestors[0]
    position=" ".join(audit.number(n) for n in reversed(numbered))
    paragraph=public_text(unit)
    require(paragraph.count("⟦")==paragraph.count("⟧")==1,"Reference not isolated")
    address=case["source"]["address"]
    mark_id = sha256(f"{SAMPLE} {key} {index}".encode()).hexdigest()[:8]
    cue = public_text(source)[:175]
    series,year,n=key.split("/")[:3]
    link=f"{audit.SITE}{series}/{year}/{n}/pdfs/{series}_{year}{int(n):04d}_en.pdf"
    return dict(code=mark_id,act=key.split("/enacted")[0],source=address,opening=cue,
                numbers_inside=position,paragraph=paragraph,pdf=link)


def material():
    report=check()
    panel=[]
    numbers={}
    for t,(group,key,_,_,root) in zip(report["documents"],inputs(),strict=True):
        require(t["key"]==key,"Document order")
        if group=="control":
            continue
        chosen=[r for r in t["crossing"] if len(r["alternatives"])==1]+t["controls"]
        if not chosen:
            continue
        parents={c:p for p in root.iter() for c in p}
        blocks=list(root.iter(BLOCK))
        links=[x for x in root.iter(audit.LINK) if any(audit.name(e) in audit.REGIONS
               and audit.name(parents[e])=="Primary" for e in audit.ancestors(x,parents))]
        for case in chosen:
            row=prompt(key, root, case, blocks, links, parents)
            numbers[row["code"]]=(t,case)
            panel.append(row)
    require(len(panel)==len(numbers)==140,"Panel changed")
    return sorted(panel,key=lambda row:row["code"]),numbers


def confirm(record=False):
    rows,numbers=material()
    data="".join(json.dumps(row,ensure_ascii=False)+"\n" for row in rows)
    if record:
        PATH.mkdir(exist_ok=True)
        (PATH/"passages.jsonl").write_text(data,encoding="utf-8")
    require((PATH/"passages.jsonl").read_text(encoding="utf-8")==data,"Check reading sheets")
    return rows,numbers


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    result,_=confirm(parser.parse_args().record)
    print(Counter(r["act"] for r in result))
