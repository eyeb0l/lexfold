"""Legislation readers, reference trails and the concordance of defined labels."""
from __future__ import annotations

from collections import defaultdict, Counter
import gzip
from hashlib import sha256
import json
from urllib.parse import urlsplit

from library import ROOT, read, slug, instrument_id, url
from publisher import locator
import shared
from list_reader import NOTES, publish_lists

OFFICIAL = "https://www.legislation.gov.uk/"
DATE = "2025-01-01"
METHODS = {
    "SampleTitle":"Full title in the XML",
    "Citation":"Publisher’s citation tag",
    "Table":"Title in a table cell",
}
LEG_TYPES = {
    "ukpga":"UK Public General Act", "uksi":"UK Statutory Instrument",
    "asp":"Act of the Scottish Parliament","ssi":"Scottish Statutory Instrument",
    "nia":"Act of the Northern Ireland Assembly","nisi":"Northern Ireland Order in Council",
    "nisr":"Northern Ireland Statutory Rule","apni":"Act of the Parliament of Northern Ireland",
    "wsi":"Welsh Statutory Instrument","mwa":"National Assembly for Wales Measure",
    "anaw":"Act of the National Assembly for Wales","eudr":"EU Directive",
    "eur":"EU Regulation","eudn":"EU Decision",
}
FIELDS = {
    "local":"Local government", "information":"Information rights", "finance":"Financial services",
    "justice":"Courts and procedure", "consumers":"Consumer protection",
    "criminal":"Criminal law", "institutions":"Legislative institutions",
    "welfare":"Social security","professions":"Regulated professions",
}
FLAGS = {
    "Prospective":"Prospective","Repealed":"Repealed","Dead":"Dead",
    "ordinary":"No status recorded","inverted":"Inconsistent dates","linked":"With references",
    "variation":"Territorial alternative","compared":"Two-date comparison",
    "end":"End date added on repeat","shared":"Contains a shared address",
    "lists":"Following definition list","notes":"Reading notes",
    "former":"Earlier wording retained in XML", "later":"Later XML start date",
    "expired":"XML end by 1 January 2025",
}
REPEAT = {
    "identical":"Identical files",
    "order":"Only the order of attributes changed",
    "metadata":"Only the metadata changed",
    "dates":"Dates or extent added",
    "note":"Dates added and a note revised",
}


def repeat_comparison(documents):
    source=ROOT/"research/verification/sameday"
    details=read(source/"wording/results.json")["instruments"]
    if set(documents)!=set(details):
        raise ValueError("Repeat comparison does not cover the atlas")
    ends={}
    for item in read(source/"results.json")["attribute_changes"]:
        base="/".join(item["uri"].split("/")[:3])
        earlier=documents[base]["provisions"][item["position"]-1]
        if earlier["uri"]!=item["uri"] or set(item["fields"])!={"versionEnd"}:
            raise ValueError("Review changed row "+item["uri"])
        old,added=item["fields"]["versionEnd"]
        if earlier["versionEnd"]!=old or old or not added:
            raise ValueError("Unexpected date comparison "+item["uri"])
        ends[item["uri"]]=added
    comparison={}
    for key,item in details.items():
        if item["status"]!="matched" or item["sha256"][0]!=documents[key]["sha256"]:
            raise ValueError("Check original and repeat for "+key)
        variant=("identical" if item["bytes_equal"] else "order" if item["parsed_equal"] else
                 "metadata" if item["body_equal"] else "note" if item.get("changed_commentaries") else "dates")
        meta=item["metadata"]
        changes=Counter(c["kind"] for c in meta["effects"].get("changes",[]))
        parts=[str(changes[k])+" "+noun+("s" if changes[k]!=1 else "")
               for k,noun in (("added","addition"),("removed","removal"),("edited","edit")) if changes[k]]
        differences=" and ".join([", ".join(parts[:-1]),parts[-1]]) if len(parts)>1 else "".join(parts)
        comparison[key]=dict(kind=variant,label=REPEAT[variant],differences=differences,modified=meta["modified"],
            reordered=meta["effects"]["shared_reordered"],
            earlier=meta["effects"]["counts"][0],later=meta["effects"]["counts"][1],
            dates=sorted({row["after"] for row in item.get("scope_changes",[]) if row["attribute"]=="RestrictEndDate"}),
            rows=sum(p["uri"] in ends for p in documents[key]["provisions"]))
    counts=Counter(item["kind"] for item in comparison.values())
    if [counts[k] for k in REPEAT]!=[10,32,14,4,1] or len(ends)!=16:
        raise ValueError("Review the five groups of responses")
    return comparison,ends


def shared_locations():
    instruments=defaultdict(list)
    provisions=defaultdict(list)
    for row in shared.entries():
        path=row["act"].replace("-","/")
        instruments[path].append(row)
        routes={key[1] for key in row["links"] if key[0] in
                {"Enclosing text","Whole provision","First context","Second context"}}
        found={path+"/"+route.removesuffix("/scotland") for route in routes}
        for place in found:
            provisions[place].append(row)
    return instruments,provisions


def dated(path):
    return OFFICIAL+path+"/"+DATE


def instrument_number(key):
    kind, year, n = key.split("/")
    return f"{LEG_TYPES[kind]} {year}, {n}"


def destination(key):
    return "to-"+key.replace("/","-")


def address(path):
    parts = path.split("/")[3:]
    return "p-"+"-".join(parts)


def page_readings(passages):
    folder=ROOT/"research/verification/pinpoints/reading"
    study=read(folder/"results.json")
    if study["passages"]!=sha256((ROOT/"data/passages.json").read_bytes()).hexdigest():
        raise ValueError("Recheck the dated HTML excerpts")
    dates={row["origin"]:row for row in read(folder/"dates.json")["records"]}
    pages=read(folder/"evidence/manifest.json")
    results=[]
    for i,(row,hit) in enumerate(zip(study["records"],passages["passages"],strict=True),1):
        page=pages[row["file"]]
        if ((row["n"],row["anchor"],row["title"],page["url"])!=
                (i,hit["anchor"],hit["snippet"][1],dated(hit["origin"]))):
            raise ValueError("Page and excerpt no longer match")
        change=dates.get(hit["origin"])
        gone=row["match"]=="absent"
        if change and (i not in change["numbers"] or gone!=(change["outcome"]=="dots")):
            raise ValueError("Revisit the version comparison")
        if gone and not change:
            raise ValueError("Former passage needs the earlier page")
        results.append(dict(match=row["match"],earlier=change["before"] if gone else None,
                            later=change["on"] if row.get("future") else None,
                            warning=bool(row["warnings"])))
    return results,dates


def build_edges(analysis,sensitivity,passages,names,readings):
    # Ordered to agree with query.py even when shortest paths are tied.
    pairs = {(e["source"],e["target"]):{
        **e, "methods":dict(e["methods"]),
    } for e in analysis["graph"]}
    for hit in sensitivity["cell_hits"]:
        s,t = hit["source"],hit["target"]
        e=pairs.setdefault((s,t), {"source":s, "target":t, "inSample":True, "methods":{}})
        hits=e["methods"].setdefault("Table",[])
        if hit["origin"] not in hits:
            hits.append(hit["origin"])
    checks=ROOT/"research/verification/pinpoints"
    repeals=read(checks/"repeals.json")
    repeated=read(checks/"atlas.json")["matches"]
    snippets=defaultdict(list)
    support=defaultdict(set)
    for r,reading in zip(passages["passages"],readings,strict=True):
        point=dated(r["origin"])+"#"+r["anchor"]
        marked=repeals.get(point)
        repeal=bool(marked and marked["target"]==r["target"] and marked["title"]==r["snippet"][1])
        family=repeated.get(point,[])
        duplicate=("different" if len({n["text_sha256"] for n in family})>1 else
                   "territorial" if family else "")
        selected=support[r["source"],r["target"]]
        if reading["match"]!="absent":
            selected.add("html")
            if reading["match"]=="pin":
                selected.add("markers")
            if not reading["warning"]:
                selected.add("unflagged")
        snippets[r["origin"],r["target"]].append(dict(r,repeal=repeal,duplicate=duplicate,**reading))
    if sum(r["repeal"] for rows in snippets.values() for r in rows)!=len(repeals):
        raise ValueError("Check the title matches within repeal markup")
    only = {tuple(edge) for edge in passages["summary"]["only_prospective"]}
    edges=[]
    for (s,t),pair in pairs.items():
        modes=set(pair["methods"])
        present = "SampleTitle" in modes or "Citation" in modes
        flags = []
        if present:
            flags.append("core")
            if (s,t) not in only:
                flags.append("exclude")
        if "Citation" in modes:
            flags.append("tags")
        for key in ("html","markers","unflagged"):
            if "Citation" in modes or key in support[s,t]:
                flags.append(key)
        if "Table" in modes:
            flags.append("tables")
        rows=[]
        for method,locations in pair["methods"].items():
            origins=[]
            for path in locations:
                extracts = snippets[path,t] if method=="SampleTitle" else []
                if method=="SampleTitle" and not extracts:
                    raise ValueError(f"Missing text for {path} to {t}")
                origins.append({"path":path,"url":dated(path),"snippets":extracts})
            rows.append({"method":METHODS[method],"origins":origins})
        edges.append(dict(pair,rows=rows,tag=destination(t),names=names,
            name=names[t] if t in names else instrument_number(t),
            link=url(instrument_id(t)) if t in names else OFFICIAL+t,
            source_link=url(instrument_id(s)+"#"+destination(t)),
            core=present,flags=flags,prospective=(s,t) in only))
    return edges


def concordance(pub,names):
    terms=read(ROOT/"data/definitions.json")
    study=read(ROOT/"research/verification/territorial/results.json")["lexfold"]
    missing={row["term"]:row for row in study["allowances"]}
    ids=set()
    for item in terms["sharedTerms"]:
        key="term-"+slug(item["term"])
        if key in ids:
            raise ValueError(f"Duplicate term slug {key}")
        ids.add(key)
        item["id"]=key
        item["warning"]=None
        if item["term"] in missing:
            match=missing.pop(item["term"])
            pins=[form["formula"] for form in item["variants"] for where in form["occurrences"]
                  if where["pin"]==match["pin_in_both_runs"]]
            if pins!=[match["retained_in_both_runs"]]:
                raise ValueError("Recheck the allowance warning for "+key)
            item["warning"]="allowance"
        if item["term"]=="couple":
            item["warning"]="scope"
        search=[]
        kinds=[]
        if len(item["variants"])>1:
            kinds.append("multiple")
        for form in item["variants"]:
            search.append(form["formula"])
            if form["instruments"]>1 and "shared" not in kinds:
                kinds.append("shared")
            for row in form["occurrences"]:
                instrument = row["instrument"]
                path = urlsplit(row["pin"]).path.strip("/").removesuffix("/"+DATE)
                row["name"]=names[instrument]
                row["path"]=locator(path)
                row["link"]=url(instrument_id(instrument)+("#"+address(path) if path in NOTES else ""))
                search.append(row["name"])
        item["kinds"]=kinds
        pub.include("Defined terms","terms.html#"+key,item["term"]," ".join(search),
                    f"{item['instruments']} instruments")
    if missing:
        raise ValueError("Entries missing from allowance warning")
    pub.page("terms","Statutory definitions","terms",current="atlas",terms=terms,
             options=[("kind","Wording",[("multiple","Two or more formulas"),("shared","Identical wording across instruments")])],
             description="Compare the formulas and pinpoints behind the shared labels found in our sample of UK legislation.")


def atlas_pages(pub,analysis,territories,changes,case_links):
    names={s["id"]:s["title"] for s in analysis["summary"]}
    documents=json.load(gzip.open(ROOT/"data/corpus.json.gz"))["records"]
    captures={doc["id"]:doc for doc in documents}
    repeats,ends=repeat_comparison(captures)
    affected,shared_at=shared_locations()
    by_section,list_acts=publish_lists(pub,names,address)
    locations={p["uri"] for doc in documents for p in doc["provisions"]}
    if not set(NOTES).union(by_section)<=locations:
        raise ValueError("Reading aid without an atlas provision")
    cells=read(ROOT/"data/sensitivity.json")
    passages=read(ROOT/"data/passages.json")
    readings,boundaries=page_readings(passages)
    edges=build_edges(analysis,cells,passages,names,readings)
    alternatives={r["path"]:r for r in territories["rows"]}
    reviewed={r["before_url"]:r for r in changes["rows"]}
    routes = []
    for edge in edges:
        if edge["inSample"]:
            routes.append([edge["source"],edge["target"],edge["flags"]])
    totals=Counter(flag for _,_,opts in routes for flag in opts)
    comparison=read(ROOT/"research/verification/pinpoints/reading/results.json")["graph"]
    if any(totals[key]!=comparison[key]["direct"] for key in ("html","markers","unflagged")):
        raise ValueError("The route finder disagrees with the text comparison")
    if totals["core"]!=cells["baseline_pairs"] or len(routes)!=371 or totals["exclude"]!=passages["summary"]["full_path_retained"]:
        raise ValueError("Revisit the sample, comparison and prospective status counts")
    ordered=sorted(analysis["summary"],key=lambda r:r["title"].removeprefix("The "))
    fields={}
    for inst in ordered:
        k=inst["id"]
        inst["key"]=instrument_id(k)
        inst["repeat"]=repeats[k]
        inst["shared"]=affected.get(k,[])
        inst["lists"]=k in list_acts
        inst["group"]=FIELDS.get(inst["field"], inst["field"].capitalize())
        fields[inst["field"]]=inst["group"]
        outgoing=sorted((e for e in edges if e["source"]==k),key=lambda e:(not e["inSample"],e["name"]))
        incoming=sorted((e for e in edges if e["target"]==k),key=lambda e:names[e["source"]])
        targets=defaultdict(list)
        for e in outgoing:
            for path in sorted({p for sites in e["methods"].values() for p in sites}):
                targets[path].append(e)
        inst["core"]=sum(e["core"] for e in outgoing)
        inst["within"]=sum(e["inSample"] and e["core"] for e in outgoing)
        inst["extra"]=len(outgoing)-inst["core"]
        doc=captures[k]
        provisions=[]
        flags=set()
        for p in doc["provisions"]:
            path=p["uri"]
            variation=alternatives.get(path)
            reviewed_at=reviewed.get(dated(path))
            state=[p["editorialStatus"] or "ordinary"]
            if p["invertedSourceInterval"]:
                state.append("inverted")
            if p["versionEnd"] and p["versionEnd"]<=DATE:
                state.append("expired")
            if p["versionStart"] and p["versionStart"]>DATE:
                state.append("later")
            boundary=boundaries.get(path)
            if boundary and boundary["outcome"]=="dots":
                state.append("former")
            if targets[path]:
                state.append("linked")
            if variation:
                state.append("variation")
            if reviewed_at:
                state.append("compared")
            if path in ends:
                state.append("end")
            if path in shared_at:
                state.append("shared")
            if path in NOTES:
                state.append("notes")
            if path in by_section:
                state.append("lists")
            flags.update(state)
            provisions.append(dict(p,id=address(path),url=dated(path),flags=state,
                 boundary=boundary,
                 variation=variation,compared=reviewed_at,targets=targets[path],
                 end_added=ends.get(path),shared=shared_at.get(path,[]),
                 note=NOTES.get(path),lists=by_section.get(path,[])))
        if len({p["id"] for p in provisions})!=len(provisions):
            raise ValueError("Ambiguous fragment in "+k)
        related=[r for r in alternatives.values() if r["instrument"]==k]
        pub.page(inst["key"],inst["title"],"instrument",current="atlas",inst=inst,source=dated(k),
                 outgoing=outgoing,incoming=incoming, names=names,provisions=provisions,
                 statuses=[("status","Show addresses",[(key, label) for key,label in FLAGS.items() if key in flags])],
                 modes=[("scope","Target",[("sample","In the sample"),("external","Outside the sample")]),
                       ("method","Evidence",[("core","Main comparison"),("tags","Citation tag"),("tables","Table cell")])],
                 variations=related, court_links=case_links.get(k,[]),
                 index=("Legislation",k,inst["group"]+" "+instrument_number(k)))
    pub.page("atlas","Legislative atlas","atlas",rows=ordered, names=names, routes=routes,
        totals=totals, scripts=("routes",), n=sum(r["provisions"] for r in ordered),
        options=[("field","Field",sorted(fields.items(),key=lambda pair:pair[1])),
                 ("repeat","Second copy",list(REPEAT.items()))],
        description="Find a provision in the archived UK legislation, follow references between Acts and inspect every match.")
    concordance(pub,names)
