"""Compute independent calendar expectations and counterexamples for the Lean run."""

from datetime import date, timedelta
from itertools import product
from hashlib import sha256

from records import require

SWITCH = date(2020, 12, 1)
HEARINGS = (date(2020, 11, 30), SWITCH, date(2020, 12, 2), date(2025, 1, 1))
CONVICTIONS = (
    None,
    date(1990, 2, 9),
    *HEARINGS[:3],
    date(2024, 2, 29),
    HEARINGS[-1],
    date(2025, 1, 2),
)
DAYS = (
    date(2019, 6, 28),
    date(2020, 2, 29),
    date(2020, 4, 13),
    date(2020, 4, 14),
    SWITCH,
    date(2022, 6, 15),
    date(2022, 6, 16),
    date(2025, 1, 1),
)

# Each change has an ordinary, closed, correct answer to try to disprove.
# A syntax error, a timeout or a rejected theorem cannot count as a witness.
MUTATIONS = {
    "Save the day the Code began": (
        "if d < codeStart then .preserved act",
        "if d ≤ codeStart then .preserved act",
        "Entry.draft 20201202 (some 20201201) .offence = .notExcluded",
    ),
    "Allow a deemed date to displace the original": (
        "(asNew = true ∧ d < codeStart)",
        "False",
        "Entry.source 20201202 (some 20201130) .offence true = .preserved .offence",
    ),
    "Drop later dealings about a sentence": (
        "if continued then .preserved .sentence",
        "if False then .preserved .sentence",
        "Entry.source 20210101 (some 20201130) .sentence false = .preserved .sentence",
    ),
    "Assume a missing conviction is recent": (
        "| none => .missing\n  else .beforeModel",
        "| none => .notExcluded\n  else .beforeModel",
        "Entry.draft 20210101 none .offence = .missing",
    ),
    "Require every offence to predate a change": (
        "(first::d::ds).any",
        "(first::d::ds).all",
        "Charge.reading 20220616 [20220615] = 1",
    ),
    "Read only the first offence in the file": (
        "(first::d::ds).any",
        "((first::d::ds).take 1).any",
        "Charge.reading 20220616 [20200413] = 0",
    ),
    "Treat the first day of a new rate as saved": (
        "decide (first < boundary)",
        "decide (first ≤ boundary)",
        "Charge.reading 20200414 [] = 1",
    ),
    "Omit the April exception": (
        "if saved april first rest then 0 else 1",
        "1",
        "Charge.reading 20200413 [] = 0",
    ),
    "Always use the last schedule": (
        "if saved june first rest then",
        "if saved june first rest && false then",
        "Charge.reading 20220615 [] = 1",
    ),
}


def serial(day):
    return day.strftime("%Y%m%d") if day else "0"


def classify(day, conviction, act):
    if day < SWITCH:
        return "outside"
    if conviction is None:
        return "unknown"
    if conviction > day:
        return "inconsistent"
    if conviction <= date(2020, 11, 30):
        return "saved-" + act
    return "no-exclusion"


def comparisons(schedules):
    # The independent implementation consults the dated table for *each*
    # offence, then uses the oldest of the applicable versions. This avoids
    # transcribing the nested ifs or the single/multiple split in the proof.
    rows = []
    for h, d, a, b in product(
        HEARINGS, CONVICTIONS, ("offence", "sentence"), ("false", "true")
    ):
        answer = classify(h, d, a)
        rows.append(f"entry,{serial(h)},{serial(d)},{a},{b},{answer},{answer}")
    n_entry = len(rows)
    starts = [date.fromisoformat(s["start"]) for s in schedules]

    def version(day):
        return max(i for i, start in enumerate(starts) if day >= start)

    for x in DAYS:
        for n in range(3):
            for rest in product(DAYS, repeat=n):
                ds = (x, *rest)
                result = min(map(version, ds))
                key = "/".join(map(serial, ds))
                rows.append(f"group,{key},{result},{serial(min(ds))}")
    require(len(set(rows)) == len(rows), "Unexpected duplicate")
    # Check the closed-interval test by visiting each real calendar day
    # between every ordered pair of endpoints, including leap days.
    examined = stable = 0
    for lo, hi in product(DAYS, repeat=2):
        if lo > hi:
            continue
        values = {version(lo + timedelta(days=n)) for n in range((hi - lo).days + 1)}
        require(
            (len(values) == 1) == (version(lo) == version(hi)), "Interval discrepancy"
        )
        examined += 1
        stable += len(values) == 1
    data = "\n".join(rows) + "\n"
    return dict(
        entries=n_entry,
        groups=len(rows) - n_entry,
        intervals=examined,
        stable=stable,
        sha256=sha256(data.encode()).hexdigest(),
    ), data
