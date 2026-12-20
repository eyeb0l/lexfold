"""Compare each complete record with the December model, then check every partial record."""

from collections import Counter
from datetime import date, timedelta
from itertools import combinations, product
from pathlib import Path
import json
import sys

if __package__:
    from .ledger import analyse, due, introduction, notice, prepare, repair, resolve
    from .screen import check
else:
    from ledger import analyse, due, introduction, notice, prepare, repair, resolve
    from screen import check

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from holdings.counts import assess
from independent.eligibility import counts


def load_cases():
    return json.loads((HERE / "examples.json").read_bytes())


def mask_answers(keys, mask):
    return {name: bool(mask & (1 << i)) for i, name in enumerate(keys)}


def reference(case, rows, answers):
    """Count again by assigning each person a status in each relevant capacity."""
    credits, positions = [], []
    for row in rows:
        lease = row["lease"]
        people = case["deeds"][lease]["holders"] if lease else []
        admitted = {}
        for p in people:
            key = p + "/" + lease
            within = key + "/" + str(row["flat"])
            admitted[p] = answers[p] and answers.get(within, answers.get(key, True))
        positions.append(admitted)
        credits.append(bool(admitted) and all(admitted.values()))
    record = assess(positions)
    cross = counts(len(rows), sum(bool(r) for r in positions), sum(credits))
    check(cross.items() <= record.items() and record["represented"] == sum(credits), "Earlier incidence checks")
    return credits, record


def guarantees(keys, match, masks, winning, side):
    """Independent check of sufficiency by intersection of sets of complete records."""
    if winning >= match or winning.isdisjoint(match):
        return []
    opposite = (match - winning) if side else (match & winning)
    results = []
    for size in range(1, len(keys)+1):
        for subset in combinations(keys, size):
            if any(set(earlier) <= set(subset) for earlier in results):
                continue
            if not opposite.intersection(*(masks[k, side] for k in subset)):
                results.append(list(subset))
    return results


def original(sheet):
    exercise = json.loads((HERE.parent / "holdings/law.json").read_bytes())["examples"]["exercise"]
    cases, unknown = exercise["cases"], exercise["unresolved"]
    check(len(cases) == 16 and len(unknown) == 65, "Old five-flat example")
    for code, row in {**cases, **unknown}.items():
        people = dict(zip("ABCD", ({"0": False, "1": True, "?": None}[i] for i in code), strict=True))
        new = analyse(sheet, {**sheet["facts"], **people})
        check(new["credit"] == row["credit"] and new["membership"] == row["membership"],
              "Earlier answer " + code)
        if "?" in code:
            check(new["counts"] == row["counts"] and
                  all(["".join(s) for s in new[k]] == row[k] for k in ("pass_if", "fail_if")),
                  "Checks to resolve " + code)
        else:
            check(new["counts"] == [row["represented"]], "Earlier total " + code)
    return len(cases) + len(unknown)


def grid():
    summaries, trace, totals = {}, [], Counter()
    for name, case in load_cases().items():
        sheet = prepare(case)
        facts = list(sheet["facts"])
        reach = {k: sum(k in r["requires"] for r in sheet["rows"]) for k in facts}
        trace.append(name + "|" + ",".join(map(str, reach.values())))
        complete = []
        for i in range(2 ** len(facts)):
            assignments = mask_answers(facts, i)
            credits, prior = reference(case, sheet["rows"], assignments)
            check(prior["premises"] == sheet["building"] and prior["qualifying"] == sheet["qualifying"],
                  "Membership changed the building")
            trace.append(f"{i}|{sum(credits)}|" + "".join(str(int(v)) for v in credits))
            complete.append((credits, prior))
        totals["complete"] += len(complete)
        winning = {i for i, (_, r) in enumerate(complete) if r["membership"]}
        # Index compatible masks by known answers, separately from iterating
        # over the unknown positions in the model.
        masks = {(key, bit): {i for i in range(len(complete)) if bool(i & (1 << j)) == bit}
                 for j, key in enumerate(facts) for bit in (False, True)}
        for values in product((False, True, None), repeat=len(facts)):
            evidence = dict(zip(facts, values, strict=True))
            out = analyse(sheet, evidence)
            match = set(range(len(complete)))
            for k, v in evidence.items():
                if v is not None:
                    match &= masks[k, v]

            def collect(items):
                unique = set(items)
                return unique.pop() if len(unique) == 1 else None

            lines = [complete[i] for i in match]
            numbers = sorted({record["represented"] for _, record in lines})
            status = [collect(bits) for bits in zip(*(cr for cr, _ in lines), strict=True)]
            check(out["counts"] == numbers and out["completions"] == len(match) and out["credit"] == status
                  and out["membership"] == collect(record["membership"] for _, record in lines)
                  and out["sufficient_number"] == collect(record["enough"] for _, record in lines),
                  f"Revisit {name} {values}")
            holes = [k for k, v in evidence.items() if v is None]
            for side, key in ((True, "pass_if"), (False, "fail_if")):
                check(out[key] == guarantees(holes, match, masks, winning, side), "Sufficient checks " + name)
                totals[key] += len(out[key])
            relevant = {k for batch in out["pass_if"] for k in batch}
            check(relevant == {k for batch in out["fail_if"] for k in batch} ==
                  {k for j, k in enumerate(facts) if k in holes and
                   any((i ^ (1 << j)) not in winning for i in match & winning)},
                  "Pivotal answers " + name)
            largest_step = max((reach[k] for k in holes), default=0)
            gaps = [b - a for a, b in zip(numbers, numbers[1:])]
            check(max(gaps, default=0) <= largest_step, "Gap exceeds the reach of a single missing fact")
            totals["records"] += 1
            totals["with_gaps"] += any(g > 1 for g in gaps)
            totals["dependent"] += out["membership"] is None
            totals["consistent_completions"] += len(match)
        summaries[name] = {**case, "sheet": sheet, "reach": reach, "initial": analyse(sheet)}
    totals["original"] = original(summaries["leases"]["sheet"])
    return summaries, dict(totals), "\n".join(trace) + "\n"


# The invitation and claim columns concern C only. Other people do not
# change between the two dates. An earlier agreement is assumed genuine.
HISTORY = {
    "pending": ("Agreed by 31 August, entry still pending", False, True, False, True, False),
    "entered": ("Agreed by 31 August, entered on 14 September", False, True, False, True, True),
    "promised": ("Agreed on 14 September, no entry", False, False, False, True, False),
    "late": ("Agreed and entered on 14 September", False, False, False, True, True),
    "after": ("Agreed and entered on 16 September", False, False, False, False, False),
    "only": ("Entered without assent throughout", False, False, True, False, True),
    "subscriber": ("Subscriber at incorporation, entry delayed", True, False, False, False, False),
    "member": ("Agreed and entered by 31 August", False, True, True, True, True),
}
INVITATIONS = {"earlier": ("31 August", date(2026, 8, 31)),
               "first": ("1 September", date(2026, 9, 1)),
               "second": ("2 September", date(2026, 9, 2)),
               "none": ("No effective invitation", None)}
CLAIM = date(2026, 9, 15)
CHECKS = {
    "thirteen": ("29 Sep, still outstanding", date(2026, 9, 29), True, True, True),
    "fourteen": ("30 Sep, still outstanding", date(2026, 9, 30), True, True, True),
    "fifteen": ("1 Oct, still outstanding", date(2026, 10, 1), True, True, True),
    "done": ("1 Oct, already put right", date(2026, 10, 1), True, False, True),
    "absent": ("1 Oct, no prior demand", date(2026, 10, 1), False, True, True),
    "interest": ("1 Oct, no interest in claim", date(2026, 10, 1), True, True, False),
}


def timing():
    company = prepare(load_cases()["leases"])
    dates = {k: dt for k, (_, dt) in INVITATIONS.items()}
    labels = {k: text for k, (text, _) in INVITATIONS.items()}
    ds = dict(labels, exemption="D agreed, no invitation")
    outcomes = {}
    for h, (label, subscribed, agreed, entry, claim_assent, claim_entry) in HISTORY.items():
        early = introduction(subscribed, agreed, entry)
        at_claim = introduction(subscribed, claim_assent, claim_entry)
        score = analyse(company, dict(company["facts"], A=True, B=True, C=at_claim, D=False))
        for c, d in product(dates, ds):
            members = {"A", "B"} | ({"C"} if early else set())
            promised = ({"C"} if agreed else set()) | ({"D"} if d == "exemption" else set())
            owed = due(set("ABCD"), members, promised)
            # Keep the invitation-stage checklist even if C later agrees.
            # At [35(iii), 39] the Court describes the common ground on
            # agreement or membership by the date of the claim itself.
            joined = {"A", "B"} | ({"C"} if at_claim else set())
            final_assent = ({"C"} if claim_assent else set()) | ({"D"} if d == "exemption" else set())
            required = due(set("ABCD"), joined, final_assent)
            given = {"C": dates[c], "D": dates.get(d)}
            outcomes["/".join([h, c, d])] = dict(
                owed=owed, initial=notice(owed, given, CLAIM), required=required,
                at_claim=at_claim, represented=score["counts"][0], membership=score["membership"],
                **notice(required, given, CLAIM))
    defaults = {}
    for k, (_, when, given, outstanding, interested) in CHECKS.items():
        defaults[k] = repair(date(2026, 9, 16) if given else None, when, outstanding=outstanding,
                             interested=interested)
    return dict(histories={k: v[0] for k, v in HISTORY.items()}, invitations=labels, d_choices=ds,
                checks={k: v[0] for k, v in CHECKS.items()}, results=outcomes, applications=defaults)


def date_examples(assets, documents, readings):
    """Link the selected cases to the complete calendar review."""
    examples = {
        "st-james": ("2021-04-05", 20, "deadline"),
        "vizion": ("2024-12-10", 29, "deadline"),
        "alexandra": ("2024-08-28", 28, "question"),
        "law-russell": ("2024-04-26", 20, "withdrawn"),
        "whitworth": ("2025-09-03", 4, "withdrawn"),
        "henry": ("2023-03-03", 13, "discrepancy"),
        "rich": ("2023-07-06", 30, "admission"),
        "belsize": ("2022-02-08", 27, "registration"),
        "nonet": ("2022-05-13", 8, "discrepancy"),
        "sloane-costs": ("2019-11-21", 8, "withdrawal"),
        "hampton": ("2019-05-14", 29, "admission"),
        "newport": ("2023-01-30", 3, "admission"),
        "southview": ("2020-09-04", 33, "admission"),
    }
    result = {}
    annotations = {(r["copy"], r["start"]): r for r in readings}
    for key, (start, n, role) in examples.items():
        source = documents[key]
        check(str(n) in source["starts"], "No paragraph for " + key)
        name = source["copy"].removeprefix("papers/")
        asset = assets[name]
        annotation = annotations[(name, start)]
        check(annotation["role"] == role, "Calendar reading " + key)
        hits = [p for field in ("fortnights", "pdfium") for p in (asset[field] or []) if p["start"] == start]
        check(hits and len({p["end"] for p in hits}) == 1, "Missing date pair " + key)
        first, last = date.fromisoformat(start), date.fromisoformat(hits[0]["end"])
        check(last - first == timedelta(days=14), "Calendar interval " + key)
        example = dict(start=start, end=str(last), paragraph=n, role=role, reading=annotation["note"])
        for edge in ("first", "last"):
            example[edge] = sorted({page for p in hits for page in p[edge]})
        if role == "deadline":
            # These are counterfactual service dates, not findings of delivery.
            contrasts = [notice(["X"], {"X": first + timedelta(days=i)}, last) for i in (0, 1)]
            check([r["state"] for r in contrasts] == ["met", "short"], "Check deadline " + key)
            example["if_given_on_deadline_or_next_day"] = contrasts
        if key == "sloane-costs":
            # The end of this pair is withdrawal of the old claim. Use the
            # earlier entitlement decision [6, 12–13] for the new claim.
            live = date(2019, 12, 6)
            check(str(6) in documents["sloane"]["starts"] and live == last + timedelta(days=1),
                  "Related Sloane Gardens decision")
            example["live_claim"] = dict(date=str(live), elapsed=(live-first).days, source="sloane")
        if key == "hampton":
            given = date(2019, 4, 10)
            check(given < first < last, "Hampton House [7, 29–30]")
            example["invitation_after_claim"] = (first-given).days
        result[key] = example
    return result


def comparisons():
    # The 30 remaining flats in the Law Commission's building of 50 are
    # outside its example. They are ignored in this holder count.
    deeds = {"Head": dict(flats=list(range(1, 21)), holders=["H"])}
    for j in range(1, 19):
        deeds["Sub" + str(j)] = dict(flats=[j], holders=["P" + str(j)], out_of="Head", short=j <= 13)
    rows, landlords = resolve(50, deeds)
    head = [r["flat"] for r in rows[:20] if r["people"] == ["H"]]
    check(head == [*range(1, 14), 19, 20] and landlords == ["H"], "Law Commission CP 243 at 3.42")
    # 110 Boulevard [4]. The four distinct groups include a pair. The
    # person count and flat count happen to coincide for different reasons.
    pattern = ("A", "B", "C", "DE", "A")
    boulevard = assess([{p: True for p in group} for group in pattern])
    boulevard["groups"] = len(set(pattern))
    check((boulevard["people"], boulevard["represented"], boulevard["groups"],
           boulevard["repeats"], boulevard["additional"]) == (5, 5, 4, 1, 1), "110 Boulevard [4]")
    # Transcribe the stated running totals. Do not conflate a form, a unit
    # and a natural person, or claim to have the underlying entries.
    start = 72 + 136
    added = start + 5
    removed = added - 2
    decision = [start, added, removed, removed - 5, removed - 5 - 3]
    check(decision == [208, 213, 211, 206, 203] and removed - 11 == 200, "Adelphi Wharf [184–194]")
    # A separate reading of "only two" is most consequential for unequal
    # blocks. Count all splits and occupancies through 60 flats, ordered by
    # which group is participating. Both groups are nonempty.
    trials = disagreements = 0
    first = None
    for n in range(3, 61):
        for q in range(max(3, (2*n+2)//3), n+1):
            for a in range(1, q):
                b, unqualified = q - a, n - q
                trials += 1
                by_flat = counts(n, q, a)
                check(by_flat["premises"] and by_flat["membership"] == (b + unqualified <= a),
                      "Two participating groups comparison")
                if by_flat["membership"]:
                    disagreements += 1
                    if first is None:
                        first = [n, a, b, unqualified]
    first_gap = (date(2025, 1, 13) - date(2025, 1, 9)).days
    second_gap = (date(2025, 3, 6) - date(2025, 2, 25)).days
    check([first_gap, second_gap] == [4, 9], "Maltings Close [65, 77]")
    tudor = repair(date(2025, 9, 20), date(2025, 10, 8), outstanding=False, interested=True)
    check(tudor["elapsed"] == 18 and tudor["interval"] and not tudor["conditions"], "Tudor Court [13, 60–65]")
    # Keep the percentage conceded for this application separate from the
    # count. The objector's total is a starting assumption for arithmetic.
    needed = (381 + 1)//2
    sensitivity = []
    for n in range(187, 193):
        decisions = {counts(381, q, n)["membership"] for q in range(n, 382)}
        check(decisions == {n >= needed}, "Vizion denominator")
        sensitivity.append(dict(if_represented=n, threshold_met=n >= needed))
    area = 4275  # Hundredths of a percentage point, conceded only for the proceedings.
    area_tests = {str(limit): area > limit*100 for limit in (25, 50)}
    check(needed == 191 and 187 + 4 == needed and area_tests == {"25": True, "50": False},
          "Vizion [12, 17–18, 35–40]")
    return {"lawcom": {"covered": 20, "head_tenant": head, "other_flats_unexamined": 30},
            "boulevard": boulevard,
            "vizion": {"flats": 381, "needed": needed, "landlord_count": 187,
                       "further_flats_needed_on_that_count": needed - 187,
                       "non_residential_percent_conceded_for_claim": f"{area//100}.{area%100:02d}",
                       "over_limit": area_tests, "membership_hypotheses": sensitivity,
                       "limit_on_claim": 25, "limit_from_2025_03_03": 50},
            "maltings": {"calendar_differences": [first_gap, second_gap]},
            "tudor": {"calendar_difference": tudor["elapsed"], "breach_found": False},
            "cubix": {"members_listed": 23, "flats_held": 30, "counted": 30-1,
                      "without_two_disputed_dates": 30-1-2, "needed": 50//2},
            "adelphi": {"needed": 396//2, "running": decision, "alternative": removed-11},
            "two_groups": {"trials": trials, "disagreements": disagreements, "first": first}}
