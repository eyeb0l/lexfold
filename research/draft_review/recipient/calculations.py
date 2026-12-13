"""Two clocks after valid service. Classification of the recipient is supplied."""

from collections import Counter
from csv import DictReader
from datetime import date, datetime, time, timedelta
import gzip
import json

from readings import HERE, require

RESEARCH = HERE.parents[1]
CLOCKS = RESEARCH / "models/clocks"
DAY = timedelta(days=1)
EARLY, LATE = time(16, 29, 59), time(16, 30)


def calendar():
    data = json.loads(gzip.decompress((CLOCKS / "evidence/calendar.json.gz").read_bytes()))
    return frozenset(date.fromisoformat(row["date"]) for row in data["england-and-wales"]["events"])


def working(day, holidays):
    require(2023 <= day.year <= 2026, "Outside the example calendars")
    return day.weekday() < 5 and day not in holidays


def following(day, holidays):
    require(2023 <= day.year <= 2026, "Outside the example calendars")
    while True:
        day += DAY
        if working(day, holidays):
            return day


def claim(step, holidays):
    """Ordinary domestic claim form. The relevant step has been completed."""
    return following(following(step, holidays), holidays)


def personal(event, role, holidays):
    """Other document. Mandatory personal service, only route, no contrary order."""
    if role is None:
        return "check recipient"
    if role is False:
        return "no date by this route"
    require(role is True, "Supply a classification, not a job title")
    day = event.date()
    if event.time() < LATE and working(day, holidays):
        return day.isoformat()
    return following(day, holidays).isoformat()


def bank(holidays):
    # Dates of delivery and request appear in the evidence at [90]–[91].
    # The result under rule 10.3(1)(b) is conditional. The no-particulars-to-
    # follow assumption does not come from the judgment.
    step, request, entry = date(2023, 9, 14), date(2023, 9, 29), date(2023, 11, 7)
    deemed = claim(step, holidays)
    end = deemed + 14 * DAY
    naive = step + 14 * DAY
    require(working(end, holidays) and working(naive, holidays), "Check court opening")
    require((deemed, end, naive) == (date(2023, 9, 18), date(2023, 10, 2), date(2023, 9, 28))
            and naive < request < end < entry, "Revisit the September request")
    return {key: val.isoformat() for key, val in {
        "step": step, "first_business_day": following(step, holidays), "deemed": deemed,
        "request": request, "entry": entry, "acknowledgment_if_ordinary": end,
        "counting_from_delivery_instead": naive,
    }.items()}


def march(holidays, earlier):
    samples = []
    friday = date(2025, 3, 14)
    for role in (True, False, None):
        for at in (time(16, 29), LATE):
            instant = datetime.combine(friday, at)
            samples.append(dict(event=instant.isoformat(), qualifying_recipient=role,
                                clock_if_valid=personal(instant, True, holidays),
                                result=personal(instant, role, holidays)))
    require(earlier == [samples[i] for i in (0, 1, 2, 4)], "Earlier CJ-D1 example changed")
    require([row["result"] for row in samples] == [
        "2025-03-14", "2025-03-17", "no date by this route", "no date by this route",
        "check recipient", "check recipient",
    ], "Personal service requires a qualifying recipient")
    return samples


def compare(rows, holidays):
    first = date(2025, 1, 1)
    last = date(2026, 9, 30)
    require(len(rows) == (last - first).days + 1, "Incomplete run")
    counts = [Counter(), Counter()]
    largest = [[], []]
    postal_matches = changed = 0
    for i, row in enumerate(rows):
        day = first + i * DAY
        require(row["trigger_date"] == day.isoformat(), "Out of sequence")
        second = claim(day, holidays)
        require(row["post_claim"] == second.isoformat(), "Claim form date")
        # The original CSV names the particular methods in its examples.
        # The same rules for selecting dates apply to a valid handover.
        for n, (at, key) in enumerate(((EARLY, "email_162959"), (LATE, "email_163000"))):
            event = datetime.combine(day, at)
            ordinary = date.fromisoformat(personal(event, True, holidays))
            require(ordinary.isoformat() == row[key] and ordinary < second, "Check date comparison")
            gap = (second - ordinary).days
            if not counts[n] or gap > max(counts[n]):
                largest[n].clear()
            counts[n][gap] += 1
            if gap == max(counts[n]):
                largest[n].append(day.isoformat())
        changed += row["email_162959"] != row["email_163000"]
        postal_matches += row["post_claim"] == row["post_non_claim"]
    return {
        "from": first.isoformat(), "through": last.isoformat(), "dates": len(rows),
        "cutoff_changes": changed, "equal_postal_dates_in_earlier_study": postal_matches,
        "handover": {at.isoformat(): {
            "by_gap_in_days": {str(k): v for k, v in sorted(counts[i].items())},
            "largest_gap_on": largest[i],
        } for i, at in enumerate((EARLY, LATE))},
    }


def run():
    holidays = calendar()
    previous = json.loads((HERE.parent / "results.json").read_bytes())["drafts"]["CJ-D1"]["cases"]
    with (CLOCKS / "dates.csv").open(encoding="utf-8", newline="") as f:
        table = list(DictReader(f))
    return dict(bank=bank(holidays), march=march(holidays, previous), calendar=compare(table, holidays))
