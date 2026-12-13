"""Compare CPR amendment text, parentage and recorded responses. No network calls."""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET


HERE = Path(__file__).resolve().parent
OUTER = HERE.parent / "retrieval/outer"
RAW = HERE.parents[2] / "data/raw/uksi-1998-3132.xml.gz"
BASE = "http://www.legislation.gov.uk"
CPR = BASE + "/uksi/1998/3132"
DATE = "2025-01-01"
EDITION = "8b15a6db38dbde13f71b7b9c8b565037138ee2bd1add18dec8532914a2c09bef"
LOCAL = {
    "replace": "2016/234/made",
    "insert": "2022/783/made",
    "move": "2023/105/made",
    "before": "1998/3132/part/73/2023-04-05",
    "after": "1998/3132/part/73/2023-04-06",
    "adoption": "1999/1008/rule/3/made",
    "petition": "2003/1242/rule/3/made",
    "article": "2003/1242/article/3/made",
    "family": "2011/1045/made",
}
ROUTES = {
    10: "2.1/5/2", 11: "2.1/2", 12: "2.1", 13: "2.1/6/2", 14: "2.1/7/2",
    15: "73.3/8", 16: "73.3", 17: "73.7", 18: "73.7/8",
}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def xml(path, digest, identifier):
    body = gzip.decompress(path.read_bytes())
    require(sha256(body).hexdigest() == digest, f"{path.name} hash")
    root = ET.fromstring(body)
    require(root.findtext(".//{http://purl.org/dc/elements/1.1/}identifier") == identifier,
            f"{path.name} document identifier")
    return root


def receipt(folder, name, path, status):
    record = read(folder / "manifest.json")[f"{name}.xml"]
    identifier = f"{BASE}/uksi/{path}"
    url = identifier.replace("http:", "https:") + "/data.xml"
    require(record["url"] == url and record["http"] == status, f"{name} address or status")
    observed = datetime.fromisoformat(record["observed"])
    require(observed.utcoffset() is not None and observed.date() == date(2026, 12, 13),
            f"{name} observation date")
    if folder == OUTER:
        require(record["chain"] == [{"url": url, "http": status, "observed": record["observed"]}]
                and record["effective"] == url, f"{name} expected one hop")
    if status != 200:
        require(record["failure"] == f"HTTP {status}" and "file" not in record
                and "sha256" not in record, f"{name} non-success")
        return None
    require(record["file"] == f"{name}.xml.gz" and "failure" not in record, f"{name} response")
    return xml(folder / record["file"], record["sha256"], identifier)


def text(node):
    return " ".join("".join(node.itertext()).split())


def only(nodes, label):
    require(len(nodes) == 1, f"{label} has {len(nodes)} matches")
    return nodes[0]


def by_id(root, key):
    return only(root.findall(f".//*[@id='{key}']"), key)


def number(node):
    return text(only(node.findall("./{*}Pnumber"), "number"))


def paragraphs(rule):
    return rule.findall("./{*}P1para/{*}P2")


def legislation(sources):
    old, insert, move = (sources[k] for k in ("replace", "insert", "move"))
    require("6th April 2016" in text(by_id(old, "article-2"))
            and "substitute rules 73.1 to 73.10C as set out in Schedule 1" in text(by_id(old, "article-14"))
            and "14 to 17 and 21 apply to applications for charging orders made on or after the 6th April 2016"
            in text(by_id(old, "article-24")), "2016 transition")
    for parent, labels in [("73.3", "12345"), ("73.7", "1234567")]:
        rule = only([p for p in old.findall(".//{*}BlockAmendment//{*}P1") if number(p) == parent], parent)
        require([number(p) for p in paragraphs(rule)] == list(labels), f"2016 {parent}")
    require("1st October 2022" in text(by_id(insert, "rule-1-1"))
            and all("30" not in text(by_id(insert, f"rule-1-{k}")) for k in (2, 3)),
            "2022 commencement")
    rule = by_id(insert, "rule-30")
    require(text(rule.find("./{*}P1para/{*}Text")) == "In rule 73.3, after paragraph (7) insert—",
            "2022 instruction")
    original = only(rule.findall(".//{*}BlockAmendment/{*}P2"), "2022 insertion")
    words = text(original.find("./{*}P2para"))
    require(number(original) == "8" and words.startswith("Where paragraph (1) or (5) requires service")
            and words.endswith("the permission of the court is not required for service."), "2022 words")
    first, second = (text(by_id(move, f"rule-1-{i}").find("./{*}P2para")) for i in (1, 2))
    require(first == second and "6th April 2023" in first and "rule 24" in text(by_id(move, "rule-1-3"))
            and "rule 33" in text(by_id(move, "rule-1-4")), "2023 commencement")
    require(text(by_id(move, "rule-36")) ==
            "36 The paragraph inserted by S.I. 2022/783 as paragraph (8) of rule 73.3 "
            "is moved to become paragraph (8) of rule 73.7.", "2023 move")
    return words


def check_location(root, parent, day, words, *, partial=False):
    """Select by printed parent and direct child. The repeated id cannot make this choice."""
    rule = by_id(root, f"rule-{parent}")
    require(number(rule) == parent and rule.get("DocumentURI") == f"{CPR}/rule/{parent}/{day}",
            "parent identity")
    nodes = paragraphs(rule)
    first = day == "2023-04-05"
    labels = "123458" if parent == "73.3" else ("1234567" if first else "12345678")
    require([number(p) for p in nodes] == list("8" if partial else labels), f"{parent} labels")
    if labels.endswith("7"):
        return "absent"
    last = nodes[-1]
    check_address(last, "73.3/8", day)
    refs = {e.get("CommentaryRef") or e.get("Ref") for e in last.iter()} - {None}
    annotation = ("Rule 73.3(8) inserted (1.10.2022)" if first else
                  "Rule 73.3(8) moved to become rule 73.7(8) (6.4.2023)")
    require(any(text(by_id(root, key)).startswith(annotation) for key in refs),
            f"{parent} linked amendment")
    body = text(last.find("./{*}P2para"))
    if not first and parent == "73.3":
        require(set(body.replace(" ", "")) == {"."}, "old location should have points only")
        return "points and move note"
    require(body == words, f"{parent} differs from insertion")
    return "2022 wording"


def check_address(node, path, day):
    require(node.get("id") == "rule-" + path.replace("/", "-")
            and node.get("IdURI") == f"{BASE}/id/uksi/1998/3132/rule/{path}"
            and node.get("DocumentURI") == f"{CPR}/rule/{path}/{day}", f"{path} address")


def scope_table(root):
    table = by_id(root, "rule-2.1-2")
    require("except to the extent that they are applied to those proceedings by another enactment"
            in text(table), "scope qualification")
    rows = table.findall(".//{*}tbody/{*}tr")
    require(len(rows) == 7, "scope row count")
    result = []
    for row in rows[4:]:
        cells = row.findall("./{*}td")
        require(len(cells) == 2, "scope columns")
        label = only(cells[0].findall("./{*}P1"), "proceedings")
        check_address(label, "2.1/5/2", DATE)
        result.append([number(label), text(label.find("./{*}P1para")), text(cells[1])])
    require(result == [
        ["5", "Family proceedings", "Courts Act 2003, s.75"],
        ["6", "Adoption proceedings", "... or Adoption and Children Act 2002, s.141 or Courts Act 2003, s.75"],
        ["7", "Election petitions in the High Court", "Representation of the People Act 1983, s.182"],
    ], "scope entries in order")
    return result


def table_sources(sources, rows):
    for row, key, ident, start in [(rows[1], "adoption", "rule-3", "1999-04-26"),
                                   (rows[2], "article", "article-3", "2003-06-02")]:
        wording = text(by_id(sources[key], ident))
        dates = sources[key].findall(".//{*}ComingIntoForce/{*}DateTime")
        require([d.get("Date") for d in dates] == [start], f"{key} commencement metadata")
        require("rule 2.1" in wording and "first column" in wording
                and f"“{row[0]}. {row[1]}”" in wording, f"{key} insertion")
    order = sources["family"]
    change, saving = (text(by_id(order, name)) for name in ("article-18", "article-39"))
    require("entry 5 (Family proceedings)" in change and "entry 6 (Adoption proceedings)" in change
            and "omit “Adoption Act 1976, s.66 or”" in change and change.count("Courts Act 2003, s.75") == 2
            and "Part 36" in saving and "17 to 19" in saving, "2011 amendments and saving")


def service_terms(root):
    """Record only the intervals and triggering words relevant to the two examples."""
    def wording(key):
        return text(by_id(root, "rule-" + key))

    require("on a defendant out of the jurisdiction" in wording("6.38")
            and "not a party to the proceedings" in wording("6.39-2"), "party distinction")
    require("creditors as are identified in the application notice or as the court directs"
            in wording("73.7-7-d"), "additional creditors")
    for key in ("73.7-1", "73.7-5"):
        require("rule 73.4(6)" in wording(key) and "served by the judgment creditor" in wording(key),
                "creditor service and transfer")
    require("the court must serve notice of the hearing" in wording("73.4-7"), "hearing notice")
    require("clear days" in wording("2.8-2") and "day on which that event occurs" in wording("2.8-3")
            and "5 days or less" in wording("2.8-4"), "calendar basis")
    terms = {}
    for key, trigger in (
        ("73.7-1", r"within (\d+) days of the date of the interim charging order"),
        ("73.7-2", r"within (\d+) days of the date of the interim charging order"),
        ("73.10-2", r"not later than (\d+) days after service on that person"),
        ("73.7-5", r"not less than (\d+) days before the hearing"),
        ("73.7-6-a", r"not less than (\d+) days before the hearing"),
        ("73.10A-2", r"not less than (\d+) days before the hearing"),
    ):
        terms[key] = int(only(re.findall(trigger, wording(key)), f"{key} timing"))
    return terms


def example_dates(terms):
    """Arithmetic on the stipulated dates only. There are no holidays in the short interval."""
    order, served, hearing = date(2024, 11, 6), date(2024, 11, 18), date(2024, 12, 18)
    clear = [hearing - timedelta(days=i) for i in range(1, (hearing - order).days)]
    weekdays = [day for day in clear if day.weekday() < 5]
    return {key: value.isoformat() for key, value in {
        "order": order, "service_by": order + timedelta(days=terms["73.7-1"]),
        "file_by": order + timedelta(days=terms["73.7-2"]), "bank_served": served,
        "bank_objection_by": served + timedelta(days=terms["73.10-2"]), "alternative_hearing": hearing,
        "alternative_service_by": clear[terms["73.7-5"]],
        "alternative_objection_by": clear[terms["73.10A-2"]],
        "alternative_filing_example": weekdays[terms["73.7-6-a"]],
    }.items()}


def compare():
    corpus = xml(RAW, EDITION, CPR + "/" + DATE)
    sources = {key: receipt(HERE / "evidence", key, path, 303 if key == "petition" else 200)
               for key, path in LOCAL.items()}
    responses = {i: receipt(OUTER, i, f"1998/3132/rule/{path}/{DATE}", 404 if i in (13, 14, 18) else 200)
                 for i, path in ROUTES.items()}
    words = legislation(sources)
    chronology = {}
    for day, root in [("2023-04-05", sources["before"]), ("2023-04-06", sources["after"]), (DATE, corpus)]:
        chronology[day] = {key: check_location(root, key, day, words) for key in ("73.3", "73.7")}
        count = len(root.findall(".//*[@id='rule-73.3-8']"))
        require(count == (1 if day == "2023-04-05" else 2), "shared occurrences")
    for i, parent in [(15, "73.3"), (16, "73.3"), (17, "73.7")]:
        check_location(responses[i], parent, DATE, words, partial=i == 15)
        if i != 15:
            require(text(by_id(responses[i], f"rule-{parent}")) == text(by_id(corpus, f"rule-{parent}")),
                    "parent wording")
    rows = scope_table(corpus)
    table_sources(sources, rows)
    require(rows == scope_table(responses[11]) == scope_table(responses[12]), "wider table requests")
    item = by_id(responses[10], "rule-2.1-5-2")
    check_address(item, "2.1/5/2", DATE)
    require([number(item), text(item.find("./{*}P1para"))] == rows[0][:2]
            and len(responses[10].findall(".//{*}tbody/{*}tr/{*}td")) == 1, "narrow table result")
    terms = service_terms(corpus)
    return {
        "edition": DATE,
        "locations": chronology,
        "moved_text_sha256": sha256(words.encode()).hexdigest(),
        "table_last_three_rows": rows,
        "narrow_results": {"73.3/8": chronology[DATE]["73.3"], "73.7/8": 404,
                           "2.1/5/2": rows[0][:2], "2.1/6/2": 404, "2.1/7/2": 404},
        "intervals_in_days": terms,
        "example_dates": example_dates(terms),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true", help="print the fresh comparison")
    args = parser.parse_args()
    result = compare()
    if args.show:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        require(result == read(HERE / "results.json"), "recorded findings differ")
        print("CPR service and scope checks passed")
