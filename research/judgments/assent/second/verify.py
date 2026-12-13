"""Compare the two recorded Rukhadze readings, one writer and question at a time."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
CITATION = "[2025] UKSC 10"
WRITERS = {
    "Lord Briggs": (1, 76),
    "Lord Leggatt": (77, 238),
    "Lord Burrows": (239, 301),
    "Lady Rose": (302, 335),
}
ANSWERS = ("yes", "no", "inferred", "qualified", "reserved", "silent")
EXPECTED = {
    ("remedial-effect", "Lady Rose"): ("reserved", "silent"),
    ("causal-role", "Lady Rose"): ("qualified", "silent"),
    ("but-for", "Lady Rose"): ("qualified", "no"),
    ("allowance", "Lady Rose"): ("silent", "inferred"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), f"Duplicate field in {path.name}")
        return result

    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def questions(data, label):
    require(isinstance(data, dict) and data.keys() == {"citation", "issues"}
            and data["citation"] == CITATION, f"{label}: expected {CITATION}")
    rows = data["issues"]
    require(isinstance(rows, list) and len(rows) == 13, f"{label}: expected 13 issues")
    fields = {"id", "statement"} if label == "questions" else {"id", "statement", "readings"}
    result = {}
    for row in rows:
        require(isinstance(row, dict) and row.keys() == fields
                and all(isinstance(row[k], str) and row[k].strip() for k in ("id", "statement"))
                and row["id"] not in result, f"{label}: invalid or duplicate issue")
        result[row["id"]] = row["statement"]
    return result


def readings(data, label, fixed):
    require(questions(data, label) == fixed, f"{label}: different questions")
    cells = {}
    for row in data["issues"]:
        key, records = row["id"], row["readings"]
        require(isinstance(records, dict) and records.keys() == WRITERS.keys(),
                f"{label}, {key}: expected all four writers")
        for writer, (start, end) in WRITERS.items():
            cell = records[writer]
            where = f"{label}, {key}, {writer}"
            require(isinstance(cell, dict) and cell.keys() == {"answer", "pins", "reason"}
                    and cell["answer"] in ANSWERS and isinstance(cell["reason"], str)
                    and cell["reason"].strip(), f"{where}: invalid answer or reason")
            pins = cell["pins"]
            require(isinstance(pins, list)
                    and all(type(p) is int and start <= p <= end for p in pins)
                    and pins == sorted(set(pins)), f"{where}: invalid paragraph references")
            # The first reader sometimes cites nearby discussion to explain silence.
            require(pins or cell["answer"] == "silent", f"{where}: missing paragraph")
            if label == "second" and cell["answer"] == "silent":
                require(not pins, f"{where}: second reader marks silence with empty pins")
            cells[key, writer] = cell
    return cells


def compare(form, first, second, bylines):
    require(len(bylines) == len(WRITERS), "Expected four bylines")
    for section, (name, bounds) in zip(bylines, WRITERS.items()):
        limits = section["first"], section["last"]
        require(section["authors"] == [name] and not section["gaps"]
                and all(type(p) is int for p in limits) and limits == bounds,
                f"Check the byline and paragraph range for {name}")

    fixed = questions(form, "questions")
    left = readings(first, "first", fixed)
    right = readings(second, "second", fixed)
    differences = {key: (cell["answer"], right[key]["answer"]) for key, cell in left.items()
                   if cell["answer"] != right[key]["answer"]}
    require(differences == EXPECTED, f"Unexpected disagreements: {differences}")
    return dict(citation=CITATION, questions=len(fixed), writers=list(WRITERS),
                comparisons=len(left), agreements=len(left) - len(differences),
                disagreements=[
                    dict(id=key[0], writer=key[1],
                         first=dict(answer=a, pins=left[key]["pins"]),
                         second=dict(answer=b, pins=right[key]["pins"]))
                    for key, (a, b) in differences.items()
                ])


def build():
    first = "../issues/positions.json"
    register = read(HERE / "../headings/register.json")
    result = compare(read(HERE / "questions.json"), read(HERE / first),
                     read(HERE / "reading.json"), register[CITATION]["bylines"])
    inputs = {name: sha256((HERE / name).read_bytes()).hexdigest()
              for name in (first, "protocol.md", "questions.json", "reading.json")}
    proof = read(HERE / "../issues/results.json")["proof"]
    require(inputs[first] == proof["inputs"]["positions.json"], "First reading changed")
    require(f"SHA-256 `{inputs['questions.json']}`" in (HERE / "protocol.md").read_text(encoding="utf-8"),
            "Questions differ from the protocol")
    return dict(**result, inputs=inputs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--print", action="store_true", help="Print the recomputed JSON")
    result = build()
    rendered = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if parser.parse_args().print:
        print(rendered, end="")
    else:
        require(rendered == (HERE / "results.json").read_text(encoding="utf-8"),
                "Recorded comparison or inputs changed")
        print(f"{result['agreements']} agreements and {len(result['disagreements'])} disagreements "
              f"in {result['comparisons']} comparisons. All disagreements concern Lady Rose.")
