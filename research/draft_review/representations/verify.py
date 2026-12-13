"""Reconcile the EIR notice with the published calendar. All checks are offline."""
from __future__ import annotations

import argparse
import csv
from datetime import date, timedelta
import gzip
import json
from math import prod
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from records import HERE, MONTHS, URLS, digest, read, require


RESEARCH = HERE.parents[1]
CLOCKS = RESEARCH / "models/clocks"
CHANGES = RESEARCH / "changes/evidence"
DAY = timedelta(days=1)
SOURCES = "44f3d04964ad21fed53ad1e325e8446977fc4a5def0f2d3cf44ec4777950f66e"
RULES = "c6fad5a04b82eb94519286081c069cfa289fa4bae5fc857fc6ca054373757bc2"
LEAN = "611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9"
EDITION = "2025-01-01", "2026-12-01"


def node(xml, key):
    found = xml.findall(f'.//*[@id="{key}"]')
    require(len(found) == 1, "Expected one " + key)
    return found[0]


def plain(el):
    return " ".join("".join(el.itertext()).split())


def paired(manifest, path, edition):
    key = path + "/" + edition
    src = manifest[key]
    url = f"https://www.legislation.gov.uk/{key}/data.xml"
    require(src["file"] == key.replace("/", "-") + ".xml.gz" and
            src["url"] == src.get("resolved", url) == url and src["http"] == 200, key)
    raw = gzip.decompress((CHANGES / src["file"]).read_bytes())
    require(digest(raw) == src["sha256"], "Check legislative capture " + key)
    return ET.fromstring(raw)


def law():
    manifest = read(CHANGES / "manifest.json")
    base = ET.fromstring(gzip.decompress((RESEARCH.parent / "data/raw/uksi-2004-3391.xml.gz").read_bytes()))
    provision = plain(node(base, "regulation-11"))
    heading = "Representations and reconsideration"
    require("when an applicant’s request is received" in plain(node(base, "regulation-12-4-a")),
            "Recheck original receipt test")
    require("providing guidance" in plain(node(base, "regulation-16-1")), "Code's status")
    for edition in EDITION:
        rule = paired(manifest, "uksi/2004/3391/regulation/11", edition)
        require(plain(node(rule, "regulation-11")) == provision, "Recheck changes to regulation 11")
        require(plain(rule.find('.//*[@id="regulation-11"]/../{*}Title')) == heading, "Check heading")
        for n, text in (
            (1, "in relation to the applicant’s request"),
            (1, "if it appears to the applicant"),
            (2, "in writing to the public authority no later than 40 working days"),
            (2, "the date on which the applicant believes"),
            (3, "on receipt of the representations"),
            (4, "as soon as possible and no later than 40 working days after the date of receipt"),
        ):
            require(text in plain(node(rule, f"regulation-11-{n}")), text)
        definitions = paired(manifest, "uksi/2004/3391/regulation/2", edition)
        require("“working day” has the same meaning as in section 10(6)" in
                plain(node(definitions, "regulation-2-1")), "EIR working day")
        require("a Scottish public authority is not" in plain(node(definitions, "regulation-2-3")),
                "Check Scottish exception")
        scotland = paired(manifest, "ssi/2004/520/regulation/16", edition)
        require("20 working days after the date of receipt" in plain(node(scotland, "regulation-16-4")),
                "Check Scottish review")
        act = paired(manifest, "ukpga/2000/36/section/10", edition)
        require("in any part of the United Kingdom" in plain(node(act, "section-10-6")), "UK calendar")
    draft, = [r["text"] for r in read(RESEARCH / "information/data.json")["drafts"] if r["id"] == "DR-INF-01"]
    earlier = read(HERE.parent / "results.json")["drafts"]["DR-INF-01"]
    require(digest(draft.encode()) == earlier["original_sha256"], "Check DR-INF-01")
    amended = draft.replace("about the failure", "in relation to the request")
    require(digest(amended.encode()) == earlier["illustrative_edit_sha256"], "Check clause amendment")
    title = "Representations about failure to comply"
    require(amended.count(title) == 1 and heading not in amended, "Check draft heading")
    return {
        "provision_sha256": digest(provision.encode()),
        "clause_edit_sha256": digest(amended.encode()),
        "with_original_heading_sha256": digest(amended.replace(title, heading).encode()),
    }


def dated(data, source, page, position):
    """One-based occurrence among the page's printed dates, in PDF extraction order."""
    raw = data[source]["selected"][str(page)]["dates"][position - 1]
    day, month, year = raw.split()
    return date(int(year), MONTHS.index(month) + 1, int(day))


def dates(data):
    def at(page, index):
        return dated(data, "warwickshire", page, index)
    first = at(2, 1)
    possible, asked, answer, legal = at(2, 11), at(3, 1), at(3, 8), at(3, 12)
    notified = at(4, 8)
    # The dates in paragraphs 28, 30 and 33–34 independently locate the
    # events selected in paragraph 9. Only the 20 February email is both
    # expressly seeking review and acknowledged the same day in the notice.
    require(first < possible < asked < answer < legal < notified, "Event order")
    require(possible == at(3, 4) and asked == at(3, 3) == at(3, 5) == at(7, 1) ==
            at(7, 3) == at(8, 1), "Messages and acknowledgement")
    require(answer == at(7, 2) and legal == at(3, 13), "Answer and date in Legal")
    require(notified == at(6, 1) == at(7, 4), "Review notification")
    return first, (possible, asked, answer, legal), notified


def holidays():
    data = CLOCKS / "evidence"
    raw = gzip.decompress((data / "calendar.json.gz").read_bytes())
    receipt = read(data / "publications.json")["calendar.json"]
    require(receipt["sha256"] == digest(raw) and receipt["url"] == "https://www.gov.uk/bank-holidays.json",
            "Check calendar receipt")
    regions = json.loads(raw)
    require(set(regions) == {"england-and-wales", "scotland", "northern-ireland"}, "Region missing")
    return {
        date.fromisoformat(e["date"])
        for region in regions.values() for e in region["events"] if e["date"].startswith("2025-")
    }


def days(a, b):
    for n in range((b - a).days + 1):
        yield a + n * DAY


def working(d, closed):
    require(d.year == 2025, "Outside calendar")
    return d.weekday() < 5 and d not in closed


def count(a, b, closed):
    """Working dates after a through b. This count alone cannot test a late weekend."""
    return sum(working(d, closed) for d in days(a + DAY, b))


def step(start, n, closed):
    """Walk forwards from receipt or backwards from notification, excluding the origin."""
    direction = DAY if n > 0 else -DAY
    left = abs(n)
    while left:
        start += direction
        left -= working(start, closed)
    return start


def published(first, actual, closed, source=CLOCKS / "dates.csv"):
    with source.open(encoding="ascii", newline="") as stream:
        records = list(csv.DictReader(stream))
    indexed = {date.fromisoformat(r["trigger_date"]): r for r in records}
    require(len(indexed) == len(records), "Duplicate calendar record")
    checked = 0
    for d in days(first, actual):
        entry = indexed[d]
        for n in (40, 41):
            require(entry[f"eir_uk_day_{n}"] == step(d, n, closed).isoformat(),
                    f"Published calendar mismatch on {d}, day {n}")
        checked += 1
    return checked


def signatures(limits, closed):
    """Fix the four events. Vary the notification only, on or after the last event."""
    require(len(set(limits)) == len(limits) == 4 and tuple(sorted(limits)) == limits, "Check limits")
    windows = []
    for left, right in zip(limits, limits[1:]):
        window = list(days(left + DAY, right))
        windows.append(dict(first=window[0], last=right, dates=len(window),
                            working_dates=sum(working(d, closed) for d in window)))
    return windows


def replay(chronology, closed):
    # The four columns are alternative *inputs* to a timing test. The notice
    # treats only one of these as the trigger. Do not infer status from an email.
    first, candidates, actual = chronology
    limits = tuple(step(t, 40, closed) for t in candidates)
    cutoff = step(actual, -40, closed)
    for d in days(first, actual):
        require((actual <= step(d, 40, closed)) == (d >= cutoff) ==
                (count(d, actual - DAY, closed) < 40), f"Reverse check failed for {d}")
    replies = list(days(candidates[-1], limits[-1] + DAY))
    patterns = {}
    for response in replies:
        outcomes = tuple(response <= last for last in limits)
        require(outcomes == tuple(count(d, response - DAY, closed) < 40 for d in candidates),
                "Counted through the answer instead of strictly between dates")
        patterns[response] = outcomes
    # Count all minimum sets of dates distinguishing the four columns.
    # Each adjacent pair can only differ in its own disjoint interval.
    windows = signatures(limits, closed)
    require(len(set(patterns.values())) == 5, "Unexpected ordering of the response patterns")
    totals = [prod(w[k] for w in windows) for k in ("dates", "working_dates")]
    options = ["earlier_email", "express_request", "initial_response", "in_legal"]
    rows = [
        dict(event=key, date=d, day_40=last, elapsed_to_notification=count(d, actual, closed),
             within_ceiling=actual <= last)
        for key, d, last in zip(options, candidates, limits, strict=True)
    ]
    return {
        "notification": actual, "candidates": rows, "earliest_passing_receipt": cutoff,
        "weekdays_excluded": sorted(h for h in closed if candidates[1] < h <= actual and h.weekday() < 5),
        "receipt_dates_checked": published(first, actual, closed),
        "response_dates_checked": len(replies), "separating_windows": windows,
        "minimum_sets_of_three_dates": totals[0], "working_dates_only": totals[1],
    }


def other_decisions(data):
    def d(source, page, pos):
        return dated(data, source, page, pos)
    # An acknowledgement and a response supply only an upper bound on
    # working days between those events. The actual receipt could be earlier.
    start, finish = d("manchester", 15, 2), d("manchester", 15, 3)
    require((start, finish) == (d("manchester", 3, 4), d("manchester", 3, 5)), "Manchester chronology")
    weekdays = sum(t.weekday() < 5 for t in days(start + DAY, finish))
    require(d("manchester", 15, 1) == d("manchester", 3, 1) < d("manchester", 3, 2) < start,
            "Representations must precede acknowledgement")
    require(d("rhondda", 4, 4) == d("rhondda", 11, 1), "Recheck second complaint")
    require(d("lambeth", 3, 1) == d("lambeth", 7, 1), "Recheck mixed message")
    receipt, letter1, letter2 = [d("upper", 3, n) for n in (1, 2, 3)]
    response, review = d("hse", 3, 1), d("hse", 3, 2)
    told_regulator, told_applicant = d("hse", 4, 1), d("hse", 4, 2)
    require(receipt == d("hse", 2, 2) < response < letter1 == review < letter2 <
            told_regulator < told_applicant, "HSE notice and Upper Tribunal order")
    require((response, review, told_regulator, told_applicant) ==
            (d("upper", 6, 1), d("upper", 6, 2), d("upper", 6, 4), d("upper", 7, 1)),
            "Upper Tribunal chronology")
    require(told_regulator == d("upper", 22, 3) and told_applicant == d("hse", 11, 3),
            "Distinguish reconsideration and notification")
    return {
        "manchester": {"acknowledgement": start, "response": finish, "maximum_working_days": weekdays},
        "ohanlon": {"request": receipt, "first_response": response, "review_requested": review,
                    "letters_first_held": [letter1, letter2], "told_regulator": told_regulator,
                    "told_applicant": told_applicant, "first_letter_after_calendar_days": (letter1 - receipt).days},
    }


def lean_replay(executable):
    """Plug the dated events into the existing formal definitions. No new theorem."""
    executable = executable.resolve()
    version = subprocess.check_output([executable, "--version"], text=True)
    require("version 4.36.0," in version and "commit " + LEAN + "," in version, "Wrong Lean binary")
    rules = (CLOCKS / "Rules.lean").read_bytes()
    require(digest(rules) == RULES, "Check existing Lean clock definitions")
    first, candidates, actual = dates(read(HERE / "sources.json"))
    closed = holidays()
    trials = [(receipt, actual) for receipt in days(first, actual)]
    last_reply = step(candidates[-1], 40, closed) + DAY
    trials.extend((d, a) for d in candidates for a in days(candidates[-1], last_reply))
    # The real notification is in both sets. Execute each input pair once.
    trials = sorted(set(trials))
    end = max(last_reply, step(actual, 40, closed))
    bits = [working(d, closed) for d in days(first, end)]
    rows, expected = [], []
    for start, action in trials:
        a, b = (start - first).days, (action - first).days
        limit = step(start, 40, closed)
        result = str(action <= limit).lower()
        rows.append(f"({a},{b})")
        expected.append(f"{a},{b},{(limit-first).days},{result},{result}")
    driver = """
open Lexfold.Clocks

def main : IO Unit := do
  let bits : List Bool := __CALENDAR__
  let cases : List (Nat × Nat) := [__PAIRS__]
  for (t, a) in cases do
    let limit := Review.ordinal (first bits) t 40
    unless max a limit < bits.length do throw (IO.userError "exhausted calendar")
    let old := Review.source (first bits) t a
    let new := Review.draft (weekday bits) t a
    IO.println s!"{t},{a},{limit},{old},{new}"
"""
    driver = driver.replace("__CALENDAR__", json.dumps(bits)).replace("__PAIRS__", ",".join(rows))
    with TemporaryDirectory() as path:
        source = Path(path) / "Calendar.lean"
        source.write_bytes(rules + driver.encode())
        output = subprocess.check_output([executable, "-DwarningAsError=true", "--run", source.name],
                                         cwd=path, text=True, timeout=60)
    require(output.splitlines() == expected, "Lean calendar replay differs")
    return len(trials)


def check_article(markdown, analysis):
    """Match each published calendar link and both numerical cells to the actual calculation."""
    def display(d):
        return f"{d.day} {MONTHS[d.month - 1]}"

    lines = [line for line in markdown.splitlines() if line.startswith("| [")]
    require(len(lines) == len(analysis["candidates"]), "Check article row count")
    for line, candidate in zip(lines, analysis["candidates"], strict=True):
        receipt, limit = candidate["date"], candidate["day_40"]
        link = f"[{display(receipt)}](calendar.html?date={receipt.isoformat()}#dates)"
        cells = [c.strip() for c in line.strip("|").split("|")]
        expected = [display(limit), "Day " + str(candidate["elapsed_to_notification"])]
        require(cells[0].startswith(link + " ") and cells[1:] == expected,
                f"Check article figures and link for {receipt}")


def results():
    data = read(HERE / "sources.json")
    require({k: v["url"] for k, v in data.items()} == URLS, "Check source addresses")
    require(digest((HERE / "sources.json").read_bytes()) == SOURCES, "Check source records")
    analysis = replay(dates(data), holidays())
    check_article((HERE / "essay.md").read_text(encoding="utf-8"), analysis)
    return {
        "statutes_and_draft": law(), "sources_sha256": SOURCES,
        "warwickshire": analysis, **other_decisions(data),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Write proposed results to a new path instead of comparing")
    parser.add_argument("--lean", type=Path, help="Also replay the dates in the existing Lean definitions")
    args = parser.parse_args()
    if args.lean:
        print(f"Lean agreed for {lean_replay(args.lean)} distinct pairs of dates.")
    output = json.dumps(results(), default=date.isoformat, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        with args.out.open("x", encoding="utf-8") as fp:
            fp.write(output)
    else:
        require(output == (HERE / "results.json").read_text(encoding="utf-8"), "Review changed results")
        print("Checked Warwickshire, the draft, both editions and the supporting chronologies.")
