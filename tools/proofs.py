"""Connect every draft to its examples and to exact, checkable Lean statements."""
from __future__ import annotations

import csv
from datetime import date,timedelta
import re
from urllib.parse import urlencode

from library import RESEARCH,read,slug,MODEL_LIMITS

# Declaration names in the technical ledgers are relative to different namespaces.
BUNDLES = {
    "formal":("formal","Rules","Thresholds","Lexfold."),
    "clocks":("models/clocks","Rules","Clocks",""),
    "place":("models/place","Place","Place","Place."),
    "convictions":("models/convictions",None,"Entries",""),
}
DRAFTS = {
    "TX-D1":("Payments on account","rules.html#tax"),
    "DR-CON-01":("A failed repair","rules.html#repair"),
    "CJ-D1":("Service in London","calendar.html?date=2025-03-14#dates"),
    "DR-INF-01":("Review of a request","calendar.html?date=2025-01-17#dates"),
    "HOU-D1":("Tenancy deposits",None),
    "PLN-D1":("A demolition notice",None),
    "DR-SENT-01":("A later hearing",None),
}


def single_file(directory, *modules):
    """Join a linear chain of local imports for reading and checking in isolation."""
    if not modules:
        raise ValueError("Missing Lean module")
    folder=RESEARCH/directory
    parts=[]
    for i,name in enumerate(modules):
        source=(folder/(name+".lean")).read_text()
        if i:
            prefix="import "+modules[i-1]+"\n"
            if not source.startswith(prefix):
                raise ValueError(f"Check imports for {directory}/{name}")
            source=source.removeprefix(prefix)
        parts.append(source)
    return "\n".join(parts)


def programme(key):
    directory,source,target,_=BUNDLES[key]
    if not source:
        return single_file(directory,target)
    return single_file(directory,source,"Claims")


def declarations(lean):
    """Expose the actual theorem headers and line numbers from the single-file downloads."""
    result={}
    path=[]
    for match in re.finditer(r"^(namespace |end |theorem )(\S+)",lean,re.M):
        command,name=match.groups()
        if command=="namespace ":
            path.append(name)
        elif command=="end ":
            if path.pop()!=name:
                raise ValueError(f"Check the namespace around {name}")
        else:
            statement,operator,_=lean[match.start():].partition(":= by")
            key=".".join([*path,name])
            if not operator or key in result or "\ntheorem " in statement:
                raise ValueError(f"Unrecognised statement {name}")
            result[key]=dict(name=key,formal=" ".join(statement.split()),
                             line=lean[:match.start()].count("\n")+1,anchor=slug(key))
    return result


def example(item,sample):
    sample=dict(sample)
    if "facts" in sample:
        return sample
    values=sample["inputs"]
    if item["id"]=="tax":
        inputs={k:f"{p//100}.{p%100:02}" for k,p in values.items()}
        pounds=lambda n:f"£{n//100:,}.{n%100:02}"
        sample["facts"]=f"Assessed {pounds(values['assessed'])}, with {pounds(values['deducted'])} deducted at source."
    else:
        inputs={k:v if v is not None else "" for k,v in values.items()}
        when=("The goods have yet to arrive." if not values["receipt"] else
              f"The goods come back on day {values['receipt']}.")
        sample["facts"]=f"The period is {values['limit']} days. The request comes on day {values['request']}. {when}"
    sample["link"]="rules.html?"+urlencode(inputs)+"#"+item["id"]
    return sample


def studies():
    items={}
    for chapter,(directory,_,target,prefix) in BUNDLES.items():
        data=read(RESEARCH/directory/"results.json")
        refs=declarations(programme(chapter))
        for study in data["studies"]:
            draft=study["draft"]
            if draft in items:
                raise ValueError("Duplicate draft "+draft)
            label,experiment=DRAFTS[draft]
            claims=[dict(**refs.pop(prefix+c["name"]),statement=c["statement"]) for c in study["claims"]]
            items[draft]=dict(chapter=chapter,draft=draft,question=study.get("question") or study["title"],
                limits=study["limits"],label=label,examples=[example(study,e) for e in study["examples"]],
                experiment=experiment,source=target+".lean",claims=claims,finding=study["finding"])
        if refs:
            raise ValueError(f"Unlinked theorem declarations in {chapter}: {sorted(refs)}")
    if DRAFTS.keys()!=items.keys():
        raise ValueError("Missing a comparison")
    return [items[k] for k in DRAFTS]


def proof_reader(pub,chapters,drafts):
    records=studies()
    if {d["id"] for d in drafts}!=DRAFTS.keys():
        raise ValueError("Every draft needs a study")
    for record in records:
        record["model_limit"]=MODEL_LIMITS[record["draft"]]
        pub.include("Proofs","proofs.html#"+record["draft"],record["question"],
                    record["finding"]+" "+record["limits"],record["draft"])
        record["title"]=chapters[record["chapter"]]["title"]
        for i,example_row in enumerate(record["examples"],1):
            anchor=record["draft"]+"-"+str(i)
            example_row["anchor"]=anchor
            pub.include("Worked examples","proofs.html#"+anchor,example_row["label"],
                        " ".join(example_row[t] for t in ("facts","result","reason")),record["label"])
        for claim in record["claims"]:
            pub.include("Proofs","proofs.html#"+claim["anchor"],claim["statement"],
                        claim["name"]+" "+claim["formal"],record["label"])
    pub.page("proofs","Seven drafts put to the test","proofs",current="drafts",
             index=("Proofs","Drafts and worked cases","Which assumptions precede the proofs? Compare the claims, limits and worked cases for all seven drafts."),
             subjects=["proofs","Lean proofs","formalisation","formalization","theorem proving","worked examples"],
             outline=[(r["draft"],r["label"]) for r in records]+[("checking","Checking the proofs")],
             records=records,n_claims=sum(len(s["claims"]) for s in records),
             n_cases=sum(len(s["examples"]) for s in records),
             description="Inspect the examples, exact Lean statements and limits of the comparisons for all seven research drafts.")


def dates():
    with (RESEARCH/"models/clocks/dates.csv").open(newline="") as f:
        rows=list(csv.reader(f))[1:]
    start=date(2025,1,1)
    if not rows or rows[-1][0]!="2026-09-30":
        raise ValueError("Date series is incomplete")
    for i,row in enumerate(rows):
        if len(row)!=10 or row[0]!=(start+timedelta(days=i)).isoformat():
            raise ValueError("Date series is out of order")
        record=[date.fromisoformat(d) for d in row[:-1]]
        if (record[6]-record[5]).days-1!=int(row[-1]):
            raise ValueError("Day 41 does not follow the gap")
    return rows


def calendar_reader(pub,chapters):
    series=dates()
    examples={
        "2025-01-17":"St Patrick’s Day",
        "2025-02-20":"Easter weekend",
        "2025-03-14":"One second at 4.30",
        "2025-12-31":"New Year’s Eve",
        "2026-06-04":"Scotland’s extra holiday",
    }
    pub.page("calendar","Which day counts?","calendar",current="report",scripts=("calendar",),
             chapter=chapters["clocks"],rows=series,presets=examples,
             fallback=[r for r in series if r[0] in examples],
             description="Compare dates for posting a document, emailing it and reviewing an environmental information request.",
             index=("Evidence","Compare two calendars",
                    "Working days. Deemed service. Civil Procedure Rules, St Patrick’s Day, forty working days for an environmental information review."))
