"""Make the statement, list and change independently inspectable."""
from collections import Counter, defaultdict

from library import RESEARCH, ROUTES, read, slug

PATH=RESEARCH/"immigration/results.json"
KINDS={
    "missing":"No matching list",
    "clock":"Time of day",
    "event":"Treaty in force",
    "certificate":"Sponsorship certificate",
    "saved":"Earlier Rules mentioned",
    "date":"Date alone",
    "variant":"With variant labels",
}


def short(key):
    return key[:2].upper()+" "+key[2:]


def origins():
    data=read(PATH)
    yield "implementation","Changes to the Immigration Rules",[data["index"]]
    for r in data["papers"]:
        yield "implementation#"+r["key"]+"-1",r["title"],[r["text"],r["pdf"],r["url"]]
    f=data["followup"]
    yield "implementation#editions","Immigration Rules · Earlier and later texts",[
        f["archive"],f["updates"],f["guide"],*[m["url"] for m in f["memos"].values()],
        *[d[k] for d in f["editions"].values() for k in ("url","pdf")]]


def trigger(row):
    if row["scope"]=="missing":
        return "missing"
    if not row["date"]:
        return "event"
    if row["clock"]:
        return "clock"
    if row["certificate"]:
        return "certificate"
    return "saved" if row["saving_language"] else "date"


def mark_ranges(entries,block):
    """Keep a named endpoint distinct from a member implied by 'to'."""
    interiors={key:line["text"] for line in block["lists"] if line["join"]=="to"
               for key in line["labels"][1:-1]}
    for entry in entries:
        entry["range_text"]=interiors.pop(entry["listed"],None)
    if interiors:
        raise ValueError("Unassigned range members")
    return sum(bool(c["range_text"]) for c in entries)


def publish(pub,chapters):
    data=read(PATH)
    choices=[]
    rows=[]
    for p in data["papers"]:
        p["name"]=short(p["key"])
        choices.append((p["key"],p["name"]+" · "+str(p["year"])))
        index=defaultdict(list)
        for change in p["records"]:
            index[change["block"]].append(change)
        blocks=p["blocks"].copy()
        if None in index:
            blocks.append(dict(scope="missing",order=None,date=None,clock=None,zone=None,lists=[],
                               heading="No implementation group named these instructions."))
        for block in blocks:
            n=block["order"]
            anchor=p["key"]+"-"+str(n or "missing")
            entries=index[n]
            inferred=mark_ranges(entries,block)
            variants=sum(c["match"]=="variant" for c in entries)
            kind=trigger(block)
            name=f'{p["name"]} · '+("Group "+str(n) if n else "Unmatched changes")
            terms=[name,p["date"],block["heading"],KINDS[kind],p["key"]]
            for x in entries:
                terms.extend([x["code"],x["label"],x["listed"] or ""])
            terms.extend(item["text"] for item in block["lists"])
            if variants:
                terms.append("variant")
            search=" ".join(terms)
            categories=[kind]
            if variants:
                categories.append("variant")
            if block.get("saving_language") and "saved" not in categories:
                categories.append("saved")
            rows.append(dict(anchor=anchor,p=p,r=block,entries=entries,kind=kind,variants=variants,inferred=inferred,
                             search=search,categories="|".join(categories)))
            targets=[(p["name"]+" "+c["label"],p["key"]+"-"+slug(c["code"])) for c in entries]
            pub.include("Immigration Rules","implementation.html#"+anchor,name,search,KINDS[kind],targets=targets)
    origins_count=Counter((c["match"],bool(c["range_text"])) for r in rows for c in r["entries"])
    if origins_count!={("literal",False):876,("literal",True):1300,("variant",False):18,
                       ("variant",True):8,("unnamed",False):9,("all",False):21,("other",False):61}:
        raise ValueError("Recheck printed labels and inferred range members")
    # Keep the main year first, then show the two comparison periods in order.
    rows.sort(key=lambda x:x["p"]["year"]!=2025)
    options=[("paper","Statement",choices),("trigger","Feature",list(KINDS.items()))]
    examples=[]
    follow=data["followup"]
    for group,caption in [("ia","International Agreement"),("af","HM Armed Forces"),
                          ("pl","Private Life"),("vda","Victim of Domestic Abuse")]:
        start=follow["editions"][group+"-before"]
        end=follow["editions"][group+"-after"]
        event=next(d for d in follow["dates"] if d["appendix"].endswith(caption))
        rows_for=[d for d in follow["comparisons"] if d["change"].startswith(event["paper"]+" ·")]
        if not rows_for:
            raise ValueError(caption)
        key=event["paper"].lower().replace(" ","")
        examples.append(dict(id=group,caption=caption,start=start,end=end,rows=rows_for,
                             event=event,key=key,memo=follow["memos"][key]))
    pub.page("implementation",ROUTES["implementation"],"implementation",current="report",
             options=options,rows=rows,kinds=KINDS,chapters=chapters,data=data,examples=examples,
             description="Find the published timing instructions for 2,293 changes, compare the Home Office lists with the PDFs and inspect eight earlier editions.")
