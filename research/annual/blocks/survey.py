"""Reconcile links and look for a second, local destination in quoted amendments."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import audit
from primary import check as primary
from register import LEG, SITE, require

PLAN = "c7b20b426950da2a9b990f6f618b166da8c36112776cc9c2878de016758e1f3c"
CONTROL = "ukpga/2015/5/schedule/1/enacted"
CONTROL_SHA = "f90affcc4b5afe2fa52dce153e68fce78efa1195b7e4027f2a2421b7f49ef46d"
BLOCK = LEG+"BlockAmendment"
LEVELS = {LEG+"P"+str(i) for i in range(1,8)}


def inputs():
    original = audit.load_json(HERE.parent/"results.json")
    wider = primary.rebuild()
    require(wider == audit.load_json(primary.HERE/"results.json"), "Wider register changed")
    tables = {r["key"]:r for r in original["documents"]+wider["documents"]}
    require(len(tables)==73 and len(original["documents"])==67, "Check the sample")
    for key, _, log, root in audit.collection():
        require(log["sha256"] == tables[key]["sha256"], "Source changed "+key)
        yield "original", key, tables[key]["counts"].get("links",0), log["sha256"], root
    extra = primary.HERE/"evidence"
    manifest = audit.load_json(extra/"manifest.json")
    for doc in wider["documents"]:
        key=doc["key"]
        raw=audit.read_bytes(extra,manifest[key],doc["xml"],key.replace("/","-")+".xml.gz")
        require(sha256(raw).hexdigest()==doc["sha256"],"Source changed "+key)
        yield "additional",key,doc["counts"].get("links",0),doc["sha256"],ET.fromstring(raw)
    directory = HERE.parents[1]/"changes/notices/evidence"
    raw = audit.read_bytes(directory, audit.load_json(directory/"manifest.json")[CONTROL],
                           SITE+CONTROL+"/data.xml",CONTROL.replace("/","-")+".xml.gz")
    require(sha256(raw).hexdigest()==CONTROL_SHA,"The positive control changed")
    yield "control",CONTROL,49,CONTROL_SHA,ET.fromstring(raw)


def collect(root):
    """An address has a hierarchy and numbers. Equal words cannot repair a different path."""
    parents={child:p for p in root.iter() for child in p}
    ids=defaultdict(list)
    owners={}
    holders={}
    slots=defaultdict(lambda:defaultdict(list))
    paths={}
    replicas=defaultdict(list)
    blocks={}
    cache={}

    def owner(node):
        if node not in owners:
            owners[node]=next((b for b in audit.ancestors(node,parents) if b.tag==BLOCK),None)
        return owners[node]

    def spelling(node):
        if node not in cache:
            cache[node]=audit.words(node)
        return cache[node]

    def describe(node):
        return {"id":node.get("id"),"block":blocks[owner(node)],"path":[list(pair) for pair in paths[node]] if node in paths else None,
                "sha256":sha256(spelling(node).encode()).hexdigest()}

    for node in root.iter():
        if node.get("id"):
            ids[node.get("id")].append(node)
        if node.tag==BLOCK:
            ordinal=len(blocks)+1
            blocks[node]=ordinal
            holders[ordinal]=audit.location(list(audit.ancestors(node,parents)))
        if node.tag not in LEVELS:
            continue
        block=owner(node)
        if block is None:
            continue
        sequence=[node]
        for above in audit.ancestors(node,parents):
            if above is block:
                break
            if above.tag in LEVELS:
                sequence.append(above)
        address=tuple((audit.name(e),audit.number(e)) for e in reversed(sequence))
        if any(not n for _,n in address):
            continue
        slots[block][address].append(node)
        paths[node]=address
        replicas[address,spelling(node)].append(node)

    counts=Counter()
    crossing=[]
    controls=[]
    for link in root.iter(audit.LINK):
        ancestors=list(audit.ancestors(link,parents))
        if not any(audit.name(n) in audit.REGIONS and parents.get(n) is not None and
                   parents[n].tag == LEG+"Primary" for n in ancestors):
            continue
        counts["links"]+=1
        source=owner(link)
        if source is None:
            counts["outside"]+=1
            continue
        counts["in_block"]+=1
        matches=ids.get(link.get("Ref"),[])
        if len(matches)!=1:
            counts["unresolved"]+=1
            continue
        target,=matches
        destination=owner(target)
        if destination is None:
            counts["leaves"]+=1
            continue
        same=source is destination
        counts["within" if same else "between"]+=1
        path=paths.get(target)
        address=path
        if same:
            alternatives=([n for n in replicas[address,spelling(target)] if owner(n) is not source]
                          if address else [])
            if not alternatives:
                continue
            counts["within_with_replica"]+=1
        else:
            alternatives=slots[source].get(address,[]) if address else []
            if path:
                counts["between_numbered"]+=1
            counts["no_path" if not path else "no_local" if not alternatives else
                   "unique_local" if len(alternatives)==1 else "ambiguous_local"]+=1
        label=audit.words(link)
        comparison=audit.label_test(label,target)
        identical=[n for n in alternatives if spelling(n)==spelling(target)]
        if not same:
            if comparison:
                counts["between_literal"]+=1
                counts["between_agree"]+=int(comparison["agrees"])
            if identical:
                counts["some_same_words"]+=1
            if len(alternatives)==1 and identical:
                counts["exact_local"]+=1
                if comparison:
                    counts["exact_literal"]+=1
                    counts["exact_agree"]+=int(comparison["agrees"])
        (controls if same else crossing).append({
            "index":counts["links"],"label":label,"literal":comparison,
            "source":audit.location(ancestors),"block":blocks[source],"target":describe(target),
            "alternatives":[dict(describe(n),equal=spelling(n)==spelling(target)) for n in alternatives],
        })
    require(counts["links"] == counts["in_block"]+counts["outside"],"Perimeter")
    require(counts["in_block"]==sum(counts[k] for k in ("within","between","unresolved","leaves")),
            "Block accounting")
    require(counts["between"]==sum(counts[k] for k in ("no_path","no_local","unique_local","ambiguous_local")),
            "Comparison accounting")
    return dict(counts=dict(counts),blocks={str(n):r for n,r in holders.items()},crossing=crossing,controls=controls)


def assemble():
    require(sha256((HERE/"protocol.md").read_bytes()).hexdigest()==PLAN,"Plan changed")
    totals=defaultdict(Counter)
    records=[]
    for group,key,expected,digest,root in inputs():
        result=collect(root)
        require(result["counts"].get("links",0)==expected,"Link count changed for "+key)
        totals[group].update(result["counts"])
        records.append(dict(group=group,key=key,sha256=digest,**result))
    require(len(records)==74 and [totals[k]["links"] for k in ("original","additional","control")] ==
            [19542,434,49],"Unexpected perimeter")
    return dict(plan=PLAN,totals={k:dict(v) for k,v in totals.items()},documents=records)


def check(write=False):
    study=assemble()
    encoded=(json.dumps(study,ensure_ascii=False,separators=(",",":"),sort_keys=True)+"\n").encode()
    output=HERE/"survey.json.gz"
    if write:
        output.write_bytes(gzip.compress(encoded,mtime=0))
    require(gzip.decompress(output.read_bytes())==encoded,"Saved study and replay differ")
    return study


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record",action="store_true")
    args=cli.parse_args()
    print(json.dumps(check(args.record)["totals"],indent=2))
