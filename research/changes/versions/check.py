"""Revisit all four unpaired references without changing the original comparison."""
from argparse import ArgumentParser
from datetime import date, timedelta
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
try:
    from audit import check, one, find
    from compare import (DATES, DC, DCT, HOST, LEG, UKM, Incomparable, inspect, normalise,
                         read_evidence, same_url, stream)
finally:
    sys.path.pop(0)

if __package__:
    from .examples import ACTUAL, CORE, SWITCH, cases
else:
    from examples import ACTUAL, CORE, SWITCH, cases

CAPTURES = HERE / "evidence"
PA = "ukpga/2023/54/section/"
AV = "ukpga/2024/10/section/"
PCR = "uksi/2015/102/regulation/"
SAVING = "uksi/2024/716/"
ERA = "ukpga/2025/36/section/"
TRAFFIC = "uksi/2026/1202/made"
JAN, DEC = DATES
LAST = "2025-02-23"
START = SWITCH.isoformat()
AV_START = "2026-05-15"
SAMPLE = {PA + "2": START, AV + "93": AV_START, PCR + "1": START, PCR + "84": START}
CONTROLS = (PA + "119/enacted", "ukpga/2023/54/schedule/11/paragraph/5/enacted",
            *(PCR + n + "/" + LAST for n in ("26", "33", "51")))


def load(path):
    return json.loads(path.read_bytes())


def content(node):
    return normalise(" ".join(node.itertext()))


def text(root, anchor):
    return content(find(root, anchor))


def assert_words(node, anchor, *parts):
    value = text(node, anchor)
    for part in parts:
        check(part in value, f"Review {anchor} for {part!r}")


def digest(raw):
    return sha256(raw).hexdigest()


def body(root, key):
    # Deliberately inspect what the file carries, including a future version
    # or dots, independently of the decision to exclude it.
    node = one((e for e in root.iter(LEG + "P1") if same_url(e.get("IdURI", ""), "id/" + key)), key)
    return content(node)


def resource(directory, key, receipt):
    root = read_evidence(directory, key, receipt)
    locator, when = key.rsplit("/", 1)
    instrument = "/".join(key.split("/")[:3])
    meta = root.find(UKM + "Metadata")
    check(root.tag == LEG + "Legislation" and same_url(root.get("IdURI", ""), "id/" + instrument)
          and same_url(root.get("DocumentURI", ""), instrument + "/" + when) and meta is not None
          and same_url(meta.findtext(DC + "identifier", ""), key)
          and meta.findtext(DC + "language", "en") == "en", "Resource identity " + key)
    if when not in ("enacted", "made"):
        day = date.fromisoformat(when)
        check(date.fromisoformat(meta.findtext(DCT + "valid", "")) <= day, "Labelled date " + key)
        if locator != instrument:
            try:
                inspect(root, locator, when)
            except Incomparable:
                # These are precisely the observations being investigated.
                check(locator in SAMPLE or (locator == PA + "11" and when == LAST),
                      "Unusable control " + key)
        else:
            check(root.get("RestrictStartDate", "") <= when < root.get("RestrictEndDate", "9999")
                  and not any(e.get("Match") == "false" or e.get("Status") in
                              ("Prospective", "Repealed", "NotYetInForce") for e in root.iter()), key)
    if directory == CAPTURES:
        check(receipt["observed"].startswith("2026-12-15T") and
              receipt["bytes"] == len(gzip.decompress((directory / receipt["file"]).read_bytes())), key)
    return root


def observation(root, locator, when):
    group = one((g for g in root.iter(LEG + "P1group")
                 if any(same_url(e.get("IdURI", ""), "id/" + locator) for e in g.findall(LEG + "P1"))),
                "containing group")
    carried = body(root, locator)
    try:
        inspect(root, locator, when)
    except Incomparable as error:
        reason = str(error)
    else:
        reason = None
    state = "passes version check"
    if group.get("Status") == "Repealed":
        check(group.get("Match") == "false" and re.fullmatch(r"\d+(?:\s*\.)+", carried)
              and reason and "repealed" in reason, "Expected revocation marker " + locator)
        state = "revocation marker"
    elif group.get("RestrictStartDate", "") > when:
        check(group.get("Match") == "false" and reason and group.get("RestrictStartDate") in reason
              and len(carried) > 300, "Expected later text " + locator)
        state = "future wording"
    else:
        check(reason is None and len(carried) > 300, "Unexpected unavailable text " + locator)
    return dict(day=when, group_start=group.get("RestrictStartDate"), state=state,
                excluded_because=reason, wording_sha256=digest(carried.encode()),
                url=HOST + locator + "/" + when)


def earlier_receipt(locator, when, now, current):
    key = locator + "/" + when
    olddir = BASE / "evidence"
    receipt = load(olddir / "manifest.json")[key]
    previous = resource(olddir, key, receipt)
    check(receipt["observed"] < current["observed"], "Capture sequence")
    check(observation(previous, locator, when) == observation(now, locator, when),
          "Changed version evidence " + key)
    previous_raw = gzip.decompress((olddir / receipt["file"]).read_bytes())
    current_raw = gzip.decompress((CAPTURES / current["file"]).read_bytes())
    check(ET.canonicalize(previous_raw) == ET.canonicalize(current_raw), "Changed XML " + key)
    changes = [a.tag.split("}")[-1] for a, b in zip(previous.iter(), now.iter(), strict=True)
               if list(a.attrib) != list(b.attrib)]
    check(changes == (["UnappliedEffect"] * 4 if key == PCR + "1/" + JAN else []),
          "Re-examine XML order " + key)
    check((previous_raw == current_raw) == (not changes), "Re-examine byte differences " + key)
    return dict(day=when, previous_sha256=receipt["sha256"], new_sha256=current["sha256"],
                same_bytes=not changes, same_canonical_xml=True, reordered_attributes_on=changes)


def comparison(roots, manifest):
    original = load(BASE / "results.json")
    check((original["baseline"], original["comparison"]) == DATES and len(original["rows"]) == 125
          and original["summary"] == {"total": 125, "same": 97, "changed": 24, "unresolved": 4},
          "Original comparison")
    prior = {r["id"]: r for r in original["rows"] if r["status"] == "unresolved"}
    check(prior.keys() == {p.replace("/", "-") for p in SAMPLE}, "Changed selection")
    records = {}
    for path, start in SAMPLE.items():
        previous = (date.fromisoformat(start) - timedelta(days=1)).isoformat()
        days = [JAN, previous, start, DEC]
        key = path.replace("/", "-")
        old = prior[key]
        obs = [observation(roots[path + "/" + d], path, d) for d in days]
        expected = ("revocation marker" if path.startswith(PCR) else "future wording")
        ok = "passes version check"
        pattern = [ok, ok, expected, expected] if path.startswith(PCR) else [expected, expected, ok, ok]
        check([e["state"] for e in obs] == pattern and obs[2]["group_start"] == start
              and all(e["group_start"] == start for e in obs if e["state"] != ok), path)
        issue = obs[3] if path.startswith(PCR) else obs[0]
        check(old["reason"] == issue["day"] + ": " + issue["excluded_because"]
              and [old["before_url"], old["after_url"]] == [obs[0]["url"], obs[-1]["url"]], key)
        receipts = [earlier_receipt(path, d, roots[path + "/" + d], manifest[path + "/" + d])
                    for d in (JAN, DEC)]
        if path.startswith(PCR):
            left, right = [inspect(roots[path + "/" + d], path, d)["main"] for d in (JAN, LAST)]
            check(stream(left) == stream(right), "Saved text requires another comparison")
        records[key] = dict(title=old["title"], provision=old["provision"], dossiers=old["dossiers"],
                            status=old["status"], switch=start, observations=obs, receipts=receipts)
    return records


def check_procurement(roots):
    assert_words(roots[PA + "127/enacted"], "section-127-2", "may by regulations appoint", "different purposes")
    assert_words(roots["ukpga/1978/30/section/13/" + JAN], "section-13",
                 "unless the contrary intention appears", "necessary or expedient")
    for item in ("2024/61", "2024/361", "2025/1316"):
        other = roots[f"uksi/{item}/made"]
        check(not re.search(r"\bsection (?:2|11|119)\b", content(find(other, "regulation-2")), re.I),
              "Recheck the other commencement instruments")
    made = roots[SAVING + "made"]
    launch = roots[SAVING + START]
    today = roots[SAVING + DEC]
    move = roots["uksi/2024/959/made"]
    assert_words(move, "regulation-1-2", "17th September 2024")
    for node in ("regulation-2-2", "regulation-2-4-a", "regulation-2-7-a"):
        assert_words(move, node, "28th October 2024", "24th February 2025")
    for root, day in ((made, "28th October 2024"), (launch, "24th February 2025"), (today, "24th February 2025")):
        assert_words(root, "regulation-2-2", "set out in the Schedule", day)
        assert_words(root, "schedule", day, "Section 2 (contracting authorities)", "Section 11 (covered",
                     "Section 119 (repeals", "Schedule 11.")
        assert_words(root, "regulation-5-3", "before " + day)
    for d, state in ((LAST, "future wording"), (START, "passes version check")):
        check(observation(roots[PA + "11/" + d], PA + "11", d)["state"] == state, "Section 11 start")
    assert_words(roots["uksi/2024/692/regulation/1/made"], "regulation-1-2",
                 "except regulation 48", "section 11", "for any purpose")
    insert = roots["uksi/2024/692/regulation/47/made"]
    assert_words(insert, "regulation-47-3", "After section 115, insert", "115A")
    assert_words(roots[PA + "115A/" + DEC], "section-115A-1",
                 "a reserved procurement arrangement", "a devolved Welsh procurement arrangement")
    assert_words(roots[PA + "115A/" + DEC], "section-115A-4", "applies only", "a utility")
    s2 = PA + "2"
    def carried(d):
        return body(roots[s2 + "/" + d], s2)

    original = carried("enacted")
    check(original == carried(JAN) == carried(LAST), "Earlier section 2")
    instruction = text(insert, "regulation-47-2")
    inserted = one(re.findall('insert “([^”]+)”', instruction), "Scottish exception")
    check("section 2(5)(a)" in instruction and "section 115A" in inserted, "Check amendment site")
    at_start = carried(START)
    old = "a devolved Scottish authority;"
    check(original.count(old) == 1 and original.replace(old, old[:-1] + " " + inserted + " ;")
          == at_start == carried("2026-01-05"), "First change to the definition")
    era = roots[ERA + "32/enacted"]
    assert_words(era, "section-32-2", "After Part 5 insert", "Part 5A")
    assert_words(roots[ERA + "159/enacted"], "section-159-3", "in accordance with regulations")
    limited = roots["uksi/2026/3/made"]
    check(limited.find(".//" + UKM + "Made").get("Date") == "2026-01-05", "Making day")
    assert_words(limited, "regulation-2-1", "day after the day on which these Regulations are made")
    assert_words(limited, "regulation-2-16-b", "subsections (2), (3) and (5) to (7)",
                 "for the purposes of making regulations or preparing and publishing a code of practice")
    assert_words(roots[PA + "83B/" + DEC], "section-83B-5",
                 "For the purposes of this Part", "a contract regulated by Scottish procurement legislation")
    check(any("6.1.2026 for specified purposes" in content(c)
              for c in roots[ERA + "32/" + DEC].iter(LEG + "Commentary")), "Partial commencement")
    added = text(roots[s2 + "/2026-01-06"], "section-2-1A")
    instruction = text(era, "section-32-3")
    # The printed pinpoint appears in one text node and four linked nodes
    # respectively. Compare words, numbers and punctuation, not XML spacing.
    def tokens(value):
        return re.findall(r"\w+|[^\s\w]", value)
    new_text = carried("2026-01-06")
    check(tokens(instruction)[-len(tokens(added)):] == tokens(added) and new_text.count(added) == 1
          and tokens(new_text.replace(added, "")) == tokens(at_start)
          and new_text == carried("2026-07-15") == carried("2026-07-16") == carried(DEC),
          "Outsourcing pointer and restriction without a textual change")
    steel = roots["uksi/2026/833/made"]
    assert_words(steel, "regulation-1-2", "16th July 2026")
    assert_words(steel, "regulation-2", "BCo", "regulation 2(1) of the 2026 Transfer Regulations")
    assert_words(roots["uksi/2026/832/regulation/2/made"], "regulation-2-1", "SPV 2026 Limited", "17312541")
    assert_words(steel, "regulation-7-1", "while BCo is wholly owned", "group undertaking wholly owned")
    assert_words(steel, "regulation-7-2", "Neither BCo nor any group undertaking", "section 2(1)")
    for d in ("2026-07-15", "2026-07-16", DEC):
        note = any("2026/833" in content(c) for c in roots[s2 + "/" + d].iter(LEG + "Commentary"))
        check(note == (d >= "2026-07-16"), "Check the separate restriction")
    return {d: digest(carried(d).encode()) for d in ("enacted", JAN, LAST, START, "2026-01-05",
                                                    "2026-01-06", "2026-07-15", "2026-07-16", DEC)}


def check_saving(roots):
    assert_words(roots[PA + "119/enacted"], "section-119-1", "Schedule 11", "repealed or revoked")
    assert_words(roots["ukpga/2023/54/schedule/11/paragraph/5/enacted"], "schedule-11-paragraph-5",
                 "Public Contracts Regulations 2015")
    current = roots[SAVING + DEC]
    assert_words(current, "regulation-5-1", "Despite the revocation", "continue to apply",
                 "modified by paragraph (4)")
    for limb in ("2", "3"):
        key = "regulation-5-" + limb
        check(text(current, key) == text(roots[SAVING + START], key), "Revisit old-procedure triggers")
    assert_words(current, "regulation-5-3-a", "concluded the framework agreement")
    assert_words(current, "regulation-5-3-c", "26(8)", "submitted for publication", "regulation 51")
    assert_words(current, "regulation-5-3-d", "has had published", "voluntary transparency notice", "99(3)(b)")
    assert_words(current, "regulation-5-4-a", "the Act does not apply")
    assert_words(current, "regulation-5-4", "regulation 113", "Schedule 4A")
    check(not re.search(r"regulation (1|84)\b", text(current, "regulation-5-4")), "Saving modification")
    def pcr(n):
        return roots[PCR + str(n) + "/" + LAST]
    assert_words(pcr(1), "regulation-1-7", "Except for Part 4", "do not extend to Scotland")
    assert_words(pcr(1), "regulation-1-8", "Part 4 does not apply", "wholly or mainly")
    assert_words(pcr(26), "regulation-26-8", "contract notice", "regulation 49")
    assert_words(pcr(49), "regulation-49-b", "submitted for publication", "regulation 51")
    assert_words(pcr(51), "regulation-51-2", "supply proof of the dates", "submitted")
    assert_words(pcr(99), "regulation-99-3-b", "had published", "voluntary transparency notice")
    assert_words(pcr(33), "regulation-33-7", "a single economic operator")
    assert_words(pcr(33), "regulation-33-8-c", "reopening competition")
    assert_words(pcr(50), "regulation-50-1", "after the award", "contract award notice")
    assert_words(pcr(50), "regulation-50-4", "not be bound to submit a notice", "for each contract")
    assert_words(pcr(84), "regulation-84-1", "For every contract", "conflicts of interests detected")
    assert_words(pcr(84), "regulation-84-2", "regulation 33(7) or (8)(a)")
    assert_words(pcr(84), "regulation-84-3", "To the extent", "regulation 50 or 75(3)", "refer to that notice")
    assert_words(pcr(84), "regulation-84-7", "all procurement procedures")
    assert_words(pcr(84), "regulation-84-8", "sufficient documentation to justify decisions")
    assert_words(pcr(84), "regulation-84-9", "at least 3 years from the date of award")
    assert_words(roots[PA + "21/" + DEC], "section-21-1", "publish a tender notice", "open procedure")
    assert_words(roots[PA + "50/" + DEC], "section-50-1", "Before entering", "contract award notice")
    assert_words(roots[PA + "53/" + DEC], "section-53-1", "contract details notice", "30 days")
    records = roots[PA + "98/" + DEC]
    assert_words(records, "section-98-1", "material decision")
    assert_words(records, "section-98-3", "any communication", "before the contract is entered into")
    assert_words(records, "section-98-4", "not to award", "three years beginning",
                 "entered into", "awarded but not entered into")
    assert_words(records, "section-98-5", "defence and security")
    assert_words(records, "section-98-6", "longer period")


def check_traffic(roots):
    path = AV + "93"
    assert_words(roots[AV + "98/enacted"], "section-98-2", "93 extend only to England and Wales")
    assert_words(roots[AV + "99/enacted"], "section-99-1", "day appointed by regulations")
    assert_words(roots[AV + "99/enacted"], "section-99-2", "different purposes or areas")
    for item in ("2025/1339", "2026/731"):
        other = roots[f"uksi/{item}/made"]
        check("section 93" not in text(other, "regulation-2"), "Other vehicle commencement")
    start = roots["uksi/2026/437/made"]
    assert_words(start, "regulation-2", "15th May 2026")
    assert_words(start, "regulation-2-b", "section 93")
    carried = [body(roots[path + "/" + d], path) for d in ("enacted", JAN, "2026-05-14", AV_START, DEC)]
    check(len(set(carried)) == 1, "Same words on both sides of commencement")
    current = roots[path + "/" + DEC]
    assert_words(current, "section-93-1", "Secretary of State may by regulations", "in England")
    assert_words(current, "section-93-2", "Welsh Ministers may by regulations", "in Wales")
    assert_words(current, "section-93-3", "order or notice", "section 14")
    assert_words(current, "section-93-5", "only if the person making them considers")
    reg = roots[TRAFFIC]
    check(reg.find(".//" + UKM + "Made").get("Date") == "2026-11-16" and
          reg.find(".//" + UKM + "Laid").get("Date") == "2026-11-19", "Made and laid dates")
    check(CORE == date(2027, 2, 11) and ACTUAL == date(2028, 10, 2), "Timetable in examples")
    assert_words(reg, "regulation-1-2", "11th February 2027", "subject as follows")
    assert_words(reg, "regulation-1-3", "Regulations 7", "9(4)(b) and (c) and 9(5)(b) and (c)",
                 "come into force on 2nd October 2028")
    assert_words(reg, "regulation-3-1", "made by a traffic regulation authority after the commencement date")
    assert_words(reg, "regulation-3-2", "made before the commencement date", "measure being amended")
    assert_words(reg, "regulation-3-3", "any provision", "not being amended")
    assert_words(reg, "regulation-3-4", "do not apply", "section 22C")
    assert_words(reg, "regulation-3-5", "11th February 2027")
    assert_words(reg, "regulation-4-1", "the date on which it is made", "the date on which it comes into force",
                 "its duration or anticipated duration")
    assert_words(reg, "regulation-5-1", "each restriction", "exception")
    assert_words(reg, "regulation-7-1", "section 14", "undertaking works itself")
    assert_words(reg, "regulation-7-2", "each instance of the actual start", "each instance of the actual stop")
    assert_words(reg, "regulation-8", "electronically", "D-TRO data specification")
    assert_words(reg, "regulation-9-4-a", "on the day", "makes the order")
    assert_words(reg, "regulation-9-4-d", "two working days", "direction was received")
    assert_words(reg, "regulation-9-5-a", "on the day", "issues the notice", "regulation 10")
    assert_words(reg, "regulation-10-1", "correct information", "two working days", "became aware")
    assert_words(roots["uksi/1992/1215/regulation/10/made"], "regulation-10-2-c",
                 "the date of the notice and its maximum duration")
    assert_words(roots["ukpga/1984/27/section/14/" + DEC], "section-14-1-a", "works")
    assert_words(roots["ukpga/1984/27/section/15/" + DEC], "section-15-7", "five days", "twenty-one")
    bands = [("i", "12am", "7.59am", "10am on the same day"),
             ("ii", "8am", "4.30pm", "two hours after the {event} time"),
             ("iii", "4.31pm", "11.59pm", "10am on the next day")]
    for measure in ("4", "5"):
        for letter, event in (("b", "start"), ("c", "stop")):
            anchor = f"regulation-9-{measure}-{letter}"
            assert_words(reg, anchor, "regulation 7", "no later than")
            for number, start, end, deadline in bands:
                assert_words(reg, anchor + "-" + number, f"{event} time occurring",
                             f"beginning with {start} and ending with {end}", deadline.format(event=event))


def check_publications(copies=None):
    documents = load(HERE / "publications.json")
    failure = documents["dated_attempt"]
    check(failure["url"] == HOST + "uksi/2026/1202/" + DEC + "/data.xml" and failure["http"] == 404,
          "No use as dated legislation")
    for key, suffix, total in (("av-digital", "uksi_20261202_en.pdf", 12),
                               ("av-digital-em", "uksiem_20261202_en_001.pdf", 6)):
        item = documents[key]
        check(item["http"] == 200 and item["url"] == HOST + "uksi/2026/1202/pdfs/" + suffix
              and re.fullmatch("[0-9a-f]{64}", item["sha256"]) and item["pages"] == total
              and all(1 <= n <= total for n in item["starts"].values()), "Printed text " + key)
        if copies is not None:
            from pypdf import PdfReader
            path = copies / (key + ".pdf")
            check(digest(path.read_bytes()) == item["sha256"] and path.stat().st_size == item["bytes"],
                  "Different copy " + key)
            doc = PdfReader(path)
            check(len(doc.pages) == total, "Printed length")
            for paragraph, page in item["starts"].items():
                number = paragraph.removeprefix("9(").removesuffix(")") if "(" in paragraph else paragraph
                marker = "(" + number + ")" if "(" in paragraph else number + ("." if key == "av-digital" else " ")
                check(re.search(r"^\s*" + re.escape(marker), doc.pages[page-1].extract_text(), re.M),
                      f"Check {paragraph} on page {page} in {key}")
    return documents


def evaluate(copies=None):
    manifest = load(CAPTURES / "manifest.json")
    check(len(manifest) == 59 and {x["file"] for x in manifest.values()}
          == {p.name for p in CAPTURES.glob("*.gz")}, "Evidence inventory")
    roots = {k: resource(CAPTURES, k, row) for k, row in manifest.items()}
    controls = load(BASE / "controls/manifest.json")
    roots.update({k: resource(BASE / "controls", k, controls[k]) for k in CONTROLS})
    records = comparison(roots, manifest)
    changes = check_procurement(roots)
    check_saving(roots)
    check_traffic(roots)
    readings = load(HERE / "readings.json")
    check(readings.keys() == records.keys(), "One separate reading for each failed comparison")
    for key, item in readings.items():
        check(item["conclusion"] and item["limit"] and item["link"] and item["sources"], key)
        for source, anchor in item["sources"]:
            check(source in roots, source)
            find(roots[source], anchor)
        records[key]["follow_up"] = item
    return dict(observed="2026-12-15", dates=list(DATES), records=records,
                method="Original four exclusions retained. Wording fingerprints cover the P1 and its printed "
                       "numbers, joining text nodes with single spaces. Identical words do not establish effect.",
                section_2=changes, examples=cases(), publications=check_publications(copies),
                receipts={k: dict(url=r["url"], observed=r["observed"], sha256=r["sha256"])
                          for k, r in [*manifest.items(), *((k, controls[k]) for k in CONTROLS)]})


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--copies", type=Path, help="Check both printed copies and paragraph starts with pypdf")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    results = evaluate(args.copies)
    path = HERE / "results.json"
    output = json.dumps(results, ensure_ascii=False, indent=2) + "\n"
    if args.write:
        path.write_text(output, encoding="utf-8")
    check(output == path.read_text(encoding="utf-8"), "Compare recorded results")
    print(f'{len(results["records"])} dated readings, {len(results["receipts"])} legislative sources checked')


if __name__ == "__main__":
    main()
