"""Verify the annual study, its individual observations and the election comparison."""
from __future__ import annotations

import argparse
import gzip
from hashlib import sha256
import json
from xml.etree import ElementTree as ET

from audit import (FRAME, HERE, REGISTRY, LEG, SEALS, load_json, number,
                   require, study, words)
from elections import trace
from pages import matched_pages

LEDGER=HERE/"links.json.gz"
REPORT=HERE/"results.json"


def rent_control():
    """The two physical sites can form a coherent single legal reference."""
    key="ukpga/2025/26/enacted"
    r=load_json(REGISTRY/"manifest.json")[key]
    doc=ET.fromstring(gzip.decompress((REGISTRY/r["file"]).read_bytes()))

    def locate(node, id):
        items=node.findall(f".//*[@id='{id}']")
        require(len(items)==1, "Check rent period location "+id)
        return items[0]

    section=locate(locate(doc,"section-1"),"p00741")
    provision=locate(section,"p00779")
    schedule=locate(doc,"schedule-6-paragraph-2")
    change=locate(schedule,"schedule-6-paragraph-2-b")
    replacement=locate(change,"p24020")
    formula=locate(schedule,"schedule-6-paragraph-2-c")
    require(number(section)=="4A" and number(provision)=="5" and number(replacement)=="a",
            "Check both possible locations")
    require("In relation to an existing tenancy" in words(schedule) and
            "section 4A of the 1988 Act (inserted by section 1) is to be read as if" in words(schedule),
            "Check the terms of application")
    require("in subsection (5), for paragraph (a)" in words(change)
            and "there were substituted" in words(change), "Check the replacement instruction")
    original,=[n for n in provision.iter(LEG+"P3") if number(n)=="a"]
    require("the first day of the tenancy" in words(original)
            and "the day after the last day" in words(replacement)
            and "commencement date" in words(replacement), "Check the contrasting start dates")
    refs=[(words(n),n.get("Ref")) for n in formula.iter(LEG+"InternalLink")]
    require(refs[-2:]==[("(5)","p00779"),("(a)","p24020")], "Rent links changed")
    return {"key":key, "provision":"schedule-6-paragraph-2-c","reference":refs[-2:],
            "original":words(original),"instruction":words(change),"formula":words(formula)}


def build(pdf=False):
    summary,records=study()
    counts=summary["counts"]["all"]
    require([sum(d["key"].startswith(x+"/") and d["language"]=="en" for d in summary["documents"])
             for x in FRAME]==[36,15,6,5] and len(records)==67,"Check the four series")
    require(len([key for key in records if not records[key]])==23,"Check the count of untagged texts")
    require(counts["links"]==counts["unique"]==19542 and counts["with_uris"]==10376,
            "ID or address coverage differs")
    require(summary["attributes"]=={"DocumentURI IdURI":10376, "Ref alone":9166},
            "Check address attributes")
    require(counts["flagged"]==len(summary["flags"])==54 and
            all(len(r["issues"])==1 for r in summary["flags"]), "Different or overlapping observations")
    require((counts["literal"],counts["self"],counts["pair"])==(18777,659,4550),
            "Check eligibility")
    require((counts["flag_label"],counts["flag_self"],counts["flag_pair"])==(3,40,11),
            "Check flagged passages")
    require(counts["literal"]+counts["self"]+sum(summary["unchecked_patterns"].values())==counts["links"],
            "Each element must be accounted for")
    summary["scope"]={"texts":len(records),"acts":len({d["act"] for d in summary["documents"]}),
                      "documents_with_links":sum(bool(rows) for rows in records.values()),
                      "documents_with_flags":len({r["key"] for r in summary["flags"]})}
    summary["html"]=matched_pages(summary,records)
    for name,row in summary["html"]["counts"].items():
        expected=({"same":52,"empty":2} if name=="enacted" else {"same":42,"plain":10,"empty":2})
        require(row["focus"]==expected, "Reported HTML outcomes differ")
    summary["scope"]["provisions_with_flags"]=len({r["html"]["enacted"]["source"].split("#")[0]
                                                  for r in summary["flags"]})
    summary["elections"]=trace(pdf)
    summary["rent"]=rent_control()
    summary["seals"]=SEALS
    ledger=json.dumps(records,ensure_ascii=False,separators=(",",":"),sort_keys=True).encode()+b"\n"
    summary["ledger_sha256"]=sha256(ledger).hexdigest()
    return summary,ledger


def check(write=False,pdf=False):
    summary,payload=build(pdf)
    serial=json.dumps(summary, ensure_ascii=False,indent=2,sort_keys=True)+"\n"
    if write:
        REPORT.write_text(serial,encoding="utf-8")
        LEDGER.write_bytes(gzip.compress(payload,mtime=0))
    else:
        require(REPORT.read_text(encoding="utf-8")==serial, "Annual results changed")
        require(gzip.decompress(LEDGER.read_bytes())==payload, "Annual observations changed")
    return summary


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf",action="store_true",help="Read each pinned page with pypdf and PDFium")
    parser.add_argument("--write",action="store_true",help="Rebuild the results after verification")
    args=parser.parse_args()
    if args.write and not args.pdf:
        parser.error("Use --pdf when regenerating the public records")
    result=check(args.write,args.pdf)
    print(result["scope"],result["html"]["counts"])
