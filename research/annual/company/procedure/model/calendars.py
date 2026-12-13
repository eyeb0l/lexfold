"""Check the six dated histories and compare an inclusive calendar with the earlier model."""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
from datetime import date, timedelta
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "timing"))
try:
    import calendar_check as timing
finally:
    sys.path.pop(0)

DAY = timedelta(days=1)
START = date(2024, 10, 30)
LAST = date(2024, 12, 31)
FILING = date(2025, 3, 20)
EARLY = date(2025, 1, 15)
GAME = date(2022, 2, 1)
ROWS = ("100", "110", "010", "111", "000", "011")
DATES = ("start", "last", "effective", "upload", "filed", "through", "completed")
FIELDS = set(DATES) | {"id", "scheme", "event", "pattern", "passes"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def bits(values):
    return "".join("1" if value else "0" for value in values)


def checks(e, u, f):
    reference = any((e, f))
    return [reference, f, all((reference, u)), any((e, u)), u]


def observations(facts, upload):
    """Interpret the last inclusive day, independently of the Lean ordinal comparison."""
    through = facts.on - DAY if facts.on is not None else date.max
    return tuple(facts.effective <= day <= through for day in (facts.end, upload, facts.filed))


def parse(row):
    require(set(row) == FIELDS, "Case fields")
    values = {}
    for key in DATES:
        raw = row[key]
        if key == "completed" and raw is None:
            continue
        require(type(raw) is str, "Date required")
        values[key] = date.fromisoformat(raw)
        require(raw == values[key].isoformat(), "Use YYYY-MM-DD")
    start, last, effective, upload, filed, through = (values[k] for k in DATES[:-1])
    require((start, last, filed) == (START, LAST, FILING), "Changed accounting period or filing")
    require(last < upload <= filed and effective <= upload, "Upload outside the assumed window")
    require(effective <= through < date.max, "Invalid interval")
    if row["scheme"] == "game":
        require(row["event"] == "expiry" and row["completed"] is None, "Expected game expiry")
        require(effective.replace(year=effective.year + 3) == through + DAY,
                "Expected the stipulated three years")
    else:
        require(row["scheme"] == "film" and row["event"] == "supersession", "Expected film supersession")
        require("completed" in values and upload < values["completed"] <= through and
                values["completed"] < filed, "Expected completion after upload and before the final and filing")
    facts = timing.Facts(start, last, filed, filed, effective, row["event"], through + DAY,
                         False, "pre", "interim", True, "open")
    facts.check(worked=True)
    observed = observations(facts, upload)
    require(bits(observed) == row["pattern"], "Changed E/U/F pattern")
    require(isinstance(row["passes"], list) and all(type(v) is bool for v in row["passes"])
            and row["passes"] == checks(*observed), "Changed five answers")
    return facts, upload


def examples():
    data = json.loads((HERE / "cases.json").read_text(encoding="utf-8"), object_pairs_hook=timing.unique)
    require(type(data) is list and len(data) == len(ROWS), "Expected six dated histories")
    pairs = [parse(row) for row in data]
    require(tuple(row["pattern"] for row in data) == ROWS, "Expected protocol order and controls")
    require(len({row["id"] for row in data}) == len(ROWS) and
            all(type(row["id"]) is str and row["id"] for row in data), "Case identifiers")
    for i, j, field in ((0, 1, "upload"), (2, 5, "through")):
        changed = {key for key in DATES if data[i][key] != data[j][key]}
        require(changed == {field}, "Unmatched contrast for " + field)
    # Gregorian dates for the six ordinal inputs in Filing.dated_rows, in order.
    require([(x.effective.toordinal(), u.toordinal(), x.on.toordinal()) for x, u in pairs] == [
        (738187, 739285, 739283), (738187, 739266, 739283), (739253, 739266, 739313),
        (738246, 739266, 739342), (738125, 739266, 739221), (739253, 739266, 739344)],
        "Worked dates no longer match dated_rows")
    return pairs


def signatures(rows):
    columns = [checks(*(v == "1" for v in row)) for row in rows]
    return [bits(col) for col in zip(*columns)] if columns else [""] * 5


def subsets(rows):
    for n in range(len(rows) + 1):
        yield from combinations(rows, n)


def separation():
    # Inspect all 64 subsets, including the empty one, independently of the proofs.
    valid = set(ROWS)
    require(valid == {bits((e, u, f)) for e, u, f in product((False, True), repeat=3) if not f or u},
            "Unexpected admissible domain")
    separating = []
    for subset in subsets(ROWS):
        distinguishable = len(set(signatures(subset))) == 5
        require(distinguishable == set(ROWS[:3]).issubset(subset), "Incorrect separating subset")
        if distinguishable:
            separating.append(subset)
    require(len(separating) == 8 and separating[0] == ROWS[:3], "Unexpected minimum")
    require(signatures(ROWS[:3]) == ["110", "000", "010", "111", "011"], "Protocol signatures")
    return dict(rows=list(ROWS[:3]), signatures=signatures(ROWS[:3]), subsets=2**len(ROWS),
                separating=len(separating), shortest=[list(s) for s in separating if len(s) == 3])


def grid():
    """Include equality at each observation and changes on either side of both cut-offs.

    Diagnostic rows also include grants after upload, and other regimes.
    They are not proposed filings or histories of particular productions.
    """
    for start, filed in product(timing.neighbours(START), timing.neighbours(FILING)):
        for upload in (LAST + DAY, EARLY, filed - DAY, filed):
            # Include boundary neighbours for both representations of an ending.
            # For instance, to put the first inactive day one day before LAST,
            # the inclusive interval must have begun by LAST minus two days.
            anchors = {t for day in (LAST, upload, filed) for t in timing.neighbours(day)}
            nearby = sorted(anchors | {t - DAY for t in anchors})
            for effective in nearby:
                base = timing.Facts(start, LAST, filed, filed, effective, "none", None,
                                    False, "pre", "interim", True, "open")
                yield base, upload
                for through in nearby:
                    if through >= effective:
                        for event in ("expiry", "supersession"):
                            yield replace(base, on=through + DAY, event=event), upload


def compare(facts, upload):
    facts.check(worked=True)
    require(facts.end < upload <= facts.filed and facts.phase == "pre" and facts.certificate == "interim"
            and facts.accompanies and facts.completion == "open" and facts.event in ("none", "expiry", "supersession"),
            "Calendar outside the replay schema")
    observed = observations(facts, upload)
    passes = checks(*observed)
    prior = timing.evaluate(facts)
    require((prior["atEnd"], prior["atFiling"]) == (observed[0], observed[2]), "Earlier observations")
    if prior["regime"] == "transition":
        require(prior["dateTest"] == prior["survives"] == passes[0], "First column disagrees with timing")
    if facts.effective <= upload:
        require(bits(observed) in ROWS, "Unexpected gap in one interval")
    values = (facts.start, facts.end, facts.effective, upload, facts.filed)
    wire = ["C", *(str(d.toordinal()) for d in values), str(timing.EVENTS.index(facts.event)),
            str(facts.on.toordinal() if facts.on else 0)]
    answer = [bits(observed), bits(passes), prior["regime"], bits([prior["dateTest"]]), bits([prior["survives"]])]
    return ",".join(wire), ",".join(answer)


def report():
    require((START, FILING) == (timing.LAST_START, timing.ASSENT), "Changed boundary in timing")
    requests, answers = [], []
    digest = sha256()

    def add(row):
        request, answer = row
        requests.append(request + "\n")
        answers.append(answer + "\n")
        digest.update(f"{request}={answer}\n".encode())
        return answer.split(",")

    for triple in product((False, True), repeat=3):
        add(("B," + ",".join(bits(triple)), bits(triple) + "," + bits(checks(*triple))))
    pairs = examples()
    for facts, upload in pairs:
        add(compare(facts, upload))

    # An upload date is a new assumption, absent from the prior examples.
    earlier = timing.worked()
    history = {}
    for key in ("grant-before", "grant-after", "expiry-before", "expiry-transition", "expiry-ordinary",
                "replaced-before", "replaced-ordinary"):
        facts = earlier[key]
        pattern, columns, regime, limb, survives = add(compare(facts, EARLY))
        history[key] = dict(pattern=pattern, first=columns[0] == "1", regime=regime,
                            dateTest=limb == "1", survives=survives == "1")
        if key.startswith("expiry-"):
            older = replace(facts, effective=GAME)
            require(timing.evaluate(older) == timing.evaluate(facts), "Earlier grant changed " + key)
            require(add(compare(older, EARLY)) == [pattern, columns, regime, limb, survives], "Grant replay")
    require(replace(earlier["expiry-transition"], effective=GAME) == pairs[0][0] == pairs[1][0],
            "Expiry examples no longer match the earlier timing study")

    counts, regimes = Counter(), Counter()
    late = 0
    for facts, upload in grid():
        pattern, _, regime, _, _ = add(compare(facts, upload))
        counts[pattern] += 1
        regimes[regime] += 1
        late += facts.effective > upload
    require(set(counts) == set(ROWS) | {"001"}, "Grid should include late grants but no interruptions")
    summary = dict(separation=separation(), examples=len(pairs), truth_rows=8, earlier=history,
                   earlier_upload=EARLY.isoformat(), earlier_grant_repeats=3,
                   grid=dict(rows=sum(counts.values()), patterns=dict(sorted(counts.items())),
                             regimes=dict(sorted(regimes.items())), grants_after_upload=late),
                   trace_rows=len(requests), trace_sha256=digest.hexdigest())
    return summary, "".join(requests), "".join(answers)
