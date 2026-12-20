"""Provisional historical readings. A text search result is not an inspected PDF."""

from pathlib import Path
import json
import re

if __package__:
    from .screen import check, digest
else:
    from screen import check, digest

HERE = Path(__file__).resolve().parent
# Start and end at the numbered passages. Stop before a following heading,
# page footer or signature. Keep interior headings, page numbers and OCR slips.
BOUNDARIES = {
    "queenswood": [(12, 19, "fails on this point.")],
    "devonshire": [(24, 24, "on the relevant date."), (27, 31, "in this case the Applicant,")],
    "devonshire-later": [(1, 1, '2002 ("the Act").'), (6, 6, "5thSeptember 2011)."),
                          (20, 21, "claim notice.")],
    "fairfield": [(1, 6, "the entry is being made."), (37, 40, "manage the Properties.")],
    "wentworth": [(21, 31, "claim was given.")],
}
URLS = {
    "queenswood": "ew/cases/EWLVT/2012/LON_00AR_LOA_2011_0004.pdf",
    "devonshire": "ew/cases/EWLVT/2012/CHI_21UD_LRM_2011_0016.pdf",
    "devonshire-later": "ew/cases/EWLVT/2012/CHI_21UD_LRM_2012_0015.pdf",
    "fairfield": "uk/cases/UKFTT/PC/2017/RP_MAN_00EM_LRM_2017_0005.pdf",
    "wentworth": "uk/cases/UKFTT/PC/2017/RP_CHI_43UM_LRM_2017_0004.pdf",
}
SECOND = "ew/cases/EWLVT/2017/CHI_43UM_LRM_2017_0004.pdf"
ORIGIN = "https://www.bailii.org/"


def indexed_passage(body, target, start, end, last):
    item, = [s.partition("\n")[2] for s in body.split("\nURL: ")[1:] if s.partition("\n")[0] == target]
    item = "\n" + item.partition("\n---")[0]
    begin = item.index(f"\n{start}. ")
    finish = item.index(last, item.index(f"\n{end}. ", begin)) + len(last)
    passage = item[begin:finish]
    numbers = re.findall(r"^(\d[\do]?)\. ", passage, re.M)
    wentworth = target.endswith((URLS["wentworth"], SECOND))
    expected = ["3o" if wentworth and i == 30 else str(i) for i in range(start, end + 1)]
    check(numbers == expected and "..." not in passage, "Incomplete indexed passage")
    return " ".join(passage.split())


def compare(key, refs, directory):
    results = []
    for a, b, tail in BOUNDARIES[key]:
        passages = []
        for ref in refs:
            raw = (directory / ref["copy"]).read_bytes()
            check(len(raw) == ref["bytes"] and digest(raw) == ref["sha256"], "Changed search extracts")
            passages.append(indexed_passage(raw.decode(), ref["index_url"], a, b, tail))
        check(len(passages) == 2 and passages[0] == passages[1], "Different indexed reasons " + key)
        results.append(dict(first=a, last=b, sha256=digest(passages[0].encode())))
    return results


def indexed(copies=None):
    data = json.loads((HERE / "extracts.json").read_bytes())
    cases = data["cases"]
    check(cases.keys() == BOUNDARIES.keys() and data["checked"] == "2026-12-20", "Extract coverage")
    for key, record in cases.items():
        refs = record["extracts"]
        expected = [URLS[key], SECOND if key == "wentworth" else URLS[key]]
        targets = [ORIGIN + x for x in expected]
        if key == "devonshire":
            targets[0] = targets[0].replace("www.bailii.org", "knyvet.bailii.org")
        check(len(refs) == 2 and [x["index_url"].replace("http:", "https:") for x in refs] == targets
              and record["finding"] and record["limit"], "Index targets " + key)
        check(all(re.fullmatch("index-[A-Za-z0-9-]+", x["copy"]) and x["bytes"] > 0
                  and re.fullmatch("[a-f0-9]{64}", x["sha256"]) for x in refs), "Search receipts")
        check([(p["first"], p["last"]) for p in record["paired"]] ==
              [(a, b) for a, b, _ in BOUNDARIES[key]] and
              all(re.fullmatch("[a-f0-9]{64}", p["sha256"]) for p in record["paired"]), "Indexed paragraphs")
        attempts = record["requests"]
        check([r["url"] for r in attempts] == [ORIGIN + x for x in dict.fromkeys(expected)], "Direct requests")
        for ref in attempts:
            check(ref["http"] == 403 and ref["type"] == "text/html" and re.fullmatch("[a-z0-9-]+", ref["copy"]),
                  "No direct PDF " + key)
            if copies:
                raw = (copies / "primary" / ref["copy"]).read_bytes()
                check(len(raw) == ref["bytes"] and digest(raw) == ref["sha256"], "Changed failure response")
        if copies:
            check(compare(key, refs, copies / "primary") == record["paired"], "Recheck indexed comparison")
    return data
