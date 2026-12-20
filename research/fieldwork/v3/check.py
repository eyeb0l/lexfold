"""Replay the frozen TX-01 revision and, optionally, compare an external dry return locally."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

from materials import HERE, ORDERS, REVIEW, readers, reference, review
from design import comparison, read_key, require

sys.path.insert(1, str(HERE.parent))
import verify as original

ROOT = HERE.parents[2]
PATHS = ("README.md", "assessor.md", "cases.json", "check.py", "design.py", "intro.md", "key.csv", "materials.py",
         "operations.md", "practice.md", "records.md", "review.md", "score.py", "test_revision.py", "volunteer.md",
         "../assurance.json", "../card.md", "../sources.md", "../keys.json", "../study.py", "../verify.py",
         "../../../tools/field_sheets.py", "../../../tools/field_revision.py")


def comparison_return(text):
    source = csv.reader(text, strict=True)
    require(next(source, []) == list(REVIEW), "Review header")
    rows = list(source)
    require(len(rows) == 16, "One row per file")
    differences = []
    for given, key in zip(rows, read_key(), strict=True):
        require(len(given) == len(REVIEW) and given[0] == key["file"], "File order and fields")
        require(all(item.strip() for item in given[-2:]), "Supply reasons and provisions separately for each file")
        for name, value in zip(REVIEW[1:-2], given[1:-2], strict=True):
            if value != key[name]:
                differences.append([given[0], name])
    return differences


def serial(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def hashes(texts):
    return {name: sha256(value.encode("utf-8")).hexdigest() for name, value in sorted(texts.items())}


def table(text):
    return [[c.strip() for c in line.strip("|").split("|")] for line in text.splitlines()
            if line.startswith("|") and "---" not in line]


def check_printed(text, answers):
    _, *rows = table(text)
    cells = {r[0]: r[1:] for r in rows}
    require(len(cells) == len(rows) == len(answers), "Printed key size")
    for row in answers:
        def alternatives(field):
            return " / ".join(row[field+"_"+n] for n in "12" if row[field+"_"+n])
        expected = [row["fifth"], alternatives("excess"), alternatives("each"),
                    row["instruction"].title(), " ".join(row["sources"])]
        require(cells.get(row["file"]) == expected, "Printed key " + row["file"])


def check_practice(text):
    import score
    first, second = text.split("## Sealed comparison")
    _, *examples = table(first)
    _, *marks = table(second)
    require(len(marks) == len(examples) == 16, "Calibration length")
    for (name, expression), (case, *mark) in zip(examples, marks, strict=True):
        require(name == case, "Calibration file")
        score.validate_mark(name, tuple(mark), "No live response" in expression)
    require(set(x[1] for x in marks) == set("MUOC") and sum(x[4] == "1" for x in marks) == 3,
            "Calibration coverage")


def verify(freeze=False):
    first = json.loads((HERE.parent/"assurance.json").read_bytes())
    require(first["protocol_version"] == 2, "Wrong predecessor")
    for path, wanted in first["sha256"].items():
        require(sha256((HERE.parent/path).read_bytes()).hexdigest() == wanted, "Changed predecessor " + path)
    original.check_law(reference("sources.md"))
    original.check_materials(reference("sources.md"), reference("card.md"))
    result = comparison()
    masters = readers()
    brief = review()
    require(len(masters) == 20 and all("Version 2" not in s for s in masters.values()), "Reader packet")
    protocol = (HERE/"README.md").read_text(encoding="utf-8")
    require(all(protocol.count(f"| {i} | {' '.join(row)} |") == 1 for i, row in enumerate(ORDERS, 1)),
            "Printed order grid")
    check_printed((HERE/"assessor.md").read_text(encoding="utf-8"), read_key())
    check_practice((HERE/"practice.md").read_text(encoding="utf-8"))
    records = (HERE/"records.md").read_text(encoding="utf-8").split("\n## ")[1:4]
    require([len(table(part))-1 for part in records] == [4, 8, 8] and
            [len(table(part)[0]) for part in records] == [5, 5, 7],
            "One record per place or file")
    receipt = dict(protocol_version=3, date="2026-12-15", status=result["status"],
                   design=dict(forms=2, files=16, outcomes=26, places=32, orders=8,
                               planned_seconds=1200, abstract_mark_sequences=4**8),
                   previous_sources=first["source_sha256"],
                   sha256={k: sha256((HERE/k).read_bytes()).hexdigest() for k in sorted(PATHS)},
                   readers=hashes(masters), review=hashes(brief), results=hashes({"results.json": serial(result)}))
    for name, data in (("results.json", result), ("seal.json", receipt)):
        path = HERE/name
        if freeze:
            path.write_text(serial(data), encoding="utf-8")
        require(path.read_bytes() == serial(data).encode("utf-8"), "Different frozen material " + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--freeze", action="store_true", help="Maintainer only, before any independent returns")
    action.add_argument("--return-csv", type=Path, help="Read a deposited review privately, outside this project")
    options = parser.parse_args()
    verify(options.freeze)
    print("TX-01 v3. Checked 16 files, 26 outcomes, nine threshold cells per form, 512 eligibility tables, "
          "eight orders, four dated laws and the versioned masters. No participant records read.")
    if options.return_csv:
        path = options.return_csv.resolve()
        require(not path.is_relative_to(ROOT), "Keep reviews outside this project")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            different = comparison_return(stream)
        print(serial(dict(differences=different, manual="Compare reasons, authorities and objections in all cases.")))
        if different:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
