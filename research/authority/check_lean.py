"""Check the proofs, their statements, boundary examples and deliberate changes."""

import argparse
import json
import os
import re
import subprocess
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from verify import (
    HERE,
    HISTORY,
    MODEL,
    RECEIPTS,
    RECORDS,
    all_events,
    iso,
    read,
    require,
    verify,
)

HISTORY_THEOREMS = (
    "in_view",
    "later_evidence",
    "relevant_action",
    "relevant_support",
    "later_account_at_baseline",
    "jwanczuk_attribution",
    "agnew_on_bear",
    "no_single_action",
)
THEOREMS = (
    "commencement",
    "prior_event",
    "missing_file",
    "same_day",
    "interval",
    "interval_determination",
    "two_dates",
    "example_2010",
)
# All replacements are legal Lean. The expected failure must be inside the named
# proof, so a bad build environment or a typo in a replacement cannot count.
HISTORY_MUTATIONS = (
    (
        "r.occurred ≤ eventsBy ∧ r.dated ≤ evidenceBy)",
        "r.occurred ≤ eventsBy ∧ r.occurred ≤ evidenceBy)",
        "in_view",
    ),
    (
        "r.actor = actor ∧ r.target = some point)).map",
        "r.actor = actor ∧ r.target ≠ some point)).map",
        "agnew_on_bear",
    ),
    (
        "r.actor = actor ∧ r.target = some point)).map",
        "r.witness = actor ∧ r.target = some point)).map",
        "jwanczuk_attribution",
    ),
    (
        "r.witness = source ∧ r.target = some point)).map",
        "r.actor = source ∧ r.target = some point)).map",
        "jwanczuk_attribution",
    ),
    (
        '"jwanczuk-follow", "jwanczuk-ewca", 738804, "jwanczuk"',
        '"jwanczuk-follow", "jwanczuk", 738804, "jwanczuk-ewca"',
        "jwanczuk_attribution",
    ),
)
MUTATIONS = (
    ("day < start", "day ≤ start", "same_day"),
    ("asOf < start then", "asOf ≤ start then", "commencement"),
    ("|| before start determined", "&& before start determined", "prior_event"),
    (
        "settled = .missing ∨ determined = .missing then",
        "settled = .missing ∧ determined = .missing then",
        "missing_file",
    ),
    ("northernIreland : Nat := 734485", "northernIreland : Nat := 734484", "two_dates"),
)


def evidence_days(value, start):
    """All possible truth values of a prior event under the stipulated evidence."""
    if value == "missing":
        return {True, False}
    if value == "absent":
        return {False}
    return {value < start}


def evaluate(start, as_of, settled, determined):
    if start > as_of:
        return "notInForce"
    outcomes = {
        s or d
        for s, d in product(
            evidence_days(settled, start), evidence_days(determined, start)
        )
    }
    if len(outcomes) != 1:
        return "unresolved"
    return "excepted" if True in outcomes else "notExcepted"


def term(value):
    return f"(.dated {value})" if isinstance(value, int) else f".{value}"


def examples(data):
    """Kernel-check individual examples derived from a set-of-possibilities calculation."""
    events = {row["id"]: row for row in all_events(data)}
    for key in ("scots-change", "ni-change"):
        start = iso(events[key]["date"]).toordinal()
        baseline = iso(data["baseline"]).toordinal()
        between = iso("2010-07-01").toordinal()
        evidence = ("missing", "absent", start - 1, start, start + 1, between)
        for as_of, settled, determined in product(
            (start - 1, start, baseline), evidence, evidence
        ):
            answer = evaluate(start, as_of, settled, determined)
            claim = f"Savings.answer {start} {as_of} {term(settled)} {term(determined)}"
            yield f"example : {claim} = .{answer} := by decide"


def check_axioms(output, namespace, theorems):
    for name in theorems:
        if f"'{namespace}.{name}' does not depend on any axioms" in output.splitlines():
            continue
        info = re.findall(
            rf"^'{namespace}\.{name}' depends on axioms: \[(.*?)\]$",
            output,
            re.MULTILINE,
        )
        require(
            len(info) == 1 and set(info[0].split(", ")) <= {"propext", "Quot.sound"},
            f"{name}: expected one report and only the recorded axioms",
        )


def invoke(compiler, script, code, *options):
    script.write_text(code, encoding="utf-8")
    flags = ["-DwarningAsError=true", "-R", str(script.parent)]
    return subprocess.run(
        [compiler, *flags, *options, str(script)],
        cwd=HERE,
        check=False,
        env={**os.environ, "LEAN_PATH": str(script.parent)},
        capture_output=True,
        text=True,
        timeout=90,
    )


def check(compiler):
    data = read(RECORDS)
    verify(data, read(RECEIPTS))
    version = subprocess.check_output(
        [compiler, "--version"], cwd=HERE, text=True, timeout=30
    )
    pin = (HERE / "lean-toolchain").read_text(encoding="utf-8").strip().split(":v")[-1]
    require(
        f"version {pin}," in version, f"expected Lean {pin}, found {version.strip()}"
    )
    checks = list(examples(data))
    with TemporaryDirectory(prefix="lexfold-authority-") as temp:
        work = Path(temp)
        check_model(compiler, work, MODEL, THEOREMS, MUTATIONS)
        check_model(compiler, work, HISTORY, HISTORY_THEOREMS, HISTORY_MUTATIONS)
        weakened = check_statements(compiler, work, checks)
    count = len(THEOREMS) + len(HISTORY_THEOREMS)
    changes = len(MUTATIONS) + len(HISTORY_MUTATIONS)
    print(
        f"Lean {pin} checked {count} theorems against their statements "
        f"and {len(checks)} comparisons. "
        f"Detected {changes} changes to rules, dates or attribution "
        f"and {weakened} weakened theorems."
    )


def check_model(compiler, work, model, theorems, mutations):
    code = model.read_text(encoding="utf-8")
    require(
        tuple(re.findall(r"^theorem (\w+)", code, re.MULTILINE)) == theorems,
        "theorem list has changed",
    )
    script = work / model.name
    result = invoke(compiler, script, code, "-o", str(script.with_suffix(".olean")))
    require(result.returncode == 0, result.stdout + result.stderr)
    check_axioms(result.stdout, model.stem, theorems)
    for old, new, proof in mutations:
        require(code.count(old) == 1, f"mutation no longer unique: {old}")
        mutated = code.replace(old, new)
        result = invoke(compiler, work / "Changed.lean", mutated)
        diagnostics = result.stdout + result.stderr
        lines = [
            int(n) for n in re.findall(r"Changed\.lean:(\d+):\d+: error:", diagnostics)
        ]
        start = mutated.index(f"theorem {proof} ")
        first = mutated[:start].count("\n") + 1
        last = first + mutated[start:].split("\n\n")[0].count("\n")
        require(
            result.returncode == 1 and any(first <= n <= last for n in lines),
            f"expected a failure in {proof} after changing {old!r}\n{diagnostics}",
        )


def weakenings():
    """Keep the original proof but drop conclusions or add an assumption."""
    code = HISTORY.read_text(encoding="utf-8")
    for name, weaker in (
        ("later_account_at_baseline", "(view entries baseline baseline).length ≤ 11"),
        (
            "jwanczuk_attribution",
            'supported_actions entries "jwanczuk" "odonnell-reading" = [.follows]',
        ),
    ):
        header = f"theorem {name} :"
        start = code.index(header) + len(header)
        end = code.index(" := by", start)
        yield HISTORY, name, code[:start] + " " + weaker + code[end:]

    code = MODEL.read_text(encoding="utf-8")
    name = "interval_determination"
    header = f"theorem {name} (earlier later asOf day : Nat)"
    require(code.count(header) == 1, f"missing declaration: {name}")
    yield MODEL, name, code.replace(header, header + " (_extra : earlier = later)")


def check_statements(compiler, work, checks):
    statements = (HERE / "Statements.lean").read_text(encoding="utf-8")
    expected = [f"Savings.{name}" for name in THEOREMS] + [
        f"History.{name}" for name in HISTORY_THEOREMS
    ]
    body = re.sub(r"/-.*?-/", "", statements, flags=re.S)
    names = re.findall(r"^example : .*? := (\w+\.\w+)$", body, re.M | re.S)
    require(names == expected, "theorem statement inventory has changed")
    script = work / "Statements.lean"
    result = invoke(compiler, script, statements + "\n" + "\n".join(checks) + "\n")
    require(result.returncode == 0, result.stdout + result.stderr)

    challenges = list(weakenings())
    for model, name, code in challenges:
        weak = work / f"Weaker{model.name}"
        result = invoke(compiler, weak, code, "-o", str(weak.with_suffix(".olean")))
        require(result.returncode == 0, result.stdout + result.stderr)
        check_axioms(result.stdout, model.stem, [name])
        challenge = statements.replace(f"import {model.stem}", f"import {weak.stem}")
        result = invoke(compiler, script, challenge, "--json")
        messages = [json.loads(line) for line in result.stdout.splitlines()]
        require(
            result.returncode == 1
            and len(messages) == 1
            and messages[0]["severity"] == "error"
            and messages[0]["data"].startswith(f"Type mismatch\n  {name}\n"),
            f"expected a statement mismatch for {name}\n{result.stdout}{result.stderr}",
        )
    return len(challenges)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lean", default="lean", help="Lean executable or absolute path"
    )
    check(parser.parse_args().lean)
