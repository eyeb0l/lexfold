"""Check the answer key from the facts and enumerate competing eligibility rules."""
from collections import Counter
from csv import DictReader
from fractions import Fraction
from itertools import product, pairwise
import json
import re

from materials import HERE, ORDERS, cases, prompt

SIGNS = "<=>"
CELLS = tuple(a+b for a in SIGNS for b in SIGNS)
RULES = tuple(dict(zip(CELLS, bits)) for bits in product((False, True), repeat=9))
MONOTONE = tuple(rule for rule in RULES if
                 all(rule[x+y] <= rule[u+y] for x, u in pairwise(SIGNS) for y in SIGNS) and
                 all(rule[x+y] <= rule[x+v] for y, v in pairwise(SIGNS) for x in SIGNS))
CODES = ("CFI", "ECFI", "C", "CFIR", "CFI", "C", "ECFI", "F")


def require(value, message):
    if not value:
        raise ValueError(message)


def integer(n):
    return type(n) is int and n > 0


def sign(x):
    return "<" if x < 0 else ">" if x > 0 else "="


def cell(assessment, excess):
    return sign(excess-1000) + sign(Fraction(excess, assessment)-Fraction(1, 5))


def solve(q):
    """Ordinary positive whole-pound examples, with stipulated adjusted deductions and claim validity."""
    assessment, deductions, claim = q["assessed"], q["deductions"], q["claim"]
    require(integer(assessment) and not assessment % 5, "Need an exact fifth")
    require(len(deductions) in (1, 2) and len(set(deductions)) == len(deductions)
            and all(integer(d) and d < assessment for d in deductions), "Deductions")
    fifth = assessment // 5
    excesses = [assessment - d for d in deductions]
    require(claim is None or integer(claim) and claim < min(excesses), "Claim not smaller on both records")
    require(all(r % 2 == 0 for r in excesses) and (claim is None or not claim % 2), "Need whole-pound halves")
    decision = []
    for excess in excesses:
        qualifies = excess >= 1000 and 5*excess >= assessment
        require(qualifies or claim is None, "Reduction outside the exercise")
        decision.append((claim if claim is not None else excess)//2 if qualifies else 0)
    instruction = "hold" if len(set(decision)) > 1 else "pay" if decision[0] else "none"
    return dict(file=q["id"], fifth=fifth, excess=excesses, each=decision, instruction=instruction,
                cells=[cell(assessment, e) for e in excesses], sources=CODES[int(q["id"][1])-1])


def read_key():
    with (HERE/"key.csv").open(encoding="utf-8", newline="") as stream:
        return list(DictReader(stream, strict=True))


def check_key(questions, answer_key):
    required = [p+str(i) for p in "AB" for i in range(1, 9)]
    require([q["id"] for q in questions] == required, "Case order")
    solutions = {}
    for q, k in zip(questions, answer_key, strict=True):
        r = solve(q)
        name = q["id"]
        for field in ("file", "fifth", "instruction", "sources"):
            require(str(r[field]) == k[field], name+" "+field)
        for field in ("excess", "each"):
            require([*map(str, r[field]), *([""] if len(r[field]) == 1 else [])] ==
                    [k[field+"_1"], k[field+"_2"]], name+" alternatives")
        text = prompt(q)
        figures = [int(n.replace(",", "")) for n in re.findall("£([0-9,]+)", text)]
        expected = [q["assessed"], *q["deductions"]] + ([q["claim"]] if q["claim"] is not None else [])
        require(figures == expected and ("on either record" in text) == (q["claim"] is not None)
                and ("Two records" in text) == (len(q["deductions"]) == 2), name+" prompt")
        solutions[name] = r
    for form in "AB":
        rows = [q for q in questions if q["id"].startswith(form)]
        require([i+1 for i, q in enumerate(rows) if q["claim"] is not None] == [4], "One valid reduction")
        require([i+1 for i, q in enumerate(rows) if len(q["deductions"]) > 1] == [2, 3, 4, 7, 8], "Conflict files")
        require([q["id"][1] for q in rows if solutions[q["id"]]["instruction"] == "hold"] == ["2", "7"],
                "Both kinds of material uncertainty")
        require(rows[3]["claim"] < min(1000, rows[3]["assessed"]//5), "Claim must expose retesting")
    prompts = {q["id"]: q for q in questions}
    for first, second in (("A4", "B7"), ("B4", "A7")):
        require(all(prompts[first][f] == prompts[second][f] for f in ("assessed", "deductions")),
                "Unmatched reductions")
        require(len(set(solutions[first]["each"])) == 1 and len(set(solutions[second]["each"])) == 2
                and min(solutions[second]["each"]) > 0, "Conditional positive amounts")
    require(prompts["A5"]["assessed"] == prompts["B5"]["assessed"] == 5000 and
            prompts["A5"]["deductions"] == prompts["B5"]["deductions"] == [4000], "Double equality")
    return solutions


def action(amounts):
    return "hold" if len(set(amounts)) > 1 else amounts[0]


def observations(rows, rule, *, alternatives):
    """A rival table changes only eligibility. Conditional arithmetic and holding are fixed."""
    results = []
    for row in rows:
        values = tuple((row["claim"] or excess)//2 if rule[c] else 0
                       for c, excess in zip(row["cells"], row["excess"], strict=True))
        results.append(values if alternatives else action(values))
    return tuple(results)


def partition(rows, *, alternatives):
    actual = tuple(tuple(r["each"]) if alternatives else action(r["each"]) for r in rows)
    predictions = [observations(rows, rule, alternatives=alternatives) for rule in RULES]
    compatible = [rule for rule, prediction in zip(RULES, predictions, strict=True) if prediction == actual]
    groups = Counter(predictions)
    return dict(tables=len(compatible), monotone=sum(r in MONOTONE for r in compatible),
                distinct_patterns=len(groups), largest_tie=max(groups.values()),
                unique_patterns=sum(v == 1 for v in groups.values()),
                positive_cells=[[k for k in CELLS if r[k]] for r in compatible])


def coverage(questions, solutions):
    rows = [dict(solutions[q["id"]], claim=q["claim"]) for q in questions]
    out = {}
    for scope, group in (("all", rows), ("without_claim", [r for r in rows if r["claim"] is None])):
        cells = Counter(c for row in group for c in row["cells"])
        counts = {k: cells[k] for k in CELLS}
        out[scope] = dict(branches=sum(cells.values()), cells=counts, represented=len(cells))
        for name, full in (("final_only", False), ("with_branches", True)):
            out[scope][name] = partition(group, alternatives=full)
    return out


def comparison():
    data = json.loads((HERE/"cases.json").read_bytes())
    require({k: v for k, v in data.items() if k != "cases"} == dict(
        version=3, law_at="2025-01-01", assessment_year="2023–24", payment_year="2024–25", currency="GBP"), "Header")
    questions = cases()
    solutions = check_key(questions, read_key())
    require((len(RULES), len(MONOTONE)) == (512, 20), "Decision tables")
    by_form = {form: coverage([q for q in questions if q["id"].startswith(form)], solutions) for form in "AB"}
    require(by_form["A"] == by_form["B"], "Different types of comparison on the two forms")
    base = json.loads((HERE.parent/"keys.json").read_bytes())["cases"]
    start = {q["id"]: solve(q) for q in base}
    require(all(q["each"] == start[q["id"]]["each"] and q["decision"] == start[q["id"]]["instruction"]
                for q in base), "Reproduce previous amounts and decisions")
    previous = coverage(base, start)
    require(previous["all"]["with_branches"]["tables"] == 8 and
            previous["without_claim"]["with_branches"]["monotone"] == 2, "Historical coverage")
    for group in by_form.values():
        for name, branches in (("all", 13), ("without_claim", 11)):
            row = group[name]
            require(row["branches"] == branches and row["represented"] == 9 and
                    row["with_branches"]["tables"] == row["with_branches"]["monotone"] == 1,
                    "Eligibility table coverage")
            require(row["final_only"]["tables"] == 1, "Only the correct table can pass all final instructions")
            require(row["final_only"]["distinct_patterns"] == 128 and
                    row["with_branches"]["distinct_patterns"] == 512, "Pattern collisions")
    conflicts = {q["id"]: q for q in questions if len(q["deductions"]) == 2}
    before = {name: solve(dict(q, claim=None))["each"] for name, q in conflicts.items()}
    decisions = {name: solutions[name]["each"] for name in conflicts}
    mistakes = {}
    for name, rule in (
            ("never_hold", lambda k, a, b: False), ("always_hold", lambda k, a, b: True),
            ("compare_payability", lambda k, a, b: bool(a) != bool(b)),
            ("compare_before_reduction", lambda k, a, b: action(before[k]) == "hold")):
        mistakes[name] = [k for k, (a, b) in decisions.items() if rule(k, a, b) != (a != b)]
    require(mistakes["compare_payability"] == ["A7", "B7"] and
            mistakes["compare_before_reduction"] == ["A4", "B4"], "Conflict alternatives")
    require(all(sorted(column) == list("12345678") for column in zip(*ORDERS, strict=True)) and
            Counter(pair for row in ORDERS for pair in pairwise(row)) ==
            Counter((a, b) for a in "12345678" for b in "12345678" if a != b), "Position and predecessor balance")
    return dict(version=3, status="Unadministered design. No participants, results or live draw.",
                previous=previous, by_form=by_form, files=solutions, errors_by_hold_rule=mistakes,
                orders=list(ORDERS), cells="Cash first, then fraction. < below, = equal, > above.",
                scope="Eligibility tables only, fixing the reduction arithmetic and referral rule. "
                      "Exhausting nine cells cannot validate general tax calculations or predict reader behaviour.")
