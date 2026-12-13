"""Derive dated examples and a line-by-line oracle without invoking Lean."""

import csv
import re
from collections import Counter
from datetime import date, datetime, time
from io import StringIO
from itertools import product
from runpy import run_path

from proofs import require
from sources import DAY, FIRST, LAST, RESEARCH, SPECIAL, digest, unique

END = date(2026, 9, 30)
TIMES = (time(0, 1), time(16, 29, 59), time(16, 30), time(23, 59))
METHODS = ("post", "exchange", "delivery", "fax", "electronic", "personal")
CALENDARS = ("uk", "england_wales", "without_june_15")
COLUMNS = (
    "trigger_date",
    "post_non_claim",
    "post_claim",
    "email_162959",
    "email_163000",
    "eir_uk_day_40",
    "eir_uk_day_41",
    "eir_ew_only_day_40",
    "eir_no_scottish_special_day_40",
    "late_calendar_dates_with_40_elapsed",
)
# The Practice Direction supplies weekdays and circumstances but no fixed year.
# Assign actual 2025 dates and specific times without changing those facts.
PRACTICE = (
    (
        "post",
        "2025-01-06",
        "12:00",
        "2025-01-08",
        "first class post) on a Monday",
        "following Wednesday",
    ),
    ("exchange", "2025-01-10", "12:00", "2025-01-13", "at the DX on a Friday", "following Monday"),
    ("fax", "2025-01-11", "12:00", "2025-01-13", "sent by fax on a Saturday", "following Monday"),
    (
        "personal",
        "2025-01-12",
        "12:00",
        "2025-01-13",
        "before 4.30p.m. on a Sunday",
        "next day (Monday",
    ),
    (
        "delivery",
        "2025-04-17",
        "16:31",
        "2025-04-22",
        "Thursday (a business day) before Good Friday",
        "following Tuesday",
    ),
    (
        "post",
        "2025-05-05",
        "12:00",
        "2025-05-07",
        "on a bank holiday Monday",
        "following Wednesday",
    ),
)


def open_day(d, holidays):
    return d.weekday() < 5 and d not in holidays


def observed(trigger, holidays, length):
    """Finite window with the trigger at index one, for fax and same-day cases."""
    bits = "".join(
        "1" if FIRST <= d <= LAST and open_day(d, holidays) else "0"
        for d in (trigger + (i - 1) * DAY for i in range(length))
    )
    return bits, [i for i, bit in enumerate(bits) if bit == "1"]


def service(working, method, at, sent):
    # Work with qualifying date indices and choose by their order, including the
    # target date. Day 1 is the event. Day 3 is the second calendar date after.
    if method in ("post", "exchange"):
        return next(i for i in working if i >= 3)
    if 1 in working and at < time(16, 30):
        return 1
    return next(i for i in working if i > (sent if method == "fax" else 1))


def seconds(at):
    return at.hour * 3600 + at.minute * 60 + at.second


def event_rows(d, holidays, old, extra=()):
    bits, working = observed(d, holidays, 10)
    claim = [i for i in working if i > 1][1]
    specs = [
        (mode, at, sent)
        for mode, at in product(METHODS, TIMES)
        for sent in ((0, 1) if mode == "fax" else (1,))
    ]
    rows = []
    for mode, at, sent in [*specs, *extra]:
        event = datetime.combine(d, at)
        transmitted = d + (sent - 1) * DAY
        index = service(working, mode, at, sent)
        expected = d + (index - 1) * DAY
        args = mode, event, transmitted
        require(
            old["original_date"](*args) == old["draft_date"](*args) == expected,
            f"Original service comparison failed at {args}",
        )
        key = d.toordinal()
        rows.append(
            (f"S,{key},{bits},{mode},{seconds(at)},{sent}", f"{key},{index},{index},{claim}")
        )
    return rows, tuple(
        d + (i - 1) * DAY
        for i in (
            service(working, "post", TIMES[0], 1),
            claim,
            service(working, "electronic", TIMES[1], 1),
            service(working, "electronic", TIMES[2], 1),
        )
    )


def practice_examples(text, holidays):
    paragraphs = re.split(r"10\.[2-7] Example [1-6] ", text)[1:]
    cases = []
    for i, (record, paragraph) in enumerate(zip(PRACTICE, paragraphs, strict=True), 2):
        mode, start, at, end, facts, outcome = record
        require(facts in paragraph and outcome in paragraph, f"Check PD 6A para 10.{i}")
        d = date.fromisoformat(start)
        bits, working = observed(d, holidays, 10)
        result = service(working, mode, time.fromisoformat(at), 1)
        require(
            (d + (result - 1) * DAY).isoformat() == end and bits[result] == "1",
            f"Failed example in PD 6A para 10.{i}",
        )
        cases.append(
            {"paragraph": f"10.{i}", "method": mode, "event": start + "T" + at, "deemed": end}
        )
    return cases


def review_row(d, label, holidays, original):
    """Rank ordered working dates. Separately test each intervening calendar date."""
    bits, working = observed(d, holidays, 80)
    following = [i for i in working if i > 1]
    d39, d40, d41 = following[38:41]
    total, late, codes = 0, [], {}
    for i in range(1, d41 + 1):
        before = total
        if i > 1 and bits[i] == "1":
            total += 1
        due_test = i <= d40
        strict_test = before < 40
        elapsed_test = total <= 40
        require(due_test == strict_test, f"Bad count at {d}, {i}")
        if elapsed_test != due_test:
            require(
                total == before == 40 and bits[i] == "0" and i > d40,
                "Unexpected elapsed-day discrepancy",
            )
            late.append(i)
        if original:
            # Reuse the two old predicates unchanged. Control all non-time facts.
            # Put the same count first in the applicant field, then the authority field.
            for application, notification in ((total, 0), (0, total)):
                case = original["Review"](
                    True,
                    application,
                    notification,
                    False,
                    True,
                    False,
                    False,
                    (False, False, False),
                )
                source, draft = original["source_review"](case), original["draft_review"](case)
                require(
                    source == draft and bool(source) != elapsed_test, "Original predicates drifted"
                )
        codes[i] = "".join("1" if yes else "0" for yes in (due_test, strict_test, elapsed_test))
    require(total == 41 and late == list(range(d40 + 1, d41)), "Wrong dates after day 40")
    targets = [1, 2, d39, *range(d40, d41 + 1)]
    key = 10 * d.toordinal() + CALENDARS.index(label)
    row = f"R,{key},{bits}", ",".join([str(key), str(d40), str(d41), *(codes[i] for i in targets)])
    return row, d + (d40 - 1) * DAY, d + (d41 - 1) * DAY, len(targets), d41


def distributions(days):
    gaps = {
        "claim_after_post": [(r[2] - r[1]).days for r in days],
        "ew_only_early_by": [(r[5] - r[7]).days for r in days],
        "without_special_early_by": [(r[5] - r[8]).days for r in days],
        "late_with_40_elapsed": [r[9] for r in days],
    }
    out = {"start": days[0][0].isoformat(), "end": days[-1][0].isoformat(), "starts": len(days)}
    for name, values in gaps.items():
        require(min(values) >= 0, "A supposedly stricter calendar shortened a period")
        out[name] = {str(k): v for k, v in sorted(Counter(values).items())}
    return out


def transcript(rows):
    require(len({k for k, _ in rows}) == len(rows), "Duplicate replay input")
    return digest("".join(f"{key}\t{answer}\n" for key, answer in rows).encode("ascii"))


def csv_bytes(days):
    out = StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    require(all(re.fullmatch("[a-z][a-z_0-9]*", name) for name in COLUMNS), "Unsafe CSV header")
    writer.writerow(COLUMNS)
    for row in days:
        require(
            len(row) == len(COLUMNS)
            and all(type(d) is date for d in row[:-1])
            and type(row[-1]) is int
            and row[-1] >= 0,
            "Expected only dates and a non-negative count",
        )
        writer.writerow(row)
    return out.getvalue().encode("ascii")


def control_cases(cases, uk, days):
    records = {}
    for key, (trigger, action) in cases.items():
        row = unique((r for r in days if r[0] == trigger), key)
        total = sum(open_day(trigger + i * DAY, uk) for i in range(1, (action - trigger).days + 1))
        records[key] = {
            "requested": trigger.isoformat(),
            "response": action.isoformat(),
            "working_days": total,
            "ceiling": row[5].isoformat(),
            "in_time": action <= row[5],
        }
    require(
        records["bromley"]["working_days"] == 39 and records["bromley"]["in_time"],
        "Reassess the Bromley findings",
    )
    require(
        records["yorkshire"]["working_days"] == 63 and not records["yorkshire"]["in_time"],
        "Reassess the East Riding findings",
    )
    return records


def compare(calendars, cases, pd):
    initial = run_path(str(RESEARCH / "work/verify_rules.py"))
    original = run_path(str(RESEARCH / "information/test_refactors.py"))
    uk = set.union(*calendars.values())
    local = calendars["england-and-wales"]
    without_special = uk - {SPECIAL}
    # This modifies the isolated copy's calendar, not the original module or its predicates.
    initial["HOLIDAYS"].clear()
    initial["HOLIDAYS"].update(local)
    practice = practice_examples(pd, local)
    old_cases = list(original["review_cases"]())
    require(
        len(old_cases) == 6144
        and all(
            original["source_review"](case) == original["draft_review"](case) for case in old_cases
        ),
        "The original count-based grid changed",
    )
    services, reviews, dates = [], [], []
    replay_actions = original_actions = 0
    for offset in range((END - FIRST).days + 1):
        d = FIRST + offset * DAY
        extra = [
            (method, time.fromisoformat(t), 1)
            for method, start, t, *_ in PRACTICE
            if start == d.isoformat()
        ]
        rows, service_dates = event_rows(d, local, initial, extra)
        services.extend(rows)
        row, day40, day41, n, actions = review_row(d, "uk", uk, original)
        reviews.append(row)
        replay_actions += n
        original_actions += actions
        row, local40, _, n, _ = review_row(d, "england_wales", local, None)
        reviews.append(row)
        replay_actions += n
        if d.year == 2026:
            row, no_special, next_day, n, _ = review_row(
                d, "without_june_15", without_special, None
            )
            reviews.append(row)
            replay_actions += n
            require(
                day40 == (next_day if d < SPECIAL <= no_special else no_special),
                "Expected exactly one lost working date",
            )
        else:
            require(day41 < SPECIAL, "Special holiday reached by an earlier window")
            no_special = day40
        require(
            (service_dates[1] == service_dates[0]) == open_day(d + DAY, local),
            "Wrong claim form gap",
        )
        require(day41 <= LAST, "An example escapes the observed period")
        dates.append(
            (d, *service_dates, day40, day41, local40, no_special, (day41 - day40).days - 1)
        )
    require(len(dates) == 638 and dates[-1][0] == END, "Changed date grid")
    data = csv_bytes(dates)
    record = {
        "periods": [
            distributions([r for r in dates if r[0].year == year]) for year in [2025, 2026]
        ],
        "service": {
            "rows": len(services),
            "transcript_sha256": transcript(services),
            "practice": practice,
        },
        "review": {
            "windows": len(reviews),
            "actions": replay_actions,
            "original_count_cases": len(old_cases),
            "uk_calendar_actions": original_actions,
            "transcript_sha256": transcript(reviews),
            "decisions": control_cases(cases, uk, dates),
        },
        "dates_sha256": digest(data),
    }
    return record, services + reviews, data
