"""Check the five insertions, a separate unlinked reference and dated controls offline."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ANNUAL = HERE.parents[1]
sys.path.insert(0, str(ANNUAL))
try:
    from audit import DC, LEG, LINK, SITE, load_json, number, read_bytes, require, words
finally:
    sys.path.pop(0)


def xml(folder, key):
    receipt = load_json(folder / "manifest.json")[key]
    raw = read_bytes(folder, receipt, SITE + key + "/data.xml", key.replace("/", "-") + ".xml.gz")
    root = ET.fromstring(raw)
    require(root.findtext(".//" + DC + "identifier") == "http://www.legislation.gov.uk/" + key, key)
    return root


def identified(root, value):
    items = root.findall(f'.//*[@id="{value}"]')
    require(len(items) == 1, f"Expected one element for {value}")
    return items[0]


def passage(root, *path):
    for level, label in enumerate(path, 2):
        matches = [e for e in root.iter(LEG + f"P{level}") if number(e) == label]
        require(len(matches) == 1, f"Check numbered path {path}")
        root = matches[0]
    return root


def insertions(act, pins):
    paragraph = identified(act, pins["paragraph"])
    links = [link for area in ("Body", "Schedules")
             for link in act.find(LEG + "Primary/" + LEG + area).iter(LINK)]
    readings = (HERE.parent / "readings/passages.jsonl").read_text(encoding="utf-8")
    samples = {item["code"]: item for item in map(json.loads, readings.splitlines())
               if item["act"] == "asp/2025/12" and "a supporter withdraws consent under ⟦" in item["paragraph"]}
    require(len(samples) == 4, "Check the original four marks")
    blocks = {}
    signal = "a supporter withdraws consent under subsection"
    for row in pins["insertions"]:
        key = row["amendment"]
        direction = identified(act, pins["paragraph"] + "-" + key.split("-")[0])
        name = row["section"]
        if name == "17BA":
            require(number(direction.find(".//" + LEG + "P1")) == name, "Inserted section " + name)
        else:
            require("In section " + name + " (" in words(direction), "Amended section " + name)
        source = identified(act, pins["paragraph"] + "-" + key)
        block, = source.iter(LEG + "BlockAmendment")
        blocks[key] = block
        label = row["supporter"]
        power = passage(block, label)
        require(power is identified(act, row["ref"]), "Wrong block " + name)
        require(words(power) == label + " A supporter may withdraw an intimation under subsection (1)(b).", name)
        person = passage(block, row["person"])
        require("P may—" in words(person) and "intimation under subsection (1)(a)" in words(person)
                and "consent to" in words(passage(block, row["person"], "a", "ii")), "P's actions in " + name)
        for kind in ("notice", "continuation"):
            case = row[kind]
            marked = links[case["index"] - 1]
            line = passage(block, *case["path"])
            require(marked in line.iter(LINK) and marked.get("Ref") == row["ref"]
                    and words(marked) == f"subsection ({label})"
                    and f"{signal} ({label})" in words(line), "Wrong reference in " + name)
            if "panel" in case:
                sample = samples.pop(case["panel"])
                require(sample["source"] == source.get("DocumentURI").replace("http:", "https:")
                        and sample["numbers_inside"].split() == case["path"], "Check panel identifier")
        notice = passage(block, row["notice"]["path"][0])
        carry = passage(block, row["continuation"]["path"][0])
        require("give notice in writing" in words(notice) and "P that the consent has been withdrawn" in words(notice)
                and "after P attains the age of 18 years" in words(carry)
                and "P takes any action mentioned in subsection (" + row["person"] + ")" in words(carry),
                "Check consequences in " + name)
    require(not samples and len(blocks) == 5 and words(paragraph).count(signal) == 10, "Recheck all occurrences")
    return blocks


def separate_question(act, blocks, base, pin):
    require(pin["section"] == "17ZA" and pin["amendment"] == "7-f", "Scope of comparison")
    clause = passage(blocks[pin["amendment"]], *pin["path"])
    require("P withdraws an intimation or consent" in words(clause)
            and any(pin["unlinked_words"] in (link.tail or "") for link in clause.iter(LINK)),
            "Check the final unlinked reference in 17ZA(3E)(b)")
    require("section 17ZA(2) and (3)" in words(identified(act, pin["comparison"])), "17A comparison")
    ministers, timing, information = [words(identified(base, value)) for value in pin["ministers"]]
    board, release, conditions = [words(identified(base, value)) for value in pin["board"]]
    require("Scottish Ministers" in ministers and "section 17(5), (7) and (9)" in ministers
            and "section 17(10)" in ministers and "neither subsection (5) nor (7) applies" in timing
            and "subsection (9) applies the Scottish Ministers" in information, "Ministerial route")
    require("Parole Board for Scotland" in board and "section 17(6) and (8)" in board
            and "subsection (5) applies the Board" in release
            and "subsection (7) applies the Board" in conditions, "Board route")
    example = pin["illustration"]
    licence = xml(HERE / "evidence", example["licence"])
    short, power, terms, exception, curfew = [words(identified(licence, key)) for key in example["provisions"]]
    require("18 months or more" in words(identified(base, example["notification"]))
            and "short-term prisoner” means a person serving a sentence of imprisonment for a term of less than four years" in short
            and "Scottish Ministers may release on licence" in power and "a short-term prisoner" in power,
            "Conditions assumed in the example")
    require("The Scottish Ministers may" in terms and "any other long-term or life prisoner" in terms
            and "Subsection (3)(b) above does not apply" in exception and "section 3AA" in exception
            and "section 3AA" in curfew and "a curfew condition" in curfew, "Licence conditions")


def dated_controls(act, pins):
    day = pins["as_at"]
    controls = HERE / "evidence"
    paragraph = xml(controls, "asp/2025/12/schedule/3/paragraph/2/" + day)
    section = xml(controls, "asp/2025/12/section/39/" + day)
    base = xml(controls, "asp/2003/7/part/2/" + day)
    require("by regulations, appoint" in words(identified(act, "section-116-2")), "Appointment")
    group, = section.findall('.//{*}P1group/{*}P1[@id="section-39"]/..')
    for node in (group, identified(paragraph, "schedule-3-part-2"), identified(paragraph, pins["paragraph"])):
        require(node.get("Status") == "Prospective" and node.get("Match") == "false", "Check commencement")
    require(identified(paragraph, "schedule-3").get("RestrictStartDate") == day, "Schedule start date")
    require("".join(words(identified(act, pins["paragraph"])).split()) ==
            "".join(words(identified(paragraph, pins["paragraph"])).split()), "Recheck paragraph wording")
    for name in ("16ZA", "16D", "17ZA", "17DA"):
        route = words(identified(base, "section-" + name + "-1-b"))
        require("supporter intimates" in route and "the victim consents" in route, "Initiator in " + name)
    require(base.find('.//*[@id="section-17BA"]') is None, "Check earlier scheme")
    for year, instrument in [(2025, 393), (2026, 66), (2026, 120), (2026, 334)]:
        root = xml(controls, f"ssi/{year}/{instrument}/made")
        reg = words(identified(root, "regulation-2"))
        appointments = [words(row[0]) for row in root.findall(".//{*}Schedule//{*}tbody/{*}tr")]
        if instrument in (120, 334):
            require(appointments and "Section 39" not in appointments, "Recheck appointment table")
            rows = [v for v in appointments if "schedule 3" in v]
            require(rows == ([f"Paragraph 1{n} of schedule 3" for n in ("(1)", "(4)", "(5)(a)", "(5)(b)")]
                             if instrument == 334 else []), "Schedule 3 entries")
        else:
            require(("section 62" if instrument == 393 else "11 February 2026") in reg
                    and "section 39" not in reg and "schedule 3" not in reg, "Earlier regulations")
    return base


def check_pdfs(pins, extract):
    if extract:
        from pypdf import PdfReader
    for key, directory, file, count in [("act_pages", "controls", "asp12.pdf", 129),
                                        ("bill_pages", "evidence", "12-passed.pdf", 128)]:
        folder = ANNUAL / "printing" / directory
        record = load_json(folder / "manifest.json")[file]
        data = read_bytes(folder, record, record["url"], file + ".gz")
        if not extract:
            continue
        markers = []
        for row in pins["insertions"]:
            power, notice, end = row[key]
            prefix = f"a supporter withdraws consent under subsection ({row['supporter']})"
            markers.append((power, f"({row['supporter']}) A supporter may withdraw an intimation under subsection (1)(b)."))
            markers.append((notice, prefix + ", give notice in writing to—"))
            markers.append((end, prefix + ", or"))
        first, second = pins["separate_question"][key]
        markers.append((first, "where, under subsection (3C), P withdraws an intimation or consent"))
        markers.append((second, "notice in writing to any person who will no longer be given information under subsection (3)"))
        with PdfReader(BytesIO(data)) as pdf:
            require(len(pdf.pages) == count, "Length of " + file)
            texts = {p: " ".join(pdf.pages[p - 1].extract_text().split()) for p in {p for p, _ in markers}}
            for page, phrase in markers:
                require(texts[page].count(phrase) == 1, f"Check {file} PDF page {page} for {phrase}")


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--pdf", action="store_true", help="Read the printed passages with pypdf")
    args = cli.parse_args()
    pins = load_json(HERE / "pins.json")
    act = xml(ANNUAL / "evidence", pins["enacted"])
    blocks = insertions(act, pins)
    base = dated_controls(act, pins)
    separate_question(act, blocks, base, pins["separate_question"])
    check_pdfs(pins, args.pdf)
    print("Five insertions, ten internal links, one unlinked comparison and dated source checks passed.")
    if args.pdf:
        print("Printed passages checked in the Bill as passed and the enacted Act.")


if __name__ == "__main__":
    main()
