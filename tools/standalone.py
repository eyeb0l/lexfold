"""Build and check one self-contained Lean reading copy per registered proof study."""

import argparse
import gzip
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib

from library import DOWNLOAD, RESEARCH, ROOT, read
from proofs import BUNDLES


# In import order. A path with a slash is relative to research/, otherwise to
# the study. Include a dependency's proofs unchanged but index them only once.
MODULES = {
    **{folder: (rules, "Claims") if rules else (target,)
       for folder, rules, target, _ in BUNDLES.values()},
    "annual/blocks/model": ("Quotation",),
    "annual/certificate": ("Certificate",),
    "annual/company/conversion/minimum": ("Windows",),
    "annual/company/procedure/model": ("annual/company/timing/Timing", "Filing"),
    "annual/company/ranges": ("Scope",),
    "annual/company/switch/inputs/model": ("annual/company/switch/model/Switch", "Inputs"),
    "annual/company/switch/later/model": ("annual/company/switch/model/Switch", "Carry"),
    "annual/company/switch/model": ("Switch",),
    "annual/company/timing": ("Timing",),
    "authority": ("Savings", "History"),
    "boundary": ("Boundary",),
    "employment": ("Corrections",),
    "fieldwork": ("Envelope",),
    "judgments/assent/issues": ("Assent",),
    "judgments/chronology": ("Timeline", "Decisions", "Observed"),
    "judgments/limits": ("Language",),
    "judgments/management/holdings": ("judgments/management/model/Membership", "Holdings"),
    "judgments/management/capacity": ("Capacity",),
    "judgments/management/model": ("Membership",),
    "judgments/reports": ("Pairs",),
    "judgments/whole/fractions": ("Fractions",),
    "judgments/whole/contribution/model": ("Contribution",),
    "judgments/whole/opening": ("judgments/whole/fractions/Fractions", "Opening"),
    "liberty": ("Liberty",),
    "longitudinal": ("Overlap",),
    "territories": ("Routes",),
    "validation/rules": ("formal/Rules", "Boundaries"),
    "verification/intervals/destinations/model": ("Destinations",),
    "verification/pinpoints/reading/detours": ("Detours",),
    "verification/sameday/interval": ("Dates",),
}
TARGETS = {
    **{folder: target for folder, _, target, _ in BUNDLES.values()},
    "judgments/chronology": "Timeline",
    "authority": "Authority",
    "validation/rules": "Review",
}
STATEMENTS = {
    **{folder: "Locks" for folder in ("formal", "models/clocks", "models/place", "employment", "liberty")},
    "fieldwork": "CheckEnvelope",
    "territories": "Claims",
}


def checkers(folder):
    """Export checkers in the study replay, additional to Lean itself."""
    if folder in ("annual/certificate", "authority", "territories"):
        return []
    if folder == "fieldwork":
        return read(RESEARCH / folder / "assurance.json")["lean"]["checkers"]
    if folder == "validation/rules":
        folder = "formal"  # The validation driver uses the formal study's Suite.
    data = read(RESEARCH / folder / "results.json")
    for record in (data, data.get("proof", {}), data.get("verification", {})):
        if names := record.get("checkers") or record.get("export_checkers"):
            return names
    raise ValueError(f"Missing export checker inventory for {folder}")


def statements(folder):
    """The names assigned to the independent examples, in source order."""
    path = RESEARCH / folder / (STATEMENTS.get(folder, "Statements") + ".lean")
    examples = re.split(r"^example ", path.read_text(encoding="utf-8"), flags=re.M)[1:]
    names = []
    for example in examples:
        # A proposition can contain record fields or let bindings using :=.
        _, _, proof = example.rpartition(":=")
        match = re.match(r"\s*@?([\w.]+)\b", proof)
        if not match:
            raise ValueError(f"Unrecognised assignment in {path}")
        names.append(match[1])
    if not names:
        raise ValueError(f"No independent statements in {path}")
    return names


def header(lines, start):
    """These sources introduce proofs with := by or a term on the next line."""
    for end in range(start, len(lines)):
        line = lines[end]
        if end > start and not line.startswith(" "):
            break
        if match := re.search(r" :=(?: by\b|$)", line):
            text = "\n".join([*lines[start:end], line[:match.start()]])
            return " ".join(text.split())
    raise ValueError(f"Unrecognised proof boundary for {lines[start]}")


def declarations(source, offset=0, selected=None):
    """Read the repository's named namespaces and unindented theorem headers."""
    lines = source.splitlines()
    path, claims = [], []
    for i, line in enumerate(lines):
        command, _, rest = line.partition(" ")
        if command == "namespace":
            path.append(rest)
        elif command == "end":
            if not path or path.pop() != rest:
                raise ValueError(f"Unexpected {line}")
        elif command == "theorem":
            name = ".".join([*path, rest.partition(" ")[0]])
            if selected is None or name in selected:
                claims.append(dict(name=name, formal=header(lines, i), line=offset + i + 1))
    if path:
        raise ValueError(f"Unclosed namespace {path}")
    return claims


def programme(folder, profile):
    modules = MODULES[folder]
    expected = statements(folder)
    sources, parts, claims = [], [], []
    offset = 0
    for i, module in enumerate(modules):
        path = (module if "/" in module else folder + "/" + module) + ".lean"
        selected = None
        if folder == "annual/certificate":
            path += ".gz"
            body = gzip.decompress((RESEARCH / path).read_bytes())
            receipt = read(RESEARCH / folder / "results.json")["proof"]
            if sha256(body).hexdigest() != receipt["uncompressed_sha256"] or expected != receipt["theorems"]:
                raise ValueError("Annual certificate differs from the recorded proof")
            selected = set(expected)  # Keep the intermediate batch proofs in the file.
        else:
            body = (RESEARCH / path).read_bytes()
        source = body.decode("utf-8")
        dependency = "Init" if not i or folder == "authority" else Path(modules[i-1]).name
        imports = [] if folder in ("employment", "territories") else ["import " + dependency]
        if re.findall(r"^.*\bimport\b.*$", source, re.M) != imports:
            raise ValueError(f"Check imports in {path}")
        if re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", source):
            raise ValueError(f"Check proof assumptions in {path}")
        if i:
            source = source.replace(imports[0] + "\n", "", 1)
        if "/" not in module:
            claims.extend(declarations(source, offset, selected))
        sources.append(path)
        parts.append(source)
        offset += source.count("\n") + 1
    names = [c["name"] for c in claims]
    if len(names) != len(set(names)) or len(names) != len(expected) or any(
            name != short and not name.endswith("." + short) for name, short in zip(names, expected)):
        raise ValueError(f"Proof and statement inventories differ for {folder}")
    return dict(profile=profile, sources=sources, download=TARGETS.get(folder, modules[-1]) + ".lean",
                text="\n".join(parts), claims=claims, checkers=checkers(folder))


def inventory():
    """Index all registered studies by directory relative to research/."""
    with (ROOT / "tests/research.toml").open("rb") as stream:
        profiles = tomllib.load(stream)["lean"]
    jobs = {Path(p).parent.as_posix(): p for p in profiles}
    if len(jobs) != len(profiles) or jobs.keys() != MODULES.keys():
        raise ValueError("Match the reading copies to the registered Lean studies")
    records = {folder: programme(folder, profile) for folder, profile in jobs.items()}
    if len({r["download"] for r in records.values()}) != len(records):
        raise ValueError("Duplicate Lean download name")
    return records


def check(downloads, lean):
    copies = {}
    for record in inventory().values():
        name = record["download"]
        copies[name] = (downloads / name).read_bytes()
        if copies[name] != record["text"].encode("utf-8"):
            raise ValueError(f"{name} differs from its research sources")

    # Use precisely the release pin and environment of the offline launcher.
    sys.path.insert(0, str(ROOT / "tests"))
    try:
        from research import check_lean, environment
    finally:
        sys.path.pop(0)
    env = environment()
    with TemporaryDirectory(prefix="lexfold-standalone-") as scratch:
        check_lean(lean, scratch, env)
        for name, data in copies.items():
            with TemporaryDirectory(dir=scratch) as work:
                (Path(work) / name).write_bytes(data)
                subprocess.run([lean, "-DwarningAsError=true", name], cwd=work, env=env, check=True)
            print(f"Checked {name}", flush=True)
    print(f"Checked {len(copies)} standalone Lean files.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True, type=Path, help="Unpacked Lean 4.36.0 bin/lean")
    parser.add_argument("--downloads", type=Path, default=DOWNLOAD, help="Default is site/downloads")
    args = parser.parse_args()
    try:
        check(args.downloads, args.lean.resolve())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
