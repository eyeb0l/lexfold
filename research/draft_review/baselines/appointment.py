"""Check the apparent outstanding change to section 59A(1)(a) against its source and repeal."""
from __future__ import annotations

import gzip

M = "{http://www.legislation.gov.uk/namespaces/metadata}"
ACT = "ukpga/2017/32/"
SCHEDULE = ACT + "schedule/14/"
ASSENT = "2026-03-18"


def check(x):
    require, one = x.require, x.one

    def line(root, anchor):
        node = one(x.locate(root, anchor).iter(x.L+"Text"), anchor)
        accepted = x.INLINE | {x.L+t for t in ("InternalLink", "InlineAmendment", "Citation", "CitationSubRef")}
        require(all(n.tag in accepted for n in node.iter()), "Unknown markup in " + anchor)
        return x.fold("".join(node.itertext()))

    instruction = x.source(SCHEDULE + "paragraph/23/enacted")
    require(line(instruction, "schedule-14-paragraph-23-1").startswith("Section 59A ")
            and line(instruction, "schedule-14-paragraph-23-2") ==
            "In subsection (1)(a) for “section 9” substitute “section 8 or 8A”.", "Check the 2017 instruction")
    for day in (x.BASE, x.LATER):
        target = x.source("ukpga/1970/9/section/59A/" + day)
        effect = one((e for e in target.iter(M+"UnappliedEffect")
                      if e.get("AffectedProvisions") == "s. 59A(1)(a)" and
                      e.get("AffectingURI") == "http://www.legislation.gov.uk/id/ukpga/2017/32"), "59A effect")
        flag = one(effect.iter(M+"InForce"), "effect status")
        require(effect.get("AffectingProvisions") == "Sch. 14 para. 23(2)"
                and effect.get("Type") == "words substituted" and flag.get("Applied") == "false"
                and flag.get("Prospective") == "true" and "under section 9 of this Act" in
                line(target, "section-59A-1-a"), "Check the target and flag")

        key = SCHEDULE + ("paragraph/23/" if day == x.BASE else "") + day
        schedule = x.locate(x.source(key), "schedule-14")
        child = x.locate(schedule, "schedule-14-paragraph-23")
        require(child.get("Status") == "Prospective" and child.get("Match") == "false"
                and set(line(child, "schedule-14-paragraph-23")) == {" ", "."}, "Check the child label")
        if day == x.BASE:
            require(schedule.get("RestrictEndDate") == ASSENT and not schedule.get("Status"), "Check January")
        else:
            require(schedule.get("RestrictStartDate") == ASSENT and schedule.get("Status") == "Repealed",
                    "Check repeal on the parent Schedule")

    original = x.source(ACT + "section/61/enacted")
    revised = x.source(ACT + "section/61/" + x.LATER)
    power = line(original, "section-61-6")
    require(power == "Subsections (1) to (5) and Schedule 14 come into force on such day as the Treasury "
            "may by regulations made by statutory instrument appoint." and
            line(revised, "section-61-6") == power.replace("(1)", "(2)").replace("and Schedule 14", "..."),
            "Check the scope of the appointment")
    for section in (original, revised):
        require("may make transitional, transitory or saving provision" in line(section, "section-61-3")
                and "different days for different purposes" in line(section, "section-61-7"), "Check the powers")

    initial, amendment, final = (x.source("uksi/" + key + "/made")
                                 for key in ("2021/1079", "2024/422", "2026/356"))
    for si, date in zip((initial, amendment, final), ("2021-09-23", "2024-03-25", "2026-03-24")):
        preamble = one(si.iter(x.L+"SecondaryPreamble"), "preamble")
        require(one(si.iter(M+"Made"), "made date").get("Date") == date
                and "sections 60(4) and 61(6)" in "".join(preamble.itertext()), "Check appointment powers")
    first = one(initial.iter(x.D+"title"), "2021 title").text
    second = one(amendment.iter(x.D+"title"), "2024 title").text
    require(line(initial, "regulation-2") == "6th April 2024 is appointed as the day on which sections 60(1) "
            "to (3) and 61(1) to (5) of, and Schedule 14 to, the Finance (No. 2) Act 2017 come into force."
            and line(amendment, "regulation-2-1") == first + " are amended as follows."
            and line(amendment, "regulation-2-2") == "In regulation 2 (appointed day) for “2024” substitute “2026”.",
            "Check the postponed date")
    require(line(final, "regulation-2") == "1st April 2026 is appointed as the day on which sections 60(1) "
            "to (3) and 61(2) to (5) of the Finance (No. 2) Act 2017 come into force."
            and "The following Regulations are revoked" in "".join(x.locate(final, "regulation-3").itertext())
            and line(final, "regulation-3-a").casefold() == first.casefold() + ";"
            and line(final, "regulation-3-b").casefold() == second.casefold() + ".", "Check the revocations")

    act = x.source("ukpga/2026/11/section/258/enacted")
    require(one(act.iter(M+"EnactmentDate"), "assent").get("Date") == ASSENT
            and line(act, "section-258-6") == "Schedule 14 to F(No.2)A 2017 is repealed."
            and line(act, "section-258-7-c-i") == "for “(1)” substitute “(2)”;"
            and line(act, "section-258-7-c-ii") == "omit “and Schedule 14”."
            and line(act, "section-258-8") == "The amendments made by subsections (2) to (5) come into force "
            "on the same day as section 60 of F(No.2)A 2017 comes into force.", "Check scope of the deferral")

    # The original corpus has no timestamp for this file. Check the edition and bytes directly.
    raw = gzip.decompress((x.RESEARCH.parent / "data/raw/ukpga-1978-30.xml.gz").read_bytes())
    require(x.digest(raw) == "4facfbb24722b348cca8c0cd94c5e4c283763dc4a589ed404e10a9181d8008ac",
            "Interpretation Act changed")
    interpretation = x.ET.fromstring(raw)
    require(one(interpretation.iter(x.D+"identifier"), "edition").text == interpretation.get("DocumentURI")
            == "http://www.legislation.gov.uk/ukpga/1978/30/" + x.BASE
            and line(interpretation, "section-4-b") == "where no provision is made for its coming into force, "
            "at the beginning of the day on which the Act receives the Royal Assent."
            and "previous operation of the enactment repealed" in line(interpretation, "section-16-1-b")
            and "except sections 1 to 3 and 4(b)" in line(interpretation, "section-23-1"),
            "Check the default for primary legislation")
