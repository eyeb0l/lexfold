"""Present the recorded notes, their supplied paths and separate numbered checks."""
from __future__ import annotations

from collections import defaultdict
from itertools import permutations
import re

from library import RESEARCH, read

FOLDER = RESEARCH / "verification/intervals/destinations"
TITLES = ("Car", "Fuel for the car", "Van", "Fuel for the van")
LABELS = {
    "same": "Same instruction", "lead": "Opening words",
    "other": "Different instruction", "missing": "Page unavailable",
}


def diagram():
    rows = read(FOLDER / "results.json")["controls"]
    model = read(FOLDER / "model/results.json")
    written = "".join(r["letter"] for r in rows)
    paths = "".join(r["instruction"]["suffix"] for r in rows)
    if (written != "abcd" or paths != "acbd" or
            not all(r["instruction"]["suffix"] == r["affected"]["suffix"] for r in rows)):
        raise ValueError("Recheck the four amendments")
    cases = ["".join(p) for p in permutations(written)]
    if any(m["paths"] != dest * 2 or m["written"] != src * 2
           for m, dest, src in zip(model["examples"], paths, written, strict=True)):
        raise ValueError("Proof study and redirect observations disagree")
    return dict(rows=[dict(r, title=t, to=written.index(dest))
                      for r, t, dest in zip(rows, TITLES, paths, strict=True)],
                written=written, observed=paths, index=cases.index(paths), cases=cases, grid=model['grid'])


def extract(lines):
    """Separate the printed number from the instruction when displaying adjacent spans."""
    return [re.sub(r"^(\d+(?:\(\d+\))?|\([a-z0-9]+\))(?=[a-zA-Z])", r"\1 ",
                   line.replace("U.K.", "").replace("“ ", "“").replace(" ”", "”"))
            for line in dict.fromkeys(lines)]


def notes():
    entries = read(FOLDER / "results.json")["rows"]
    groups = defaultdict(list)
    for r in entries:
        doc = r["host"].split("#")[0]
        row = dict(r, tag=LABELS[r["result"]],
                   actual=extract(r["reached"]), expected=extract(r["enacted"]["instruction"]))
        groups[r["title"]].append((doc, row))
    # Use the order on the page within each section or Schedule paragraph.
    def note(entry):
        doc, row = entry
        path = re.match(r".+/(\d+)([A-Z]*)/\d{4}-\d{2}-\d{2}$", doc)
        return int(path[1]), path[2], int(row["mark"][1:])
    return {title: [item for _, item in sorted(group, key=note)] for title, group in groups.items()}
