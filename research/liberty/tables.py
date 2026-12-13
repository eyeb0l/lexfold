"""Project the same 256 by 64 comparison checked against Lean into a reading aid."""

from hashlib import sha256
import json
from pathlib import Path

from documents import require
from readings import (
    PASSAGES, QUESTIONS, marks, mask, possibilities,
    subsets, supported, transcript_line,
)


def compact(rows, options):
    signs = {True: "Y", False: "N", None: "?"}
    answers = []
    for key in QUESTIONS:
        values = {options[i][key] for i in rows}
        require(bool(values), "No consistent answers")
        answers.append(signs[next(iter(values)) if len(values) == 1 else None])
    return "".join(answers)


def table():
    experiment = json.loads((Path(__file__).parent / "results.json").read_text())["experiment"]
    require([s["key"] for s in experiment["sources"]] == list(PASSAGES), "Source order")
    require(list(experiment["questions"].items()) == list(QUESTIONS.items()), "Question order")
    options = possibilities()
    rows = {}
    transcript = sha256()
    for subset in sorted(subsets(PASSAGES), key=mask):
        accepted = supported(subset, options)
        transcript.update(transcript_line(subset, accepted).encode())
        tags = marks(subset)
        selected = "".join("1" if key in subset else "0" for key in PASSAGES)
        rows[selected] = [
            len(accepted), compact(accepted, options),
            tags["express_reservation"], tags["express_overruling"],
        ]
    require(len(rows) == 256, "Incomplete comparison")
    require(transcript.hexdigest() == experiment["transcript_sha256"], "Comparison changed")
    choices = [
        ("All eight", experiment["full"]),
        ("Matches only", experiment["windows"][0]),
        ("One either side", experiment["windows"][1]),
        ("Two either side", experiment["windows"][2]),
        ("PDF pages", experiment["sensitivity"]["matching_pdf_pages"]),
        ("Omit 205", experiment["sensitivity"]["without_reservation"]),
    ]
    presets = {}
    for title, sample in choices:
        selected = "".join("1" if key in sample["retained"] else "0" for key in PASSAGES)
        require(rows[selected][0] == sample["completions"], "Check the preset")
        presets[title] = selected
    return {"rows": rows, "presets": presets, "questions": QUESTIONS, "sources": experiment["sources"]}


if __name__ == "__main__":
    print(json.dumps(table(), ensure_ascii=False))
