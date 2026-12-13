"""Check the readings, repeat the selection and regenerate the public reference register."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
import csv
from io import StringIO
import json
from pathlib import Path

import comparison
from directions import (
    HERE, PROTOCOL, PARTS, FINDER, CLASSES, batch, divide, inventory,
    mix, order, require, return_sheets, select, worksheets,
)

FIRST = "5d18ac100eef56c55d742505c3a52084823c7dc3c14043b62cd25f70526fa877"
SECOND = "157e251cdda0c7ce64a3e8d029dd96daf5f9a6f42438b15e717c876f7303ce44"


def counts(labels):
    data = Counter(labels)
    require(not data.keys() - set(CLASSES), "Unrecognised judgement")
    return {name: data[name] for name in CLASSES}


def totals(keys, readings):
    """Bounds across treatments of open answers, conditional on holding 'other' aside."""
    c = counts(readings[k][0] for k in keys)
    n = len(keys) - c["other"]
    return dict(matches=len(keys), judgments=len({order(k)[:2] for k in keys}), answers=c,
                internal_or_open=n, strict=[c["found"], c["found"] + c["open"]],
                accepting_near=[c["found"] + c["near"], n - c["miss"]])


def movement(keys, earlier, later):
    return {name: counts(later[k][0] for k in keys if earlier[k][0] == name)
            for name in CLASSES}


def contrast(keys, left, right):
    """Assigned second readings concern a selected set. Never extrapolate their frequency."""
    return dict(matches=len(keys), table=movement(keys, left, right),
                different=[k for k in keys if left[k][0] != right[k][0]],
                different_aids=[k for k in keys if set(left[k][1]) != set(right[k][1])])


def repeats(rows):
    # Exploratory diagnostic after finding two directions in [2025] UKSC 21.
    groups = divide(rows, lambda k: (k.rsplit(".", 1)[0], rows[k]["block"],
                                     rows[k]["code"], rows[k]["address"]))
    return [keys for keys in groups.values() if len(keys) > 1]


def summary(rows, primary, picks, second):
    classes = divide(rows, lambda k: "supplementary" if order(k)[3] else "primary")
    first = {k: [row["previous"], []] for k, row in rows.items() if "previous" in row}
    require(set(picks) == set(second) and select(rows, primary) == picks, "Wrong challenge")
    result = {}
    for name, keys in classes.items():
        years = divide(keys, lambda k: str(2000 + order(k)[0]))
        chosen = [k for k in keys if k in picks]
        result[name] = dict(
            overall=totals(keys, primary),
            periods={year: totals(v, primary) for year, v in years.items()},
            selection=dict(Counter(picks[k] for k in chosen)),
            second_reading=contrast(chosen, primary, second),
            substituting_second=totals(keys, primary | second),
        )
    result["previous"] = contrast(first, first, primary)
    del result["previous"]["different_aids"]  # No structured alternatives in that study.
    result["repeated_in_one_block"] = repeats(rows)
    return result


def table(rows, primary, picks, second):
    return {
        k: row | {"reading": primary[k]} | (
            {"selection": picks[k], "challenge": second[k]} if k in picks else {}
        ) for k, row in rows.items()
    }


def register(cases, rows):
    """One row per occurrence. PDF page is the page of the direction itself."""
    out = StringIO()
    writer = csv.writer(out, delimiter="\t", lineterminator="\n")
    writer.writerow(("key", "citation", "source", "grammar", "occurrence", "points",
                     "web_address", "pdf_address", "first", "reading", "alternatives", "reason",
                     "selection", "challenge", "second_alternatives", "second_reason", "web", "pdf"))
    for key, row in rows.items():
        case = cases[key.rsplit(".", 2)[0]]
        _, _, n, reverse, j = order(key)
        label, aids, reason = row["reading"]
        check, more, note = row.get("challenge", ("", [], ""))
        writer.writerow((key, case["citation"], n, "supplementary" if reverse else "primary",
                         j, row["direction"], row["address"], row.get("pdf_address", row["address"]),
                         row.get("previous", ""), label, " ".join(map(str, aids)), reason,
                         row.get("selection", ""), check, " ".join(map(str, more)), note,
                         case["html"], case["pdf"] + "#page=" + str(row["pages"][0])))
    return out.getvalue().encode()


def evidence():
    cases, rows = inventory()
    primary, root = return_sheets(HERE / "answers", cases, divide(rows, batch), FIRST)
    picks = select(rows, primary)
    return cases, rows, primary, root, picks


def report():
    cases, rows, primary, root, picks = evidence()
    second, challenge = return_sheets(HERE / "challenge", cases, mix(picks), SECOND)
    files = dict(protocol=PROTOCOL, parts=PARTS, finder=FINDER, answers=root, challenge=challenge)
    return cases, dict(sha256=files, summary=summary(rows, primary, picks, second),
                       rows=table(rows, primary, picks, second))


def outputs(cases, data):
    return {"results.json": (json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n").encode(),
            "register.tsv": register(cases, data["rows"]),
            "comparison.json": (json.dumps(comparison.evaluate(cases, data), indent=2) + "\n").encode()}


def main():
    p = ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--prepare", type=Path, help="Write new private challenge sheets once")
    group.add_argument("--write", action="store_true", help="Rebuild the public outputs")
    args = p.parse_args()
    if args.prepare:
        _, rows, _, _, picks = evidence()
        jobs = mix(picks)
        worksheets(args.prepare, rows, jobs)
        print({k: len(v) for k, v in jobs.items()})
        return
    cases, data = report()
    for name, content in outputs(cases, data).items():
        if args.write:
            (HERE / name).write_bytes(content)
        require((HERE / name).read_bytes() == content, "Public file differs from source reading " + name)
    for name in ("primary", "supplementary"):
        entry = data["summary"][name]
        print(name, entry["overall"], "challenge", entry["second_reading"]["matches"])


if __name__ == "__main__":
    main()
