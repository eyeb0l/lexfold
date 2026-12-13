"""Reconcile the passages, two proceedings and dates in the recipient note."""

import argparse
import gzip
import json
import re
from xml.etree import ElementTree as ET

from calculations import CLOCKS, RESEARCH, run
from readings import HERE, MOJ, PAGES, digest, plain, read, require

CAPTURES = CLOCKS / "evidence"
XML = "{http://www.legislation.gov.uk/namespaces/legislation}"
PAIRS = ("6.2", "6.14", "6.15", "6.26", "6.27", "7.5")
CPR = "http://www.legislation.gov.uk/uksi/1998/3132/"
COVERAGE = {
    "gregson": [1, 2, 4, 9, 10, 11, 13, 26, 31, 33],
    "dalescope": [3, 17, 18, 19, 24],
    "bank": [*range(1, 8), 10, 58, *range(72, 79), 90, 91, *range(171, 186)],
}


def one(seq, label):
    items = list(seq)
    require(len(items) == 1, f"Expected one {label}, found {len(items)}")
    return items[0]


def unique(tree, key):
    return one(tree.findall(f'.//*[@id="{key}"]'), key)


def joined(element):
    return " ".join("".join(element.itertext()).split())


def wording(element):
    return joined(next(element.iter(XML + "Text")))


def xml(path):
    return ET.fromstring(gzip.decompress(path.read_bytes()))


def as_made(schedule, number):
    parent = schedule
    for level, key in enumerate(number.split("-"), 1):
        parent = one((item for item in parent.iter(XML + "P" + str(level))
                      if item.findtext(XML + "Pnumber") == key), number)
    return wording(parent)


def amendments(base):
    original = xml(CAPTURES / "uksi-2008-2178-made.xml.gz")
    rename = xml(CAPTURES / "uksi-2009-3390-made.xml.gz")
    update = xml(CAPTURES / "uksi-2011-88-made.xml.gz")
    require("1st October 2008" in joined(unique(original, "rule-1-2"))
            and "For Part 6 substitute Part 6" in joined(unique(original, "rule-5")),
            "Check the date and scope of Part 6")
    schedule = unique(original, "schedule-1")
    # The FBN transcript prints 6.5(3)(e) at [11]. Check the actual limbs.
    limbs = unique(base, "rule-6.5-3").iter(XML + "P3")
    require([joined(item.find(XML + "Pnumber")) for item in limbs] == ["a", "b", "c"],
            "Check paragraph (3) before relying on a reported rule number")
    for rule in ("6.3-1-a", "6.3-1-c", "6.5-3-b", "6.20-1-a", "6.20-1-c",
                 "6.22-1", "6.22-2-b", "6.22-3"):
        require(as_made(schedule, rule) == wording(unique(base, "rule-" + rule)),
                "Recompare the words in " + rule)
    require("parenthesis below rules 6.5(3) and 6.26" in joined(unique(rename, "article-5-b-ii"))
            and "Practice Direction 6A" in joined(unique(rename, "article-5-b")),
            "Which note changed?")
    require("after “rule 6.23” delete “(2)(a)”" in joined(unique(update, "article-4-n-i")),
            "Review the voluntary route")
    original_exception = as_made(schedule, "6.22-2-a")
    require(original_exception.count("6.23(2)(a)") == 1 and
            original_exception.replace("6.23(2)(a)", "6.23...") ==
            wording(unique(base, "rule-6.22-2-a")), "Address exception in 6.22(2)(a)")
    require("after “A claim form served” insert “within the United Kingdom”"
            in joined(unique(update, "article-4-j")), "Read the 2011 insertion")
    amended = as_made(schedule, "6.14").replace(
        "A claim form served", "A claim form served within the United Kingdom", 1)
    require(amended == wording(unique(base, "rule-6.14")), "Which form is covered?")


def compare_publications(base, pages):
    require(pages.keys() == {MOJ + name for name in PAGES}, "Ministry pages")
    terms = {}
    for path, headings in PAGES.items():
        page = pages[MOJ + path]
        require(page["sections"].keys() == headings.keys(), "Ministry headings at " + path)
        for anchor, labels in headings.items():
            parts = page["sections"][anchor]
            require(parts.keys() == set(labels.values()), "Passage inventory at " + anchor)
            terms.update(parts)
    # Each pinpoint is compared to the corresponding element, independently
    # of the visible heading or order of paragraphs on the Ministry site.
    def typography(text):
        return text.replace(" –", "—").replace("‘", "“").replace("’", "”")

    addresses = ("6.2(a)", "6.2(b)", "6.3(1)(a)", "6.3(1)(c)", "6.5(3)", "6.5(3)(b)",
                 "6.14", "6.15(4)", "6.15(4)(b)", "6.20(1)(a)", "6.20(1)(c)",
                 "6.22(1)", "6.22(2)", "6.22(2)(a)", "6.22(2)(b)", "6.22(3)", "6.27",
                 "10.3(1)", "10.3(1)(a)", "10.3(1)(b)", "12.3(1)", "12.3(1)(a)", "12.3(1)(b)",
                 "13.2", "13.2(a)", "13.3(1)", "13.3(1)(a)", "13.3(2)",
                 "81.5(1)", "81.5(2)", "81.5(2)(a)", "81.5(2)(b)", "81.5(2)(c)")
    for label in addresses:
        path = label.replace("(", "-").replace(")", "")
        text = wording(unique(base, "rule-" + path))
        if label == "6.22(2)(a)":
            # CLML preserves the deletion marker as three dots.
            text = text.replace("6.23...", "6.23")
        prefix = "(" + label.rsplit("(", 1)[1] if "(" in label else label
        ministry = typography(terms[label])
        if label == "6.2(a)":
            ministry = ministry.replace("Act 1971 1 in", "Act 1971 in")  # footnote
        if label == "12.3(1)(a)":
            ministry = ministry.replace("(a)t he defendant", "(a) the defendant")
        if label.startswith("13."):
            ministry = ministry.replace(" ( GL )", "(GL)").replace("because–", "because—")
        require(ministry == prefix + " " + text, "Ministry wording at " + label)
    note = list(unique(base, "rule-6.5").iter(XML + "Text"))[-1]
    require(typography(terms["6.5 note"]) == joined(note), "Rule 6.5 parenthesis")
    # Preserve the different positions of the geographical qualification.
    old = as_made(unique(xml(CAPTURES / "uksi-2008-2178-made.xml.gz"), "schedule-1"), "6.26")
    where = " within the United Kingdom"
    require(old.count("claim form, served") == 1
            and "6.26 " + old.replace("form, served", "form, served" + where) == typography(terms["6.26"])
            and old.replace("form, served", "form" + where + ", served") ==
            wording(unique(base, "rule-6.26")), "The two openings of rule 6.26")
    for key in ("2.8-2", "2.8-3-a", "2.8-4-a"):
        require(wording(unique(base, "rule-" + key)) in terms["2.8(1)–(5)"], "Time under " + key)
    for rule, pos, labels in (
        ("6.26", 10, ("6.26 row 6", "6.26 date")),
        ("7.5-1", 2, ("7.5(1) delivery", "7.5(1) step", "7.5(1) personal", "7.5(1) personal step")),
    ):
        cells = [node for node in unique(base, "rule-" + rule).iter() if node.tag.endswith("}td")]
        values = [" ".join(" ".join(t.itertext()).split()) for t in cells[pos:pos + len(labels)]]
        require(values == [terms[key] for key in labels], "Table in " + rule)
    practice = plain(gzip.decompress((CAPTURES / "practice.html.gz").read_bytes()).decode("utf-8"))
    require("a director, the treasurer" in terms["PD 6A 6.2(1)"]
            and "the secretary of the company or corporation" in terms["PD 6A 6.2(1)"]
            and "a manager or other officer" in terms["PD 6A 6.2(1)"]
            and all(value in practice for key, value in terms.items() if key.startswith("PD 6A")),
            "Recheck the Practice Direction")
    return len(terms)


def legislation():
    base = xml(RESEARCH.parent / "data/raw/uksi-1998-3132.xml.gz")
    require(base.get("DocumentURI") == CPR + "2025-01-01", "Check the historical edition")
    amendments(base)
    for label in PAIRS:
        dated = xml(RESEARCH / f"changes/evidence/uksi-1998-3132-rule-{label}-2026-12-01.xml.gz")
        later = unique(dated, "rule-" + label)
        require(later.get("DocumentURI") == CPR + "rule/" + label + "/2026-12-01"
                and joined(later) == joined(unique(base, "rule-" + label)),
                "Check the December edition of " + label)
    return compare_publications(base, read("ministry.json")["pages"])


def citations(cases, essay):
    require(cases.keys() == COVERAGE.keys(), "Check the paragraph inventory")
    notes = (HERE / "README.md").read_text("utf-8")
    pdfs = read("pdfs.json")["transcripts"]
    require(pdfs.keys() == {"fbn", "priv"}, "Check the two PDF judgments")
    for key, target in (("fbn", essay), ("priv", notes)):
        require(pdfs[key]["url"] in target, "Link missing for " + key)
    counts = {}
    for name, numbers in COVERAGE.items():
        row = cases[name]
        require(row["transcript"] in notes, "Transcript missing for " + name)
        if name != "dalescope":
            require(row["reproduction"] in essay, "Link missing for " + name)
        paragraphs = row["paragraphs"]
        require(list(map(str, numbers)) == list(paragraphs), "Coverage of " + name)
        for size, mark in paragraphs.values():
            require(type(size) is int and size > 30 and re.fullmatch("[0-9a-f]{64}", mark),
                    "Invalid paragraph fingerprint")
        counts[name] = len(paragraphs)
    return counts


def results():
    return dict(paragraphs=citations(read("judgments.json"), (HERE / "essay.md").read_text("utf-8")),
                passages=legislation(),
                inputs={name: digest((HERE / name).read_bytes())
                        for name in ("judgments.json", "ministry.json", "pdfs.json")},
                **run())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="replace recorded results after re-reading")
    args = parser.parse_args()
    observed = results()
    if args.record:
        (HERE / "results.json").write_text(json.dumps(observed, indent=2) + "\n", encoding="utf-8")
    require(observed == read("results.json"), "Review the new source readings and results")
    print("CJ-D1: 48 paragraph records, two PDF references, six later rules, six handovers, 638 dates.")
