"""Compare the three old reliefs across the index, repeal list and calculation."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from observed import act, check, digest, legal, serial, text, unique

OUTPUT = HERE / "comparison.json"
PARA = "schedule-2-paragraph-"
CTA = "ukpga/2009/4/"
EDITION = "/2026-12-01/data.xml"
PARTS = (("15", "support"), ("15A", "correction"), ("15B", "support"))
OLD = ("film", "television", "video games")


def compare(schedule, index, chapters):
    omissions = legal(unique(schedule, PARA + "12-4"))
    rows = [[text(c) for c in r] for r in unique(index, "schedule-4").findall(".//{*}tr")]
    special = "special video games relief (in Chapter 5 of Part 15B)"
    check(omissions.count(special) == rows.count([special, "section 1217E(1)"]) == 1,
          "Check separate index entry for special relief")
    references = []
    for n in ("3", "4"):
        line, = legal(unique(schedule, PARA + "21-" + n))
        sections = re.findall(r"\b(\d+[A-Z]*)\(1\) or \(2\)", line)
        check(len(sections) == 3 and "as it applies in relation to AP2" in line,
              f"Inspect cross-references in paragraph 21({n})")
        references.append(sections)
    check(references[0] == references[1], "Different sets of earlier amounts")
    result = []
    for i, (part, name, section) in enumerate(zip(chapters, OLD, references[0], strict=True), 1):
        chapter = unique(chapters[part], f"part-{part}-chapter-3")
        label = name + " tax relief"
        key = f"{label} (in Part {part})"
        check(omissions.count(key) == 1, "Missing or repeated omission of " + key)
        row, = [r for r in rows if r and r[0] == key]
        location = re.fullmatch(r"section (\d+[A-Z]*)\(2\)", row[1])
        check(location, "Check index reference for " + key)
        definition = unique(chapter, "section-" + location[1] + "-2")
        check(f"Relief under this Chapter (“{label}”)" in text(definition), "Definition of " + key)
        phrase, = legal(unique(schedule, PARA + "21-1-b-" + "i" * i))
        part_named = re.fullmatch(re.escape(label) + r" under Chapter 3 of Part (\d+[A-Z]*) of .*", phrase)
        check(part_named, "Check name of predecessor in paragraph 21")
        periods = []
        for n in ("1", "2"):
            rule = unique(chapter, f"section-{section}-{n}")
            words = " ".join(legal(rule))
            formula, = rule.findall(".//{*}math")
            check("80% of the total amount of qualifying expenditure" in words, "Recheck cap")
            check("E is—" in words, "Recheck definition of E")
            periods.append(dict(formula=text(formula),
                                uses_to_date="qualifying expenditure incurred to date" in words))
        result.append(dict(relief=label, index_and_omission=part, index_ref=row[1],
                           paragraph_21_1_b=part_named[1], section_in_21_3_and_4=section,
                           first=periods[0], subsequent=periods[1]))
    return result


def sources():
    schedule = act("procedure/transitions", "tabled.xml", "ukpga/2024/3/schedule/2/enacted/data.xml")
    index = act("index/evidence", "index.xml", CTA + "schedule/4" + EDITION)
    chapters = {part: act("index/" + folder, "P" + part + ".xml", CTA + "part/" + part + EDITION)
                for part, folder in PARTS}
    return schedule, index, chapters


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    result = serial(compare(*sources()))
    if parser.parse_args().write:
        OUTPUT.write_bytes(result)
    check(OUTPUT.read_bytes() == result, "Inspect the comparison before updating it")
    print("Three indexed reliefs and six prior calculations", digest(result))
