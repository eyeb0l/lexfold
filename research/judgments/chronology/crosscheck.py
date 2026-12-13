"""Export the fixed day table and the expected, separately computed Lean transcript."""
from datetime import date

from chronology import HERE, read_json


def number(key):
    year, n = key.split("-")
    return int(year) * 100 + int(n)


def shift(day):
    return (date.fromisoformat(day)-date(2023,1,1)).days


def decision(k, times):
    return [number(k), *(shift(times[k][field]) for field in ("start", "end", "handed"))]


def update(pair):
    return str(all(s["use"] == "update" for s in pair["sites"])).lower()


def make_table(pairs):
    times = read_json(HERE / "hearings/hearings.json")
    keys = {r[role] for r in pairs for role in ["source", "target"]}
    rows = ["import Timeline", "", "namespace Lexfold.Timeline", "",
            "-- YYYYNN identifies [YYYY] UKSC NN. Day zero is 1 January 2023.",
            "-- First and last dates printed on the cover, then delivery of reasons."]
    transcript = []
    for k in sorted(keys, key=number):
        data = decision(k, times)
        rows.append(f"private def j{data[0]} : Decision := ⟨{', '.join(map(str, data))}⟩")
    rows += ["", "-- Citing judgment, cited judgment, occurrences and whether every",
             "-- occurrence supplies a procedural update.", "def observed : List Pair := ["]
    entries = []
    for p in pairs:
        k, t = p["source"], p["target"]
        count = len(p["sites"])
        entries.append(f"  ⟨j{number(k)}, j{number(t)}, {count}, {update(p)}⟩")
        fields = [*decision(k,times), *decision(t,times), count, update(p),
                  p["cited"] < p["end"], p["cited"] <= p["end"], p["timing"] == "after",
                  p["heard"] > p["end"], p["from_end"], p["until_reasons"]]
        transcript.append(",".join(str(field).lower() for field in fields))
    rows += [",\n".join(entries)+"]", "", "end Lexfold.Timeline"]
    return "\n".join(rows)+"\n", "\n".join(transcript)+"\n"
