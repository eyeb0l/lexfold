"""Check a separate reading of seven unchanged 2025 draft comparisons. Offline."""
from __future__ import annotations

import argparse
import csv
from datetime import date, datetime, time, timedelta
import importlib.util
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("second_reading_sources", HERE / "sources.py")
src = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(src)
R = src.RESEARCH
require = src.require
read = src.read
digest = src.digest
ONE = timedelta(days=1)
RECORD = HERE / "results.json"
NOTES = HERE / "review.json"
DRAFTS = {
    "TX-D1": ("work", "fbd12aabbaf27cce8105460e424b4ad61cc3931b392e344b1344fc5b866ef46c"),
    "CJ-D1": ("work", "82bb309fc2b20215d5b43440ad3317d04081a2a616cd20d4cb15b9e11ec054b5"),
    "DR-INF-01": ("information", "2bebefefaa4759287575d8f393e02cc0c23c03781cdaa17bb841a6af155f717f"),
    "DR-CON-01": ("information", "682cf17ac197648f80a67d362a67b7f7b5204df93475c89c5062b444a2536005"),
    "HOU-D1": ("housing", "452db5695fa95b431a4d16b0afe4d8f9cdb5aa032991880810947ff1f422b0d1"),
    "PLN-D1": ("housing", "cf8b1539650965d63e3d0975ea14062eb6bec7cc131401bc58efce4bb39e6ae4"),
    "DR-SENT-01": ("institutions", "682fe8ae2c0980244d77d69918936c3f4cc09df3d261328d175492da82440dee"),
}
EDITS = {
    "CJ-D1": ("service on the person", "service of the document personally in accordance with rule 6.22"),
    "DR-INF-01": ("about the failure", "in relation to the request"),
}
# Keep key observations tied to the prose as well as to the result file.
EXAMPLES = {
    "TX-D1": ("£5,000", "£4,100", "£900", "£4,000", "£1,000"),
    "CJ-D1": ("4.29 pm", "14 March 2025", "4.30 pm", "Monday 17 March", "junior employee"),
    "DR-INF-01": ("6 January 2025", "7 January", "4 March", "working day 41", "day 40"),
    "DR-CON-01": ("23 February", "29 February", "4 March", "12 March", "11 March", "8 March"),
    "HOU-D1": ("16 March 2024", "17 March", "15 March", "21 March", "14 April"),
    "PLN-D1": ("1 May 2025", "10 am", "10.01 am", "9.59 am", "2 June"),
    "DR-SENT-01": ("13 and 14 April 2020", "1 December 2020", "table 2", "£21", "table 1", "£16"),
}


def original(draft):
    folder, _ = DRAFTS[draft]
    rows = read(R / folder / "data.json")["drafts"]
    return src.one((r["text"] for r in rows if r["id"] == draft), draft)


def inspect_draft(draft, wording, note):
    pin = digest(wording.encode())
    require(pin == DRAFTS[draft][1], f"Changed draft {draft}")
    fields = {"title", "finding", "evidence", "recommendation", "sources"}
    if draft in EDITS:
        fields.add("replacement")
    require(set(note) == fields and all(note.values()), f"Wrong fields {draft}")
    require(note["finding"] == ("Amend the draft" if draft in EDITS else "Add a test"), draft)
    require("\n\n" in note["evidence"] and all(t in note["evidence"] for t in EXAMPLES[draft]),
            f"Check worked example {draft}")
    record = {"original_sha256": pin}
    if draft in EDITS:
        old, new = EDITS[draft]
        require(wording.count(old) == 1, f"Ambiguous substitution {draft}")
        require(note["replacement"].endswith(f"for “{old}” substitute “{new}”."), f"Proposed words {draft}")
        changed = wording.replace(old, new)
        require(changed.count(new) == wording.count(new) + 1, f"Unapplied change {draft}")
        record.update(illustrative_edit_sha256=digest(changed.encode()))
    return record


def adjusted(in_year, previous, later):
    """Whole pounds here. The original two gate functions take pence."""
    require(0 <= previous <= in_year and later >= 0, "Inconsistent PAYE figures")
    return in_year - previous + later


def tax(work):
    records = []
    for previous, later, expected in ((0, 0, False), (100, 0, True), (100, 100, False)):
        counted = adjusted(4100, previous, later)
        passes = 5000 - counted >= max(1000, 5000 // 5)
        require(passes == expected and all(work[fn](500000, counted * 100) == expected
                for fn in ("old_gate", "restated_gate")), "Tax threshold disagreement")
        records.append(dict(previous=previous, later=later, counted=counted, excess=5000-counted,
                            thresholds=passes))
    return dict(assessed_pounds=5000, collected_pounds=4100, cases=records)


def holidays(calendar):
    require(set(calendar) == {"england-and-wales", "scotland", "northern-ireland"}, "Incomplete UK calendar")
    dates = {}
    for area, data in calendar.items():
        require(data["division"] == area, "Regional calendar mismatch")
        dates[area] = {date.fromisoformat(event["date"]) for event in data["events"]}
        require(date(2025, 1, 1) in dates[area], "Check calendar year")
    return dates


def nth_workday(start, exclusions, count=40):
    # Used only in Jan–Mar 2025. Christmas Day and Good Friday cannot intervene.
    require(count > 0 and date(2025, 1, 1) <= start <= date(2025, 3, 14), "Outside worked dates")
    d = start
    while count:
        d += ONE
        require(d <= date(2025, 3, 31), "Truncated working calendar")
        count -= int(d.weekday() < 5 and d not in exclusions)
    return d


def review(info, areas):
    united = set.union(*areas.values())
    with (R / "models/clocks/dates.csv").open(encoding="utf-8") as stream:
        previous = {r["trigger_date"]: r for r in csv.DictReader(stream)}
    action = date(2025, 3, 4)
    rows = []
    for day, expected in ((6, 41), (7, 40)):
        trigger = date(2025, 1, day)
        end = nth_workday(trigger, united)
        table = previous[trigger.isoformat()]
        require(end.isoformat() == table["eir_uk_day_40"]
                and nth_workday(trigger, united, 41).isoformat() == table["eir_uk_day_41"],
                "Existing EIR calendar disagrees")
        require(nth_workday(trigger, united, expected) == action, "Review day")
        for sooner in (False, True):
            # The old checks receive a finding of valid representations. This input
            # models the second message alone only when the first did not qualify.
            case = info["Review"](True, 1, expected, sooner, True, False, False, (False,) * 3)
            errors = {"time to notify"} if action > end or sooner else set()
            require(info["source_review"](case) == info["draft_review"](case) == errors,
                    "Recheck the review obligations")
            rows.append(dict(receipt=trigger.isoformat(), day_40=end.isoformat(),
                             reply_day=expected, earlier_possible=sooner, late=bool(errors)))
    return dict(reply=action.isoformat(), controls=rows)


def personal(when, qualifies, exclusions):
    if qualifies is None:
        return "check recipient"
    if not qualifies:
        return "no date by this route"
    d = when.date()
    if when.time() < time(16, 30) and d.weekday() < 5 and d not in exclusions:
        return d.isoformat()
    return nth_workday(d, exclusions, 1).isoformat()


def service(work, areas):
    london = areas["england-and-wales"]
    first = datetime(2025, 3, 14, 16, 29)
    later = first + timedelta(minutes=1)
    check = date(2025, 3, 17)
    require(check not in london and check in areas["northern-ireland"], "Regional holiday contrast")
    answers = []
    for minute, valid, expected in (
        (first, True, "2025-03-14"), (later, True, "2025-03-17"),
        (first, False, "no date by this route"), (first, None, "check recipient"),
    ):
        actual = personal(minute, valid, london)
        require(actual == expected, "Recipient or time")
        raw = [work[fn]("personal", minute, None).isoformat() for fn in ("original_date", "draft_date")]
        require(raw[0] == raw[1] == ("2025-03-14" if minute == first else "2025-03-17"), "CPR time")
        answers.append(dict(event=minute.isoformat(), qualifying_recipient=valid,
                            clock_if_valid=raw[0], result=actual))
    return answers


def short_deadline(original_end, request, receipt):
    if receipt is None:
        return None
    require(request <= receipt and request <= original_end, "Invalid repair sequence")
    return max(receipt + 7 * ONE, original_end + (receipt - request) + ONE)


def repairs(info):
    trigger = date(2024, 1, 31)
    end = trigger + 30 * ONE
    request = date(2024, 2, 23)
    received = date(2024, 3, 4)
    collection = date(2024, 2, 29)
    as_of = date(2024, 3, 1)
    seen = []
    for available in (collection, None):
        attempted = available is not None and available <= as_of
        seen.append(dict(available=available.isoformat() if available else None,
                         attempt=attempted, short_term=short_deadline(end, request, None)))
    require(seen[0]["attempt"] and not seen[1]["attempt"], "Attempt distinction")
    cases = []
    for receipt, expected in ((None, None), (collection, date(2024, 3, 8)), (received, date(2024, 3, 12))):
        limit = short_deadline(end, request, receipt)
        inputs = (30, (request-trigger).days, (receipt-trigger).days if receipt else None)
        prior = [info[fn](*inputs) for fn in ("source_rejection_limit", "draft_rejection_limit")]
        require(limit == expected and prior == [(limit-trigger).days if limit else None] * 2, "Repair clock")
        cases.append(dict(receipt=receipt.isoformat() if receipt else None,
                          limit=limit.isoformat() if limit else None))
    require((received-request).days + 1 == 11 and received + 7*ONE == date(2024, 3, 11), "Inclusive pause")
    return dict(as_of=as_of.isoformat(), at_review=seen, arithmetic=cases)


def holding_case(paid, agreement):
    # Hypothetical fixtures exclude variations, earlier rejection and paras 8–12.
    require(paid <= agreement, "Deposit received after agreement")
    deadline = paid + 14 * ONE
    if agreement == deadline:
        return "review the deadline itself"
    return (deadline + 6 * ONE).isoformat() if agreement > deadline else None


def housing(place):
    agreement = date(2024, 3, 16)
    reached = agreement + 29 * ONE
    require(reached == date(2024, 4, 14), "Deposit day 30")
    rows = []
    for day, exposure in ((3, None), (1, "2024-03-21")):
        paid = date(2024, 3, day)
        end = holding_case(paid, agreement)
        require(end == exposure, "Independent repayment route")
        for cutoff, amount in ((reached-ONE, 0), (reached, 12000)):
            old = place["housing"](2, 1, 1, 1, paid.toordinal(), agreement.toordinal(), 12000,
                                   0, cutoff.toordinal())
            require(old.split(",") == [str(agreement.toordinal())]*3 + ["1", str(amount), str(amount)],
                    "Existing conversion calculation")
        rows.append(dict(holding=paid.isoformat(), deadline=(paid + 14*ONE).isoformat(),
                         paragraph_4c_end=end, paragraph_7_date=agreement.isoformat(),
                         day_30=reached.isoformat()))
    return rows


def written_route(notice, reply, start):
    if reply is None:
        return "check sequence"
    return notice < reply < start


def planning(place):
    grant, notice = datetime(2025, 5, 1), datetime(2025, 5, 30, 10)
    switch, start = datetime(2025, 6, 1), datetime(2025, 6, 2)
    rows = []
    for minutes in (-1, 1):
        when = notice + timedelta(minutes=minutes)
        require(grant < min(when, notice) and max(when, notice) < switch < start, "Version dates")
        expected = written_route(notice, when, start)
        # Ordered integers preserve the order of events even on a single date.
        sequence = sorted([grant, notice, when, switch, start])
        g, n, t, s, b = (sequence.index(d) + 1 for d in (grant, notice, when, switch, start))
        raw = place["planning"](1, b, 1, 1, g, n, 1, 2, 0, 0, 0, 1, 1, t, 1, 1, s)
        require(raw.split(",") == [str(int(expected))]*5 + ["1", "0"], "Written route and saving")
        rows.append(dict(statement=when.isoformat(), condition_met=expected))
    require([x["condition_met"] for x in rows] == [False, True], "Chronology")
    return dict(notice=notice.isoformat(), works=start.isoformat(), cases=rows,
                date_only=written_route(notice, None, start))


def surcharge(records, prices):
    # Only the two stipulated conditional discharges dealt with together on 2 December.
    require(sorted(day for day, _ in records) == [13, 14], "Wrong group of April 2020 offences")
    ages = [age for day, age in sorted(records)]
    if ages not in ([18, 18], [17, 18]):
        raise ValueError("Outside the age comparison")
    table = "2" if all(age >= 18 for age in ages) else "1"
    return dict(table=int(table), pounds=prices[table])


def convictions(receipts):
    earlier = read(R / "models/convictions/results.json")["sources"]
    schedules = earlier["schedules"]
    require(earlier["draft_sha256"] == DRAFTS["DR-SENT-01"][1], "Convictions comparison pin")
    prices = receipts["prices"]["tables"]
    require(prices == {"1": 16, "2": 21} and schedules[0]["pounds"] == prices["2"], "2019 entries")
    require(schedules[0]["start"] == "2019-06-28" and schedules[1]["start"] == "2020-04-14",
            "Saved edition")
    rows = []
    for age in (18, 17):
        group = [(13, age), (14, 18)]
        for ordering in (group, group[::-1]):
            dates = [date(2020, 4, d) for d, _ in ordering]
            vintage = max(s["start"] for s in schedules if date.fromisoformat(s["start"]) <= min(dates))
            amount = surcharge(ordering, prices)
            require(vintage == "2019-06-28" and amount["pounds"] == (21 if age == 18 else 16),
                    "Disposal comparison")
            rows.append(dict(april_day_and_age=[list(x) for x in ordering], version=vintage, **amount))
    return rows


def replay():
    notes = read(NOTES)
    require(set(notes) == set(DRAFTS), "Draft list changed")
    drafts = {key: inspect_draft(key, original(key), note) for key, note in notes.items()}
    receipts, calendar = src.evidence()
    src.check_citations(notes, receipts)
    areas = holidays(calendar)
    work = runpy.run_path(str(R / "work/verify_rules.py"))
    info = runpy.run_path(str(R / "information/test_refactors.py"))
    place = runpy.run_path(str(R / "models/place/experiments.py"))
    cases = {"TX-D1": tax(work), "CJ-D1": service(work, areas), "DR-INF-01": review(info, areas),
             "DR-CON-01": repairs(info), "HOU-D1": housing(place), "PLN-D1": planning(place),
             "DR-SENT-01": convictions(receipts)}
    for key, record in drafts.items():
        record.update(cases=cases[key], sources=src.GROUPS[key])
    return dict(review_sha256=digest(NOTES.read_bytes()), baseline="2025-01-01",
                drafts=drafts, sources=receipts)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record", action="store_true", help="replace the separate local results after review")
    args = cli.parse_args()
    report = replay()
    if args.record:
        RECORD.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    else:
        require(report == read(RECORD), "Changed evidence, review or calculations. Inspect the differences.")
    print(f"{len(report['drafts'])} unchanged drafts, {len(report['sources'])} sources, "
          f"{len(EDITS)} illustrative repairs, offline examples agree.")


if __name__ == "__main__":
    main()
