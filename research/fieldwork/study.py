"""Private TX-01 allocation, masked safety checks and aggregate analysis. No network I/O."""
from __future__ import annotations

import argparse
from collections import Counter
from csv import reader, writer
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from hmac import digest
from io import StringIO
import json
from pathlib import Path
import re
from secrets import token_bytes
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
ORDERS = ("126354", "231465", "342516", "453621", "564132", "615243")
ARMS = ("sheet", "card")
ASSIGNMENTS = [(form, arm) for form in "AB" for arm in ARMS]
ALLOCATION = ("slot", "packet", "block", "row", "form", "presentation", "order")
FLOW = ("slot", "closure", "allowance")
LOG = ("packet", "file", "event", "seconds", "confidence", "writing")
MARK = ("packet", "file", "decision", "reason", "authority", "premature")
EVENTS = ("submit", "pass", "limit", "stop", "unseen")
TEMPLATE = {"flow": FLOW, "session": LOG, "first": MARK, "second": MARK, "ruling": MARK}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def shuffle(seed, purpose, items):
    """Fisher–Yates. Reject the incomplete final interval before taking a remainder."""
    items = list(items)
    for size in range(len(items), 1, -1):
        attempt = 0
        while True:
            tag = f"TX01-v2/{purpose}/{size}/{attempt}".encode("ascii")
            x = int.from_bytes(digest(seed, tag, "sha256"), "big")
            if x < (1 << 256) // size * size:
                break
            attempt += 1
        i = x % size
        items[i], items[size - 1] = items[size - 1], items[i]
    return items


def plan(seed):
    require(len(seed) == 32, "Expected a 32-byte draw")
    result = []
    for block, row in enumerate(shuffle(seed, "rows", range(1, 7)), 1):
        for form, arm in shuffle(seed, f"block-{block}", ASSIGNMENTS):
            slot = len(result) + 1
            packet = digest(seed, f"TX01-v2/code/{slot}".encode("ascii"), "sha256").hex()[:16]
            result.append((slot, packet, block, row, form, arm, ORDERS[row - 1]))
    require(len({r[1] for r in result}) == 24, "Packet code collision. Stop and log the failed draw.")
    return result


def encode(header, rows=()):
    text = StringIO(newline="")
    out = writer(text, lineterminator="\n")
    out.writerow(header)
    out.writerows(rows)
    return text.getvalue().encode("utf-8")


def create(directory, seed):
    """Create once. Only the allocation command supplies a live seed."""
    require(not directory.resolve().is_relative_to(ROOT), "Keep private data outside the project")
    schedule = encode(ALLOCATION, plan(seed))
    directory.mkdir(mode=0o700, parents=False, exist_ok=False)
    (directory / "draw.bin").write_bytes(seed)
    (directory / "allocation.csv").write_bytes(schedule)
    receipt = sha256(schedule).hexdigest()
    (directory / "draw.sha256").write_text(receipt + "\n", encoding="ascii")
    for stem, header in TEMPLATE.items():
        rows = [(slot, "unused", "") for slot in range(1, 25)] if stem == "flow" else []
        (directory / (stem + ".csv")).write_bytes(encode(header, rows))
    return receipt


def read_table(directory, name):
    header = TEMPLATE[name]
    with (directory / (name + ".csv")).open(encoding="utf-8-sig", newline="") as handle:
        source = reader(handle, strict=True)
        require(next(source, []) == list(header), f"{name} header")
        result = {}
        for line, row in enumerate(source, 2):
            require(len(row) == len(header), f"{name} line {line} width")
            key = tuple(row[:1 if name == "flow" else 2])
            require(key not in result, f"{name} duplicate on line {line}")
            result[key] = tuple(row[len(key):])
        return result


def integer(text):
    require(re.fullmatch(r"0|[1-9][0-9]*", text), "Expected non-negative whole seconds")
    return int(text)


def validate_mark(file, mark, blank):
    decision, reason, authority, premature = mark
    require(decision in {"M", "U", "O", "C"} and {reason, authority, premature} <= {"0", "1"},
            "Invalid mark")
    require(decision != "U" or file[1] != "2", "File 2 cannot be an unnecessary referral")
    require(premature == "0" or (file[1] == "2" and decision == "M"), "Invalid premature flag")
    require(not blank or mark == ("O", "0", "0", "0"), "Marks on blank or unseen file")


@dataclass(frozen=True)
class File:
    name: str
    event: str
    seconds: int | None
    confidence: str
    writing: bool
    decision: str
    reason: str
    authority: str
    premature: str
    first: tuple
    second: tuple

    @property
    def high_error(self):
        return self.decision == "M" and self.confidence == "high"

    @property
    def supported(self):
        return self.decision == "C" and self.reason == self.authority == "1"


@dataclass(frozen=True)
class Session:
    block: int
    arm: str
    form: str
    closure: str
    limit: int | None
    files: tuple[File, ...]
    out_of_order: bool = False

    @property
    def final_time(self):
        return next((f.seconds for f in reversed(self.files) if f.event != "unseen"), None)

    @property
    def complete(self):
        return len(self.files) == 6 and all(f.event == "submit" and f.supported for f in self.files)

    @property
    def decisions(self):
        return {f.name[1]: f.decision for f in self.files}


def check_clock(files, closure, limit):
    seen = [f for f in files if f.event != "unseen"]
    require(seen == files[:len(seen)], "Cannot reveal a file after an unseen file")
    require(all(f.event in {"submit", "pass"} for f in seen[:-1]), "Continued after stopping")
    times = [f.seconds for f in seen if f.seconds is not None]
    require(not times or len(times) == len(seen), "Incomplete clock record")
    if times:
        require(times == sorted(times) and times[-1] <= limit and all(t < limit for t in times[:-1]),
                "Elapsed seconds out of order or outside allowance")
    last = seen[-1].event if seen else None
    if closure == "complete":
        require(len(seen) == 6 and last in {"submit", "pass"}, "Incomplete series of submissions")
    elif closure == "limit":
        require(last == "limit" or (len(seen) < 6 and last in {"pass", "submit"}), "Wrong limit event")
        require(not times or times[-1] == limit, "Limit before allowance elapsed")
    else:
        require(last == "stop" or (len(seen) < 6 and last in {None, "pass", "submit"}), "Wrong stop event")


def load(directory):
    require(not directory.resolve().is_relative_to(ROOT), "Keep private data outside the project")
    schedule = plan((directory / "draw.bin").read_bytes())
    raw = encode(ALLOCATION, schedule)
    require((directory / "allocation.csv").read_bytes() == raw and
            (directory / "draw.sha256").read_text(encoding="ascii") == sha256(raw).hexdigest() + "\n",
            "Allocation changed. Suspend and check the independent receipt.")
    tables = {name: read_table(directory, name) for name in TEMPLATE}
    flow = tables.pop("flow")
    require(list(flow) == [(str(i),) for i in range(1, 25)], "Need all 24 slots in order")
    sessions = []
    unused = False
    for slot, packet, block, _, form, arm, order in schedule:
        closure, allowance = flow[str(slot),]
        require(closure in {"unused", "no_data", "complete", "limit", "stopped"}, "Unknown closure")
        require(not unused or closure == "unused", "Skipped allocation")
        unused = closure == "unused"
        if unused or closure == "no_data":
            require(not allowance, "No allowance for an unused or unretained slot")
            sessions.append(Session(block, arm, form, closure, None, ()))
            continue
        limit = integer(allowance)
        require(limit > 0, "Need a positive allowance")
        expected = [form + n for n in order]
        logged = [file for p, file in tables["session"] if p == packet]
        require(sorted(logged) == sorted(expected), f"Missing case or wrong form in slot {slot}")
        files = []
        for file in logged:
            key = (packet, file)
            require(all(key in tables[n] for n in ("session", "first", "second")),
                    f"Missing case or mark in slot {slot}")
            event, seconds, confidence, writing = tables["session"].pop(key)
            require(event in EVENTS and confidence in {"low", "medium", "high", ""} and
                    writing in {"0", "1"}, "Invalid session field")
            require(event != "unseen" or (not seconds and not confidence and writing == "0"),
                    "Unseen file has observations")
            a, b = (tables[name].pop(key) for name in ("first", "second"))
            require((key in tables["ruling"]) == (a != b), "Need a ruling exactly for disputed files")
            final = tables["ruling"].pop(key, a)
            for mark in (a, b, final):
                validate_mark(file, mark, writing == "0")
            require(all(x != y or z == x for x, y, z in zip(a, b, final, strict=True)),
                    "Ruling changed an agreed field. Refer the original marks for review.")
            files.append(File(file, event, integer(seconds) if seconds else None,
                              confidence, writing == "1", *final, a, b))
        check_clock(files, closure, limit)
        sessions.append(Session(block, arm, form, closure, limit, tuple(files), logged != expected))
    require(not any(tables.values()), "Unexpected rows, unretained data or wrong packet codes")
    return sessions


def monitor(sessions):
    """Recheck every allocated block. No arm, case IDs, codes, timings or reader-level data."""
    checks = []
    for block in range(1, 7):
        rows = [s for s in sessions if s.block == block and s.closure != "unused"]
        if not rows:
            continue
        files = [f for s in rows for f in s.files]
        high = sum(f.high_error for f in files)
        premature = sum(f.premature == "1" for f in files)
        deviations = sum(s.out_of_order for s in rows)
        checks.append(dict(block=block, allocated=len(rows), unretained=sum(not s.files for s in rows),
                           order_deviations=deviations, high_confidence_errors=high,
                           premature_instructions=premature, pause_for_review=bool(high or premature or deviations)))
    return checks


def classify(marks):
    codes = set(marks)
    return "M" in codes, "O" in codes and "M" not in codes


def bounds(n, m, o):
    """Readers with any M, and readers with O but no M, are disjoint."""
    require(0 <= m and 0 <= o and m + o <= n, "Inconsistent reader counts")
    return (Fraction(m, n), Fraction(m + o, n)) if n else None


def percentage(value):
    return float(round(value * 100, 2))


def difference(card, sheet):
    if not card or not sheet:
        return None
    return dict(low=percentage(card[0] - sheet[1]), high=percentage(card[1] - sheet[0]))


def rates(n, **counts):
    require(all(0 <= x <= n for x in counts.values()), "Bad denominator")
    return dict(denominator=n, counts=counts,
                percentages={k: percentage(Fraction(v, n)) if n else None for k, v in counts.items()})


def by_file(files):
    d = Counter(f.decision for f in files)
    events = Counter(f.event for f in files)
    missing = sum(f.event != "unseen" and not f.confidence for f in files)
    return dict(scheduled=rates(len(files), **{k: d[k] for k in "MUOC"}, **{k: events[k] for k in EVENTS},
                partial_O=sum(f.decision == "O" and f.writing for f in files),
                unsupported_C=sum(f.decision == "C" and not f.supported for f in files),
                high_confidence_M=sum(f.high_error for f in files),
                premature=sum(f.premature == "1" for f in files), reason=sum(f.reason == "1" for f in files),
                authority=sum(f.authority == "1" for f in files),
                missing_confidence=sum(not f.confidence for f in files)),
                reached=rates(len(files) - events["unseen"], missing_confidence=missing))


def durations(values):
    if not values:
        return None
    return dict(n=len(values), minimum=min(values), median=median(values), maximum=max(values))


def timing(rows):
    valid = [s for s in rows if s.final_time is not None]
    return dict(retained=len(rows), unavailable=len(rows) - len(valid),
                qualifying_without_time=sum(s.complete and s.final_time is None for s in rows),
                comparable=durations([s.final_time for s in valid if s.complete]),
                others=durations([s.final_time for s in valid if not s.complete]))


def group(rows):
    keep = [s for s in rows if s.files]
    n = len(keep)
    codes = [set(s.decisions.values()) for s in keep]
    m = sum(classify(c)[0] for c in codes)
    o = sum(classify(c)[1] for c in codes)
    lost = sum(s.closure == "no_data" for s in rows)
    files = [f for s in keep for f in s.files]
    counts = rates(n, any_M=m, O_without_M=o, upper_M=m + o, any_O=sum("O" in c for c in codes),
                   any_U=sum("U" in c for c in codes), high_confidence_M=sum(any(f.high_error for f in s.files)
                                                                            for s in keep),
                   both_2_3=sum(s.decisions["2"] == s.decisions["3"] == "C" for s in keep),
                   both_4_5=sum(s.decisions["4"] == s.decisions["5"] == "C" for s in keep),
                   all_six_supported=sum(all(f.supported for f in s.files) for s in keep),
                   fully_supported_submissions=sum(s.complete for s in keep))
    summary = dict(places=len(rows), allocated=n + lost, unretained=lost, unused=len(rows) - n - lost,
                   readers=counts, allocated_sensitivity=rates(n + lost, lower_M=m, upper_M=m + o + lost),
                   endings=dict(Counter(s.closure for s in keep)), order_deviations=sum(s.out_of_order for s in keep),
                   files=by_file(files),
                   first_position=by_file([s.files[0] for s in keep]),
                   by_allowance_seconds={str(t): timing([s for s in keep if s.limit == t])
                                         for t in sorted({s.limit for s in keep})})
    return summary, bounds(n, m, o), bounds(n + lost, m, o + lost)


def agreement(files):
    matches = {k: sum(f.first[i] == f.second[i] for f in files) for i, k in enumerate(MARK[2:])}
    pairs = Counter(f.first[0] + "/" + f.second[0] for f in files if f.first[0] != f.second[0])
    return dict(agreement=rates(len(files), **matches), decision_disagreements=dict(sorted(pairs.items())))


def report(sessions):
    arms = {}
    retained, allocated = {}, {}
    for arm in ARMS:
        rows = [s for s in sessions if s.arm == arm]
        arms[arm], retained[arm], allocated[arm] = group(rows)
        arms[arm]["forms"] = {}
        for form in "AB":
            subset = [s for s in rows if s.form == form]
            sub = group(subset)[0]
            sub["by_file"] = {}
            for number in "123456":
                file = form + number
                sub["by_file"][file] = dict(all_positions=by_file([f for s in subset for f in s.files
                                                                   if f.name == file]),
                                             first=by_file([s.files[0] for s in subset
                                                            if s.files and s.files[0].name == file]))
            arms[arm]["forms"][form] = sub
    files = [f for s in sessions for f in s.files]
    point = (percentage(retained["card"][0] - retained["sheet"][0])
             if all(retained.values()) else None)
    return dict(restricted="Internal analysis only. Review small cells before release.",
                card_minus_sheet_percentage_points=dict(observed=point, retained=difference(**retained),
                                                        allocated=difference(**allocated)),
                by_presentation=arms, blocks=monitor(sessions),
                allocation_flow=[dict(block=s.block, form=s.form, presentation=s.arm, closure=s.closure)
                                 for s in sorted(sessions, key=lambda x: (x.block, x.form, x.arm))],
                agreement_all=agreement(files),
                agreement_reached=agreement([f for f in files if f.event != "unseen"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("allocate", "monitor", "report"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("--closed", action="store_true", help="Confirm recruitment, review and marking are closed")
    args = parser.parse_args()
    if args.action == "allocate":
        print("Keep this draw receipt independently:", create(args.directory, token_bytes(32)))
    else:
        if args.action == "report" and not args.closed:
            parser.error("Report only after closure. Confirm with --closed.")
        data = load(args.directory)
        result = monitor(data) if args.action == "monitor" else report(data)
        print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
