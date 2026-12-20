"""Build the comparison table from the independent solve and the staff examples."""
import csv
import json
import re

from library import RESEARCH

BASE = RESEARCH / "fieldwork"


def compare(amount, other):
    return 0 if amount < other else 1 if amount == other else 2


def figure():
    labels = ("Below", "Equal", "Above")
    cells = [dict(plain=0, claims=0, answer=None) for _ in range(9)]

    def record(amount, fifth, answer):
        index = 3 * compare(amount, 1000) + compare(amount, fifth)
        entry = cells[index]
        if answer != (amount >= max(1000, fifth)) or entry["answer"] not in (None, answer):
            raise ValueError(f"Recheck the payment decision for cell {index}")
        entry["answer"] = answer
        return index

    with (BASE / "audit/independent.tsv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            i = record(int(row["excess"]), int(row["one_fifth"]), row["outcome_each"] != "none")
            cells[i]["plain" if row["claimed"] == "-" else "claims"] += 1

    examples = []
    lines = (BASE / "practice.md").read_text(encoding="utf-8").splitlines()
    for line in lines:
        if not re.match(r"\| W[1-4] \|", line):
            continue
        code, total, paid, amount, fifth, _, _, each = map(str.strip, line.strip("|").split("|"))
        left, part = (int(value.replace(",", "")) for value in (amount, fifth))
        index = record(left, part, each != "None")
        examples.append(dict(code=code, amount=amount, fifth=fifth, index=index, each=each,
                             total=total, paid=paid))
    if ([e["index"] for e in examples] != [0, 1, 3, 4]
            or sum(c["plain"] + c["claims"] for c in cells) != 16
            or any(c["answer"] is None for c in cells)):
        raise ValueError("Recheck the grid against the staff examples")
    revision = json.loads((BASE / "v3/results.json").read_bytes())
    a, b = (revision["by_form"][key] for key in "AB")
    if a != b or a["without_claim"]["represented"] != 9 or a["all"]["branches"] != 13:
        raise ValueError("Check revised threshold counts")
    for cell, name in zip(cells, (x+y for x in "<=>" for y in "<=>"), strict=True):
        cell["revised"] = a["without_claim"]["cells"][name]
        cell["reductions"] = a["all"]["cells"][name] - cell["revised"]
    return dict(labels=labels, grid=[(label, cells[i*3:i*3+3]) for i, label in enumerate(labels)],
                examples=examples)
