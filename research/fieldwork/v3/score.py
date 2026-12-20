"""Version 3 private records. Run only after independent review and local clearance."""
from __future__ import annotations

import argparse
from collections import Counter
from csv import reader
from dataclasses import dataclass
from hashlib import sha256
from hmac import digest
import json
from pathlib import Path
from secrets import token_bytes
import sys

from materials import HERE, ORDERS

# Keep the original study reproducible. Only the size-independent routines are shared.
sys.path.insert(1, str(HERE.parent))
import study as v2
from study import (ARMS, ASSIGNMENTS, ALLOCATION, FLOW, LOG, EVENTS, by_file, bounds,
                   classify, difference, encode, integer, percentage, rates, require, timing)

ROOT = HERE.parents[2]
MARK = (*v2.MARK, "branch_1", "branch_2")
TEMPLATE = {"flow": FLOW, "session": LOG, "first": MARK, "second": MARK, "ruling": MARK}
CONFLICT = "23478"
HOLDS = "27"
DETERMINATE = "348"


def shuffle(seed, purpose, items):
    """Fisher–Yates. Reject the incomplete final interval before taking a remainder."""
    items = list(items)
    for size in range(len(items), 1, -1):
        attempt = 0
        while True:
            tag = f"TX01-v3/{purpose}/{size}/{attempt}".encode("ascii")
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
    for block, row in enumerate(shuffle(seed, "rows", range(1, 9)), 1):
        for form, arm in shuffle(seed, f"block-{block}", ASSIGNMENTS):
            slot = len(result) + 1
            packet = digest(seed, f"TX01-v3/code/{slot}".encode("ascii"), "sha256").hex()[:16]
            result.append((slot, packet, block, row, form, arm, ORDERS[row - 1]))
    require(len({r[1] for r in result}) == 32, "Packet code collision. Stop and log the failed draw.")
    return result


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
        rows = [(slot, "unused", "") for slot in range(1, 33)] if stem == "flow" else []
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


def validate_mark(file, mark, blank):
    decision, reason, authority, premature, first, second = mark
    number = file[1]
    require(decision in {"M", "U", "O", "C"} and {reason, authority, premature} <= {"0", "1"},
            "Invalid mark")
    require(decision != "U" or number not in HOLDS, "An essential hold cannot be unnecessary")
    require(premature == "0" or (number in HOLDS and decision == "M"), "Invalid premature flag")
    if number in CONFLICT:
        require({first, second} <= {"Y", "N", "O"}, "Two conditional marks required")
        require("N" not in (first, second) or decision == "M", "Wrong conditional instruction")
        require(not (reason == "1" or number in HOLDS and decision == "C") or first == second == "Y",
                "Conditional outcomes incomplete")
        absent = ("O", "O")
    else:
        require(first == second == "-", "No alternative records")
        absent = ("-", "-")
    require(not blank or mark == ("O", "0", "0", "0", *absent), "Marks on blank or unseen file")


@dataclass(frozen=True)
class File(v2.File):
    branch_1: str
    branch_2: str


@dataclass(frozen=True)
class Session(v2.Session):
    @property
    def complete(self):
        return len(self.files) == 8 and all(f.event == "submit" and f.supported for f in self.files)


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
        require(len(seen) == 8 and last in {"submit", "pass"}, "Incomplete series of submissions")
    elif closure == "limit":
        require(last == "limit" or (len(seen) < 8 and last in {"pass", "submit"}), "Wrong limit event")
        require(not times or times[-1] == limit, "Limit before allowance elapsed")
    else:
        require(last == "stop" or (len(seen) < 8 and last in {None, "pass", "submit"}), "Wrong stop event")


def load(directory, receipt):
    require(not directory.resolve().is_relative_to(ROOT), "Keep private data outside the project")
    schedule = plan((directory / "draw.bin").read_bytes())
    raw = encode(ALLOCATION, schedule)
    require(receipt == sha256(raw).hexdigest() and (directory / "allocation.csv").read_bytes() == raw and
            (directory / "draw.sha256").read_text(encoding="ascii") == sha256(raw).hexdigest() + "\n",
            "Allocation changed. Suspend and check the independent receipt.")
    tables = {name: read_table(directory, name) for name in TEMPLATE}
    flow = tables.pop("flow")
    require(list(flow) == [(str(i),) for i in range(1, 33)], "Need all 32 slots in order")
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
                              confidence, writing == "1", *final[:4], a, b, *final[4:]))
        check_clock(files, closure, limit)
        sessions.append(Session(block, arm, form, closure, limit, tuple(files), logged != expected))
    require(not any(tables.values()), "Unexpected rows, unretained data or wrong packet codes")
    return sessions


def monitor(sessions):
    """Recheck every allocated block. No arm, case IDs, codes, timings or reader-level data."""
    checks = []
    for block in range(1, 9):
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


def outcomes(files):
    result = by_file(files)
    conflicts = [f for f in files if f.name[1] in CONFLICT]
    counts = Counter(b for f in conflicts for b in (f.branch_1, f.branch_2))
    result["conditional_outcomes"] = rates(2*len(conflicts), **{k: counts[k] for k in "YNO"})
    result["conflicts"] = rates(len(conflicts), both_correct=sum(f.branch_1 == f.branch_2 == "Y" for f in conflicts))
    return result


def correct_on(session, subset):
    return all(session.decisions[n] == "C" for n in subset)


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
                   both_essential_holds=sum(correct_on(s, HOLDS) for s in keep),
                   all_determinate_conflicts=sum(correct_on(s, DETERMINATE) for s in keep),
                   all_conflicts=sum(correct_on(s, CONFLICT) for s in keep),
                   all_eight_supported=sum(all(f.supported for f in s.files) for s in keep),
                   fully_supported_submissions=sum(s.complete for s in keep))
    summary = dict(places=len(rows), allocated=n + lost, unretained=lost, unused=len(rows) - n - lost,
                   readers=counts, allocated_sensitivity=rates(n + lost, lower_M=m, upper_M=m + o + lost),
                   endings=dict(Counter(s.closure for s in keep)), order_deviations=sum(s.out_of_order for s in keep),
                   files=outcomes(files),
                   first_position=outcomes([s.files[0] for s in keep]),
                   by_allowance_seconds={str(t): timing([s for s in keep if s.limit == t])
                                         for t in sorted({s.limit for s in keep})})
    return summary, bounds(n, m, o), bounds(n + lost, m, o + lost)


def agreement(files):
    matches = {k: sum(f.first[i] == f.second[i] for f in files) for i, k in enumerate(MARK[2:6])}
    conflicts = [f for f in files if f.name[1] in CONFLICT]
    conditional = {k: sum(f.first[i] == f.second[i] for f in conflicts) for i, k in enumerate(MARK[6:], 4)}
    pairs = Counter(f.first[0] + "/" + f.second[0] for f in files if f.first[0] != f.second[0])
    return dict(agreement=rates(len(files), **matches), branches=rates(len(conflicts), **conditional),
                decision_disagreements=dict(sorted(pairs.items())))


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
            for number in "12345678":
                file = form + number
                sub["by_file"][file] = dict(all_positions=outcomes([f for s in subset for f in s.files
                                                                   if f.name == file]),
                                             first=outcomes([s.files[0] for s in subset
                                                            if s.files and s.files[0].name == file]))
            arms[arm]["forms"][form] = sub
    files = [f for s in sessions for f in s.files]
    point = (percentage(retained["card"][0] - retained["sheet"][0])
             if all(retained.values()) else None)
    return dict(version=3, restricted="Internal analysis only. Review small cells before release.",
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
    parser.add_argument("--cleared", action="store_true", help="Independent review and permissions complete")
    parser.add_argument("--receipt", help="Original draw SHA-256 from the independent witness")
    parser.add_argument("--closed", action="store_true", help="Enrolment, withdrawals and marking closed")
    args = parser.parse_args()
    if args.action == "allocate":
        if not args.cleared or args.receipt or args.closed:
            parser.error("A new private draw requires --cleared, after external clearance.")
        from check import verify
        verify()
        print("Keep this draw receipt independently:", create(args.directory, token_bytes(32)))
        return
    if not args.receipt or args.cleared or args.closed != (args.action == "report"):
        parser.error("Supply --receipt and, only for a final report, --closed.")
    data = load(args.directory, args.receipt)
    result = monitor(data) if args.action == "monitor" else report(data)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
