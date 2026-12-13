"""Independent comparison by scanning the records in chronological order."""
from __future__ import annotations

from collections import Counter
from itertools import product
from typing import NamedTuple

KINDS = ("agreement", "payment", "offer", "note")
DAYS = (0, 1, 2)
MAX_RECORDS = 4
EXAMPLES = (
    ("offer-only", "An offer alone", False, (("offer", 1),)),
    ("agreement-only", "The amount is agreed before payment", True,
     (("offer", 1), ("agreement", 3))),
    ("admitted", "Liability admitted", True, (("agreement", 3), ("payment", 7))),
    ("reserved", "Liability expressly reserved", False, (("agreement", 3), ("payment", 7))),
    ("same-day", "Agreement and payment on the same day", False, (("payment", 3), ("agreement", 3))),
    ("payment-only", "Paid on day 3 without agreement", True, (("payment", 3),)),
    ("payment-delayed", "Paid on day 7 without agreement", True, (("payment", 7),)),
    ("payment-first", "Payment before the recorded agreement", True, (("payment", 3), ("agreement", 7))),
    ("later-note", "A later note records an earlier agreement", False,
     (("note", 9), ("payment", 7), ("agreement", 3))),
    ("repeated-records", "Two records of the same payment", False,
     (("payment", 7), ("agreement", 3), ("offer", 1), ("payment", 7), ("agreement", 3))),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Dates(NamedTuple):
    earlier: int | None
    later: int | None
    payment_only: int | None
    judicial: int | None


def evaluate(admission, events):
    """Scan for the first eligible entry in each row. Reject conflicting payment records."""
    require(type(admission) is bool, "Expected a fixed admission flag")
    events = tuple(events)
    for kind, day in events:
        require(kind in KINDS and type(day) is int and day >= 0, "Expected a known event and natural day")
    require(len({d for k, d in events if k == "payment"}) <= 1, "Conflicting payment days")
    ordered = sorted(events, key=lambda entry: entry[1])
    return Dates(
        next((d for k, d in ordered if admission and k == "agreement"), None),
        next((d for k, d in ordered if k == "agreement"), None),
        next((d for k, d in ordered if k == "payment"), None),
        next((d for k, d in ordered if k in ("agreement", "payment")), None),
    )


def check_boundaries(admission, events, dates):
    """Check each shortcut directly from unsorted witnesses, including empty sets and ties."""
    a = {d for k, d in events if k == "agreement"}
    p = {d for k, d in events if k == "payment"}
    agrees = all(any(i <= j for i in a) for j in p)
    pays = all(any(j <= i for j in p) for i in a)
    original = agrees if admission else not (a or p)
    require((dates.later == dates.judicial) == agrees, "Agreement shortcut")
    require((dates.payment_only == dates.judicial) == pays, "Payment shortcut")
    require((dates.earlier == dates.judicial) == original, "Earlier limb shortcut")
    require((dates.earlier != dates.later) == (not admission and bool(a)), "Admission condition")
    candidates = (a if admission else set(), a, p, a | p)
    for name, day, possible in zip(Dates._fields, dates, candidates, strict=True):
        require((day is None and not possible) or
                (type(day) is int and day in possible and all(day <= d for d in possible)),
                "Missing or incorrect first witness for " + name)
    return agrees, pays


def example(key, label, admission, events):
    dates = evaluate(admission, events)
    agrees, pays = check_boundaries(admission, events, dates)
    return dict(id=key, label=label, admission=admission,
                events=[dict(kind=k, day=d) for k, d in events], **dates._asdict(),
                agreement_shortcut=agrees, payment_shortcut=pays)


def row(key, admission, events, dates):
    records = ",".join(k[0] + str(d) for k, d in events)
    return "|".join([key, str(admission).lower(), records,
                     *("-" if d is None else str(d) for d in dates)])


def histories():
    alphabet = [(k, d) for d in DAYS for k in KINDS]
    for n in range(MAX_RECORDS + 1):
        for events in product(alphabet, repeat=n):
            if len({d for k, d in events if k == "payment"}) <= 1:
                yield events


def reference():
    examples, trace = [], []
    for key, label, admission, events in EXAMPLES:
        examples.append(example(key, label, admission, events))
        trace.append(row(key, admission, events, evaluate(admission, events)))
    counts = Counter()
    for events in histories():
        for admission in (False, True):
            dates = evaluate(admission, events)
            agrees, pays = check_boundaries(admission, events, dates)
            trace.append(row("grid", admission, events, dates))
            if agrees and pays:
                counts["neither_event" if dates.judicial is None else "same_first_day"] += 1
            elif agrees:
                counts["agreement_alone" if dates.payment_only is None else "agreement_first"] += 1
            else:
                require(pays, "At least one shortcut must give the earliest day")
                counts["payment_alone" if dates.later is None else "payment_first"] += 1
    grid = dict(days=list(DAYS), kinds=list(KINDS), max_records=MAX_RECORDS,
                comparisons=counts.total(), cases=dict(sorted(counts.items())))
    return examples, grid, "\n".join(trace) + "\n"
