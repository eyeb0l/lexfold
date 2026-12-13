"""Check the frozen arithmetic and declarations. Supply --lean to recheck the proofs."""
from argparse import ArgumentParser
from collections import Counter
from datetime import date
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from independent import calendar_check

HERE = Path(__file__).resolve().parent
FORMAL = HERE.parents[2] / "formal"
FROZEN = {
    "protocol.md": "cdfde0c234cea6e2954a690bf6ab9c22c716a3b4e2b4384e12dbb6d1b6f7886b",
    "interchange.md": "16ae0923d280ae3dc887141f5cc33f782ab109e0eda2e782a559c288754b1e11",
}
CLAIMS = {
    "neither": "Both date comparisons are false exactly on an interval across the cut-off.",
    "never_both": "They cannot both be true in the stipulated order.",
    "comparisons": "Only intervals across the cut-off distinguish different assignments of dates.",
    "distinguishing": "One such row suffices to distinguish all four pairs. Every separating set contains one.",
    "later_alone": "Observing only the later result can never distinguish all four.",
    "exit_unknown": "Characterise when the given prison date permits UK departures on both sides.",
    "prison_unknown": "Characterise the converse, including the first possible day.",
    "inclusive": "The first day of custody counts as day one of the balance.",
    "coincide": "The uncapped balance and the delay always give the same first date.",
    "difference": "The excess over the original expiry is the entire difference in release dates.",
    "same_release": "The release days agree exactly when the delay fits within the original slack.",
    "same_pair": "Both dates agree exactly when the next custody starts the following day.",
    "hidden": "For every departure date some cases agree on release alone.",
    "visible": "For every departure date any positive difference in release dates has a witness.",
}
MODULES = {"Dates": "Init", "Statements": "Dates", "Trace": "Dates"}
INVALID = ("", "\n", "T,1,1,1,0", "T,1,1,1,0\r\n", "T,1,1,1,0,\n", "T,1,1,0\n", "U,1,1,1,0\n",
           "T,0,1,1,1\n", "T,1,1,0,0\n", "T,2,1,1,1\n", "T,1,3,2,1\n", "C,0,2,2,3\n",
           "C,1,1,2,3\n", "C,1,2,1,3\n", "C,1,2,2,2\n", "C,1,2,4,3\n",
           *("T,1,2,2," + n + "\n" for n in ("-1", "+1", "01", "1.0", " 1", "1 ", "1e0", "", "١")))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def shared():
    sys.path.insert(0, str(FORMAL))
    try:
        spec = spec_from_file_location("formal_verifier", FORMAL / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def code(name):
    return (HERE / (name + ".lean")).read_text(encoding="utf-8")


def inventory():
    for module, dependency in MODULES.items():
        body = code(module)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", body),
                "Unexpected proof shortcut in " + module)
        require(re.findall(r"^import .*", body, re.M) == ["import " + dependency], "Import in " + module)
    body = code("Dates")
    positions = [(m[1], body.count("\n", 0, m.start()) + 1)
                 for m in re.finditer(r"^theorem (\w+)\b", body, re.M)]
    locks = re.findall(r"^example :.*? := (\w+)$", code("Statements"), re.M | re.S)
    require([name for name, _ in positions] == list(CLAIMS) == locks, "Proof and statement inventory")
    return [dict(id=n, line=i, meaning=CLAIMS[n]) for n, i in positions]


def summarise(requests, answers):
    rows, results = requests.splitlines(), answers.splitlines()
    require(len(rows) == len(results) == 9819, "Grid size")
    require(len(set(rows)) == len(rows), "Repeated request")
    dates, calendars = Counter(), Counter()
    for row, answer in zip(rows, results, strict=True):
        tag, *fields = row.split(",")
        p, z, third, last = map(int, fields)
        a, b, c, d, e, f = map(int, answer.split(","))
        if tag == "T":
            require((a,b,c,d) == (p < third, z < third, third <= p, third <= z), "Date flags")
            require((e,f) == (p < third <= p+last, 1 < third <= z < third+last), "Uncertainty flags")
            require(not (b and c), "Both true")
            choices = {(x,y) for x in (a,b) for y in (c,d)}
            require(len(choices) == (4 if p < third <= z else 1), "Discriminating cases")
            dates["before" if b else "after_or_on" if c else "crossing"] += 1
        else:
            require(tag == "C", "Unknown tag")
            require(a == third-p and b == z-p-1 and c == z+a-1 == e, "First date")
            require(d == min(e,last) and f == last+b and e-d == max(0,b-(last-third)), "Expiry")
            calendars["both_equal" if b == 0 else "release_only" if d == e else "neither_equal"] += 1
    return dict(rows=len(rows), requests_sha256=sha256(requests.encode()).hexdigest(),
                answers_sha256=sha256(answers.encode()).hexdigest(), date_tests=dates, calendars=calendars)


def illustrations(requests, answers):
    """Locate the readers' six examples in the verified grid, without a third calculation."""
    rows = {q:(i+1,list(map(int,a.split(",")))) for i,(q,a) in
            enumerate(zip(requests.splitlines(), answers.splitlines(), strict=True))}
    dates, releases = [], []
    cut = date(2022,6,28).toordinal()
    for p,u in [(cut-1,cut-1), (cut-1,cut), (cut,cut)]:
        key = f"T,{p},{u},{cut},1"
        i,(_,b,c,_,_,_) = rows[key]
        dates.append(dict(row=i, prison=date.fromordinal(p).isoformat(), country=date.fromordinal(u).isoformat(),
                          earlier=bool(b), later=bool(c)))
    offset = date(2022,6,24).toordinal()-1
    for back in [2,4,6]:
        key = "C," + ",".join(str(n+offset) for n in (1,back,5,8))
        i,(balance,delay,uncapped,capped,release,expiry) = rows[key]
        releases.append(dict(row=i, back=back, balance=balance, delay=delay, candidate=uncapped-offset,
                             capped=[capped-offset,8], deferred=[release-offset,expiry-offset]))
    return dict(dates=dates, offset=offset, releases=releases)


def controls(suite, work):
    def change(module, name, before, after):
        text = code(module)
        require(text.count(before) == 1, "Mutation site in " + module)
        (work / (name + ".lean")).write_text(text.replace(before, after), encoding="utf-8")

    change("Dates", "Exclusive", "x.back + balance x - 1", "x.back + balance x")
    errors = suite.compile("Exclusive", expect_error=True)
    lines = {claim["id"]: claim["line"] for claim in inventory()}
    require(any(lines["inclusive"] <= m["pos"]["line"] < lines["coincide"] and
                "omega could not prove" in m["data"] for m in errors), "Exclusive first day escaped")
    change("Dates", "SameDay", "theorem neither (cut : Nat) (t : Events) :",
           "theorem neither (cut : Nat) (t : Events) (_extra : t.prison = t.country) :")
    require(not suite.compile("SameDay"), "Weaker proof did not compile")
    change("Statements", "Challenge", "import Dates", "import SameDay")
    errors = suite.compile("Challenge", expect_error=True)
    require(len(errors) == 1 and errors[0]["data"].startswith("Type mismatch\n  neither"),
            "Extra coincidence assumption escaped the statement check")
    change("Trace", "Confounded", "let t : Events := ⟨p,u⟩", "let t : Events := ⟨p,p⟩")
    require(not suite.compile("Confounded"), "Changed reader failed to compile")
    for name, last in (("Trace", "1,0,0,1,1,1"), ("Confounded", "1,1,0,0,1,1")):
        observed = suite.run(suite.lean, "--run", name + ".lean", stdin="T,1,1,2,1\nT,1,2,2,1\n")
        require(observed.stdout == "1,1,0,0,1,0\n" + last + "\n", "Date substitution in " + name)
    for row in INVALID:
        result = suite.run(suite.lean, "--run", "Trace.lean", stdin=row, expect_error=True)
        require(not result.stdout and any(reason in result.stderr for reason in
                ("truncated row", "non-canonical number", "expected natural", "invalid row", "empty file")),
                "Unexpected rejection of " + repr(row))
    print(f"Detected three mutations and rejected {len(INVALID)} invalid rows", flush=True)


def replay(tools, lean, requests, answers):
    with TemporaryDirectory(prefix="lexfold-departure-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        for name in MODULES:
            shutil.copyfile(HERE / (name + ".lean"), work / (name + ".lean"))
            require(not suite.compile(name), "Unexpected diagnostics in " + name)
        actual = suite.run(suite.lean, "--run", "Trace.lean", stdin=requests).stdout
        require(actual == answers, "Lean and calendar disagree")
        print(f"Matched {len(answers.splitlines())} rows", flush=True)
        controls(suite, work)
        proof = work / "proof.ndjson"
        names = ["Lexfold.Departure." + name for name in CLAIMS]
        with proof.open("w", encoding="utf-8") as out:
            suite.run(suite.bin / "leanexport", "Dates", "--", *names, output=out)
        tools.inspect_export(proof, names)
        config = dict(use_stdin=False, export_file_path=str(proof), permitted_axioms=sorted(tools.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)
        (work / "nanoda.json").write_text(json.dumps(config), encoding="utf-8")
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted all {len(names)} statements", flush=True)


def build(lean=None):
    files = [*FROZEN, "independent/examples.json", "independent/calendar_check.py", "verify.py",
             "guidance/editions.py", "guidance/receipts.json", "guidance/readings.json",
             "../../../formal/verify.py", *(m + ".lean" for m in MODULES)]
    inputs = {name: sha256((HERE / name).read_bytes()).hexdigest() for name in files}
    for name, digest in FROZEN.items():
        require(inputs[name] == digest, "Changed protocol " + name)
    statements = inventory()
    requests, answers = calendar_check.grid()
    comparison = summarise(requests, answers)
    cases = calendar_check.check_examples()
    figures = illustrations(requests, answers)
    tools = shared()
    if lean:
        replay(tools, lean, requests, answers)
    return dict(comparison=comparison, examples=cases, figures=figures,
                proof=dict(lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT,
                           checkers=list(tools.CHECKERS), axioms=sorted(tools.AXIOMS), claims=statements,
                           controls=["Omit the return day.", "Require coincident dates.",
                                     "Use the prison date for both events."],
                           invalid_rows=len(INVALID), inputs=inputs))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="Check the register without running Lean (default)")
    mode.add_argument("--lean", help="Path to the pinned Lean executable")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("Recording requires --lean")
    text = json.dumps(build(args.lean), ensure_ascii=False, indent=2) + "\n"
    out = HERE / "results.json"
    if args.record:
        out.write_text(text, encoding="utf-8")
    require(text == out.read_text(encoding="utf-8"), "Changed proof or calendar comparison")
    print("Departure dates checked", "with Lean" if args.lean else "offline (Lean not run)")
