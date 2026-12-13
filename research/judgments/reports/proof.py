"""Link the general Lean claims to the observed rows and check the exported theorems."""
from __future__ import annotations

from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from evidence import HERE, require
from grouping import DIRECTIONS, FORWARD, bins, differences, mutated
from dictionary import assignments

MODULES = ("Pairs", "Statements", "Trace")
CLAIMS = {
    "flag_iff": "A warning is exactly a pair of matching keys and unequal answers.",
    "possible": "A deterministic rule fits every answer exactly when the check is silent.",
    "detection": "For a consistent key, changing to a fresh value flags exactly a non-empty proper subset.",
    "one_place": "Changing one named site or one decision is detected exactly when another label remains.",
    "uniform": "Changing all the answers to one value leaves no warning.",
    "one_loss": "One of two incompatible rows must fail a pair of deterministic lookups.",
    "lower": "Disjoint incompatible pairs give a lower bound on failures, even under reordering.",
    "forced": "At the bound, a row incompatible with an unpaired observation must fail.",
    "certificate": "Eight selected pairs and four supporting comparisons are incompatible as printed.",
    "eight": "Any table containing the witness occurrences loses at least eight matches.",
    "necessary": "With the further supporting occurrences, all four specified losses are unavoidable at eight.",
}


def shared():
    directory = HERE.parents[1] / "formal"
    sys.path.insert(0, str(directory))
    try:
        spec = spec_from_file_location("formal_verifier", directory / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def source(name):
    return (HERE / (name + ".lean")).read_text(encoding="utf-8")


def fields(row):
    return row.code, row.key, row.n.label, row.r.series, row.r.label


def witness_block(rows, cover):
    by_id = {row.code: row for row in rows}
    require(len(by_id) == len(rows), "One row per occurrence")
    occupied = {code for pair in cover["witness"] for code in pair}
    require(len(occupied) == 2*len(cover["witness"]) and occupied <= by_id.keys(), "Not a packing")
    extra = []
    for code in cover["always"]:
        partners = [b if code == a else a for a, b in cover["edges"]
                    if code in (a, b) and not {a, b} <= occupied]
        require(partners and code in occupied, "No unused witness for " + code)
        extra.append((code, partners[0]))

    def fact(code):
        return "⟨" + ", ".join(json.dumps(x) for x in fields(by_id[code])) + "⟩"

    def block(label, entries):
        pairs = ",\n".join("  (" + fact(a) + ",\n   " + fact(b) + ")" for a, b in entries)
        return "def " + label + " : Packing := [\n" + pairs + "]\n"

    return block("witness", cover["witness"]) + "\n" + block("pressure", extra)


def transcript(rows, cover):
    """Build an independent record. Lean starts with ungrouped, unmodified rows."""
    def bit(value):
        return "1" if value else "0"
    for direction in DIRECTIONS:
        groups = bins(rows, direction).values()

        def sort_key(group):
            x = group[0]
            return (x.r.label, "") if direction == FORWARD else (x.n.label, x.r.series)

        for group in sorted(groups, key=sort_key):
            bad = differences(group, direction)
            prefix = "F:" if direction == FORWARD else "R:"
            yield prefix + ",".join(s.code for s in group) + ":" + bit(bad)
            if bad:
                continue
            altered = [mutated(s, direction) for s in group]
            for i, row in enumerate(group):
                changed = group[:i] + [altered[i]] + group[i+1:]
                yield "S:" + row.code + ":" + bit(differences(changed, direction))
            for key in dict.fromkeys(s.key for s in group):
                changed = [a if b.key == key else b for a, b in zip(altered, group, strict=True)]
                yield "J:" + key + ":" + bit(differences(changed, direction))
            yield "A:" + bit(differences(altered, direction))
    winners = {tuple(choice) for choice in cover["choices"]}
    for choice in product(*cover["witness"]):
        omit = set(choice)
        okay = assignments((row for row in rows if row.code not in omit), "full")
        require(okay == (tuple(sorted(choice)) in winners), "Lookup and graph methods disagree")
        yield "C:" + ",".join(choice) + ":" + bit(okay)


def inventory(rows, cover):
    for name in MODULES:
        text = source(name)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", text)
                and re.findall("^import .*", text, re.M) == ["import Init" if name == "Pairs" else "import Pairs"],
                "Audit " + name)
    text = source("Pairs")
    data = witness_block(rows, cover)
    require(text.count("-- BEGIN WITNESSES") == text.count("-- END WITNESSES") == 1
            and "-- BEGIN WITNESSES\n" + data + "-- END WITNESSES" in text, "Witness inputs changed")
    declarations = {m[1]: text.count("\n", 0, m.start()) + 1
                    for m in re.finditer(r"^theorem (\w+)\b", text, re.M)}
    checks = re.findall(r"^example : (.*?) := (\w+)$", source("Statements"), re.M | re.S)
    require(list(declarations) == list(CLAIMS) == [name for _, name in checks], "Theorem inventory")
    return [dict(name=n, line=v, claim=CLAIMS[n]) for n, v in declarations.items()]


def controls(suite, work):
    body = source("Pairs")
    start, witness = body.split("def witness : Packing")
    before, test = witness.split("theorem certificate :")
    # Replace the House of Lords label with the matching Supreme Court label.
    old = '"[2015] UKHL 10"'
    require(before.count(old) == 2, "Check the two Fish & Fish rows")
    changed = before.replace(old, '"[2015] UKSC 10"')
    content = start + "def witness : Packing" + changed
    (work / "Changed.lean").write_text(content + "theorem certificate :" + test, encoding="utf-8")
    messages = suite.compile("Changed", expect_error=True)
    require(any(m["severity"] == "error" and "false" in m["data"]
                and m["pos"]["line"] in range(content.count("\n")+1, content.count("\n")+7)
                for m in messages), "Change did not invalidate the witness proof")
    proof = ("example : ¬ (∀ p ∈ witness, incompatible p.1 p.2 = true) := by decide\n"
             "example : (witness.countP (fun p => incompatible p.1 p.2)) = 7 := by decide\n"
             "end Lexfold.Reports\n")
    (work / "Converse.lean").write_text(content + proof)
    require(not suite.compile("Converse"), "Cannot prove the changed result")

    # The original proof still works with an additional premise. Its stated
    # scope no longer matches the independently checked theorem type.
    weak = body.replace("theorem necessary (", "theorem necessary (_extra : True) (")
    require(weak != body, "Missing theorem")
    (work / "Weakened.lean").write_text(weak)
    (work / "Lock.lean").write_text(source("Statements").replace("import Pairs", "import Weakened"))
    require(not suite.compile("Weakened"), "Weaker theorem failed to compile")
    messages = suite.compile("Lock", expect_error=True)
    require(len(messages) == 1 and "necessary" in messages[0]["data"]
            and "type mismatch" in messages[0]["data"].lower(), "Weakening escaped statement check")


def replay(tools, lean, table, output):
    with TemporaryDirectory(prefix="lexfold-reports-") as scratch:
        work = Path(scratch)
        suite = tools.Suite(lean, work)
        for module in MODULES:
            shutil.copyfile(HERE / (module + ".lean"), work / (module + ".lean"))
            require(not suite.compile(module), "Unexpected messages from " + module)
        (work / "rows.tsv").write_text(table, encoding="utf-8")
        result = suite.run(suite.lean, "--run", "Trace.lean", "rows.tsv").stdout
        require(result == output, "Lean and Python comparisons differ")
        controls(suite, work)
        print(f"{len(output.splitlines()):,} comparisons and two Lean changes checked.", flush=True)
        roots = ["Lexfold.Reports." + name for name in CLAIMS]
        proof = work / "proof.ndjson"
        with proof.open("w") as handle:
            suite.run(suite.bin / "leanexport", "Pairs", "--", *roots, output=handle)
        tools.inspect_export(proof, roots)
        (work / "nanoda.json").write_text(json.dumps(dict(
            use_stdin=False, export_file_path=str(proof), permitted_axioms=sorted(tools.AXIOMS),
            unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)))
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted the export", flush=True)


def check(rows, cover, compiler=None):
    claims = inventory(rows, cover)
    tools = shared()
    table = "".join("\t".join(fields(row)) + "\n" for row in rows)
    output = "".join(line + "\n" for line in transcript(rows, cover))
    if compiler:
        replay(tools, compiler, table, output)
    return dict(lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT, claims=claims,
                checkers=list(tools.CHECKERS), axioms=sorted(tools.AXIOMS),
                comparisons=len(output.splitlines()), input_sha256=sha256(table.encode()).hexdigest(),
                trace_sha256=sha256(output.encode()).hexdigest(),
                changes=["Substitute UKSC for UKHL in Fish & Fish and prove seven surviving witness pairs.",
                         "Add a premise to the forced-loss theorem and challenge its independent type check."])
