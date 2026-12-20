"""Conditional participation by flat. Membership, credit and effective notice are different facts."""

from collections import Counter
from datetime import date
from itertools import product
import re


def unique(seq, predicate):
    return isinstance(seq, list) and bool(seq) and all(predicate(i) for i in seq) and len(seq) == len(set(seq))


def label(s):
    return isinstance(s, str) and re.fullmatch(r"[A-Z][A-Za-z0-9]*(?: Ltd)?", s)


def resolve(total, deeds):
    """Only simple, non-branching chains at each flat. Outside questions stay outside.

    All leases supplied as long qualify apart from priority. A short tenancy
    here supplies no long interest. No competing titles, excluded long leases,
    mixed demises of parts of one flat, changes of title or inferred grants.
    Accept the interests as given, including A holding under A and B in
    Fairfield Drive. Do not decide whether a disposition was effective.
    """
    if type(total) is not int or total < 1 or not isinstance(deeds, dict):
        raise ValueError("Supply flats and instruments")
    for name, rec in deeds.items():
        if not (label(name) and isinstance(rec, dict) and {"holders", "flats"} <= rec.keys()
                <= {"holders", "flats", "out_of", "short"} and unique(rec["holders"], label)
                and unique(rec["flats"], lambda i: type(i) is int and 1 <= i <= total)
                and type(rec.get("short", False)) is bool
                and ("out_of" not in rec or (label(rec["out_of"]) and rec["out_of"] in deeds))):
            raise ValueError("Check instrument " + str(name))

    landlords = set()
    for rec in deeds.values():
        if "out_of" in rec:
            parent = deeds[rec["out_of"]]
            if (parent.get("short") or not set(rec["flats"]).issubset(parent["flats"])
                    or set(rec["holders"]) == set(parent["holders"])):
                raise ValueError("Unsupported subletting")
            landlords.update(parent["holders"])

    holdings = []
    for n in range(1, total + 1):
        remaining = {k for k, r in deeds.items() if n in r["flats"]}
        chain, grant, selected = [], None, None
        while remaining:
            following = [k for k in remaining if deeds[k].get("out_of") == grant]
            if len(following) != 1:
                raise ValueError(f"Competing or circular title at flat {n}")
            grant = following[0]
            remaining.remove(grant)
            chain.append(grant)
            if not deeds[grant].get("short"):
                selected = grant
        people = sorted(deeds[selected]["holders"]) if selected else []
        holdings.append(dict(flat=n, chain=chain, lease=selected, people=people))
    return holdings, sorted(landlords)


def prepare(case):
    """Identify the shared questions without multiplying memberships or applications."""
    holdings, landlords = resolve(case["flats"], case["deeds"])
    interests = {}
    for row in holdings:
        for p in row["people"]:
            interests.setdefault(p, set()).add(row["lease"])
    members, scope = case["members"], case["coverage"]
    allowed = {p + "/" + lease for p, leases in interests.items() if len(leases) > 1 for lease in leases}
    frequency = Counter(row["lease"] for row in holdings)
    # One answer covers an instrument unless the example expressly asks
    # about the evidence for particular flats in a multi-flat demise.
    per_flat = {f'{p}/{r["lease"]}/{r["flat"]}' for r in holdings if frequency[r["lease"]] > 1
                for p in r["people"]}
    if not isinstance(members, dict) or members.keys() != interests.keys():
        raise ValueError("One membership answer per qualifying person")
    if not isinstance(scope, dict) or not scope.keys() <= allowed | per_flat:
        raise ValueError("Coverage must concern a repeated interest or a flat within a shared instrument")
    if any(k.rsplit("/", 1)[0] in scope for k in per_flat & scope.keys()):
        raise ValueError("Choose whole-instrument or separate flat answers for the same person and lease")
    facts = {**members, **scope}
    if any(v is not None and type(v) is not bool for v in facts.values()):
        raise ValueError("Use true, false or unknown")
    for row in holdings:
        gates = [k for p in row["people"] for k in (p + "/" + row["lease"], f'{p}/{row["lease"]}/{row["flat"]}')
                 if k in scope]
        row["requires"] = row["people"] + gates
    q = sum(bool(h["people"]) for h in holdings)
    groups = len({tuple(h["people"]) for h in holdings if h["people"]})
    n = case["flats"]
    return dict(facts=facts, rows=holdings, landlords=landlords, qualifying=q, groups=groups,
                building=q >= 2 and 3*q >= 2*n, building_minimum=max(2, (2*n + 2)//3),
                required=2 if q == 2 else (n+1)//2, branch=4 if q == 2 else 5)


def completions(facts):
    if any(v is not None and type(v) is not bool for v in facts.values()):
        raise ValueError("Use true, false or unknown")
    unknown = [k for k, v in facts.items() if v is None]
    for bits in product((False, True), repeat=len(unknown)):
        yield {**facts, **dict(zip(unknown, bits, strict=True))}


def verdict(values):
    return True if all(values) else None if any(values) else False


def settles(missing, records, value):
    """Smallest by inclusion, allowing several equally useful sets.

    Resolve the other gaps against the proposed conclusion. A subset is
    enough precisely when this completion has the proposed result.
    """
    candidates = [[k for k in missing if answers[k] == value]
                  for answers, passed in records if passed == value]
    found = []
    for keys in sorted(candidates, key=lambda x: (len(x), [missing.index(k) for k in x])):
        if not any(set(proved) <= set(keys) for proved in found):
            found.append(keys)
    return found


def analyse(sheet, facts=None):
    """Exact images of completions. Uncertainty about one entry travels with the person."""
    if facts is None:
        facts = sheet["facts"]
    if facts.keys() != sheet["facts"].keys():
        raise ValueError("Incomplete or additional evidence")
    rows = sheet["rows"]
    outcomes, alternate, records = [], set(), []
    for assignment in completions(facts):
        admitted = {k for k, v in assignment.items() if v}
        credit = [bool(r["people"]) and admitted.issuperset(r["requires"]) for r in rows]
        outcomes.append(credit)
        records.append((assignment, sum(credit) >= sheet["required"]))
        if sheet["groups"] == 2 and sheet["qualifying"] > 2 and all("/" not in k for k in facts):
            # Stress test the different reading only with group-wide status.
            alternate.add(all(assignment.values()))
    totals = sorted(set(map(sum, outcomes)))
    credit = [verdict(col) for col in zip(*outcomes, strict=True)]
    result = verdict([n >= sheet["required"] for n in totals])
    missing = [k for k, v in facts.items() if v is None]
    sufficient = [n > 1 and 2*n >= len(rows) for n in totals]
    return dict(counts=totals, credit=credit, completions=len(outcomes), membership=result,
                pass_if=settles(missing, records, True) if result is None else [],
                fail_if=settles(missing, records, False) if result is None else [],
                sufficient_number=verdict(sufficient), both_groups=sorted(alternate))


def introduction(subscriber, assent, entry):
    """After incorporation. No cessation or rectification. Entry includes an effective old election route."""
    if any(type(flag) is not bool for flag in (subscriber, assent, entry)):
        raise ValueError("Use settled facts for each time")
    return subscriber or (assent and entry)


def due(people, members, agreed):
    """Run at the invitation stage and again at claim on the premise in Avon [39]."""
    if not (members | agreed) <= people:
        raise ValueError("Unrecognised invitation record")
    return sorted(people - members - agreed)


def notice(owed, effective, claim):
    """Stable eligibility at invitation. Effective giving before or on the claim date is supplied."""
    if (type(claim) is not date or not isinstance(effective, dict)
            or not isinstance(owed, list) or not all(label(name) for name in owed)
            or len(set(owed)) != len(owed) or not set(owed) <= effective.keys()
            or any(d is not None and (type(d) is not date or d > claim) for d in effective.values())):
        raise ValueError("Give a date or explicit omission for each person")
    if not owed:
        return dict(state="none", elapsed=None, missing=[], late=[])
    missing = sorted(name for name in owed if effective[name] is None)
    days = {name: (claim - effective[name]).days for name in owed if effective[name] is not None}
    late = sorted(name for name, gap in days.items() if gap < 14)
    return dict(state="missing" if missing else "short" if late else "met",
                elapsed=None if missing else min(days.values()), missing=missing, late=late)


def repair(given, check_on, *, outstanding, interested):
    """An independent illustration of s 107. No inference of relief or standing."""
    if (type(check_on) is not date or (given is not None and (type(given) is not date or given > check_on))
            or type(outstanding) is not bool or type(interested) is not bool):
        raise ValueError("Check notice date, interest and default")
    days = (check_on - given).days if given else None
    return dict(elapsed=days, interval=days is not None and days > 14, interested=interested,
                outstanding=outstanding, conditions=interested and outstanding and days is not None and days > 14)
