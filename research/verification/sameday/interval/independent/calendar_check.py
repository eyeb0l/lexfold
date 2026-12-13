"""Offline, day-by-day checks of the two calendars in ../protocol.md."""

from datetime import date, timedelta
from itertools import product
import json
from pathlib import Path
import re

_DAY = timedelta(days=1)
_ROW = re.compile(r"([TC]),((?:(?:0|[1-9][0-9]*),){3}(?:0|[1-9][0-9]*))")


def _cutoff(p, u, c, n):
    if min(p, u, c) < 1 or not p <= u <= p + n:
        raise ValueError("invalid observation or bound")
    # A completion may lie outside the input grid. Day zero never exists.
    uk_choices = {day < c for day in range(p, p + n + 1)}
    prison_choices = {day < c for day in range(max(1, u - n), u + 1)}
    return p < c, u < c, p >= c, u >= c, len(uk_choices) == 2, len(prison_choices) == 2


def _balance(p, a, r, e, step):
    """Consume (p, r] from a, counting a as the first day."""
    if not (p < a < e and p < r <= e):
        raise ValueError("invalid balance dates")
    days = 0
    candidate = a
    while p < r:
        p += step
        if days:
            candidate += step
        days += 1
    return days, candidate, min(candidate, e)


def _defer(p, a, r, e, step):
    """Move each supplied endpoint once for every day in (p, a)."""
    if p >= a:
        raise ValueError("custody must follow departure")
    days = 0
    day = p + step
    while day < a:
        if r is not None:
            r += step
        if e is not None:
            e += step
        days += 1
        day += step
    return days, r, e


def _comparison(p, a, r, e):
    if min(p, a, r, e) < 1:
        raise ValueError("ordinals start at one")
    # Use ordinal steps here so a result may cross the end of year 9999.
    balance, candidate, capped = _balance(p, a, r, e, 1)
    delay, release, expiry = _defer(p, a, r, e, 1)
    return balance, delay, candidate, capped, release, expiry


def replay(requests: str) -> str:
    """Check a complete LF-terminated interchange batch or raise ValueError."""
    if not requests.endswith("\n"):
        raise ValueError("expected at least one request and a final LF")
    answers = []
    for number, line in enumerate(requests[:-1].split("\n"), 1):
        match = _ROW.fullmatch(line)
        if match is None:
            raise ValueError(f"malformed request on line {number}")
        operation = _cutoff if match[1] == "T" else _comparison
        result = operation(*map(int, match[2].split(",")))
        answers.append(",".join(str(int(field)) for field in result) + "\n")
    return "".join(answers)


def _ordinals(first, count):
    return [(first + i * _DAY).toordinal() for i in range(count)]


def grid() -> tuple[str, str]:
    """Return canonical requests and answers in interchange order."""
    lines = []
    for days, cutoffs, bounds in (
        (_ordinals(date(2022, 6, 24), 9), [date(2022, 6, 28).toordinal()], range(9)),
        (range(1, 8), range(1, 9), range(8)),
    ):
        for p, u, c, n in product(days, days, cutoffs, bounds):
            if 0 <= u - p <= n:
                lines.append(f"T,{p},{u},{c},{n}\n")
    for first in (date(2022, 6, 24), date(2024, 2, 23), date(2025, 12, 24)):
        for p, a, r, e in product(_ordinals(first, 14), repeat=4):
            if p < a < e and p < r <= e:
                lines.append(f"C,{p},{a},{r},{e}\n")
    requests = "".join(lines)
    return requests, replay(requests)


def _example(case):
    inputs = case["inputs"]
    p = date.fromisoformat(inputs["removal"])
    a = date.fromisoformat(inputs["custody"])
    r, e = (date.fromisoformat(inputs[k]) if inputs[k] else None for k in ("crd", "expiry"))
    result = {"first": p + _DAY}
    if case["method"] == "balance":
        days, candidate, release = _balance(p, a, r, e, _DAY)
        result.update(last=r, candidate=candidate, capped=candidate > e)
        expiry = e
    elif case["method"] == "delay":
        days, release, expiry = _defer(p, a, r, e, _DAY)
        result.update(last=a - _DAY)
    else:
        raise ValueError("unknown calendar")
    result.update(days=days)
    if "further_gap" in inputs:
        gap = inputs["further_gap"]
        start = date.fromisoformat(gap["released"])
        end = date.fromisoformat(gap["rearrested"])
        if not a <= start < end:
            raise ValueError("misordered further gap")
        result.update(initial_release=release, initial_expiry=expiry)
        extra, release, expiry = _defer(start, end, release, expiry, _DAY)
        result.update(extra_first=start + _DAY, extra_last=end - _DAY, extra_days=extra)
    result.update(release=release, expiry=expiry)
    return {k: v.isoformat() if isinstance(v, date) else v for k, v in result.items()}


def check_examples() -> list[dict]:
    """Check the transcribed numeric claims. The PDFs are not runtime inputs."""
    data = json.loads(Path(__file__).with_name("examples.json").read_text(encoding="utf-8"))
    reports = []
    for case in data["examples"]:
        result = _example(case)
        for key, expected in case["published"].items():
            if result[key] != expected:
                raise ValueError(f"{case['id']} {key} computed {result[key]}, printed {expected}")
        reports.append({"id": case["id"], **result})
    return reports


if __name__ == "__main__":
    print(json.dumps(check_examples(), indent=2))
