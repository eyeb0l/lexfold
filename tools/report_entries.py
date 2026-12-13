"""The eight pairs that set the upper limit on a consistent report index."""
import csv

from library import RESEARCH, read

BASE = RESEARCH / "judgments/reports"
ORDER = ["agbaje", "fish", "rukhadze", "squire", "paul", "bancoult", "chartbrook", "kent"]


def origins():
    for group in index()["groups"]:
        sources = [r["pdf_link"] for r in group["rows"]] + [s["url"] for s in group["sources"]]
        yield "reports#pair-" + group["code"], group["title"], sources


def index():
    results = read(BASE / "results.json")["dictionary"]["main"]
    readings = {r["code"]: r for r in read(BASE / "readings.json")
                if r["kind"] in {"from_report", "from_neutral_in_series"}}
    if set(ORDER) != readings.keys():
        raise ValueError("Update the ordered list of report conflicts")
    with (BASE / "occurrences.tsv").open(encoding="utf-8", newline="") as source:
        entries = {r["code"]: r for r in csv.DictReader(source, delimiter="\t")}
    groups = []
    covered = set()
    for code in ORDER:
        reading = readings[code]
        ids = set(reading["ids"])
        pair, = (p for p in results["witness"] if set(p) <= ids)
        from_report = reading["kind"] == "from_report"
        common, choice = ("report", "neutral") if from_report else ("neutral", "report")
        label, = {entries[key][common] for key in ids}
        lines = []
        for key in pair + [i for i in reading["ids"] if i not in pair]:
            row = entries[key]
            lines.append(dict(row, value=row[choice], remove=key in results["always"],
                              pdf_link=row["pdf"] + "#page=" + row["page"]))
        if (ids & covered or len({r["value"] for r in lines}) != 2 or
                lines[0]["value"] == lines[1]["value"] or len({r["series"] for r in lines}) != 1):
            raise ValueError("Expected one separate conflict with two alternatives")
        covered.update(ids)
        groups.append(dict(reading, rows=lines, label=label, from_report=from_report,
                           forced=bool(ids.intersection(results["always"]))))
    if covered != {key for pair in results["edges"] for key in pair}:
        raise ValueError("Report index has other conflicts")
    return dict(groups=groups, count=len(covered), maximum=results["maximum"],
                solutions=results["solutions"])
