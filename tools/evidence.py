"""Publish the four studies whose evidence can be explored record by record."""
from __future__ import annotations

from difflib import SequenceMatcher
from markupsafe import Markup, escape
import re

from library import RESEARCH, read, instrument_id, locators
from publisher import locator


COUNTRIES = {"E": "England", "W": "Wales", "S": "Scotland", "NI": "Northern Ireland"}
STATES = {"changed": "Wording differs", "same": "Wording matches", "unresolved": "Unresolved"}
EXAMPLES = {
    "ukpga-1972-70-section-100B": "Agendas in Wales",
    "ukpga-1990-43-section-150": "Stray dogs in Scotland",
    "ukpga-1988-50-schedule-17-paragraph-47": "Overlapping labels",
    "ukpga-1971-77-section-28A": "Three versions",
}
NOTES = {
    "ukpga-1972-70-section-100B": "The version marked W refers to principal councils in England. For publication by a Welsh principal council, start with section 100BA.",
    "ukpga-1990-43-section-150": "Follow subsection (1)(b). The reference to the nearest police station survives in the Scottish version.",
    "ukpga-1988-50-schedule-17-paragraph-47": "Two labels cover England and Wales. Check the substitution and its commencement before using this amendment instruction.",
    "ukpga-1971-77-section-28A": "The two alternatives refer back to one another. Each appears just once here.",
    "ukpga-1984-27-schedule-5": "The alternative schedule uses a different address and links to itself in the XML.",
}


def rules(pub, chapters):
    results = read(RESEARCH/"formal/results.json")
    for study in results["studies"]:
        pub.include("Evidence", "rules.html#"+study["id"], study["title"],
                    study["finding"]+" "+" ".join(c["statement"] for c in study["claims"]),
                    "Test the rules · " + study["draft"])
    pub.page("rules","Test the rules","rules",current="report",scripts=("rules",),
             chapter=chapters["formal"], results=results,
             description="Check the exact boundary of two illustrative rules against different interpretations and inspect the claims proved in Lean.")


def histories(pub,chapters,guide):
    data = read(RESEARCH/"authority/records.json")
    labels = {}
    dated = []
    for history in data["histories"]:
        for event in history["events"]:
            labels[event["id"]] = event["label"]
            witnesses = {ref["source"] for ref in event["evidence"]
                         if data["sources"][ref["source"]]["kind"] == "judgment"}
            if witnesses:
                witness, = witnesses
                dated.append({"event":event,"source":data["sources"][witness]})
            content = " ".join([event["actor"], event["scope"], event["claim"],
                                *(data["sources"][e["source"]]["title"]+" "+e["quote"] for e in event["evidence"])])
            pub.include("Case histories","histories.html#"+event["id"],event["label"],content,history["title"])
    dated.sort(key=lambda r:r["event"]["date"])
    pub.include("Case histories", "histories.html#dates", "Which account was available?",
                "Compare the date of a judgment with the date of a later court’s account.", "Two dates")
    pub.page("histories","Case histories","histories",current="report",scripts=("savings","accounts"), dated=dated,
             data=data, labels=labels, chapter=chapters["authority"], guide=guide,
             outline=[(h["id"], h["title"]) for h in data["histories"]] + [("dates","Compare the dates")],
             description=data["intro"])


def versions(pub,chapters,names):
    data = read(RESEARCH/"territories/results.json")
    instruments = set()
    for row in data["rows"]:
        key = row["instrument"]
        instruments.add(key)
        row["title"] = names[key]
        row["instrument_key"] = instrument_id(key)
        row["comment"] = NOTES.get(row["id"])
        row["label"] = locator(row["path"])
        row["label"] = row["label"][0].upper()+row["label"][1:]
        row["issues"] = []
        if "several" in row["routes"].values():
            row["issues"].append("overlap")
        for b in row["branches"]:
            if b["start"] and b["end"] and b["start"] > b["end"]:
                b["inverted"] = True
                row["issues"].append("inverted")
        if any(b["text_digest"]==row["branches"][0]["text_digest"] for b in row["branches"][1:]):
            row["issues"].append("identical")
        if len(row["branches"]) > 2:
            row["issues"].append("multiple")
        if row["id"] in NOTES:
            row["issues"].append("study")
        row["search"] = " ".join([names[key], row["label"], row["path"],
            row["comment"] or "", *(b["title"] for b in row["branches"])])
        pub.include("Territorial versions","versions.html#"+row["id"], names[key]+" · "+row["label"],
                    row["search"], " and ".join(b["label"] for b in row["branches"]))
    data["rows"].sort(key=lambda r:(r["title"], [int(p) if p.isdigit() else p for p in re.split(r"(\d+)",r["path"])]))
    pub.page("versions","Territorial versions","versions",current="atlas",
             chapter=chapters["territories"], data=data, countries=COUNTRIES, examples=EXAMPLES,
             options=[("instrument","Instrument",sorted(((k,names[k]) for k in instruments), key=lambda p:p[1])),
                      ("finding","Finding",[("study","Worked examples"),("overlap","Overlapping labels"),
                      ("inverted","Dates out of order"),("identical","Identical extracted text"),("multiple","Three versions")])],
             description="Inspect the geographic labels of every linked territorial version in the frozen sample.")


def mark_changes(before,after):
    """Align words and punctuation. Always keep both complete source strings."""
    def parts(text):
        return re.findall(r"\w+|[^\w\s]|\s+",text or "")
    a,b = parts(before),parts(after)
    left,right = [],[]
    for op, i,j,m,n in SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        l,r = escape("".join(a[i:j])),escape("".join(b[m:n]))
        if l:
            left.append(l if op=="equal" else Markup("<del>{}</del>").format(l))
        if r:
            right.append(r if op=="equal" else Markup("<ins>{}</ins>").format(r))
    return Markup("").join(left),Markup("").join(right)


def comparison(pub,chapters,changes,items):
    deposit = read(RESEARCH/"changes/versions/deposits/results.json")
    follow = read(RESEARCH/"changes/versions/results.json")["records"]
    if follow.keys() != {r["id"] for r in changes["rows"] if r["status"] == "unresolved"}:
        raise ValueError("Revisit every unpaired reference")
    keys = set()
    for row in changes["rows"]:
        row["follow_up"] = follow.get(row["id"], {}).get("follow_up")
        row["records"] = [*row["dossiers"], *([row["draft"]] if row["draft"] else [])]
        keys.update(row["records"])
        row["note"] = {"ukpga-1988-33-section-133":"appeal","asc-2023-3-section-88":"welsh",
        "ukpga-2000-36-section-40":"masked","uksi-2004-3391-regulation-13":"masked",
        "uksi-2024-716-regulation-5":"changes","ukpga-2020-17-section-2":"convictions"}.get(row["id"])
        segment_text = []
        if row["follow_up"]:
            segment_text.extend((row["follow_up"]["conclusion"], row["follow_up"]["limit"]))
        for segment in row["segments"]:
            segment["first"],segment["second"] = mark_changes(segment["before"],segment["after"])
            segment_text.extend((segment["before"] or "", segment["after"] or ""))
        searchable = " ".join([row["title"], row["provision"], row["reason"], *row["records"], *segment_text])
        pub.include("Comparisons","comparison.html#"+row["id"],row["title"]+" · "+row["provision"],
                    searchable,STATES[row["status"]],locators(row["before_url"],row["title"]))
    ordered = sorted(changes["rows"],key=lambda r:(list(STATES).index(r["status"]), r["title"], r["provision"]))
    settings = [("record","Proposal or draft",[(k,k+" · "+items[k]) for k in sorted(keys)]),
                ("status","Result",list(STATES.items()))]
    pub.page("comparison","Compare two dates","comparison",current="report",data=changes, rows=ordered,
             options=settings, statuses=STATES, chapters=chapters, items=items, deposit=deposit,
             description="Compare the wording of the dated legislative provisions cited by Lexfold’s proposals and drafts, with both sources beside each result.")
