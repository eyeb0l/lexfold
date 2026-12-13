"""Independent label inventory and optional Lean replay. Does not perform a legal search."""

from __future__ import annotations

import argparse
import gzip
import json
import re
import subprocess
import tempfile
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from xml.parsers import expat

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data"
NATIONS = {"E": "england", "W": "wales", "S": "scotland", "NI": "northernIreland"}
# Freeze the public statements independently of both Lean files. In particular,
# dropping or weakening a result and its matching example must not pass replay.
CLAIM_TYPES = {
    "correspondence": (
        "(q : Country) (vs : List Surface) : route q vs = classify (candidates q vs)"
    ),
    "only": (
        "(q : Country) (vs : List Surface) (k : String) : "
        "route q vs = .one k ↔ candidates q vs = [k]"
    ),
    "missing": (
        "(q : Country) (vs : List Surface) : route q vs = .none ↔ candidates q vs = []"
    ),
    "conflict": (
        "(q : Country) (vs : List Surface) : "
        "route q vs = .several ↔ 2 ≤ (candidates q vs).length"
    ),
    "stillConflict": (
        "(q : Country) (vs more : List Surface) (h : route q vs = .several) : "
        "route q (vs ++ more) = .several"
    ),
    "duplicate": (
        "(q : Country) (a b : Surface) (vs : List Surface) "
        "(ha : q ∈ a.countries) (hb : q ∈ b.countries) : route q (a :: b :: vs) = .several"
    ),
}
EXPECTED = {
    "instruments": 61,
    "affected": 9,
    "locations": 69,
    "alternatives": 70,
    "direct_links": 70,
    "additional_links": 3,
    "different_path": 1,
    "same_text": 2,
    "routes": {"none": 73, "one": 201, "several": 2},
    "locations_by_kind": {"P1group": 61, "P1": 7, "Schedule": 1},
    "presentation_links": 245,
    "missing_targets": 13,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reread(source):
    """An event stream, independent of the tree walker. Index by local version ID."""
    primary = {}
    alternate = {}
    version = None
    pointer_count = Counter()
    graph = {}
    doc_ids = set()
    current = None

    def start(tag, attrs):
        nonlocal version, current
        local = tag.split(":")[-1]
        if local == "Version":
            version = attrs["id"]
            require(version not in doc_ids, "Duplicate XML version")
            doc_ids.add(version)
        refs = attrs.get("AltVersionRefs", "").split()
        if not version:
            pointer_count.update(refs)
        if attrs.get("Concurrent") == "true" and (refs or version):
            if not version:
                require(current is None, "Nested section alternatives")
                current = {"refs": refs, "extent": attrs["RestrictExtent"]}
            else:
                require(version not in alternate, "Repeated version root")
                alternate[version] = attrs["RestrictExtent"]
                graph[version] = refs
        if current and attrs.get("IdURI"):
            path = attrs["IdURI"].split("/id/")[1]
            require(path not in primary, "Duplicate main group")
            primary[path] = current
            current = None

    def end(tag):
        nonlocal version
        if tag.split(":")[-1] == "Version":
            version = None

    parser = expat.ParserCreate()
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.Parse(source, True)
    return primary, alternate, graph, pointer_count, doc_ids


def check(data):
    require(data["baseline"] == "2025-01-01", "Wrong edition")
    require(data["summary"] == EXPECTED, "Unexpected release counts")
    require(
        {r["instrument"] for r in data["documents"]}
        == {
            r["id"] for r in json.loads((DATA / "analysis.json").read_text())["summary"]
        },
        "Instrument set changed",
    )
    rows = {r["path"]: r for r in data["rows"]}
    require(len(rows) == len(data["rows"]) == EXPECTED["locations"], "Address count")
    statuses = Counter()
    kinds = Counter()
    seen = set()
    equality = []
    for doc in data["documents"]:
        key = doc["instrument"]
        source = gzip.decompress(
            (DATA / "raw" / (key.replace("/", "-") + ".xml.gz")).read_bytes()
        )
        require(sha256(source).hexdigest() == doc["sha256"], f"Changed source {key}")
        roots, alts, graph, refs, version_ids = reread(source)
        require(
            len(roots) == doc["locations"] and len(version_ids) == doc["versions"], key
        )
        require(
            set(alts) == {v for r in roots.values() for v in r["refs"]},
            "Orphaned alternative",
        )
        for addr, root in roots.items():
            item = rows[addr]
            seen.add(addr)
            kinds[item["kind"]] += 1
            refs.subtract(root["refs"])
            items = item["branches"]
            require(
                item["instrument"] == key and item["id"] == addr.replace("/", "-"), addr
            )
            require([v["ref"] for v in items] == ["main", *root["refs"]], addr)
            require(items[0]["refs"] == root["refs"] and items[0]["path"] == addr, addr)
            votes = defaultdict(list)
            for branch in items:
                ref = branch["ref"]
                extent = root["extent"] if ref == "main" else alts[ref]
                require(branch["label"] == extent, addr)
                if ref != "main":
                    require(branch["refs"] == graph[ref], addr)
                    if branch["blocks"] == items[0]["blocks"]:
                        equality.append(addr)
                codes = extent.replace(".", "").split("+")
                require(
                    codes == branch["countries"] and set(codes) <= set(NATIONS), addr
                )
                for nation in codes:
                    votes[nation].append(ref)
                digest = sha256("\n".join(branch["blocks"]).encode()).hexdigest()
                require(
                    digest == branch["text_digest"], "Changed projection at " + addr
                )
            counts = {
                n: ("none", "one", "several")[min(len(votes[n]), 2)] for n in NATIONS
            }
            require(counts == item["routes"], addr)
            statuses.update(counts.values())
        other = [p for p in data["other"] if p["origin"].startswith(key + "/")]
        require(Counter(p["ref"] for p in other) == +refs, "Presentation references")
        require(len(other) == doc["other_links"], "Presentation count")
        for entry in other:
            require(
                (entry["ref"] not in version_ids) == (entry["target"] == "unresolved"),
                key,
            )
    require(
        seen == rows.keys() and kinds == EXPECTED["locations_by_kind"], "Main locations"
    )
    require(statuses == EXPECTED["routes"], "Label counts")
    require(
        equality == ["ukpga/1988/50/section/50", "ukpga/1988/50/section/51"], "Controls"
    )
    require(
        len(data["other"]) == EXPECTED["presentation_links"]
        and sum(r["target"] == "unresolved" for r in data["other"])
        == EXPECTED["missing_targets"],
        "Other links",
    )

    # The legal counterexamples are grounded in these words. This checks their
    # presence, not the interpretation of the surrounding legislation.
    def contains(path, label, text):
        branches = rows[path]["branches"]
        selected = [b for b in branches if b["label"] == label]
        require(len(selected) == 1, f"Expected {label} at {path}")
        return text in " ".join(selected[0]["blocks"])

    require(
        contains("ukpga/1972/70/section/100B", "W", "principal council in England"),
        "Welsh-labelled counterexample",
    )
    require(
        contains("ukpga/1972/70/section/100B", "E", "five clear days"),
        "Inspection period",
    )
    for label, expected in [("S", True), ("E+W", False)]:
        require(
            contains(
                "ukpga/1990/43/section/150", label, "police station which is nearest"
            )
            == expected,
            "Territorial comparison",
        )
    require(
        rows["ukpga/1988/50/schedule/17/paragraph/47"]["routes"]
        == {"E": "several", "W": "several", "S": "one", "NI": "none"},
        "Overlap control",
    )
    return sum(statuses.values())


def witness_code(data):
    # Encode only symbolic IDs and territory labels, never statutory text. Lean
    # reduces each closed example using its kernel, without native_decide.
    lines = ["open Lexfold", "set_option maxHeartbeats 1000000"]
    for i, item in enumerate(data["rows"]):
        parts = []
        for v in item["branches"]:
            require(re.fullmatch(r"main|v[0-9]+", v["ref"]), "Unsafe key")
            countries = ", ".join("." + NATIONS[c] for c in v["countries"])
            parts.append(f'⟨"{v["ref"]}", [{countries}]⟩')
        lines.append(f"def group{i} : List Surface := [{', '.join(parts)}]")
        for c, nation in NATIONS.items():
            status = item["routes"][c]
            if status == "one":
                (key,) = [v["ref"] for v in item["branches"] if c in v["countries"]]
                outcome = f'.one "{key}"'
            else:
                outcome = "." + status
            lines.append(f"example : route .{nation} group{i} = {outcome} := by decide")
    return "\n".join(lines)


def claim_inventory(proof, lock):
    """Check the local declaration and assignment formats before Lean elaboration."""
    require(
        not re.search(r"\b(sorry|admit|axiom|unsafe|native_decide|partial)\b", proof),
        "Proof escape",
    )
    # These files use unnested block comments and one declaration per command.
    comments = re.compile(r"/-.*?-/|--[^\n]*", re.S)
    declarations = re.findall(
        r"^[ \t]*theorem\s+(\S+)\s+(.*?)\s+:=", comments.sub("", proof), re.M | re.S
    )
    examples = re.findall(
        r"^[ \t]*example\s+(.*?)\s+:=\s+(\S+)", comments.sub("", lock), re.M | re.S
    )
    for source, entries in (
        ("Routes.lean", declarations),
        ("Claims.lean", [(name, statement) for statement, name in examples]),
    ):
        names = [name for name, _ in entries]
        require(
            sorted(names) == sorted(CLAIM_TYPES),
            f"{source} public claim inventory changed: {names}",
        )
        for name, statement in entries:
            require(
                " ".join(statement.split()) == CLAIM_TYPES[name],
                f"{source} statement changed for {name}",
            )
    return [name for name, _ in declarations]


def lean_check(binary, data):
    proof = (HERE / "Routes.lean").read_text()
    lock = (HERE / "Claims.lean").read_text()
    claims = claim_inventory(proof, lock)
    if not binary:
        return
    version = subprocess.check_output([binary, "--version"], text=True).strip()
    require("version 4.36.0," in version, f"Use pinned Lean 4.36.0: {version}")
    witnesses = witness_code(data)
    cases = sum(line.startswith("example : ") for line in witnesses.splitlines())
    require(cases == sum(EXPECTED["routes"].values()), "Observed case count")
    mutations = [
        ("| _ => .several", "| _ => .one key", "first candidate wins"),
        ("| [] => .none", '| [] => .one "main"', "missing label defaults to main"),
        ("if q ∈ v.countries then", "if q ∉ v.countries then", "membership reversed"),
    ]
    with tempfile.TemporaryDirectory(prefix="lexfold-routes-") as temp:
        file = Path(temp) / "SurfaceCheck.lean"

        def run(source):
            file.write_text(source)
            return subprocess.run(
                [binary, str(file)],
                check=False,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=90,
            )

        accepted = run(proof + "\n" + lock + "\n" + witnesses)
        require(
            not accepted.returncode and "warning:" not in accepted.stdout,
            accepted.stdout,
        )
        for old, new, label in mutations:
            require(old in proof, "Stale mutation " + label)
            changed = proof.replace(old, new, 1)
            # First check that the altered algorithm itself compiles. The unaltered
            # general statements then have to fail, even without real-data tests.
            prefix = changed.split("private theorem cons", 1)[0] + "\nend Lexfold\n"
            require(not run(prefix).returncode, "Invalid mutation " + label)
            rejected = run(changed + "\n" + lock)
            require(
                rejected.returncode == 1 and "error" in rejected.stdout,
                "Undetected " + label,
            )
    print(version)
    print(
        f"Lean checked {len(claims)} general claims, {cases} observed cases "
        f"and rejected {len(mutations)} rule mutations."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lean", help="Path to the pinned Lean binary for the additional formal checks"
    )
    args = parser.parse_args()
    data = json.loads((HERE / "results.json").read_text())
    count = check(data)
    print(
        f"Independent XML replay: {len(data['rows'])} locations, {count} territory queries."
    )
    lean_check(args.lean, data)
