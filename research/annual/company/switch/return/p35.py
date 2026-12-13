"""Replay just the two P35 comparisons. No return or live service is involved."""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from compare import ARCHIVES, read

HERE=Path(__file__).resolve().parent
OUT=HERE/"fields.json"
RULES=HERE/"rules.tsv"
RULE_DIGEST="1fa3af43673bd0f178b7914c5fbc6a5c9fa9a86071696f2be1964f12ee21daba"
TYPES=["CTwholePoundStructure"]*3+["CTpoundPenceStructure"]
NAMES=["RelevantGlobalExpenditure","UKrelevantGlobalExpenditure",
       "QualifyingExpenditure","ExpenditureCreditClaimed"]


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def rules():
    check(sha256(RULES.read_bytes()).hexdigest()==RULE_DIGEST,"Check published comparisons")
    with RULES.open(encoding="utf-8") as f:
        return list(csv.DictReader(f,delimiter="\t"))


def extract(directory):
    first,second=[read(directory/f"HMRC-CT-2014-v1-{k}.zip",k) for k in ARCHIVES]
    check(first==second and [tuple(r.values()) for r in rules()]==first[1],"Different definitions or checks")
    schema=[ET.fromstring(d) for d in first[0]]
    root=schema[0]
    row,=root.findall(".//{*}element[@name='VideoGames']")
    entries=row.findall(".//{*}element")
    check(root.get("minOccurs")=="0" and root.get("maxOccurs")=="1" and
          all(n.get("minOccurs")==n.get("maxOccurs")=="1" for n in [row]+entries),
          "Optional group, mandatory four entries")
    fields={f"P35{letter}":dict(name=entry.get("name"),type=entry.get("type").removeprefix("ct:"))
            for letter,entry in zip("ABCD",entries,strict=True)}
    types={}
    for definition in schema[3:]:
        base,=[item.get("base") for item in definition.iter() if item.get("base")]
        conditions={n.tag.partition("}")[2]:n.attrib["value"] for n in definition.iter() if "value" in n.attrib}
        types[definition.get("name")]=dict(base=base.removeprefix("ct:"),**conditions)
    return dict(archives={str(k):v for k,v in ARCHIVES.items()},fields=fields,types=types)


def bounds(types,key):
    seen=set()
    limits={}
    while key!="xsd:decimal":
        check(key not in seen,"Type cycle")
        seen.add(key)
        row=types[key]
        for name,value in row.items():
            if name!="base":
                limits.setdefault(name,[]).append(value)
        key=row["base"]
    return limits


def verify(data,tests):
    fields=data["fields"]
    check(data["archives"]=={str(i):v for i,v in ARCHIVES.items()},"Wrong release")
    check(list(fields)==["P35A","P35B","P35C","P35D"] and
          [v["name"] for v in fields.values()]==NAMES and
          [v["type"] for v in fields.values()]==TYPES,"Compare the four field definitions")
    for i,key in enumerate(TYPES):
        limit=bounds(data["types"],key)
        whole=i<3
        check(limit==dict(minInclusive=["0.00"],maxInclusive=["99999999999.00" if whole else "99999999999.99"],
                          pattern=([r".*\.00"] if whole else [])+[r"-?(([1-9][0-9]*)|0)\.[0-9]{2}"]),
              "Check monetary constraints for "+key)
    check(len(tests)==13,"Count selected checks")
    prefix="ct:VideoGamesExpenditureCredit/ct:VideoGames/ct:"
    relevant=[(r["error"],r["context_below_CreativeIndustries"][len(prefix):],r["test"])
              for r in tests if r["context_below_CreativeIndustries"].startswith(prefix)]
    check(relevant==[("8055",NAMES[1],". <= ../ct:"+NAMES[0]),("8056",NAMES[3],". < ../ct:"+NAMES[2])],
          "Compare P35 assertions")


def pair(a,b,c,d):
    """Integer pence, including the three amounts required in whole pounds."""
    if not all(type(v) is int and 0<=v<=9999999999999 for v in (a,b,c,d)):
        return False
    return a%100==b%100==c%100==0 and b<=a and d<c


def recheck():
    cases=json.loads((HERE.parent/"inputs/model/cases.json").read_bytes())
    values={}
    for case in cases["cases"]:
        a,b,c=cases["new_world"],case["new_uk"],case["revised"]
        check(pair(a*100,b*100,c*100,c*34),"Unexpected comparison failure for "+case["id"])
        values[case["id"]]=[a,b,c,c*34]
    aa,bb=values["at-limit"],values["more-europe"]
    check(aa[:2]==bb[:2] and [aa[2],bb[2]]==[600000,700000],"Indistinguishable inputs")
    return len(values)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--originals",type=Path)
    args=parser.parse_args()
    data=json.loads(OUT.read_bytes())
    if args.originals:
        check(extract(args.originals)==data,"Check P35 types")
    verify(data,rules())
    print(recheck(),"worked histories satisfy the two comparisons in the recorded releases")


if __name__=="__main__":
    main()
