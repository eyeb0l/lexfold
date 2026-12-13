"""Reproduce the frozen sentencing study. Add --lean for proof and differential replay."""

from argparse import ArgumentParser
from datetime import date, timedelta
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from records import HERE, RESEARCH, require, sources
from replay import comparisons, MUTATIONS

FORMAL = RESEARCH / "formal"
PINS = (
    "capture.py",
    "records.py",
    "replay.py",
    "verify.py",
    "Entries.lean",
    "Statements.lean",
    "Compare.lean",
    "study.json",
    "evidence/manifest.json",
)


def runner():
    sys.path.insert(0, str(FORMAL))
    try:
        spec = spec_from_file_location("proof_tools", FORMAL / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def root_names(program):
    names = []
    for short in ("Entry", "Charge"):
        ns = f"Lexfold.{short}"
        prefix = "namespace " + ns + "\n"
        require(program.count(prefix) == program.count("end " + ns) == 1,
                "Missing or repeated declaration namespace")
        section = program.split(prefix)[1].split("end " + ns)[0]
        names.extend(
            ns + "." + name for name in re.findall(r"^theorem (\w+)\b", section, re.M)
        )
    return names


def check_claims(program, statements, study):
    """Check correspondence with the separate propositions. Only Lean checks their types."""
    names = root_names(program)
    locked = []
    for ns in ("Lexfold.Entry", "Lexfold.Charge"):
        start = "namespace " + ns + "\n"
        require(statements.count(start) == 1, "Missing statement namespace")
        section = statements.split(start, 1)[1].split("end " + ns, 1)[0]
        references = re.findall(r":=\n  (\w+)$", section, re.M)
        require(section.count("example :") == len(references), "Unmatched statement")
        locked.extend(ns + "." + name for name in references)
    require(
        len(set(names)) == len(names) == 10
        and names == locked == [c["name"] for c in study["claims"]],
        "Unmatched claim or statement",
    )
    return names


def public_examples(study, transcript, schedules):
    """Bind five published examples to labelled rows and the observed pound amounts."""
    require(study["draft"] == "DR-SENT-01", "Different draft")
    lines = transcript.splitlines()
    require(len(lines) == len(set(lines)), "Repeated comparison row")
    rows = set(lines)
    starts = [date.fromisoformat(s["start"]) for s in schedules]
    require(starts == [date(2019, 6, 28), date(2020, 4, 14), date(2022, 6, 16)],
            "Review the dates of the three schedules")
    prices = ["£" + str(s["pounds"]) for s in schedules]
    old, april, june = prices
    # The missing-date example uses a representative in-scope hearing.
    cases = [
        ("The day before", ("30 November 2020", "deals with the sentence on 2 December",
                            "must treat the person as just convicted"),
         "The earlier law continues.",
         ["entry,20201202,20201130,sentence,true,saved-sentence,saved-sentence"]),
        ("On the boundary", ("1 December 2020", "deals with the offence on 2 December"),
         "Section 2 does not exclude the Code.",
         ["entry,20201202,20201201,offence,false,no-exclusion,no-exclusion"]),
        ("A missing record", ("says to treat the person as just convicted", "does not give the original date"),
         "Look for the original conviction.",
         ["entry,20201202,0,offence,true,unknown,unknown"]),
        ("Same court, different days", ("1 December 2020", "13 and 14 April 2020", "together on 2 December"),
         f"The 2019 table supplies the {old} entry.",
         ["group,20200413,0,20200413", "group,20200414,1,20200414",
          "group,20200413/20200414,0,20200413", "group,20200414/20200413,0,20200413"]),
        ("A range that crosses a change", ("15 or 16 June 2022",), "Two possible tables remain.",
         ["group,20220615,1,20220615", "group,20220616,2,20220616"]),
    ]
    require(len(study["examples"]) == len(cases), "Example count")
    for item, (label, facts, result, witnesses) in zip(study["examples"], cases, strict=True):
        require(item["label"] == label and all(text in item["facts"] for text in facts)
                and item["result"] == result and set(witnesses) <= rows,
                "Example mismatch: " + label)
    require(f"the {april} entry" in study["examples"][3]["reason"]
            and f"selects {april} and the later one {june}" in study["examples"][4]["reason"],
            "Example amounts differ")
    require("16 to 17 June" in study["examples"][4]["reason"], "Example interval differs")
    # June 17 and 30 are outside the eight-day comparison grid. Visit all the dates
    # in the two stated later intervals using the actual schedule chronology.
    for length in (2, 15):
        selected = {
            max(i for i, start in enumerate(starts) if start <= date(2022, 6, 16) + timedelta(days=n))
            for n in range(length)
        }
        require(selected == {2}, "Later June example")


def witness_program(program):
    require(len(MUTATIONS) == 9, "Unexpected mutation count")
    a = program.split("theorem restatement")[0] + "\nend Lexfold.Entry\n"
    b = (
        program.split("end Lexfold.Entry")[1].split("theorem any_early")[0]
        + "\nend Lexfold.Charge\n"
    )
    definitions = a + b
    tests = []
    for index, (name, (old, new, proposition)) in enumerate(MUTATIONS.items()):
        require(old != new, f"Unchanged mutation: {name}")
        require(definitions.count(old) == 1, f"Mutation site changed: {name}")
        altered = definitions.replace(old, new).replace("Lexfold.", f"Wrong{index}.")
        tests.append(altered.removeprefix("import Init").strip())
        contrary = proposition.replace("Entry.", f"Wrong{index}.Entry.").replace(
            "Charge.", f"Wrong{index}.Charge."
        )
        tests.append(f"example : ¬ ({contrary}) := by decide")
    correct = ["import Entries", "open Lexfold"] + [
        f"example : {prop} := by decide" for _, _, prop in MUTATIONS.values()
    ]
    return "\n\n".join(correct + tests) + "\n"


def weaken(suite, work, program):
    old = "theorem restatement (day : Nat) (date : Option Nat) (act : Occasion) (asNew : Bool) :"
    require(program.count(old) == 1, "Expected the complete entry comparison")
    # Restrict only the published theorem, leaving the other original lemmas
    # able to use its stronger predecessor. The weakened theorem itself proves.
    weak = program.replace("restatement", "originalEquivalent")
    restricted = (
        old[:-1]
        + "(_known : date ≠ none) :\n    source day date act asNew = draft day date act :=\n  originalEquivalent day date act asNew\n\n"
    )
    weak = weak.replace("end Lexfold.Entry", restricted + "end Lexfold.Entry")
    (work / "Weak.lean").write_text(weak)
    locks = (
        (HERE / "Statements.lean").read_text().replace("import Entries", "import Weak")
    )
    (work / "RequireFull.lean").write_text(locks)
    require(not suite.compile("Weak"), "Restriction should still prove")
    failures = suite.compile("RequireFull", expect_error=True)
    require(
        len(failures) == 1
        and "restatement" in failures[0]["data"]
        and "type mismatch" in failures[0]["data"].lower(),
        f"Wrong diagnostic: {failures}",
    )


def replay(lean, tools, names, data, program):
    with TemporaryDirectory(prefix="lexfold-convictions-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        for key in ("Entries", "Statements", "Compare"):
            shutil.copyfile(HERE / f"{key}.lean", work / f"{key}.lean")
            require(not suite.compile(key), f"Diagnostics in {key}")
        actual = suite.run(suite.lean, "--run", "Compare.lean").stdout
        require(
            actual == data, "Entry or schedule results differ from calendar interpreter"
        )
        (work / "Counterexamples.lean").write_text(witness_program(program))
        require(
            not suite.compile("Counterexamples"), "Counterexamples should all prove"
        )
        weaken(suite, work, program)
        print(
            "Calendar comparison, mutations and weakened-statement control passed",
            flush=True,
        )
        proof = work / "proof.ndjson"
        with proof.open("w", encoding="utf-8") as out:
            suite.run(suite.bin / "leanexport", "Entries", "--", *names, output=out)
        tools.inspect_export(proof, names)
        settings = dict(
            use_stdin=False,
            export_file_path=str(proof),
            permitted_axioms=sorted(tools.AXIOMS),
            unpermitted_axiom_hard_error=True,
            num_threads=2,
            nat_extension=True,
            string_extension=True,
        )
        (work / "nanoda.json").write_text(json.dumps(settings))
        for checker, args in tools.CHECKERS.items():
            suite.run(suite.bin / checker, *args)
            print(f"{checker} accepted all {len(names)} claims", flush=True)


def results(lean=None):
    tools = runner()
    provenance = sources()
    counts, data = comparisons(provenance["schedules"])
    study = json.loads((HERE / "study.json").read_text())
    program = (HERE / "Entries.lean").read_text()
    names = check_claims(program, (HERE / "Statements.lean").read_text(), study)
    public_examples(study, data, provenance["schedules"])
    require(
        not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe)\b", program),
        "Audit proofs",
    )
    witness_program(program)
    if lean:
        replay(lean, tools, names, data, program)
    return dict(
        studies=[study],
        baseline="2025-01-01",
        lean=tools.LEAN_VERSION,
        commit=tools.LEAN_COMMIT,
        checkers=list(tools.CHECKERS),
        axioms=sorted(tools.AXIOMS),
        sources=provenance,
        comparisons=counts,
        counterexamples=[dict(change=k, correct=v[2]) for k, v in MUTATIONS.items()],
        weakened="Only known conviction dates",
        sha256={f: sha256((HERE / f).read_bytes()).hexdigest() for f in PINS},
    )


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Path to Lean v4.36.0")
    parser.add_argument(
        "--record", action="store_true", help="Record only after full replay"
    )
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("--record requires --lean")
    output = HERE / "results.json"
    result = results(args.lean)
    if args.record:
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    require(
        result == json.loads(output.read_text()), "Study differs from the recorded run"
    )
    print(
        "Sentencing study verified",
        "with Lean replay" if args.lean else "against recorded proofs",
        result["comparisons"],
    )


if __name__ == "__main__":
    main()
