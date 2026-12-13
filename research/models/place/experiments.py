"""Independent reference answers, small exhaustive grids and diagnostic search."""

from collections import Counter
from datetime import date, timedelta
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, pairwise, product

BIT = (0, 1)
OPTIONS = (0, 1, 2)  # old, Commission, absent or unmatched
PROFILES = tuple(product(BIT, repeat=3))  # notice, access, response
FILES = tuple(product(BIT, OPTIONS, OPTIONS))
CORRECT = (1, 1, 1)
FIXED = ((1, 1, 2), (1, 2, 1), (1, 0, 2), (0, 1, 2), (0, 2, 1))


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def csv(*fields):
    return ",".join(map(str, fields))


def bits(values):
    return "".join(str(int(v)) for v in values)


def housing(use, eligible, fees, consent, paid, agreement, pence, start, cutoff):
    # Consent 0 is refused, 1 established, 2 disputed. Only a fresh payment
    # and a conversion with the four relevant positive facts have dates.
    converted = {(1, 1): agreement, (1, 2): "?"}.get((fees, consent), "-")
    result = (paid, "-", converted, "-")[use] if eligible else "x"
    amount = pence if type(result) is int and cutoff - result + 1 >= 30 else 0
    return csv(result, result, result, int(agreement >= start), amount, amount)


def deposit_cases(rows):
    big = 10**26
    pairs = [(0, 0), (10, 1), (10, 10), (1, 10), (big, big + 17)]
    for use, housing_gate, fees, consent in product(range(4), BIT, BIT, OPTIONS):
        for paid, agreement in pairs:
            for switch in sorted({max(agreement - 1, 0), agreement, agreement + 1}):
                for as_at in sorted({day + n for day in (paid, agreement) for n in (28, 29, 30)}):
                    pence = (big + 37) if paid == big else 12000
                    fields = (use, housing_gate, fees, consent, paid, agreement, pence,
                              switch, as_at)
                    rows[csv("D", *fields)] = housing(*fields)

    # An independent calendar walk, including the receipt itself, rather
    # than adding the offsets used by the Lean definitions.
    dates = (date(2019, 6, 1), date(2020, 12, 23), date(2021, 3, 1),
             date(2021, 3, 2), date(2024, 2, 16), date(2024, 2, 29),
             date(2024, 3, 1), date(2024, 3, 10), date(2024, 3, 12),
             date(2024, 3, 24), date(2024, 10, 18), date(2025, 1, 1))
    checks = {}
    for day in dates:
        civil = [day + timedelta(days=n) for n in range(45)]
        checks[day.isoformat()] = [civil[i - 1].isoformat() for i in (15, 21, 30)]
        for i in (None, 7, 14, 15, 28):
            start = civil[14 if i is None else i]
            end = civil[civil.index(start) + 6]
            args = [day.toordinal()] + ([] if i is None else [start.toordinal()])
            rows[csv("H", *args)] = csv(start.toordinal(), end.toordinal())
    require(checks["2020-12-23"][:2] == ["2021-01-06", "2021-01-12"],
            "Birmingham dates")
    require(checks["2024-03-10"][2] == "2024-04-08" and
            checks["2024-03-12"][2] == "2024-04-10", "Split receipt dates")
    return checks


def ledger_cases(rows):
    # Group receipts by effective day in Python. Compare the full ordering
    # of every short ledger, including repeated days and zero amounts.
    entries = tuple(product((0, 1, 3), (0, 1, 12000, 30000)))
    by_curve, by_totals = {}, {}
    count = 0
    for length in range(4):
        for ledger in product(entries, repeat=length):
            count += 1
            buckets = Counter()
            for day, amount in ledger:
                buckets[day] += amount
            totals = tuple(buckets[t] for t in range(4))
            curve = []
            for target in range(-1, 4):
                k = target + 29
                observed = sum(v for d, v in buckets.items() if k - d + 1 >= 30)
                lookup = max(0, target)
                args = [x for entry in ledger for x in entry]
                rows[csv("L", k, lookup, *args)] = csv(observed, buckets[lookup])
                curve.append(observed)
            curve = tuple(curve)
            recovered = tuple(right - left for left, right in pairwise(curve))
            require(recovered == totals, f"Recovery failed for {ledger}")
            require(by_curve.setdefault(curve, totals) == totals, "Same curve, changed amounts")
            require(by_totals.setdefault(totals, curve) == curve, "Same amounts, changed curve")

    # The public example, independently checked one day either side of
    # each threshold, including the separate top-up.
    d = date(2024, 3, 10).toordinal()
    e = date(2024, 3, 12).toordinal()
    witness = {}
    for day, pence in [(7, 0), (8, 12000), (9, 12000), (10, 42000), (11, 42000)]:
        cutoff = date(2024, 4, day)
        witness[cutoff.isoformat()] = pence
        rows[csv("L", cutoff.toordinal(), d, d, 12000, e, 30000)] = csv(pence, 12000)
    return {"ordered_ledgers": count, "distinct_daily_profiles": len(by_totals),
            "pence_at_day_30_or_later": witness}


def planning(live, begun, permission, terms, grant, notice, recipient, access,
             first, last, month, author, role, sent, writing, content, switch):
    # Build the set of satisfied recording routes. Work backwards from the
    # cut-off, separately from the clauses used by either Lean program.
    switched = int(begun >= switch)
    if not live:
        return csv("x", "x", "x", "x", "x", switched, "x")
    routes = set()
    if (access, month) == (1, 1) and begun > last > first > max(grant, notice):
        routes.add("inspection")
    valid_signatures = {(0, 0), (0, 1), (1, 0), (1, 1)}
    if ((role, content) in valid_signatures and (author, writing) == (1, 1)
            and begun > sent > notice):
        routes.add("reply")
    valid = (permission, terms, recipient) == (1, 1, 1) and min(begun - grant, begun - notice) > 0
    answer = int(valid and bool(routes))
    guard = "?" if answer and grant >= notice else answer
    lost = 0 if notice < switch else guard
    return csv(answer, answer, answer, guard, guard, switched, lost)


def work_cases(rows):
    # All assignments to the finite non-temporal fields. The notice,
    # access and reply identities are independent, including "no match".
    for facts in product(BIT, BIT, BIT, OPTIONS, OPTIONS, BIT, OPTIONS, OPTIONS, BIT, OPTIONS):
        live, permission, terms, recipient, access, month, author, role, writing, content = facts
        fields = (live, 6, permission, terms, 1, 2, recipient, access, 3, 4, month,
                  author, role, 5, writing, content, 4)
        rows[csv("P", *fields)] = planning(*fields)
    combinations_count = sum(k.startswith("P,") for k in rows)

    # There is one canonical rank vector for each weak ordering, including
    # ties and deliberately inconsistent histories. Each uses all ranks
    # from zero to its maximum. This is a syntax test, not a population.
    orderings = 0
    trials = Counter()
    for ranks in product(range(6), repeat=6):
        if len(set(ranks)) != max(ranks) + 1:
            continue
        orderings += 1
        grant, notice, first, last, sent, begun = ranks
        for access, author in ((1, 2), (2, 1), (1, 1)):
            for switch in sorted({0, begun, begun + 1}):
                fields = (1, begun, 1, 1, grant, notice, 1, access, first, last, 1,
                          author, 0, sent, 1, 0, switch)
                expected = planning(*fields)
                rows[csv("P", *fields)] = expected
                trials[expected.split(",")[3]] += 1
    require(orderings == 4683 and combinations_count == 7776, "Unexpected planning grid")
    require(set(trials) == {"?", "0", "1"}, "Timing controls lack an outcome")
    return {"non_temporal_assignments": combinations_count,
            "weak_orders_of_six_events": orderings, "chronology_trials": sum(trials.values()),
            "chronology_results": dict(sorted(trials.items()))}


def mask_for(test):
    # Construct the set of statutory label assignments that pass a file,
    # using intersection with the notice group and union of the two routes.
    names = range(len(PROFILES))
    notice = {i for i in names if PROFILES[i][0] == test[0]}
    access = {i for i in names if PROFILES[i][1] == test[1]}
    reply = {i for i in names if PROFILES[i][2] == test[2]}
    return sum(1 << i for i in notice & (access | reply))


def diagnostics(rows):
    masks = {q: mask_for(q) for q in FILES}
    choices = tuple(sorted(set(masks.values())))

    def transcript(i, suite):
        return bits((masks[q] >> i) & 1 for q in suite)

    examples = {}
    for i, v in enumerate(PROFILES):
        for q in FILES:
            value = transcript(i, (q,))
            rows[csv("Q", *v, *q)] = csv(value, value)
        prefix = transcript(i, (FIXED[0], FIXED[2]))
        finish = FIXED[-2:] if prefix == "00" else FIXED[:2]
        adaptive = prefix + transcript(i, finish)
        fixed = transcript(i, FIXED)
        rows[csv("A", *v)] = csv(adaptive, fixed)
        examples[bits(v)] = {"fixed": fixed, "adaptive": adaptive}
    for k in ("fixed", "adaptive"):
        require(len({e[k] for e in examples.values()}) == 8, "Incomplete constructive test set")
    counts = []
    for size in range(6):
        total = confirms = diagnoses = 0
        for suite in combinations(FILES, size):
            total += 1
            responses = [transcript(i, suite) for i in range(8)]
            confirms += responses.count(responses[PROFILES.index(CORRECT)]) == 1
            diagnoses += len(set(responses)) == 8
        counts.append({"files": size, "suites": total, "confirms": confirms, "diagnoses": diagnoses})
    require(next(c["files"] for c in counts if c["confirms"]) == 2, "Confirmation minimum")
    require(next(c["files"] for c in counts if c["diagnoses"]) == 5, "Diagnostic minimum")

    # A decision tree can choose a fresh file after learning each answer.
    # Enumerate the minimax cost over every non-trivial first partition.
    @lru_cache(None)
    def depth(remaining):
        if remaining.bit_count() <= 1:
            return 0
        branches = {(remaining & m, remaining & ~m) for m in choices}
        return 1 + min(max(depth(a), depth(b)) for a, b in branches if a and b)

    optimal = depth(255)
    require(optimal == 4 and max(k.bit_count() for k in masks.values()) == 3,
            "Unexpected adaptive decision tree")
    return {"allowed_files": len(FILES), "variants": len(PROFILES),
            "fixed_search": counts, "adaptive_worst_case": optimal,
            "signatures": examples}


def run():
    rows = {}
    audit = {"calendar": deposit_cases(rows), "ledger": ledger_cases(rows),
             "works": work_cases(rows), "identities": diagnostics(rows)}
    digest = sha256()
    totals = Counter()
    for query, expected in rows.items():
        digest.update(f"{query} -> {expected}\n".encode("ascii"))
        totals[query[0]] += 1
    audit.update({"rows": len(rows), "by_protocol": dict(sorted(totals.items())),
                  "transcript_sha256": digest.hexdigest()})
    return rows, audit
