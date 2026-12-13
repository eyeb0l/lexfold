"""Read five identical notice patterns against the words and three different histories."""
from __future__ import annotations

from datetime import date, timedelta
from hashlib import sha256
import re
import sys

from records import CHANGES, DATES, L, M, check, frozen, lookup, one, read_xml

BASELINES = CHANGES.parent / "draft_review" / "baselines"
sys.path.insert(0, str(BASELINES))
try:
    import appointment
    import extract
finally:
    sys.path.pop(0)


def passage(root, anchor):
    lines = lookup(root, anchor).iter(L + "Text")
    return "\n".join(" ".join("".join(t.itertext()).split()) for t in lines)


def rule(root, anchor, count=1):
    lines = passage(root, anchor)
    edits = re.findall(r'for “([^”]+)” substitute “([^”]+)”', lines)
    check(len(edits) == count, "Check the directions in " + anchor)
    # Ignore indentation inside the quotation marks in section 32(5).
    return [(old.strip(), new.strip()) for old, new in edits]


def compare(pair, anchor, directions, changed=False):
    earlier, later = [passage(doc, anchor) for doc in pair]
    candidate = earlier
    for old, new in directions:
        check(old and new and old != new and candidate.count(old) == 1 and new not in candidate,
              "Not a single substitution at " + anchor)
        candidate = candidate.replace(old, new)
    check(earlier != candidate and later == (candidate if changed else earlier),
          "Changed destination at " + anchor)
    return dict(anchor=anchor, earlier_words=earlier, later_words=later,
                replacements=[dict(old=a, new=b) for a, b in directions],
                earlier_sha256=sha256(earlier.encode()).hexdigest(),
                later_sha256=sha256(later.encode()).hexdigest(), later_text="instructed" if changed else "earlier")


def payment_checks():
    # Reuse the baseline study for the appointments, revocations, assent and
    # repeal, then check the scope of both directions, including paragraph 23(3).
    appointment.check(extract)
    key = "ukpga/2017/32/schedule/14/paragraph/23/enacted"
    act = extract.source(key)
    check(passage(act, "schedule-14-paragraph-23-1") ==
          "Section 59A (payments on account of income tax) is amended as follows.", "Tax subject")
    result = {}
    for n, label in [(1, "1"), (2, "4A")]:
        anchor = f"schedule-14-paragraph-23-{n + 1}"
        check(passage(act, anchor) == f"In subsection ({label})(a) for “section 9” substitute “section 8 or 8A”.",
              "Scope of the tax direction")
        result[n] = (f"section-59A-{label}-a", rule(act, anchor))
    return result


def employment_check():
    manifest = frozen("notices/evidence/manifest.json")

    def read(key):
        return read_xml("notices/evidence", manifest, key)
    act = read("ukpga/2017/16/section/32/" + DATES[1])
    start = read("ukpga/2017/16/part/3/" + DATES[1])
    commencement = read("uksi/2019/1436/made")
    group = one((q for q in act.iter(L + "P1group") if lookup(act, "section-32") in list(q)), "section 32")
    check(group.get("Status") == "Prospective" and group.get("Match") == "false", "Publication of section 32")
    check("appoint" in passage(start, "section-70-2") and
          "Different days may be appointed for different purposes" in passage(start, "section-70-3"),
          "Power to appoint days")
    listed = passage(commencement, "regulation-2")
    check("section 37 " in listed and "section 32" not in listed, "Scope of the 2019 appointment")
    check(passage(act, "section-32-5").startswith("In section 230(6) "), "Employment destination")
    direction = rule(act, "section-32-5")
    check(direction == [("and 49B(10)", ", 49B(10) and 49C(12)")], "Employment reference")
    return {11: ("section-230-6", direction)}


def information_check(pair):
    manifest = frozen("controls/manifest.json")

    def read(key):
        return read_xml("controls", manifest, key)
    enacted = read("ukpga/2025/18/section/88/enacted")
    later = read("ukpga/2025/18/section/88/" + DATES[1])
    duty = read("ukpga/2025/18/section/70/enacted")
    first = read("uksi/2025/996/made")
    second = read("uksi/2026/82/made")
    made = date.fromisoformat(one(first.iter(M + "Made"), "date made").get("Date"))
    check("on the day after the day on which these Regulations are made" in passage(first, "regulation-2-1")
          and passage(first, "regulation-2-1-b") == "section 88 (national security exemption)."
          and (made + timedelta(days=1)).isoformat() == "2025-09-05", "Appointment of section 88")
    check("sections 79 and 88 of the 2025 Act come into force" in passage(first, "regulation-1-2")
          and "request under a section of that Chapter before the relevant time" in passage(first, "regulation-4-1-a")
          and "certificate issued under section 79(1) before the relevant time" in passage(first, "regulation-4-2"),
          "Earlier cases")
    for anchor in ("section-88-11", "section-88-12-c"):
        check(passage(enacted, anchor) == passage(later, anchor), "Words of " + anchor)
    instruction = rule(enacted, "section-88-11")
    check(instruction == [("subsection (4) of that section", "section 45(4) or 78A of that Act")]
          and passage(enacted, "section-88-12-c").startswith(
              "regulation 13(3A)(b) and (5B)(d) of the Environmental Information Regulations 2004"),
          "Information destinations")
    check("5th February 2026" in passage(second, "regulation-2")
          and passage(second, "regulation-2-c") == "section 70 (lawfulness of processing);"
          and passage(duty, "section-70-9-c").startswith(
              "regulation 13(6) of the Environmental Information Regulations 2004"), "Section 70 comparison")
    control = compare(pair, "regulation-13-6", rule(duty, "section-70-8", 2), changed=True)
    return {16: ("regulation-13-3A-b", instruction), 17: ("regulation-13-5B-d", instruction)}, control


def contrast(notices, pairs):
    match = [n for n in notices if n["type"] == "words substituted" and n["requires_applied"] == "true"
             and n["in_force"] == [{"Prospective": "true", "Applied": "false", "Qualification": ""}]]
    check([n["ordinal"] for n in match] == [1, 2, 11, 16, 17], "Five matching notices")
    data, control = information_check(pairs["uksi/2004/3391/regulation/13"])
    instructions = payment_checks() | employment_check() | data
    rows = []
    for notice in match:
        num = notice["ordinal"]
        anchor, edits = instructions[num]
        target = one(notice["endpoints"], "target of " + str(num))
        check(target["Ref"] == anchor and target["earlier"] and target["later"], "Substitution endpoint")
        result = compare(pairs[notice["locator"]], anchor, edits)
        rows.append(dict(ordinal=num, **result))
    return dict(examples=rows, control=control)
