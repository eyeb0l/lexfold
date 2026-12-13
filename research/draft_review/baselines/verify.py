"""Rebuild and check the seven historical comparisons without contacting the publisher."""
from __future__ import annotations

import argparse
from copy import deepcopy
import gzip
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location("baseline_extract", HERE / "extract.py")
x = module_from_spec(spec)
spec.loader.exec_module(x)
spec = spec_from_file_location("baseline_appointment", HERE / "appointment.py")
appointment = module_from_spec(spec)
spec.loader.exec_module(appointment)
require, one = x.require, x.one
FILES = {
    "TX-D1": ("work", [6, 2, 4, 12]),
    "CJ-D1": ("work", [10, 4, 4, 7, 6, 2]),
    "DR-INF-01": ("information", [11, 4, 2]),
    "DR-CON-01": ("information", [16, 4, 8]),
    "HOU-D1": ("housing", [4, 23, 2, 11]),
    "PLN-D1": ("housing", [23, 6, 2]),
    "DR-SENT-01": ("institutions", [6, 7, 8]),
}
RESULTS = HERE / "results.json"


def read(path):
    return json.loads(path.read_bytes())


def build():
    cases = read(HERE / "choices.json")
    review = read(HERE.parent / "results.json")
    require(review["baseline"] == x.BASE and set(cases) == set(FILES) == set(review["drafts"]), "Check coverage")
    require(x.digest((HERE.parent / "review.json").read_bytes()) == review["review_sha256"], "Check second reading")
    output = {}
    for key, (folder, lengths) in FILES.items():
        originals = read(x.RESEARCH / folder / "data.json")["drafts"]
        draft = one((d for d in originals if d["id"] == key), key)
        pin = x.digest(draft["text"].encode())
        require(pin == review["drafts"][key]["original_sha256"], "Wrong draft " + key)
        record = cases[key]
        extracts = [x.extract(e) for e in record["extracts"]]
        require([len(e["rows"]) for e in extracts] == lengths, "Check selected passages for " + key)
        require(all(e["note"] and e["pin"] and e["role"] in {"base", "amendment", "context"}
                    for e in extracts) and extracts[0]["role"] == "base", "Check scope " + key)
        require(all(s["label"] and s["url"].startswith((x.HOST, "https://www.justice.gov.uk/"))
                    for s in record["later_sources"]), "Check later sources " + key)
        output[key] = {**record, "extracts": extracts, "draft_sha256": pin}
    return output


def content(node):
    return x.fold("".join(node.itertext()))


def rows(result, key, position):
    return result[key]["extracts"][position]["rows"]


def tax(result):
    original, fraction, money, context = (rows(result, "TX-D1", i) for i in range(4))
    require([p["number"] for p in original] == ["1(1)", "(2)", "(3)", "2", "3", "4"], "1996 coverage")
    require("1996–97" in original[1]["text"] and "1997–98" in original[2]["text"], "Original years")
    require("7th November 1997" in fraction[0]["text"] and "regulation 4" in fraction[1]["text"]
            and "“four” there shall be substituted the word “five”" in fraction[1]["text"], "Fraction change")
    require("2009-10 and subsequent years" in money[1]["text"] and "regulation 3" in money[3]["text"]
            and "for “£500” substitute “£1,000”" in money[3]["text"], "Cash change")
    require(original[4]["text"].count("£500") == original[5]["text"].count("four") == 1
            and "paragraph (c)" in original[4]["text"] and "paragraph (d)" in original[5]["text"],
            "Check the references in the 1996 prescriptions")
    require("excess" in context[3]["text"] and "proportion" in context[4]["text"]
            and context[8]["number"] == "" and context[8]["text"].startswith("exceeds the aggregate")
            and context[8]["text"].endswith("previous years."), "Missing tax adjustment")


def service(result):
    rule, instruction = rows(result, "CJ-D1", 0), rows(result, "CJ-D1", 1)
    require("6th April 2011" in instruction[1]["text"] and instruction[2]["text"] == "In Part 6—"
            and instruction[3]["number"] == "(p)" and instruction[3]["text"] ==
            "in rule 6.26, after “claim form, served” insert “within the United Kingdom”;", "Check rule 4(p)")
    before, after = (x.rows_for(x.source("uksi/1998/3132/rule/6.26/" + d), ["rule-6.26"], d)
                     for d in ("2011-04-05", "2011-04-06"))
    phrase = "claim form, served"
    lead = before[1]["text"]
    require(lead.count(phrase) == 1, "Check preceding opening")
    directed = lead.replace(phrase, phrase + " within the United Kingdom")
    displayed = lead.replace(phrase, "claim form within the United Kingdom, served")
    require(directed != displayed == rule[1]["text"] == after[1]["text"], "Check territorial placement")
    require(after == rule, "Check 2011 wording and table")
    require(before[2:] == rule[2:] and "on the day shown" in displayed
            and "transmitted" in rule[6]["text"] and rule[8]["label"] == "Personal service"
            and rule[9]["text"].startswith("(Paragraphs 10.1 to 10.7"), "Check service table or its boundaries")
    # The clocks study retains just the relevant fragment of the Ministry page.
    evidence = x.RESEARCH / "models/clocks/evidence"
    receipt = read(evidence / "publications.json")["part6.html"]
    saved = gzip.decompress((evidence / "part6.html.gz").read_bytes())
    require(receipt["url"] == "https://www.justice.gov.uk/courts/procedure-rules/civil/rules/part06"
            and x.digest(saved) == receipt["fragment_sha256"] ==
            "4432f84987278328a5692d13ea25b80bac480ae4e0e227daddc32a90eb54f01a", "Wrong Ministry fragment")
    html = x.ET.fromstring("<section>" + saved.decode().replace("<br>", " ") + "</section>")
    require(content(html.find("p")).replace(" –", "—") == "6.26 " + directed, "Different Ministry lead")
    observed = [[content(c) for c in r] for r in html.findall(".//tr")]
    expected = [[x.fold(e["number"] + " " + e["label"]), x.fold(e["text"])] for e in rule[2:9]]
    require(observed == expected, "Check all Ministry table cells")


def housing_change(root):
    """Only these four paired substitutions have been reviewed. Reject any other retained repeal."""
    root = deepcopy(root)
    section = x.locate(root, "section-213")
    pairs = []
    for text in section.iter(x.L+"Text"):
        if text.find(x.L+"Repeal") is None:
            continue
        require([n.tag for n in text[:2]] == [x.L+"Repeal", x.L+"Addition"], "Review replacement sequence")
        old, new = text[:2]
        require(old.get("RetainText") == "true" and old.get("SubstitutionRef") == new.get("ChangeId")
                and old.get("SubstitutionRef") and old.text == "a shorthold" and new.text == "an assured"
                and not len(old) and not len(new) and not (old.tail or "").strip(), "Check paired substitution")
        pairs.append(old.get("SubstitutionRef"))
        text.remove(old)
    require(len(pairs) == len(set(pairs)) == 4, "Four distinct substitutions required")
    return root


def housing(result):
    full = x.source("ukpga/2025/26/enacted")
    chapter = x.locate(full, "part-1-chapter-1")
    provision = x.locate(chapter, "section-26-3")
    require("in each place it occurs, for “a shorthold” substitute “an assured”" in content(provision),
            "Check section 26(3)")
    require("Tenant Fees Act 2019" in content(x.locate(chapter, "section-27")), "Check section 27")
    for n in (11, 12):
        text = content(x.locate(full, f"schedule-6-paragraph-{n}"))
        require(f"section {n+15} do not apply in relation to an existing tenancy" in text
                and "an assured tenancy other than an assured shorthold tenancy" in text, "Check saving")
    instrument = x.locate(x.source("uksi/2026/421/regulation/2/made"), "regulation-2")
    require("1st May 2026" in content(instrument) and "not social housing assured tenancies" in content(instrument)
            and "Chapter 1 of Part 1" in content(x.locate(instrument, "regulation-2-a")), "Check commencement")
    for n in (6, 7):
        key = f"ukpga/2019/4/schedule/2/paragraph/{n}/"
        for day in (x.BASE, x.LATER):
            sep = x.rows_for(x.source(key + day), [f"schedule-2-paragraph-{n}"], day)
            joint = rows(result, "HOU-D1", 0)
            require(sep == (joint[:3] if n == 6 else joint[3:]), "Different deposit paragraph")


def comparison(result):
    paired = 0
    for case in result.values():
        for entry in case["extracts"]:
            key = entry["xml_url"].removeprefix(x.HOST).removesuffix("/data.xml")
            if key.endswith("/made") or entry["anchors"][0] in {"rule-6.22", "rule-6.5-3", "section-416-1"}:
                continue
            later = x.source(key.removesuffix(x.BASE) + x.LATER)
            expected = entry["rows"]
            if entry["anchors"] == ["section-213"]:
                later = housing_change(later)
                expected = [{**r, "text": r["text"].replace("a shorthold", "an assured")} for r in expected]
            require(x.rows_for(later, entry["anchors"], x.LATER) == expected, "Review the December pair " + key)
            paired += 1
    require(paired == 17, "Unexpected number of dated pairs")
    for d, term in [(x.BASE, "Commissioner"), (x.LATER, "Commission")]:
        provision = x.locate(x.source("uksi/2004/3391/regulation/18/" + d), "regulation-18-10")
        section = x.locate(x.source("uksi/2004/3391/regulation/2/" + d), "regulation-2-1")
        names = [content(n) for n in section.iter(x.L+"ListItem") if content(n).startswith("“the Commi")]
        require(names == [f"“the {term}” means the Information {term};"] and
                f"between {term} and ombudsmen" in content(provision) and
                f"furnished to, the {term} under" in content(provision), "Check regulator")
    study = read(x.RESEARCH / "changes/results.json")
    require(study["baseline"] == x.BASE and study["comparison"] == x.LATER, "Wrong comparison dates")
    changed = [r["id"] for r in study["rows"] if r["draft"] == "PLN-D1" and r["status"] == "changed"]
    require(changed == ["asc-2023-3-section-88"], "Check Welsh comparator")


def verify(result):
    tax(result)
    appointment.check(x)
    service(result)
    housing(result)
    comparison(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="Replace results.json after reviewing changes")
    args = parser.parse_args()
    report = build()
    verify(report)
    if args.record:
        RESULTS.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    require(read(RESULTS) == report, "Published comparisons differ")
    entries = [e for c in report.values() for e in c["extracts"]]
    print(f"{len(report)} drafts, {len(entries)} extracts, {sum(len(e['rows']) for e in entries)} rows")


if __name__ == "__main__":
    main()
