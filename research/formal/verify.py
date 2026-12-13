"""Validate the frozen edition or rerun the Lean proof and comparison suite."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import re
import shutil
import subprocess

from attachments import require, unique
import comparisons
import source_checks

ROOT = Path(__file__).resolve().parent
LEAN_VERSION = "4.36.0"
LEAN_COMMIT = "611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9"
AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
CHECKERS = {
    "leanchecker": ["--from-export", "proof.ndjson"],
    "leanchecker-paranoid": ["--from-export", "proof.ndjson"],
    "lean4lean": ["--import", "proof.ndjson"],
    "nanoda_bin": ["nanoda.json"],
    "con-leche": ["proof.ndjson"],
    "con-ron": ["proof.ndjson"],
}
# These relaxed propositions are true. Their proofs should still compile,
# but the independent statements in Locks.lean must reject the weakenings.
WEAKEN = {
    "Tax.deductionTest": ("theorem deductionTest (a d : Nat) :",
                          "theorem deductionTest (a d : Nat) (_positive : 0 < a) :"),
    "Repair.largestLoss": ("source l q t - (t + 7) ≤ 23 ∧", "source l q t - (t + 7) ≤ 24 ∧"),
}
INVALID = ["T,1\n", "X,2,1\n", "T,-1,0\n", "T,+2,1\n", "T,01,0\n", "T,1.5,0\n",
           "R,30,1,\n", "R,30,1,2,3\n", "R,30,1,-2\n", "R,30,1,2"]
DRAFTS = {
    "TX-D1": ("work", "fbd12aabbaf27cce8105460e424b4ad61cc3931b392e344b1344fc5b866ef46c"),
    "DR-CON-01": ("information", "682cf17ac197648f80a67d362a67b7f7b5204df93475c89c5062b444a2536005"),
}


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def digest(file):
    return sha256((ROOT / file).read_bytes()).hexdigest()


def draft_hash(identifier):
    field, expected = DRAFTS[identifier]
    entries = read(f"../{field}/data.json")["drafts"]
    draft = unique((x for x in entries if x["id"] == identifier), identifier)
    require(sha256(draft["text"].encode()).hexdigest() == expected,
            f"{identifier} text changed. Review its correspondence before re-pinning the draft.")
    return expected


def declarations():
    """Locate each theorem and its proof body for the mutation diagnostics."""
    text = (ROOT / "Claims.lean").read_text()
    bounds = {}
    for namespace in ("Tax", "Repair"):
        start = text.index("namespace " + namespace)
        end = text.index("end " + namespace, start)
        section = text[start:end]
        matches = list(re.finditer(r"^theorem (\w+) .*? := by", section, re.M | re.S))
        for i, match in enumerate(matches):
            low = start + match.start()
            high = start + matches[i + 1].start() if i + 1 < len(matches) else end
            name = namespace + "." + match[1]
            require(name not in bounds, f"Duplicate theorem {name}")
            bounds[name] = (1 + text.count("\n", 0, low), text.count("\n", 0, high),
                            " ".join(match[0].removesuffix(" := by").split()))
    locks = (ROOT / "Locks.lean").read_text()
    reports = re.findall(r"^#print axioms Lexfold\.(\S+)$", locks, re.M)
    require(reports == list(bounds), "Every named theorem needs an axiom report")
    require(locks.count("example :") == len(reports), "Missing independent statement lock")
    require(list(locked_types()) == list(bounds), "Statement locks must match the named theorems")
    return bounds


def locked_types():
    """Read the actual locked propositions for the negative proof tests."""
    text = (ROOT / "Locks.lean").read_text()
    types = {}
    for namespace in ("Tax", "Repair"):
        section = text.split(f"open {namespace}\n")[1].split("\nend")[0]
        for statement, name in re.findall(r"^example : (.*?) := (\w+)$", section, re.M | re.S):
            types[namespace + "." + name] = statement
    return types


def evidence():
    sources = source_checks.check()
    bounds = declarations()
    studies = read("studies.json")
    mutations = read("mutations.json")
    require([s["id"] for s in studies] == ["tax", "repair"], "Unexpected study set")
    require([c["name"] for s in studies for c in s["claims"]] == list(bounds),
            "Claims and publication must correspond one-to-one")
    require(all(m["caught_by"] in bounds and m["before"] != m["after"] for m in mutations),
            "Every mutation needs a known theorem and a changed outcome")
    rows = {}
    for study in studies:
        key = study["id"]
        study["sources"] = sources[key]
        study["draft_text_sha256"] = draft_hash(study["draft"])
        grid, transcript = comparisons.reference(study)
        rows.update(grid)
        study["comparisons"] = len(grid)
        study["transcript_sha256"] = transcript
        study["examples"] = [comparisons.example(study, row) for row in study["examples"]]
        study["mutations"] = [
            {k: v for k, v in m.items() if k not in {"from", "to", "specialise"}}
            for m in mutations if m["caught_by"].lower().startswith(key + ".")
        ]
        for claim in study["claims"]:
            start, _, statement = bounds[claim["name"]]
            claim.update(line=start, lean=statement)
    files = ["lean-toolchain", "Rules.lean", "Claims.lean", "Locks.lean", "Replay.lean",
             "studies.json", "mutations.json", "evidence/manifest.json", "evidence/attachments.json",
             "evidence/page-checks.json",
             "verify.py", "comparisons.py", "source_checks.py", "attachments.py"]
    record = {
        "baseline": "2025-01-01", "observed": "2026-12-13", "lean": LEAN_VERSION,
        "verification": {
            "commit": LEAN_COMMIT, "checkers": list(CHECKERS), "axioms": sorted(AXIOMS),
            "claims": len(bounds), "comparisons": len(rows), "mutations": len(mutations),
            "malformed_rows": len(INVALID), "weaker_claims": list(WEAKEN),
            "captures": len(read("evidence/manifest.json")),
            "attachments": len(read("evidence/attachments.json")),
            "files_sha256": {file: digest(file) for file in files},
        },
        "studies": studies,
        "substitutions": sources["changes"],
        "technical": sources["technical"],
    }
    return record, rows, mutations, bounds


def inspect_export(path, names):
    """Check the exported declaration names and axiom set before replay."""
    identifiers = {0: ""}
    axioms, theorems = set(), set()
    with path.open(encoding="utf-8") as stream:
        header = json.loads(next(stream))["meta"]["lean"]
        require(header == {"githash": LEAN_COMMIT, "version": LEAN_VERSION},
                "Unexpected proof export toolchain")
        for line in stream:
            row = json.loads(line)
            if "in" in row:
                part = row.get("str", row.get("num"))
                tail = str(part.get("str", part.get("num")))
                identifiers[row["in"]] = (identifiers[part["pre"]] + "." + tail).lstrip(".")
            if "axiom" in row:
                axioms.add(identifiers[row["axiom"]["name"]])
            if "thm" in row:
                theorems.add(identifiers[row["thm"]["name"]])
    require(axioms == AXIOMS, f"Unexpected exported axioms: {axioms}")
    require(set(names) <= theorems, "Export omitted a named theorem")


class Suite:
    """All compilation and generated output stay inside a fresh directory."""

    def __init__(self, executable, scratch):
        resolved = shutil.which(executable)
        require(resolved, f"Lean executable not found: {executable}")
        self.lean = str(Path(resolved).absolute())
        self.scratch = scratch
        self.env = dict(os.environ, LEAN_PATH=str(scratch), LEAN_ABORT_ON_PANIC="1",
                        PATH=str(Path(self.lean).parent) + os.pathsep + os.environ["PATH"])
        for src in ROOT.glob("*.lean"):
            shutil.copyfile(src, scratch / src.name)
        shutil.copyfile(ROOT / "lean-toolchain", scratch / "lean-toolchain")
        require(self.run(self.lean, "--short-version").stdout.strip() == LEAN_VERSION and
                self.run(self.lean, "--githash").stdout.strip() == LEAN_COMMIT,
                "Use the pinned Lean release and commit")
        self.bin = Path(self.run(self.lean, "--print-prefix").stdout.strip()) / "bin"
        self.env["PATH"] = str(self.bin) + os.pathsep + self.env["PATH"]

    def run(self, *command, stdin="", output=subprocess.PIPE, expect_error=False):
        result = subprocess.run(command, cwd=self.scratch, env=self.env, input=stdin,
                                stdout=output, stderr=subprocess.PIPE, text=True,
                                encoding="utf-8", timeout=180)
        expected = 1 if expect_error else 0
        require(result.returncode == expected,
                f"{command[0]} returned {result.returncode}, expected {expected}. "
                f"{result.stderr[-2000:]} {(result.stdout or '')[-2000:]}")
        return result

    def compile(self, module, expect_error=False):
        result = self.run(self.lean, "--json", "-DwarningAsError=true", "-o", module + ".olean",
                          module + ".lean", expect_error=expect_error)
        return [json.loads(line) for line in result.stdout.splitlines()]

    def proofs(self, names):
        self.compile("Rules")
        self.compile("Claims")
        messages = self.compile("Locks")
        reports = {}
        for message in messages:
            report = re.fullmatch(r"'(Lexfold\.\S+)' depends on axioms: \[(.*)\]", message["data"])
            require(report is not None, f"Unexpected Lean message: {message['data']}")
            reports[report[1]] = set(report[2].split(", "))
        require(set(reports) == set(names) and all(s <= AXIOMS for s in reports.values()),
                "Missing proof or unexpected axiom")
        export = self.scratch / "proof.ndjson"
        with export.open("w", encoding="utf-8") as out:
            self.run(self.bin / "leanexport", "Claims", "--", *names, output=out)
        inspect_export(export, names)
        config = dict(use_stdin=False, export_file_path=str(export), permitted_axioms=sorted(AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True,
                      string_extension=True)
        (self.scratch / "nanoda.json").write_text(json.dumps(config))
        for checker, args in CHECKERS.items():
            self.run(self.bin / checker, *args)
            print(f"{checker} accepted the export", flush=True)

    def replay(self, rows):
        command = (self.lean, "--run", "Replay.lean")
        run = self.run(*command, stdin="\n".join(rows) + "\n")
        answers = run.stdout.splitlines()
        require(len(answers) == len(rows), "Truncated or extra replay output")
        for (request, expected), response in zip(rows.items(), answers):
            require(response == expected, f"{request}: expected {expected}, received {response}")
        for row in INVALID:
            rejected = self.run(*command, stdin=row, expect_error=True)
            require(not rejected.stdout and "uncaught exception" in rejected.stderr,
                    f"Unexpected malformed-input response: {row!r}")
        print(f"{len(rows):,} rows agree. {len(INVALID)} malformed rows rejected.", flush=True)

    def locks(self):
        original = (ROOT / "Claims.lean").read_text()
        path = self.scratch / "Claims.lean"
        for name, (old, new) in WEAKEN.items():
            require(original.count(old) == 1 and old != new, "Invalid weakening")
            path.write_text(original.replace(old, new))
            self.compile("Claims")
            errors = self.compile("Locks", expect_error=True)
            require(any(msg["severity"] == "error" and name.split(".")[1] in msg["data"]
                        for msg in errors), f"Statement lock missed {name}")
            print(f"Statement lock rejected a weaker {name}", flush=True)
        path.write_text(original)

    def witness(self, mutations, side):
        examples = ["import Rules", "open Lexfold"]
        for m in mutations:
            examples.append(f"example : {m['witness']} = {m[side]} := by decide")
            if side == "after":
                # A tactic can stop working even when a claim remains true.
                # Prove the negation of the locked statement in the changed model.
                name = m["caught_by"]
                args = m.get("specialise", m["witness"].split(" ", 1)[1])
                examples.extend([
                    f"open {name.split('.')[0]} in",
                    f"example : ¬ ({locked_types()[name]}) := by",
                    "  intro h",
                    f"  have impossible := h {args}",
                    "  clear h",
                ])
                if name == "Repair.completeOnly":
                    # Reduce the existential receipt day to the supplied day.
                    examples.append("  simp only [Option.some.injEq, exists_eq_left'] at impossible")
                examples.extend(["  revert impossible", "  decide"])
        (self.scratch / "Witness.lean").write_text("\n".join(examples) + "\n")
        self.compile("Witness")

    def mutate(self, mutations, bounds):
        original = (ROOT / "Rules.lean").read_text()
        self.witness(mutations, "before")
        for m in mutations:
            require(original.count(m["from"]) == 1, "Mutation has no unique target")
            altered = original.replace(m["from"], m["to"])
            (self.scratch / "Rules.lean").write_text(altered)
            self.compile("Rules")
            self.witness([m], "after")
            messages = self.compile("Claims", expect_error=True)
            start, end, _ = bounds[m["caught_by"]]
            require(any(msg["severity"] == "error" and msg["fileName"].endswith("Claims.lean")
                        and start <= msg["pos"]["line"] <= end for msg in messages),
                    f"{m['change']}: expected failure inside {m['caught_by']} missing")
            print(f"Rejected by {m['caught_by']}: {m['change']}", flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", metavar="EXECUTABLE", help="Run the pinned proof toolchain")
    parser.add_argument("--record", action="store_true", help="Write results after a full run")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("--record requires --lean")
    record, rows, mutations, bounds = evidence()
    output = ROOT / "results.json"
    body = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    if not args.record:
        require(output.read_text(encoding="utf-8") == body, "Frozen formal results do not match")
    if args.lean:
        with TemporaryDirectory(prefix="lexfold-formal-") as name:
            suite = Suite(args.lean, Path(name))
            suite.proofs(["Lexfold." + key for key in bounds])
            suite.replay(rows)
            suite.locks()
            suite.mutate(mutations, bounds)
        if args.record:
            output.write_text(body, encoding="utf-8")
        print(f"Verified {len(bounds)} statements and {len(mutations)} mutations with Lean.")
    else:
        print(f"Formal release matches its sources, drafts, {len(rows):,} Python rows and proof hashes.")
        print("The Lean proofs were not rerun. Use --lean /path/to/lean for full verification.")


if __name__ == "__main__":
    main()
