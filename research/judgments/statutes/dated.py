"""Compare provisions on three days, then check the separate amending texts."""
from __future__ import annotations

from hashlib import sha256
import json

from collect_texts import HERE, DATES, load, targets
from compare import (
    DC, HOST, UKM, LEG, read_evidence, inspect, stream, citation, differences, normalise, words,
)
from projection import require

FAILURE = "uksi/2004/339/made"
# Each row names an address in our local evidence, not a claim of commencement.
AMENDMENTS = {
    "ukpga/1971/77/section/3": [
        ("ukpga/2025/31/section/46/enacted", "section-46-2", "Conditions on limited leave"),
        ("uksi/2025/1318/regulation/2/made", "regulation-2-f", "Commencement of section 46"),
    ],
    "ukpga/1981/61/section/40A": [
        ("ukpga/2025/25/enacted", "section-1", "Appeals against deprivation decisions"),
    ],
    "ukpga/1990/8/section/70": [
        ("asc/2024/3/schedule/3/paragraph/4/enacted", "schedule-3-paragraph-4-9", "Removal of the reference to section 62D(5)"),
        ("ukpga/2023/55/schedule/17/paragraph/2/enacted", "schedule-17-paragraph-2-6", "Development corporations"),
        ("ukpga/2023/55/schedule/8/paragraph/5/enacted", "schedule-8-paragraph-5", "Joint committees"),
    ],
    "uksi/1998/3132/rule/44.2": [
        ("uksi/2025/106/rule/9/made", "rule-9", "Costs in specified SLAPP claims"),
    ],
    "ukpga/2012/5/section/10": [
        ("ukpga/2026/13/enacted", "section-1", "Removal of the two-child limit"),
    ],
}
STEPS = {
    "ukpga/1981/61/section/40A": ("2025-10-26", "2025-10-27"),
    "ukpga/2012/5/section/10": ("2026-04-05", "2026-04-06"),
}


def evidence(directory):
    receipts = json.loads((directory/"manifest.json").read_text())
    require(set(receipts) == set(targets()), "Archive does not cover the declared frame")
    require({p.name for p in directory.glob("*.xml.gz")} ==
            {r.get("file") for r in receipts.values() if "file" in r}, "Unaccounted files")
    missing = receipts[FAILURE]
    require(missing["url"] == HOST+FAILURE+"/data.xml" and
            missing.get("failure") == "HTTP 404" and missing["http"] == 404 and
            not ({"file", "sha256"} & missing.keys()), "Review incomplete identifier")
    docs = {}
    for key, receipt in receipts.items():
        if key == FAILURE:
            continue
        root = read_evidence(directory, key, receipt)
        source = "/".join(key.split("/")[:3])
        require(root.tag == LEG+"Legislation", key)
        meta = root.find(UKM+"Metadata")
        require(root.get("IdURI","").replace("http://", "https://") == HOST+"id/"+source and
                meta.findtext(DC+"identifier","").replace("http://","https://") == HOST+key,
                "Check the returned locator "+key)
        require(meta.find(".//"+UKM+"Number").get("Value") == source.split("/")[-1], "Number mismatch")
        docs[key] = root
    return docs


def quote(docs, target, anchor):
    matches = [n for n in docs[target].iter() if n.get("id") == anchor]
    require(len(matches) == 1, "Missing or repeated amendment marker "+anchor)
    return " ".join(normalise(words(n, False)) for n in matches[0].iter(LEG+"Text"))


def check_controls(docs):
    case = "ukpga/2025/25/enacted"
    require(docs[case].find(".//"+UKM+"EnactmentDate").get("Date") == "2025-10-27", "Royal Assent")
    require("before the day on which this Act is passed" in quote(docs, case, "section-1-2") and
            "on the day on which it is passed" in quote(docs, case, "section-2-3"), "Transitional scope")
    credit = "ukpga/2026/13/enacted"
    require("assessment periods commencing on or after 6 April 2026" in quote(docs,credit,"section-1-4")
            and "come into force on 6 April 2026" in quote(docs,credit,"section-3-4"), "Assessment periods")
    eir = "uksi/2004/3391/made"
    require(docs[eir].findtext(".//"+DC+"title") == "The Environmental Information Regulations 2004"
            and "public interest" in quote(docs,eir,"regulation-12"), "EIR identification")
    for path, amendments in AMENDMENTS.items():
        for source, anchor, _ in amendments:
            require(quote(docs,source,anchor), "Missing instruction for "+path)
    for path, section, readings in (
        ("ukpga/1990/8/section/70", ("62D(5)", "15J", "development corporation established"),
         (("62D(5)",),("15J", "development corporation established"))),
        ("uksi/1998/3132/rule/44.2", ("SLAPP",), ((), ("SLAPP",))),
        ("ukpga/1981/61/section/40A", ("continues to have effect during the appeal period",),
         ((), ("continues to have effect during the appeal period",))),
        ("ukpga/2012/5/section/10", ("a maximum of two",), (("a maximum of two",), ())),
    ):
        for day, wanted in zip(DATES,readings,strict=True):
            text = " ".join(b.text for b in wording(docs,path,day))
            require(tuple(s for s in section if s in text) == wanted, "Check phrases for "+path)
    for path, dates in STEPS.items():
        for day, endpoint in zip(dates,DATES,strict=True):
            require(stream(wording(docs,path,day)) == stream(wording(docs,path,endpoint)),
                    "Additional change around commencement")


def wording(docs, path, date):
    return inspect(docs[path+"/"+date], path, date)["main"]


def timeline(docs, row):
    path = row["path"]
    dates = (DATES[0], row["date"], DATES[1])
    blocks = [wording(docs, path, day) for day in dates]
    texts = []
    for day, entries in zip(dates,blocks,strict=True):
        payload = json.dumps(stream(entries),ensure_ascii=False,separators=(",",":")).encode()
        texts.append(dict(day=day, url=HOST+path+"/"+day, digest=sha256(payload).hexdigest()))
    edits = []
    for i in (0,1):
        changes = differences(blocks[i],blocks[i+1])
        require(bool(changes) == (texts[i]["digest"] != texts[i+1]["digest"]),
                "Check renumbering or ordering")
        edits.append(changes)
    require((path in AMENDMENTS) == any(edits), "Unexplained change at "+path)
    sources = [dict(url=HOST+key+"#"+anchor, title=label) for key,anchor,label in AMENDMENTS.get(path,[])]
    return dict(**row, provision=citation(path), texts=texts, edits=edits, instructions=sources)


def compare_all():
    docs = evidence(HERE/"evidence")
    check_controls(docs)
    return [timeline(docs,r) for r in load()]
