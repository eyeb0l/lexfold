"""Recheck the frozen evidence and calendar. Use --lean for a fresh proof replay."""
from __future__ import annotations

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from calendar_check import ASSENT, HERE, LAST_START, evaluate, report, require, worked
from sources_timing import captures, verify

MODULES = ("Timing", "Statements", "Trace")
CLAIMS = {
    "regimes": "The claim selects the former rule. For newer claims the start selects the amended branch.",
    "time_difference": "The alternative adds exactly the last-day-only cases to the filing-day test.",
    "withdrawal_partition": "Earlier and later unprotected revocation together cover every such withdrawal.",
    "amended": "Both amended routes reduce to suitability, surviving effect and the relevant date test.",
    "former": "The former route reduces to suitability, period-end effect and no unexcused cessation.",
    "transitional_gain": "Characterise every route added by the transition over the ordinary amended rule.",
    "former_survives": "Holding the other inputs fixed, every former success survives the transition.",
    "old_only": "Without directions an old success lost under the ordinary new rule requires supersession.",
    "transition_only": "The extra cases beyond the union of the two other rules are exactly intervening expiries of suitable certificates in force at period end.",
    "stable_dates": "The amended routes agree when the only possible event is unprotected revocation.",
    "later_period": "Identify when choosing the completion period instead of a later period changes the positive test.",
    "interim_at_completion": "The amended interim route at completion requires abandonment.",
    "later_revocation": "Unprotected later revocation removes a route that was good at submission.",
    "earlier_loss": "Given a surviving earlier route, every earlier route fails exactly when all completion routes fail.",
    "expiry_gap": "A simple intervening expiry succeeds only in transition.",
    "supersession_gap": "Intervening supersession survives both the former rule and transition.",
    "later_grant": "A grant after period end can survive both amended rules and fail the old rule.",
}


def shared():
    folder = HERE.parents[2] / "formal"
    sys.path.insert(0, str(folder))
    try:
        spec = spec_from_file_location("formal_verifier", folder / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def source(module):
    return (HERE / (module + ".lean")).read_text(encoding="utf-8")


def inventory():
    for name in MODULES:
        text = source(name)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", text),
                "Audit Lean source " + name)
        require(re.findall(r"^import .*", text, re.M) == ["import Init" if name == "Timing" else "import Timing"],
                "Audit imports " + name)
    text = source("Timing")
    require(f"if claim < {ASSENT.toordinal()} then .former" in text and
            f"if start ≤ {LAST_START.toordinal()} then .transition" in text, "Calendar ordinals")
    names = [(m[1], text.count("\n", 0, m.start()) + 1) for m in re.finditer(r"^theorem (\w+)\b", text, re.M)]
    locked = re.findall(r"^example :.*? := (\w+)$", source("Statements"), re.M | re.S)
    require([n for n, _ in names] == list(CLAIMS) == locked, "Statements or proof inventory")
    return [dict(id=n, file="Timing.lean", line=line, meaning=CLAIMS[n]) for n, line in names]


def controls(suite, work):
    def mutant(name, before, after):
        text = source("Timing")
        require(text.count(before) == 1, "Mutation site " + name)
        (work / (name + ".lean")).write_text(text.replace(before, after), encoding="utf-8")

    def against(name, module):
        target = name + module
        (work / (target + ".lean")).write_text(source(module).replace("import Timing", "import " + name))
        return target

    mutant("Boundary", "if start ≤ 739189", "if start < 739189")
    bad = suite.compile("Boundary", expect_error=True)
    # The strict cutoff invalidates the partition and two branches of the
    # later-period comparison. It also leaves one simplification unused.
    positions = inventory()
    failures = []
    for message in bad:
        theorem = next(item["id"] for item in reversed(positions) if item["line"] <= message["pos"]["line"])
        data = message["data"]
        if data.startswith("`grind` failed") and "739189" in data:
            failures.append(theorem)
        else:
            require(theorem == "later_period" and data.startswith("This simp argument is unused:"),
                    "Unexpected diagnostic at the period boundary")
    require(sorted(failures) == ["later_period", "later_period", "regimes"],
            "Wrong proof failures at the period boundary")

    mutant("Weak", "theorem earlier_loss (earlier", "theorem earlier_loss (_known : True) (earlier")
    require(not suite.compile("Weak"), "Weakened theorem failed to compile")
    bad = suite.compile(against("Weak", "Statements"), expect_error=True)
    require(len(bad) == 1 and "earlier_loss" in bad[0]["data"] and "type mismatch" in bad[0]["data"].lower(),
            "Wrong diagnostic for added premise")

    # Remove the final-certificate branch for completed work. The general
    # proofs survive because they abstract over the suitability test. The
    # calendar implementation must be able to catch this independently.
    mutant("WrongForm", "| .completed, .final | .abandoned", "| .abandoned")
    require(not suite.compile("WrongForm") and not suite.compile(against("WrongForm", "Statements")),
            "Unexpected proof failure for restricted final route")
    test = worked()["completed-final"]
    answer = suite.run(suite.lean, "--run", against("WrongForm", "Trace") + ".lean",
                       stdin=test.wire() + "\n").stdout
    require(evaluate(test)["result"] == "met" and answer.endswith(",false,failed\n"),
            "Failed to detect the lost final route")

    good = test.wire()
    for row in ("0" + good + "\n", "-1," + good + "\n", good + ",0\n", good, good.rsplit(",", 1)[0] + ",9\n"):
        suite.run(suite.lean, "--run", "Trace.lean", stdin=row, expect_error=True)


def replay(tools, lean, requests, answers):
    with TemporaryDirectory(prefix="lexfold-certificates-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        for name in MODULES:
            shutil.copyfile(HERE / (name + ".lean"), work / (name + ".lean"))
            require(not suite.compile(name), "Unexpected diagnostics in " + name)
        actual = suite.run(suite.lean, "--run", "Trace.lean", stdin=requests).stdout
        require(actual == answers, "Calendar and Lean traces differ")
        print(f"All {answers.count(chr(10))} calendar traces agree", flush=True)
        controls(suite, work)
        print("Rejected the strict threshold, weaker statement, lost final route and five invalid rows", flush=True)
        proof = work / "proof.ndjson"
        names = ["Lexfold.Timing." + name for name in CLAIMS]
        with proof.open("w", encoding="utf-8") as out:
            suite.run(suite.bin / "leanexport", "Timing", "--", *names, output=out)
        tools.inspect_export(proof, names)
        (work / "nanoda.json").write_text(json.dumps(dict(use_stdin=False, export_file_path=str(proof),
            permitted_axioms=sorted(tools.AXIOMS), unpermitted_axiom_hard_error=True,
            num_threads=2, nat_extension=True, string_extension=True)))
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted all {len(names)} statements", flush=True)


def build(lean=None):
    data, index = captures()
    observed = verify(data)
    summary, requests, answers = report()
    claims = inventory()
    tools = shared()
    if lean:
        replay(tools, lean, requests, answers)
    files = ["../protocol.md", "cases.json", "sources_timing.py", "calendar_check.py", "verify.py",
             "test_timing.py", "../../../formal/verify.py", *(f"{module}.lean" for module in MODULES),
             *(f"{folder}/manifest.json" for folder in ("evidence", "film", "prior", "retry"))]
    return dict(sources=index, observations=observed, calendar=summary, proof=dict(
        lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT, checkers=list(tools.CHECKERS),
        axioms=sorted(tools.AXIOMS), claims=claims,
        controls=["Exclude 30 October.", "Give the completion theorem an extra premise.",
                  "Deny a final certificate on completion.", "Five malformed replay rows."],
        inputs={name: sha256((HERE / name).read_bytes()).hexdigest() for name in files}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Path to the pinned Lean executable")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("Recording requires --lean")
    data = build(args.lean)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    out = HERE / "results.json"
    if args.record:
        out.write_text(text, encoding="utf-8")
    require(text == out.read_text(encoding="utf-8"), "Changed evidence, calendar or proof files")
    print("Certificate register verified", "with Lean" if args.lean else "offline (Lean not run)")
