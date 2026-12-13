"""Replay an independent solve and look for wrong rules the packets cannot expose."""
from collections import Counter, defaultdict
from csv import DictReader
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOLVE = "8ba5ec930fae43df04fa2e600094f88f4527c1492518dee8ebf2e436c775e729"


def require(value, reason):
    if not value:
        raise ValueError(reason)


def sign(x):
    return (x > 0) - (x < 0)


def cell(assessment, deduction):
    """Signs of cash and exact fraction comparisons. No percentages or rounding."""
    require(assessment > deduction >= 0, "the examples require positive excess")
    excess = assessment - deduction
    return sign(excess - 1000), sign(Fraction(excess, assessment) - Fraction(1, 5))


def eligible(pair):
    return min(pair) >= 0


def outcome(assessment, deduction, claim=None):
    """Return each instalment in pounds, or None if no payment is required."""
    due = eligible(cell(assessment, deduction))
    if claim is not None:
        require(due and 0 < claim < assessment - deduction, "outside the assumed claim facts")
        return Fraction(claim, 2)
    return Fraction(assessment - deduction, 2) if due else None


def decision(branches):
    require(bool(branches), "no records")
    if len(set(branches)) != 1:
        return "hold"
    return "none" if branches[0] is None else str(branches[0])


def frozen():
    data = (HERE / "independent.tsv").read_bytes()
    require(sha256(data).hexdigest() == SOLVE, "the pre-comparison solve has changed")
    rows = list(DictReader(data.decode("utf-8").splitlines(), delimiter="\t"))
    require(len(rows) == 16, "branch count")
    return rows


def compare(rows, key):
    groups = defaultdict(list)
    cells = Counter()
    plain = Counter()
    for row in rows:
        groups[row["file"]].append(row)
    require(len(key) == len(groups) == 12 and [v["id"] for v in key] == list(groups), "file order")
    for record in key:
        name = record["id"]
        group = groups[name]
        assessed = record["assessed"]
        claim = record["claim"]
        payments = []
        for row, deducted, excess, each in zip(group, record["deductions"], record["excess"],
                                               record["each"], strict=True):
            require(int(row["assessed"]) == assessed and int(row["deducted"]) == deducted
                    and int(row["excess"]) == assessed - deducted == excess
                    and int(row["one_fifth"]) == record["fifth"] == Fraction(assessed, 5)
                    and row["claimed"] == ("-" if claim is None else str(claim)), name + " figures")
            pay = outcome(assessed, deducted, claim)
            require(row["outcome_each"] == ("none" if pay is None else str(pay))
                    and row["basis_each_if_payable"] == ("-" if pay is None else str(2 * pay))
                    and each == (0 if pay is None else pay), name + " payment")
            payments.append(pay)
            pair = cell(assessed, deducted)
            cells[pair] += 1
            if claim is None:
                plain[pair] += 1
            require((pair[0] == 0 or eligible(pair)) == eligible(pair), name + " cash shortcut detected")
        require(all(row["file_decision"] == decision(payments) for row in group), name + " solve")
        expected = decision(payments)
        require(record["decision"] == ("pay" if expected.isdigit() else expected), name + " key")
        payable = [pay is not None for pay in payments]
        require((decision(payments) == "hold") == (len(set(payable)) > 1), name + " hold shortcut detected")
    return cells, plain


def check_exposure(cells, plain):
    # Generate one exact, no-claim example per sign pair, with small increments
    # around the cash boundary. Each has a whole-pound half and fifth.
    grid = {}
    for excess, offset in product((998, 1000, 1002), (-2, 0, 2)):
        assessed = 5 * (excess + offset)
        deducted = assessed - excess
        pair = cell(assessed, deducted)
        require(pair not in grid, "duplicate cell")
        grid[pair] = (assessed, deducted)
        should_pay = excess >= max(1000, assessed // 5)
        require(outcome(assessed, deducted) == (excess // 2 if should_pay else None), "grid arithmetic")
    require(len(grid) == 9, "incomplete grid")
    require(set(grid) - set(cells) == {(-1, -1), (-1, 0), (0, -1)}, "review packet coverage")
    require(set(cells) - set(plain) == {(0, 0)}, "review reduction coverage")
    # All deterministic yes/no tables that can see just the two comparison
    # signs. Missing positions admit arbitrary choices, including bad ones.
    tables = [dict(zip(grid, values)) for values in product((False, True), repeat=9)]
    # A stronger assumption forbids withdrawing a yes when one comparison
    # improves and the other does not get worse.
    ordered = [(a, b) for a in grid for b in grid if a[0] <= b[0] and a[1] <= b[1]]
    monotone = [t for t in tables if all(t[a] <= t[b] for a, b in ordered)]

    def fits(sample, candidates):
        return sum(all(t[pair] == eligible(pair) for pair in sample) for t in candidates)

    require((len(tables), len(monotone)) == (512, 20), "candidate count")
    require([fits(s, tables) for s in (cells, plain, grid)] == [8, 16, 1], "table count")
    require([fits(s, monotone) for s in (cells, plain, grid)] == [1, 2, 1], "monotone count")
    require(outcome(5000, 4000) == 500, "equality with no claim")
    require(grid[(0, -1)] == (5010, 4010) and outcome(5010, 4010) is None, "cash counterexample")
    unequal = [outcome(6000, d) for d in (4600, 4700)]
    equal = [outcome(6000, d, 1100) for d in (4600, 4700)]
    require(unequal == [700, 650] and decision(unequal) == "hold", "amount counterexample")
    require(equal == [550, 550] and decision(equal) == "550", "claim counterexample")
    return grid


def verify():
    key = json.loads((HERE.parent / "keys.json").read_text(encoding="utf-8"))
    cells, plain = compare(frozen(), key["cases"])
    grid = check_exposure(cells, plain)
    print("12 files and 16 branches match the independent answer sheet.")
    print("Packet branches in each cell (rows cash, columns fraction, both below/equal/above)")
    for i in (-1, 0, 1):
        print(" ".join(str(cells[i, j]) for j in (-1, 0, 1)))
    print(f"{len(cells)}/{len(grid)} cells observed. 8 of 512 possible decision tables fit.")
    print("1 of 20 monotone tables fits all branches. 2 fit the no-claim branches alone.")
    print("Counterexamples confirmed for automatic cash equality and comparing only yes/no outcomes.")


if __name__ == "__main__":
    verify()
