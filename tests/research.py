"""Replay the registered research checks offline. See docs/REPLAY.md."""

import argparse
from collections import Counter
from contextlib import nullcontext
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import tomllib

ROOT = Path(__file__).resolve().parents[1]
REGISTER = Path(__file__).with_suffix(".toml")
EXTRAS = ("pdf", "css", "lean")
EXCLUSIONS = {
    "acquisition": "Evidence acquisition or a live comparison",
    "originals": "Requires additional originals or supplementary captures",
    "private": "Study administration with private data",
    "planning": "Lists potential retrieval routes only",
    "library": "Helper module with no independent command",
}
# These two suites have their own skipUnless decorators for optional PDF readers.
PDF_SUITES = {
    "annual/test_annual.py": "test_recorded_print_history_under_two_readers",
    "immigration/test_immigration.py": "test_complete_replay",
}
# These scripts regenerate files by default. Remove the disposable copies first.
OUTPUTS = {
    "empirical/analyse.py": ("monthly-outcomes.csv", "findings.json"),
    "territories/analyse.py": ("results.json",),
}
LEAN_VERSION = "4.36.0"
LEAN_COMMIT = "611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9"
SAFE_ARGS = re.compile(r"--(check|offline|pdf|pins|print|print-check|on \d{4}-\d\d-\d\d)")
ENTRY_NAME = re.compile(r"^(test|check|verify|audit|replay)(_|$)")


@dataclass(frozen=True)
class Job:
    group: str
    path: str
    args: tuple[str, ...] = ()

    @property
    def suite(self):
        return self.group in ("unittest", "direct")

    def profile(self, options):
        if self.group == "lean_examples":
            return "lean"
        if self.path in PDF_SUITES and options.pdf:
            return "pdf"
        return self.group if self.group in EXTRAS else "core"

    def command(self, options):
        path = Path("research") / self.path
        cmd = [sys.executable, "-B"]
        if self.profile(options) not in ("pdf", "css"):
            cmd.append("-S")
        if self.group == "unittest":
            # Specify a single file. Two test_switch modules cannot share an interpreter.
            cmd += ["-m", "unittest", "discover", "-s", str(path.parent), "-p", path.name]
        else:
            cmd += [str(path), *self.args]
        if self.suite:
            cmd.append("-v")
        if self.profile(options) == "lean":
            cmd += ["--lean", str(options.lean or "<lean-executable>")]
        return cmd


def inventory(root, register):
    """Review new entry points before running them, including acquisition scripts."""
    jobs, excluded = [], {}
    for group, rows in register.items():
        if group not in ("checks", "unittest", "direct", "lean_examples", *EXTRAS, *EXCLUSIONS):
            raise ValueError(f"Unknown register group {group}")
        if not isinstance(rows, list) or not all(isinstance(row, str) and row.strip() for row in rows):
            raise ValueError(f"Expected a list of commands in {group}")
        for entry in rows:
            path, *args = entry.split()
            if not re.fullmatch(r"[\w/-]+\.py", path) or path.startswith("/"):
                raise ValueError(f"Expected a path relative to research/ in {entry}")
            if group in EXCLUSIONS:
                if args or path in excluded:
                    raise ValueError(f"Invalid exclusion {entry}")
                excluded[path] = EXCLUSIONS[group]
                continue
            if args and (group not in ("checks", "pdf") or not SAFE_ARGS.fullmatch(" ".join(args))):
                raise ValueError(f"Unreviewed arguments in {entry}")
            jobs.append(Job(group, path, tuple(args)))

    paths = {job.path for job in jobs}
    if len(set(jobs)) != len(jobs) or paths & excluded.keys():
        raise ValueError("Duplicate or conflicting register entries")
    files = {p.relative_to(root).as_posix(): p for p in root.rglob("*.py")}
    entries = set()
    for name, path in files.items():
        text = path.read_text(encoding="utf-8")
        if ENTRY_NAME.match(path.stem) or any(
                tag in text for tag in ("__main__", "def main(", "unittest.TestCase")):
            entries.add(name)
    errors = [f"Unregistered entry point {p}" for p in sorted(entries - paths - excluded.keys())]
    errors += [f"Missing entry point {p}" for p in sorted((paths | excluded.keys()) - files.keys())]
    proof_dirs = {(root / j.path).parent for j in jobs if j.group == "lean"}
    for directory in sorted({p.parent for p in root.rglob("*.lean")} - proof_dirs):
        errors.append(f"No proof replay for {directory.relative_to(root)}")
    return sorted(jobs, key=lambda j: (j.path, j.group, j.args)), excluded, errors


def select(jobs, excluded, filters):
    if not filters:
        return jobs, excluded
    chosen, exceptions = set(), {}
    for value in filters:
        key = Path(value).as_posix().removeprefix("research/")

        def matches(path):
            return key in (".", "research", path) or path.startswith(key + "/")

        selected = [job for job in jobs if matches(job.path)]
        skipped = {path: reason for path, reason in excluded.items() if matches(path)}
        if not selected and not skipped:
            raise ValueError(f"No registered commands for {value!r}")
        chosen.update(selected)
        exceptions.update(skipped)
    return [j for j in jobs if j in chosen], exceptions


def snapshot(source, target, jobs):
    # No VCS, package manager, installed browser or pre-existing bytecode is needed.
    folders = ["research", "data", "tools", "tests", "docs"]
    if any(j.path == "annual/display/fidelity/fidelity.py" for j in jobs):
        folders.append("site")
    for name in folders:
        if (source / name).is_dir():
            ignore = ["__pycache__", "*.pyc", "node_modules", ".venv"]
            if name == "site":
                ignore.append("downloads")
            shutil.copytree(source / name, target / name, ignore=shutil.ignore_patterns(*ignore))


def environment():
    env = os.environ.copy()
    for key in ("PYTHONOPTIMIZE", "PYTHONPATH", "PYTHONHOME", "PYTHONSAFEPATH", "LEAN_PATH"):
        env.pop(key, None)
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", NO_COLOR="1")
    return env


def check_lean(binary, cwd, env):
    # An elan proxy can try to install a toolchain even for a version query.
    if not binary.is_file() or not binary.with_name("leanexport").is_file():
        raise ValueError("Supply bin/lean from the unpacked Lean release, beside leanexport")
    for flag, expected in (("--short-version", LEAN_VERSION), ("--githash", LEAN_COMMIT)):
        actual = subprocess.check_output([binary, flag], cwd=cwd, env=env, text=True, timeout=30).strip()
        if actual != expected:
            raise ValueError(f"Expected {expected} from {binary} {flag}, got {actual!r}")


def count_tests(job, err, pdf):
    """Count only explicitly launched suites, without double-counting embedded replays."""
    ran = re.search(r"^Ran (\d+) tests? in ", err, re.MULTILINE)
    total = int(ran[1]) if ran else 0
    skipped = [line for line in err.splitlines() if " ... skipped " in line]
    counts = dict(tests_run=max(0, total - len(skipped)), tests_skipped=skipped)
    expected = PDF_SUITES.get(job.path) if not pdf else None
    if total <= len(skipped):
        counts["error"] = "No unittest cases ran"
    elif skipped and not (expected and len(skipped) == 1 and skipped[0].startswith(expected + " ")):
        counts["error"] = "Unexpected skipped test"
    return counts


def run(job, command, cwd, env, pdf):
    start = time.monotonic()
    result = {"status": "failed"}
    folder = (cwd / "research" / job.path).parent
    saved = {}
    try:
        for name in OUTPUTS.get(job.path, ()):
            target = folder / name
            saved[target] = target.read_bytes()
            target.unlink()
        proc = subprocess.run(command, cwd=cwd, env=env, capture_output=True, stdin=subprocess.DEVNULL)
        result["returncode"] = proc.returncode
        err = proc.stderr.decode("utf-8", errors="replace")
        if job.suite:
            result.update(count_tests(job, err, pdf))
        if proc.returncode:
            result["error"] = f"Exit {proc.returncode}"
        elif job.path == "information/foi_timeliness.py":
            if proc.stdout != (folder / "evidence/foi-decomposition.json").read_bytes():
                result["error"] = "Output differs from evidence/foi-decomposition.json"
        if not proc.returncode:
            for target, original in saved.items():
                if not target.is_file() or target.read_bytes() != original:
                    result["error"] = f"Did not reproduce {target.name} byte for byte"
        if "error" in result:
            out = proc.stdout.decode("utf-8", errors="replace")
            result["output"] = (out + err).strip()
        else:
            result["status"] = "passed"
    except OSError as exc:
        result["error"] = str(exc)
    finally:
        for target, original in saved.items():
            target.write_bytes(original)
    result["seconds"] = round(time.monotonic() - start, 3)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("study", nargs="*", help="study, subtree or script under research/")
    parser.add_argument("--pdf", action="store_true", help="also re-extract archived PDFs")
    parser.add_argument("--css", action="store_true", help="also cross-check archived selectors")
    parser.add_argument("--lean", type=Path, metavar="FILE", help="also replay proofs with Lean " + LEAN_VERSION)
    parser.add_argument("--extras-only", action="store_true", help="omit core checks on a second pass")
    parser.add_argument("--list", action="store_true", help="check coverage and list commands without running")
    parser.add_argument("--json", action="store_true", help="write one structured summary to stdout")
    options = parser.parse_args()
    if options.lean:
        options.lean = options.lean.expanduser().resolve()
    try:
        with REGISTER.open("rb") as stream:
            jobs, excluded, errors = inventory(ROOT / "research", tomllib.load(stream))
        jobs, excluded = select(jobs, excluded, options.study)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    enabled = {key for key in EXTRAS if getattr(options, key)}
    if not options.extras_only:
        enabled.add("core")
    runnable = [job for job in jobs if job.profile(options) in enabled]
    if not runnable and not options.list:
        parser.error("No selected commands are enabled. Use --list to inspect the available profiles.")

    records = []
    env = environment()
    if not options.json:
        print("Commands assume a disposable copy of the repository." if options.list else
              f"Preparing {len(runnable)} commands in a disposable copy.", flush=True)
    with nullcontext() if options.list else TemporaryDirectory(prefix="lexfold-replay-") as scratch:
        if not options.list:
            cwd = Path(scratch).resolve()
            snapshot(ROOT, cwd, runnable)
            if any(j.profile(options) == "lean" for j in runnable):
                try:
                    check_lean(options.lean, cwd, env)
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    errors.append(f"Lean prerequisite failed. {exc}")
                    enabled.remove("lean")
        for job in jobs:
            group = job.profile(options)
            command = job.command(options)
            item = dict(path=job.path, profile=group, argv=command)
            if group not in enabled:
                reason = "Lean prerequisite failed" if group == "lean" and options.lean else "Profile disabled"
                item.update(status="skipped", reason=reason)
            elif options.list:
                item.update(status="listed")
            else:
                item.update(run(job, command, cwd, env, options.pdf))
            records.append(item)
            if not options.json and (options.list or item["status"] != "skipped"):
                detail = " ".join((job.path, *job.args))
                if options.list or item.get("error"):
                    detail = shlex.join(command)
                print(f"{item['status']:7} [{group}] {detail}", flush=True)
                for skip in item.get("tests_skipped", []):
                    print(" ", skip)
                if item.get("error"):
                    print(item["error"], item.get("output", ""), sep="\n", file=sys.stderr, flush=True)

    totals = Counter(passed=0, failed=0, skipped=0, listed=0)
    totals.update(r["status"] for r in records)
    tests = sum(r.get("tests_run", 0) for r in records)
    skips = sum(len(r.get("tests_skipped", [])) for r in records)
    if options.json:
        print(json.dumps(dict(action="list" if options.list else "run", python=sys.version.split()[0],
                              commands=records, totals=totals, tests_run=tests, tests_skipped=skips,
                              excluded=excluded, errors=errors), indent=2))
    else:
        for error in errors:
            print(error, file=sys.stderr)
        omitted = Counter(r["profile"] for r in records if r["status"] == "skipped")
        if options.list:
            for path, reason in sorted(excluded.items()):
                print(f"excluded {path} — {reason}")
        counts = ", ".join(f"{n} {key}" for key, n in totals.items() if n or key == "failed")
        disabled = ", ".join(f"{n} {key}" for key, n in sorted(omitted.items()))
        print(f"Commands {counts}" + (f" ({disabled})." if disabled else "."))
        if not options.list:
            print(f"Standalone unittest cases {tests} run, {skips} skipped.")
        print(f"Registered exclusions {len(excluded)}. Setup errors {len(errors)}.")
    return int(bool(errors or totals["failed"]))


if __name__ == "__main__":
    sys.exit(main())
