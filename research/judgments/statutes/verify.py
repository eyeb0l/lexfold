"""Rebuild the links between the 130 judgments and the 61 texts without a network."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json
import re

from dated import HOST, compare_all
from collect_texts import DATES, load as selections
from locate import HERE, ROOT, require, search, CPR
from projection import (
    TITLES, LOOKUP, annotations, read, signature, paragraphs, unpack, shrink,
)

LOCKS = {
    "matches.json": "8efeb0ebfb1ed5fa300b92380dd1d05f2f0c0302d7cb46d5af5c0109f045f0f4",
    "annotations.tsv": "3dfd1f0123ae0ff03244739da99bf0897ef59ebbb1aef177f5086f1fdda4c10d",
    "projection.json.xz": "139877469308bd4c1539ebbb2d913b9501d6339e73901891d422eb44396aaf37",
    "protocol.md": "6d467e949573ace6b459d3df82bc7c8d870ea4d1164401130b446fda028c85b0",
    "evidence/manifest.json": "c0efd62f32b281b85f5d076f885ccf9138afade3db81bfde54f8c174b2556234",
    "follow.tsv": "99a70186b4eb03aa7a9fb5618c18e30ae2c6686d6099fd43fadd6ad230754831",
}
PROCEDURE = "uksi/1998/3132"
TIME = "uksi/1998/1833"
VARIANT = ("2024-29", TIME)
ROLES = {
    "direct":"Direct application", "route":"Part of the reasoning", "comparison":"Comparison",
    "mention":"Background", "conditional":"Conditional answer", "borderline":"Borderline",
}
DIGEST = re.compile(r"[a-f0-9]{64}")


def check_document(record, version, lines, year):
    require(record["digest"] == version["sha256"], "Version identity changed")
    require(len(lines) == version.get("blocks", version.get("pages")), "Block or page count changed")
    require(all(shrink(s) == s for s in lines), "Unexpected vocabulary")
    for field, pattern, targets in (("titles", TITLES, LOOKUP), ("procedure", CPR, None)):
        if field == "procedure" and year != 2025:
            require(field not in record, "CPR outside primary period")
            continue
        expected = signature(search(lines, pattern, targets))
        items = record[field]
        require(signature(items) == expected, "Search cannot be replayed")
        pos = -1
        for m in items:
            require(pos < m["start"] < version["characters"] and DIGEST.fullmatch(m["sha256"]),
                    "Inconsistent match position or digest")
            pos = m["start"]


def audit_documents(judgments, index, findings):
    pages = {r["receipt"]["url"]:r for r in json.loads((HERE.parent/"readings.json").read_text())["pages"]}
    papers = json.loads((HERE.parent/"papers.json").read_text())["documents"]
    require(set(findings) == set(judgments) and len(findings)==130, "Judgment frame changed")
    require(set(index["texts"]) == {v["digest"] for d in findings.values()
                                     for v in [*d["html"],d["pdf"]]}, "Incomplete replay")
    differences = []
    for case, item in findings.items():
        judgment = judgments[case]
        lines = index["texts"]
        for link, version in zip(judgment["html"], item["html"], strict=True):
            page = pages[link]
            require(page["citation"]==judgment["citation"] and page["handed"]==judgment["handed"]
                    and page["handed"][:4]==str(judgment["year"]), "Metadata mismatch")
            check_document(version,page,lines[version["digest"]],judgment["year"])
        pdf = item["pdf"]
        paper = papers[judgment["citation"]]
        require(judgment["pdf"]==paper["document"]["url"]
                and judgment["citation"] in paper["reading"]["citations"], "Different PDF")
        check_document(pdf,paper["reading"],lines[pdf["digest"]],judgment["year"])
        for field in ("titles", "procedure"):
            vectors = [[m["target"] for m in v.get(field,[])] for v in [*item["html"],pdf]]
            require(all(v==vectors[0] for v in vectors[:-1]), "Reconsider HTML variants")
            if vectors[0]!=vectors[-1]:
                require(case==VARIANT[0] and field=="titles" and len(vectors[-1])>4 and vectors[-1][4]==TIME and
                        vectors[0]==vectors[-1][:4]+vectors[-1][5:], "Unexamined format difference")
                differences.append((case,TIME))
    require(differences == [VARIANT], "Revisit reported working time example")
    numbers = paragraphs()
    require(set(index["pins"])==set(numbers), "Coverage of paragraph starts")
    for case, required in numbers.items():
        records = index["pins"][case]
        require(set(records) == {str(n) for n in required}, "Unmatched pinpoints")
        cols = findings[case]
        last, page = 0, 1
        for n in sorted(required):
            row = records[str(n)]
            require(DIGEST.fullmatch(row["prefix"]) and
                    last < row["block"] <= len(index["texts"][cols["html"][0]["digest"]]) and
                    page <= row["page"] <= len(index["texts"][cols["pdf"]["digest"]]),
                    "Invalid paragraph alignment")
            last, page = row["block"], row["page"]


def groups(findings, kind, field):
    result = defaultdict(list)
    for key, docs in findings.items():
        doc = docs[kind][0] if kind=="html" else docs[kind]
        for m in doc.get(field,[]):
            instrument = PROCEDURE if field=="procedure" else m["target"]
            result[key,instrument].append(m)
    return result


def describe(hits):
    return dict(judgments=len({k for k,_ in hits}), instruments=len({v for _,v in hits}),
                pairs=len(hits), mentions=sum(map(len,hits.values())),
                cross_block=sum(m["first"]!=m["last"] for items in hits.values() for m in items))


def editorial(rows, expected):
    notes = {}
    for row in rows:
        key = (row["case"],row["instrument"])
        require(key not in notes and row["role"] in ROLES and len(row["note"])>40, "Ambiguous reading")
        unpack(row["paragraphs"])
        notes[key] = row
    require(set(notes) == expected, "All 2025 pairs need a reading, including the CPR control")
    return notes


def dated(steps, notes, short_names):
    chosen = selections()
    expected = {(r["case"],r["path"]):r for r in chosen}
    require(len(steps)==len(chosen)==len(expected) and
            {(r["case"],r["path"]) for r in steps} == set(expected), "Dated selection changed")
    records = defaultdict(list)
    for row in steps:
        key = (row["case"], "/".join(row["path"].split("/")[:3]))
        require(key in notes, "No matching judgment and instrument")
        selected = expected[row["case"],row["path"]]
        require(all(row[k]==selected[k] for k in ("role","pin","date")), "Dated reading changed")
        # The purpose of following a provision need not be its editorial role.
        if row["role"]=="short-name":
            require(key in short_names and key[1]==PROCEDURE, "Short-name selection mismatch")
        else:
            role = {"neighbour":"direct", "comparator":"comparison", "structure":"route"}.get(
                row["role"], row["role"])
            require(key not in short_names and notes[key]["role"]==role, "Reading role mismatch")
        days = (DATES[0], row["date"], DATES[1])
        require([(t["day"],t["url"]) for t in row["texts"]] ==
                [(day,HOST+row["path"]+"/"+day) for day in days], "Mismatched edition")
        records[key].append(row)
    direct = {k for k,v in notes.items() if v["role"]=="direct"}
    included = [k for k,v in records.items() for row in v if row["role"]=="direct"]
    require(set(included) == direct and len(included)==len(direct), "Follow one provision per direct role")
    return records


def compile_tables():
    for key,expected in LOCKS.items():
        require(sha256((HERE/key).read_bytes()).hexdigest()==expected, "Check evidence "+key)
    results = json.loads((HERE.parent/"results.json").read_text())
    judgments = {r["key"]:r for r in results["records"]}
    names = {r["id"]:r["title"] for r in json.loads((ROOT/"data/analysis.json").read_text())["summary"]}
    findings = json.loads((HERE/"matches.json").read_text())
    index = read()
    audit_documents(judgments,index,findings)
    html = groups(findings,"html","titles")
    pdf = groups(findings,"pdf","titles")
    aliases = groups(findings,"html","procedure")
    pdf_aliases = groups(findings,"pdf","procedure")
    per_page = {k: items for k,v in pdf.items() if (items:=[m for m in v if m["first"]==m["last"]])}
    require(set(per_page)-set(html)=={VARIANT} and set(html)-set(per_page)=={("2025-11", "nia/2011/25")},
            "Check the page break comparison")
    primary = {k for k in html if k[0].startswith("2025-")}
    notes = editorial(annotations(), primary|aliases.keys())
    dates = dated(compare_all(),notes,aliases.keys()-primary)
    pairs = set(html)|set(pdf)|set(aliases)
    rows = []
    for pair in sorted(pairs, key=lambda p:(list(judgments).index(p[0]),names[p[1]])):
        key, law = pair
        j = judgments[key]
        note = notes.get(pair,{})
        role = note.get("role","unread")
        method = "title" if pair in html else "short" if pair in aliases else "pdf"
        passages = []
        if note:
            for segment in note["paragraphs"].split(", "):
                pin = index["pins"][key][str(unpack(segment)[0])]
                passages.append(dict(paragraphs=segment,page=pin["page"]))
        hit_pages = sorted({m["first"] for m in (pdf.get(pair,[]) or pdf_aliases.get(pair,[]))})
        rows.append(dict(
            id="uksc-"+key+"-"+law.replace("/","-"), case=key, instrument=law, title=names[law],
            citation=j["citation"],date=j["handed"],name=j["short"],html=j["html"][0],pdf=j["pdf"],
            title_count=len(html.get(pair,[])), pdf_count=len(pdf.get(pair,[])),
            short_count=len(aliases.get(pair,[])), pages=hit_pages, method=method, role=role,
            reading=note.get("note"),pinpoints=passages,provisions=dates.get(pair,[]),
        ))
    stats = {
        "html":describe(html), "pdf":describe(pdf), "per_page":describe(per_page),
        "common":len(set(per_page)&set(html)), "abbreviations":describe(aliases),
        "by_year":{str(year):describe({p:v for p,v in html.items() if p[0].startswith(str(year))})
                   for year in (2024,2025,2026)},
        "roles":dict(Counter(notes[p]["role"] for p in sorted(primary))),
        "additional":dict(Counter(notes[p]["role"] for p in sorted(aliases.keys()-primary))),
        "coverage":len(index["texts"]), "pins":sum(map(len,index["pins"].values())),
    }
    return {"summary":stats,"labels":ROLES,"records":rows}


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    data=compile_tables()
    filename=HERE/"results.json"
    text=json.dumps(data,indent=2,ensure_ascii=False)+"\n"
    if args.write:
        filename.write_text(text)
    else:
        require(text==filename.read_text(),"Published results differ")
    print(len(data["records"]), "pairs including controls", data["summary"])


if __name__=="__main__":
    main()
