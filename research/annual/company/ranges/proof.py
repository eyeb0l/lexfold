"""Check observations and statements, then optionally rerun Lean and six export checkers."""
from __future__ import annotations

from importlib.util import module_from_spec, spec_from_file_location
import json
import re
import shutil
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

from encode import encode
from sources import HERE, digest, read, require


MODULES = ("Scope", "Statements", "Trace")
CLAIMS = {
    "membership": "On valid inputs the enumerated positions are exactly the scope formula.",
    "interval_exact": "Using the whole interval is exact unless a pair has a strict interior.",
    "unique_of_apart": "Disjoint intervals within a host suffice for a unique applicable direction.",
    "frame": "172 valid inputs, 622 memberships, 30 single-section directions with 127 memberships, one separated pair.",
    "disjoint": "The 30 single-section directions pass the stronger interval test.",
    "one_section": "Two such directions covering one position in the same host must be the same direction.",
    "addresses": "All 87 probes have one assigned section. The 79 matching addresses leave just the eight in section 27(3) to (6) of the Finance Act.",
    "endpoints_insufficient": "Start and endpoint numbers cannot decide membership of (3) in both sections 62 and 105.",
}


def shared():
    folder = HERE.parents[2] / "formal"
    sys.path.insert(0, str(folder))
    try:
        spec = spec_from_file_location("formal_verifier", folder / "verify.py")
        tools = module_from_spec(spec)
        spec.loader.exec_module(tools)
        return tools
    finally:
        sys.path.pop(0)


def source(module):
    return read(module + ".lean").decode()


def inventory(table):
    for name in MODULES:
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", source(name)),
                "Check proof terms in " + name)
        imports = re.findall(r"^import .*", source(name), re.M)
        require(imports == ["import Init" if name == "Scope" else "import Scope"], "Check Lean imports")
    text = source("Scope")
    require(text.count("-- BEGIN DATA") == text.count("-- END DATA") == 1
            and "-- BEGIN DATA\n" + table + "-- END DATA" in text, "Observations changed")
    found = [dict(id=m[1], line=text.count("\n", 0, m.start()) + 1, meaning=CLAIMS[m[1]])
             for m in re.finditer(r"^theorem (\w+)\b", text, re.M)]
    locked = re.findall(r"^example :.*? := (\w+)$", source("Statements"), re.M | re.S)
    require([r["id"] for r in found] == list(CLAIMS) == locked, "Check all statement types")
    return found


def controls(suite, work):
    text = source("Scope")
    line, = [s for s in text.splitlines() if s.startswith("def s62 :")]
    require(".pair" in line, "Renters’ Rights control moved")
    # A local change to the recorded word must break the coverage count
    # and the example currently refuting a rule based on endpoints.
    (work / "Joined.lean").write_text(text.replace(line, line.replace(".pair", ".span")))
    errors = suite.compile("Joined", expect_error=True)
    require(len(errors) == 2 and any("covers s62 3" in e["data"] for e in errors)
            and any("observations" in e["data"] for e in errors), "Unexpected connector test " + str(errors)[:900])
    site = "theorem one_section "
    require(text.count(site) == 1, "Statement mutation site")
    (work / "Reduced.lean").write_text(text.replace(site, "theorem one_section (_extra : True) "))
    (work / "CheckReduced.lean").write_text(source("Statements").replace("import Scope", "import Reduced"))
    require(not suite.compile("Reduced"), "Changed statement should compile")
    errors = suite.compile("CheckReduced", expect_error=True)
    require(len(errors) == 1 and "one_section" in errors[0]["data"] and
            "type mismatch" in errors[0]["data"].lower(), "Unexpected statement test " + str(errors)[:900])


def replay(tools, lean, transcript):
    with TemporaryDirectory(prefix="lexfold-scope-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        for name in MODULES:
            shutil.copyfile(HERE / (name + ".lean"), work / (name + ".lean"))
            require(not suite.compile(name), "Unexpected diagnostics in " + name)
        actual = suite.run(suite.lean, "--run", "Trace.lean").stdout
        require(actual == transcript, "Different membership or host")
        controls(suite, work)
        print("All 172 directions and 87 address probes agree. Rejected the changed connector and the extra premise.", flush=True)
        proof = work / "proof.ndjson"
        roots = ["Lexfold.Scope." + name for name in CLAIMS]
        with proof.open("w") as out:
            suite.run(suite.bin / "leanexport", "Scope", "--", *roots, output=out)
        tools.inspect_export(proof, roots)
        (work / "nanoda.json").write_text(json.dumps(dict(use_stdin=False, export_file_path=str(proof),
            permitted_axioms=sorted(tools.AXIOMS), unpermitted_axiom_hard_error=True,
            num_threads=2, nat_extension=True, string_extension=True)))
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted all {len(roots)} statements", flush=True)


def check(rows, sections, lean=None):
    table, trace, coded = encode(rows, sections)
    claims = inventory(table)
    tools = shared()
    if lean:
        replay(tools, lean, trace)
    return dict(lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT, checkers=list(tools.CHECKERS),
                axioms=sorted(tools.AXIOMS), claims=claims, trace_sha256=digest(trace.encode())), coded
