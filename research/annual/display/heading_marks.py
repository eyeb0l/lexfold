"""Follow up the empty anchor boxes with a check on the first word of print."""
from __future__ import annotations

from collections import Counter
import gzip
import json
import sys
from xml.etree import ElementTree as ET

from assets import documents, HERE, SITE, require

OUT=HERE/"headings.json.gz"


def targets():
    aligned=json.loads(gzip.decompress((HERE/"alignment.json.gz").read_bytes()))["documents"]
    counts={d["key"]:Counter(r["ref"] for r in d["rows"]) for d in aligned}
    result={}
    for url,_,_,data in documents():
        key=url.removeprefix(SITE)
        panel,=ET.fromstring(data).findall('.//*[@id="viewLegSnippet"]')
        markers={}
        for i,node in enumerate(panel):
            ref=node.get("id")
            if node.get("class")!="LegAnchorID" or not counts[key][ref]:
                continue
            if ref in markers:
                markers[ref]["copies"]+=1
                continue
            # Schedules can print the reference to a section before the heading.
            following=next(n for n in list(panel)[i+1:] if "".join(n.itertext()).strip()
                           and not n.get("class","").startswith("LegArticleRef"))
            tag=following.tag.rsplit("}",1)[-1]
            require(tag in {"h2","h3","h4","h5","h6"},
                    "Ambiguous heading "+key+" "+ref)
            markers[ref]=dict(tag=tag,hits=counts[key][ref],copies=1,title=" ".join("".join(following.itertext()).split()))
        result[key]=markers
    return result


if __name__=="__main__":
    result=targets()
    flat=[r for d in result.values() for r in d.values()]
    print(len(result),"texts,",len(flat),"markers,",sum(s["hits"] for s in flat),"links")
    if sys.argv[1:]==["--write"]:
        raw=json.dumps(result,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()
        OUT.write_bytes(gzip.compress(raw,mtime=0))
    else:
        require(not sys.argv[1:] and result==json.loads(gzip.decompress(OUT.read_bytes())),"Check heading evidence")
