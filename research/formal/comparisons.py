"""Separate Python calculations using exact fractions and explicit calendar days."""
from fractions import Fraction
from hashlib import sha256
from itertools import product

from attachments import require

FIFTH = Fraction(1, 5)
FOUR_FIFTHS = Fraction(4, 5)


def natural(n):
    require(type(n) is int and n >= 0, f"Not a non-negative integer: {n!r}")


def tax(assessed, deducted):
    natural(assessed)
    natural(deducted)
    excess = assessed - deducted
    ratio_ok = excess > 0 and Fraction(excess, assessed) >= FIFTH
    result = excess >= 100_000 and ratio_ok
    strict = excess >= 100_000 and Fraction(deducted, assessed) < FOUR_FIFTHS
    gross = assessed >= 100_000 and ratio_ok
    stage = excess >= 100_000 and not excess < assessed * FIFTH
    label = excess >= 100_000 and assessed * FIFTH - excess != 0
    require(stage == result, "Unexpected Stage 13 branch disagreement")
    return result, dict(exclude_equality=strict, gross_test=gross, stage13=stage,
                        worksheet_label=label)


def repair(limit, request, receipt):
    natural(limit)
    natural(request)
    if receipt is not None:
        natural(receipt)
    if not 1 <= request <= limit <= 30 or (receipt is not None and receipt < request):
        return "outside", {}
    if receipt is None:
        return "pending", {}
    extended = limit
    for _ in range(request, receipt + 1):
        extended += 1
    floor = receipt + 7
    return (extended if extended > floor else floor), dict(extended=extended, minimum=floor)


def example(study, row):
    key = study["id"]
    inputs = row["inputs"]
    result, info = (tax if key == "tax" else repair)(**inputs)
    expected = row["expected"]
    require(type(result) is type(expected) and result == expected,
            f"Unexpected outcome: {row['label']}")
    if key == "tax":
        label = "Both thresholds met" if result else "Thresholds not met"
    elif type(result) is int:
        label = f"Day {result}"
    else:
        label = {"outside": "Outside the model", "pending": "Waiting for receipt"}[result]
    return {k: v for k, v in row.items() if k != "expected"} | {
        "result": label, "outcome": result, "alternatives": info,
    }


def tax_grid():
    # Keep the previous grid. Add penny-by-penny windows around the newly
    # identified switch points and a case larger than a machine word.
    assessments = set(range(1, 1_000_000, 137)) | {0, 10**24, 10**24 + 1}
    for centre in (100_000, 200_000, 499_995, 500_000, 600_000):
        assessments.update(range(centre - 10, centre + 11))
    for a in sorted(assessments):
        deductions = {0, a, a + 1}
        if a == 200_000:
            deductions.add(150_000)
        for centre in (4 * a // 5, a - 100_000):
            deductions.update((centre - 1, centre, centre + 1))
        for d in sorted(d for d in deductions if d >= 0):
            result, alt = tax(a, d)
            values = (result, result, alt["exclude_equality"], alt["gross_test"],
                      alt["stage13"], alt["worksheet_label"])
            yield f"T,{a},{d}", ",".join(str(v).lower() for v in values)


def repair_grid():
    for limit in range(1, 31):
        for request in range(1, limit + 1):
            for receipt in [None, request - 1, *range(request, request + 61)]:
                yield repair_row(limit, request, receipt)
        for q in (0, limit + 1):
            for t in (None, q):
                yield repair_row(limit, q, t)
    for l, q, t in product((0, 31), (0, 1, 31), (None, 0, 31)):
        yield repair_row(l, q, t)
    yield repair_row(30, 1, 366)
    yield repair_row(30, 24, 3650)


def repair_row(limit, request, receipt):
    result, _ = repair(limit, request, receipt)
    day = '-' if receipt is None else receipt
    expected = str(result) if isinstance(result, str) else f"{result},{result}"
    return f"R,{limit},{request},{day}", expected


def reference(study):
    key = study["id"]
    rows = dict((tax_grid if key == "tax" else repair_grid)())
    for item in study["examples"]:
        inputs = item["inputs"]
        if key == "tax":
            request = f"T,{inputs['assessed']},{inputs['deducted']}"
        else:
            request = repair_row(**inputs)[0]
        require(request in rows, f"Published example missing from cross-check: {request}")
    # One line of expected output per input, including the result for every
    # public example. The sorted input order is stable and part of the digest.
    transcript = "".join(f"{req}\t{ans}\n" for req, ans in rows.items())
    return rows, sha256(transcript.encode()).hexdigest()
