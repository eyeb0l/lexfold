"""Cross-tabulate a structural check with the readings. Freeze disagreements separately."""
from collections import Counter, defaultdict

import places

from directions import CLASSES, HERE, load, order, phrases, require

CONTEST = "55ed1a65fd2b6e736f63cdd2f79d3d4734241de37efa8b640a9b7a3c9f0ade96"


def conflicts(cases, records, notes):
    needed = {k for k, r in records.items() if
              r["reading"][0] != r.get("previous", r["reading"][0]) or
              r["reading"][0] != r.get("challenge", r["reading"])[0]}
    require(needed == set(notes), "Missing or extra editorial assessment")
    for key, note in notes.items():
        require(set(note) == {"view", "explanation", "pins"} and note["view"] in CLASSES
                and isinstance(note["explanation"], str) and note["explanation"].strip(),
                "Unexplained disagreement")
        pins = note["pins"]
        last = cases[key.rsplit(".", 2)[0]]["paragraphs"]
        require(isinstance(pins, list) and all(type(n) is int and 1 <= n <= last for n in pins)
                and len(set(pins)) == len(pins)
                and not set(pins).intersection([order(key)[2], *records[key]["targets"]]),
                "Repeat or impossible paragraph")
    return dict(Counter(note["view"] for note in notes.values()))


def screen(cases, rows):
    alarms, passed, failed = {}, Counter(), Counter()
    checked = 0
    for key, row in rows.items():
        source = order(key)[2]
        last = cases[key.rsplit(".", 2)[0]]["paragraphs"]
        checked += len(row["targets"])
        codes = [phrases.movement(source, target, last, row["direction"]) for target in row["targets"]]
        if any(code != "as_stated" for code in codes):
            alarms[key] = codes
            failed[row["reading"][0]] += 1
        else:
            passed[row["reading"][0]] += 1
    return dict(numbers=checked, phrases=len(rows), alarms=alarms, flagged=dict(failed), passed=dict(passed))


def by_destination(rows, reread=False, include_source=False):
    """Keep exact addresses, including subdivisions. Each group counts every occurrence."""
    groups = defaultdict(list)
    labels = {}
    for key, row in rows.items():
        year, case, source, reverse, _ = order(key)
        if reverse or row["reading"][0] == "other":
            continue
        fields = (year, case, row["direction"], row["address"])
        if include_source:
            fields += (source,)
        groups[fields].append(key)
        label = row.get("challenge", row["reading"]) if reread else row["reading"]
        labels[key] = label[0]
        require(label[0] in ("found", "near", "miss"), "Reconsider the set of internal references")
    repeated = [ids for ids in groups.values() if len(ids) > 1]
    counts = [Counter(labels[k] for k in ids) for ids in groups.values()]
    # Even with all labels in view, only a largest class in a group can be returned every time.
    least = sum(c.total() - max(c.values()) for c in counts)
    mixed = [ids for ids in repeated if len({labels[k] for k in ids}) > 1]
    opposite = [ids for ids in mixed if {"found", "miss"} <= {labels[k] for k in ids}]
    return dict(phrases=len(labels), distinct=len(groups), repeated=len(repeated), mixed=mixed,
                direct_conflicts=opposite, least_disagreements=least)


def evaluate(cases, data):
    rows = data["rows"]
    notes = load(HERE / "contest.json", CONTEST)
    changes = conflicts(cases, rows, notes)
    screens = {}
    for reverse, name in ((False, "primary"), (True, "supplementary")):
        subset = {k: r for k, r in rows.items() if order(k)[3] == reverse}
        screens[name] = screen(cases, subset)
        screens[name]["both_miss"] = [
            k for k, r in subset.items() if r["reading"][0] == "miss" and r["challenge"][0] == "miss"
        ]
    pairs = data["summary"]["repeated_in_one_block"]
    mixed = [group for group in pairs if len({rows[k]["reading"][0] for k in group}) > 1]
    later = places.scope(cases, rows, load(HERE / 'places.json', places.PLACES))
    return dict(contest_sha256=CONTEST, assessments=changes, screens=screens,
                places_sha256=places.PLACES, later_pages=later,
                destination={phase: dict(case=by_destination(rows, revised),
                                        source=by_destination(rows, revised, True))
                             for phase, revised in (("first", False), ("substitute", True))},
                repeated=len(pairs), different_in_one_block=mixed)
