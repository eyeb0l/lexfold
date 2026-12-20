"""Small counterfactuals for the dated examples, not a classifier for arbitrary files."""
from datetime import date, datetime, time, timedelta

SWITCH = date(2025, 2, 24)
CORE = date(2027, 2, 11)
ACTUAL = date(2028, 10, 2)


def trigger(route, submitted, published):
    """SI 2024/716 reg 5(3)(c)(i) or (d), with the other routes excluded.

    Both dates are known. Assume a notice of the specified kind, a valid
    submission for publication and publication on the specified service.
    """
    if any(type(d) is not date for d in (submitted, published)) or submitted > published:
        raise ValueError("Supply ordered calendar dates")
    if route == "required contract notice":
        event, day = "submitted", submitted
    elif route == "voluntary transparency notice":
        event, day = "published", published
    else:
        raise ValueError("Only the two stated routes have been examined")
    return dict(route=route, submitted=submitted.isoformat(), published=published.isoformat(),
                decisive=event, trigger_met=day < SWITCH)


def scope(made, *, amends=None):
    """Regulation 3 for an otherwise included English measure and one direct amendment.

    Use only dates. Report the boundary case as such, keeping a literal reading
    separate from any administrative treatment of an instrument on that day.
    """
    if type(made) is not date or amends is not None and (type(amends) is not date or amends > made):
        raise ValueError("Supply the making date and, if applicable, that of the older measure")
    if made < CORE:
        return "outside on its own date"
    if made == CORE:
        return "on the named day, not after it"
    if amends is None:
        return "later measure"
    if amends < CORE:
        return "later measure and amended provisions only of earlier measure"
    if amends == CORE:
        return "later measure, earlier measure not made before the named day"
    return "both later measures"


def event_limit(event):
    """Reg 9(4) and (5), actual starts and stops only. Exact local whole minutes.

    Assume a newly made qualifying s 14 measure in the later phase, authority's
    own works, ordinary clock days and the printed times as endpoints. No
    conversion rule for seconds, UTC, clock changes or pre-phase measures.
    """
    if (type(event) is not datetime or event.tzinfo is not None or event.second or event.microsecond
            or event.date() < ACTUAL):
        raise ValueError("Supply an ordinary local whole minute in the actual-time phase")
    if event.time() < time(8):
        return datetime.combine(event.date(), time(10))
    if event.time() <= time(16, 30):
        return event + timedelta(hours=2)
    return datetime.combine(event.date() + timedelta(days=1), time(10))


def cases():
    one = timedelta(days=1)
    trigger_cases = [trigger(route, sent, out)
                     for sent, out in ((SWITCH-one, SWITCH-one), (SWITCH-one, SWITCH), (SWITCH, SWITCH))
                     for route in ("required contract notice", "voluntary transparency notice")]
    scope_cases = [dict(made=d.isoformat(), amends=old.isoformat() if old else None,
                        result=scope(d, amends=old))
                   for d, old in ((CORE-one, None), (CORE, None), (CORE+one, None),
                                  (CORE+one, CORE-one), (CORE+one, CORE), (CORE+2*one, CORE+one))]
    times = [datetime.combine(ACTUAL, time(h, m))
             for h, m in ((0, 0), (7, 59), (8, 0), (16, 30), (16, 31), (23, 59))]
    return dict(procurement=trigger_cases, traffic=scope_cases,
                own_works=[dict(event=t.isoformat(timespec="minutes"),
                                latest=event_limit(t).isoformat(timespec="minutes")) for t in times])
