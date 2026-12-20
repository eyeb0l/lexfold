"""Check a private reading against the issued questions using only the standard library."""
from argparse import ArgumentParser
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re

IDS = tuple(f"{batch}-{n}" for batch, size in (("ash", 16), ("elm", 16), ("oak", 15))
            for n in range(1, size + 1))
FIELDS = ("authority", "date", "finding", "reason", "source", "judge", "pin", "answer",
          "order", "challenge", "lead", "exposure", "exposure_detail")
FINDINGS = ("applied", "aside", "unclear", "unseen")
EXPOSURES = ("none known", "prior", "during", "both", "unsure")
MATERIAL = ("README.md", "questions.md", "sources.md", "blank.json", "check.py")


def blank():
    return [{"id": key, **dict.fromkeys(FIELDS)} for key in IDS]


def unique(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("Repeated field in the return")
    return record


def check(raw, assignment, files):
    """Validate first. Bind the receipt to the questions, scope and original bytes."""
    rows = json.loads(raw, object_pairs_hook=unique)
    chosen = set(assignment)
    if not chosen or len(chosen) != len(assignment) or chosen.difference(IDS):
        raise ValueError("Expected a non-empty assignment of distinct question IDs")
    if not isinstance(rows, list) or len(rows) != len(IDS):
        raise ValueError("Keep every row in the blank form. Leave unassigned rows empty.")
    for key, row in zip(IDS, rows, strict=True):
        if not isinstance(row, dict) or row.get("id") != key or set(row) != {"id", *FIELDS}:
            raise ValueError(f"Wrong ID, fields or order at {key}")
        present = {field for field in FIELDS if row[field] is not None}
        if key not in chosen:
            if present:
                raise ValueError(f"{key} is outside the assignment")
            continue
        for field in present:
            if not isinstance(row[field], str) or not row[field].strip():
                raise ValueError(f"{key} needs text or null in {field}")
        if row["finding"] not in FINDINGS or row["exposure"] not in EXPOSURES:
            raise ValueError(f"{key} needs an explicit finding and exposure")
        if (row["exposure"] == "none known") == ("exposure_detail" in present):
            raise ValueError(f"{key} exposure and explanation disagree")
        if "date" in present:
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", row["date"]):
                raise ValueError(f"{key} needs a date in YYYY-MM-DD or null")
            date.fromisoformat(row["date"])
        if "reason" not in present:
            raise ValueError(f"{key} needs reasons or a search limitation")
        evidence = {"source", "judge", "pin", "answer", "order", "challenge"}
        if row["finding"] == "unseen":
            if present.intersection(evidence):
                raise ValueError(f"{key} cannot attribute reasons to an unseen court")
        elif not evidence.union({"authority"}).issubset(present):
            raise ValueError(f"{key} needs an authority, source, judge, pin, answer, order and challenge")
    # No free-text response, source details or reviewer identity in the receipt.
    material = [sha256(files[name]).hexdigest() for name in MATERIAL]
    serial = json.dumps([material, sorted(chosen), sha256(raw).hexdigest()]).encode("ascii")
    return [r for r in rows if r["id"] in chosen], sha256(serial).hexdigest()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("response", type=Path)
    parser.add_argument("ids", nargs="*", help="Assigned question IDs. Defaults to all 47.")
    args = parser.parse_args()
    try:
        files = {name: (Path(__file__).parent / name).read_bytes() for name in MATERIAL}
        rows, receipt = check(args.response.read_bytes(), args.ids or IDS, files)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"Checked {len(rows)} assigned records. Keep this receipt with the unchanged return.")
    print(receipt)


if __name__ == "__main__":
    main()
