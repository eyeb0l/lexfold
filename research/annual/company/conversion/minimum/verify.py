"""Check the fixed-list study offline or replay all its proofs with the pinned Lean."""
from __future__ import annotations

import argparse
from datetime import date
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations, product
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FORMAL = HERE.parents[3] / "formal"
CLAIMS = {
    "preserve_order": "Every ordered history has an allowed code, including the restrictions on sharing the middle day.",
    "preserve_answer": "Encoding the five dates preserves the answer to each of the twelve checks.",
    "preserve_lists": "A list of histories separates the checks exactly when its list of codes does.",
    "ordinary_contrast": "Every separating list needs 1000, so an earlier day and room for all required waits must exist.",
    "minimum_shape": "Every separating list has at least four rows plus one per strict step, with equality fixing the codes up to permutation.",
    "sufficient": "Any list containing the displayed minimum codes separates every pair of checks.",
    "realise_code": "Given an earlier day and room for the waits, every allowed code has an explicit ordered history.",
    "witness": "The constructed histories realise the minimum codes and separate all twelve checks at the stated size.",
    "feasible": "A fixed list fits a budget exactly when the dates have enough room and the budget covers four rows plus one per strict step.",
    "april": "For 30 October 2024 and the two April 2025 cut-offs, the four minimum budgets are four, five, five and six.",
    "alternative": "With same-day steps allowed, a six-row list separates every pair without either 0002 or 0022.",
    "indispensable": "The specified essential codes are exactly those found in every separating list of any length.",
    "catalogue_exact": "Whenever separation is possible, the catalogue contains exactly the codes realised by ordered histories.",
    "class_totals": "The four regimes have 30, 24, 24 and 21 codes, giving 17, 13, 13 and 11 distinct nonconstant answer patterns.",
}
REGIMES = {"any": (False, False), "later_decision": (False, True),
           "later_application": (True, False), "distinct": (True, True)}
DATES = ("ordinary_application", "ordinary_grant", "enquiry", "application", "decision")
D = date(2024, 10, 30).toordinal()
C = date(2025, 4, 29).toordinal()
CHANGES = [
    ("old < D", "old ≤ D", ".application, .full, .first", (D, D, D, D, D)),
    ("later ≤ last", "later < last", ".grant, .decision, .first", (D-1, D-1, C, C, C)),
    (".full => x.full", ".full => x.enquiry", ".grant, .full, .first", (D-1, D-1, C, C+1, C+1)),
    (".second => C + 1", ".second => C + 2", ".grant, .decision, .second", (D-1, D-1, C, C, C+2)),
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def shared():
    sys.path.insert(0, str(FORMAL))
    try:
        spec = spec_from_file_location("formal_verifier", FORMAL / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def source(name):
    return (HERE / (name + ".lean")).read_text(encoding="utf-8")


def inventory():
    for name, dependency in (("Windows", "Init"), ("Statements", "Windows")):
        text = source(name)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", text),
                "Check proof assumptions in " + name)
        require(re.findall(r"^import .*", text, re.M) == ["import " + dependency], "Imports in " + name)
    text = source("Windows")
    items = [dict(id=m[1], line=text.count("\n", 0, m.start()) + 1, meaning=CLAIMS[m[1]])
             for m in re.finditer(r"^theorem (\w+)\b", text, re.M)]
    locks = re.findall(r"^example :.*? := (\w+)$", source("Statements"), re.M | re.S)
    require([item["id"] for item in items] == list(CLAIMS) == locks, "Changed proof inventory")
    return items


def record(values):
    return "⟨" + ", ".join(map(str, values)) + "⟩"


def codes(items):
    return "[" + ", ".join(map(record, items)) + "]"


def comparison():
    """Generate independently checked Lean examples from just the fixed-list experiment."""
    data = json.loads((HERE / "../cases.json").read_text(encoding="utf-8"))["experiment"]
    combinations_ = product(DATES[:2], ("application", "enquiry", "decision"), (C, C+1))
    rules = [dict(id=i, ordinary=a, later=b, last=date.fromordinal(c).isoformat())
             for i, (a, b, c) in enumerate(combinations_, 1)]
    require(data["rules"] == rules and data["regimes"].keys() == REGIMES.keys(), "Check rule order")
    require((D, C, C+1) == (739189, 739370, 739371), "Check the ordinal dates")
    lines = ["import Windows", "open Lexfold.Windows"]
    rows = {}
    for key, sample in sorted(data["cases"].items()):
        events = sample["events"]
        dates = {k: date.fromisoformat(events[k]).toordinal() for k in DATES}
        a, g, e, f, d = dates.values()
        require(a <= g <= e <= f <= d and D <= e, "Date order for " + key)
        digits = [int(a >= D) + int(g >= D)] + [int(t > C) + int(t > C+1) for t in (e, f, d)]
        require(key == "".join(map(str, digits)), "Date code for " + key)
        answers = [dates[t["ordinary"]] < D and dates[t["later"]] <= date.fromisoformat(t["last"]).toordinal()
                   for t in rules]
        require(all(type(v) is bool for v in sample["passes"]) and sample["passes"] == answers,
                "Answers for " + key)
        rows[key] = answers
        lines.append(f"""example : let x : Dates := {record(dates.values())}
    ordered {D} false false x ∧ encode {D} {C} x = {record(key)} ∧
    rules.map (fun t => answer {D} {C} t x) = {json.dumps(answers)} := by
  unfold ordered
  decide""")

    summary = {}
    for regime, (q, r) in REGIMES.items():
        flags = f"{str(q).lower()} {str(r).lower()}"
        current = data["regimes"][regime]
        pool = ["".join(map(str, (o, e, f, d))) for o, e, f, d in product(range(3), repeat=4)
                if e <= f <= d and not (q and e == f == 1) and not (r and f == d == 1)]
        if not q and not r:
            require(pool == sorted(rows), "Check coverage of all date codes")
        informative = {key: tuple(rows[key]) for key in pool if len(set(rows[key])) > 1}
        require(len(set(informative.values())) == len(informative), "Repeated informative signature")
        forced = {}
        for i, j in combinations(range(len(rules)), 2):
            differences = [k for k in pool if rows[k][i] != rows[k][j]]
            require(differences, "Indistinguishable pair")
            if len(differences) == 1:
                forced.setdefault(differences[0], []).append([i+1, j+1])
        basis, = current["examples"]
        require(len(basis) == len(set(basis)) == 4 + q + r and set(basis) <= set(pool),
                "Check minimum codes in " + regime)
        require(len(set(zip(*(rows[k] for k in basis)))) == 12, "Minimum example fails in " + regime)
        expected = dict(distinct_enquiry=q, distinct_decision=r, classes=len(pool), size=len(informative),
                        smallest=len(basis), indispensable=forced)
        require(all(current[k] == v for k, v in expected.items()), "Regime mismatch for " + regime)
        summary[regime] = dict(classes=len(pool), informative=len(informative), minimum=basis,
                               indispensable=sorted(forced))
        lines.append(f"""example : catalogue {flags} = {codes(pool)} ∧
    (basis {flags}).Perm {codes(basis)} ∧
    (essential {flags}).Perm {codes(sorted(forced))} := by decide""")
    return dict(dated_rows=len(rows), answers=len(rows)*len(rules), regimes=summary), "\n\n".join(lines)+"\n"


def mutations():
    definition = re.search(r"^def answer .*?\n\n", source("Windows"), re.M | re.S)[0]
    tests = ["import Windows", "open Lexfold.Windows"]
    for i, (old, new, t, ds) in enumerate(CHANGES):
        require(definition.count(old) == 1, "Check the mutation site for " + old)
        variant = definition.replace(old, new).replace("def answer", f"def changed{i}")
        args = f"{D} {C} ⟨{t}⟩ {record(ds)}"
        tests.extend([variant, f"example : answer {args} ≠ changed{i} {args} := by decide"])
    return "\n\n".join(tests) + "\n"


def replay(tools, lean, examples, changes):
    with TemporaryDirectory(prefix="lexfold-windows-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        for name in ("Windows", "Statements"):
            shutil.copyfile(HERE / (name + ".lean"), work / (name + ".lean"))
            require(not suite.compile(name), "Unexpected diagnostics in " + name)
        for name, text in (("Examples", examples), ("Changes", changes)):
            (work / (name + ".lean")).write_text(text, encoding="utf-8")
            require(not suite.compile(name), "Unexpected diagnostics in " + name)
        print("Lean matched the dated answers, catalogues, minima and indispensable rows.", flush=True)

        target = "theorem april (n : Nat) :"
        require(source("Windows").count(target) == 1, "Check weakening site")
        weaker = source("Windows").replace(target, "theorem april (n : Nat) (_positive : 0 < n) :")
        locks = source("Statements").replace("import Windows", "import Weaker")
        (work / "Weaker.lean").write_text(weaker, encoding="utf-8")
        (work / "Challenge.lean").write_text(locks, encoding="utf-8")
        require(not suite.compile("Weaker"), "Restricted budget statement failed to compile")
        errors = suite.compile("Challenge", expect_error=True)
        require(len(errors) == 1 and errors[0]["data"].startswith("Type mismatch\n  april"),
                "Missing independent rejection of the extra premise")
        print(f"Detected {len(CHANGES)} changes and rejected a weakened statement.", flush=True)

        proof = work / "proof.ndjson"
        names = ["Lexfold.Windows." + name for name in CLAIMS]
        with proof.open("w", encoding="utf-8") as stream:
            suite.run(suite.bin / "leanexport", "Windows", "--", *names, output=stream)
        tools.inspect_export(proof, names)
        config = dict(use_stdin=False, export_file_path=str(proof), permitted_axioms=sorted(tools.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)
        (work / "nanoda.json").write_text(json.dumps(config), encoding="utf-8")
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted all {len(names)} statements", flush=True)


def build(lean=None):
    claims = inventory()
    tools = shared()
    experiment, examples = comparison()
    changes = mutations()
    if lean:
        replay(tools, lean, examples, changes)
    files = ("Windows.lean", "Statements.lean", "verify.py", "../../../../formal/verify.py")
    return dict(experiment=experiment, proof=dict(
        lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT, checkers=list(tools.CHECKERS),
        axioms=sorted(tools.AXIOMS), claims=claims, mutations=CHANGES,
        restriction="Adding a positive-budget premise excludes zero from the April statement.",
        examples_sha256=sha256(examples.encode()).hexdigest(),
        inputs={name: sha256((HERE / name).read_bytes()).hexdigest() for name in files}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Path to the pinned Lean executable")
    parser.add_argument("--record", action="store_true", help="Refresh the register after a full replay")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("--record requires --lean")
    body = json.dumps(build(args.lean), ensure_ascii=False, indent=2) + "\n"
    out = HERE / "results.json"
    if args.record:
        out.write_text(body, encoding="utf-8")
    require(body == out.read_text(encoding="utf-8"), "Changed dates, proof or verifier")
    print("Fixed lists checked", "with Lean" if args.lean else "offline (Lean not run)")
