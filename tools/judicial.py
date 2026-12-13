"""Readers for the judgment studies, including the cases the searches missed."""
from __future__ import annotations

from library import RESEARCH,read
import judgment_readings
import paragraphs
import direction_reader

FOCUS = {
    "2025-7":("boundary","Which ten years count?"),
    "2025-42":("histories#parallel-laws","How the authorities travelled"),
    "2026-16":("liberty","What an overruling leaves open"),
}
OUTSIDE = {"yes":"Rejection found on review","none_found":"None found on review",
           "uncertain":"Open to interpretation"}


def decisions(pub,chapters,case_links):
    data=read(RESEARCH/"judgments/results.json")
    readings=[
        ("agreed","Direct match · both readers"),
        ("literal","Direct match · overrule family"),
        ("split","Readers differed"),
        ("elsewhere","Elsewhere in matching reasons"),
        ("miss","Found beyond both searches"),
        ("open","Open to interpretation"),
        ("arguments","Argument or invitation"),
        ("past","Earlier treatment"),
        ("separate","Separate opinion"),
        ("different","Other use"),
        ("unconfirmed","None found on review"),
    ]
    options=[
        ("year","Year",[(y,y+(" to 1 Dec" if y=="2026" else "")) for y in data["by_year"]]),
        ("term","Search expression",[("any","Any match"),*data["families"].items(),("none","No match")]),
        ("reading","Reading",readings),
    ]
    rows=data["records"]
    # The judgment in [2024] UKSC 41 uses the trading name Nexus. Identify the
    # employer in both directions so a reader can follow the example by name.
    for row in rows:
        if row["key"] == "2024-37":
            row["short"] = "RMT and another v Nexus"
    citations(pub,chapters,rows)
    for r in rows:
        r["instruments"]=case_links.get(r["key"],[])
        group=r["group"]
        r["label"]=data["labels"][group]
        r["anchor"]="uksc-"+r["key"]
        r["number"]=r["key"].split("-")[1]
        r["related"]=FOCUS.get(r["key"])
        r["case_pages"]=[(u,u.split("/")[-1].replace("-","/").upper()) for u in r["html"]]
        terms=[]
        categories=[]
        if r["matches"]:
            terms=["any",*sorted(set(m["family"] for m in r["matches"]))]
            if group=="decision":
                categories.append("agreed")
                if r["direct"]:
                    categories.append("literal")
            elif group in ("same","agreement"):
                categories.append("split")
            elif group in ("request","limit"):
                categories.append("arguments")
            elif group=="history":
                categories.append("past")
            elif group=="separate":
                categories.append("separate")
            elif group=="other":
                categories.append("different")
            if r["second"]["context"]=="yes" and not r["second"]["wide"]:
                categories.append("elsewhere")
            if r["second"]["context"]=="uncertain":
                categories.append("open")
            text=r["reading"]+" "+r["second"]["reason"]
            r["status"]="agreed" if "agreed" in categories else "split" if "split" in categories else "matched"
        else:
            terms=["none"]
            follow=r["followup"]
            r["label"]=OUTSIDE[follow["reading"]]
            r["status"]="absent"
            categories=[{"uncertain":"open","yes":"miss","none_found":"unconfirmed"}[follow["reading"]]]
            text=follow["explanation"]+" "+follow["reasons_by"]
        r["terms"]="|".join(terms)
        r["categories"]="|".join(categories)
        r["search"]=" ".join([r["citation"],r["short"],r["topic"],r["handed"],r["label"],text,
                                *(code for _,code in r["case_pages"]),*(h["expression"] for h in r["matches"])])
        pub.include("Judgments","decisions.html#"+r["anchor"],r["short"]+" "+r["citation"],r["search"],r["topic"])
    direction_reader.attach(rows)
    judgment_readings.publish(pub, chapters, rows)
    paragraphs.publish(pub, chapters, rows)
    direction_reader.publish(pub, chapters, rows)
    pub.page("decisions","Supreme Court judgments","decisions",current="report",
             rows=rows,options=options,data=data,chapters=chapters,
             index=("Research","Judgment index","130 UK Supreme Court judgments, decisions, cases and readings."),
             description="Find a case, compare readings of the Supreme Court’s reasons and open the original PDF at the right page.")


def judge(heading):
    name = heading.split(" (")[0].rstrip(":").title().replace(" And "," and ")
    if "(DISSENTING)" in heading.upper():
        return name + " · dissenting"
    if "(CONCURRING)" in heading.upper():
        return name + " · concurring"
    return name


def citations(pub, chapters, rows):
    """Join both directions to the decision index. Do not merge separate opinions."""
    from datetime import date

    folder = RESEARCH / "judgments/chronology"
    evidence = read(folder/"results.json")
    dates = read(folder/"hearings/hearings.json")
    titles = {}
    for edition in read(folder/"html.json").values():
        heading = edition["titles"]
        for match in edition["hits"]:
            if "pin" in match:
                k = edition["key"], match["pin"], match["form"]
                name = judge(heading[str(match["byline"])])
                if titles.setdefault(k,name) != name:
                    raise ValueError("Opinions differ between copies")
    lenses = {
        "point":"Legal point", "context":"Background", "example":"Illustration",
        "update":"Later stage of a case", "submission":"A party’s argument", "limit":"Analogy limited",
    }
    other = {"rule":"legal point", "example":"illustration", "history":"later stage of a case",
             "submission":"a party’s argument", "background":"background", "distinction":"analogy limited"}
    lookup = {row["key"]:row for row in rows}
    for row in rows:
        row.update(hearing=dates[row["key"]], cites=[], incoming=[])
    connections = evidence["pairs"]
    for p in connections:
        a,b = lookup[p["source"]],lookup[p["target"]]
        p["a"],p["b"] = a,b
        p["anchor"] = "pair-"+p["source"]+"-"+p["target"]
        a["cites"].append((p["anchor"],b["short"],b["citation"]))
        b["incoming"].append((p["anchor"],a["short"],a["citation"]))
        timing = p["timing"]
        if timing == "before":
            span = (date.fromisoformat(p["start"])-date.fromisoformat(p["cited"])).days
            p["label"] = "Before the hearing"
        elif timing == "after":
            span = p["from_end"]
            p["label"] = "After the hearing"
        elif p["listed"]:
            span = 0
            p["label"] = "On a hearing day"
            timing = "same"
        else:
            raise ValueError("Describe the new timing relationship")
        p["timing"] = timing
        p["days"] = span
        p["category"] = timing + ("|unheard" if p["heard"]>p["end"] else "")
        p["uses"] = "|".join(dict.fromkeys(s["use"] for s in p["sites"]))
        p["special"] = "|".join(dict.fromkeys(
            (["split"] if any(s["different"] for s in p["sites"]) else []) +
            (["twice"] if len(p["sites"])>1 else []) +
            [s["heading"] for s in p["sites"] if s["heading"]]))
        words = [a["short"],a["citation"],a["topic"],b["short"],b["citation"],b["topic"],
                 p["cited"],p["handed"],p["end"],p["label"]]
        for s in p["sites"]:
            s["opinion"] = titles[(p["source"],s["pin"],b["citation"])]
            s["locator"] = s["pin"].capitalize() if not s["pin"].isdigit() else "Paragraph "+s["pin"]
            s["primary_role"],s["alternative"] = lenses[s["use"]],other[s["role"]]
            words.extend([s["opinion"],s["locator"],s["reading"],s["second"]])
        p["search"] = " ".join(words)
    options = [
        ("timing","Cited judgment",[("after","After the hearing"),("same","On a hearing day"),
                                   ("before","Before the hearing"),("unheard","Heard later too")]),
        ("use","First reading", list(lenses.items())),
        ("feature","Passage",[("split","Different readings"),("twice","Cited twice"),
                             ("concurring","Concurring opinion"),("dissenting","Dissenting opinion")]),
    ]
    sources = [r for r in rows if r["cites"]]
    initial = "2024-41"
    default = sorted((p for p in connections if p["source"]==initial),key=lambda p:p["cited"])
    pub.page("hearing-dates","Which judgments had been delivered?","hearing_dates",current="report",
             sources=sources, initial=initial, default=default, start=dates[initial],
             options=options,pairs=connections,chapters=chapters,scripts=["hearing-dates"],
             index=("Research","Citations by date","When did the court hear the case? Follow the 92 pairs, 97 citations and 12 different readings."),
             description="Move from hearing to hand-down for 51 Supreme Court judgments. See what the judges cited, when it appeared and how they used it.")
