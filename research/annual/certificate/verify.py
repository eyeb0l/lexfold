"""Rebuild the annual certificate offline. Optionally run Lean on it and the controls."""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from generate import body, row_text, standalone
from projection import ANNUAL, HERE, LEG, collect, counts, load, parse, readings, require, serial

ARCHIVE = HERE / "Certificate.lean.gz"
RESULT = HERE / "results.json"
RENT = "ukpga/2025/26/enacted"
LEAN_COMMIT = "611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9"
PROOFS = ("Lexfold.Certificate.Forest.nested_iff", "Lexfold.Certificate.Forest.adjacent_iff",
          "Lexfold.Annual.annual")
DOC_ONLY = b"""import Certificate
open Lexfold.Certificate Lexfold.Annual

theorem docOnly : (scan captures start).doc = 67 := congrArg State.doc checked
"""


def compare(documents, audit):
    """Use the other pass only after constructing the independent projection."""
    require(documents.keys() == audit.keys(), "different document sets")
    for key, (rows, _) in documents.items():
        require(len(rows) == len(audit[key]), "different number of links in " + key)
        for (row, pair, self_link), ref in zip(readings(rows), audit[key], strict=True):
            baseline = (
                ref["index"], ref["area"], ref["quoted"], ref["source"]["id"],
                ref["label"], ref["ref"], ref["matches"], ref["target"]["id"], ref["target"]["kind"],
                ref.get("pair", {}).get("previous"), ref.get("pair", {}).get("nested"),
                ref.get("self", {}).get("encloses"),
            )
            produced = (
                row.index, row.region, row.quoted, row.source, row.label, row.ref, 1,
                row.target.id, row.target.tag.removeprefix(LEG),
                row.index - 1 if pair is not None else None, pair, self_link,
            )
            require(baseline == produced, f"other pass disagrees at {key} link {row.index}")


def tenancy(data):
    """Check the worked example's physical setting, including the unlabelled sibling."""
    path, original, notes = [], [], {}
    para = "schedule-6-paragraph-2"

    def start(tag, attrs):
        name = attrs.get("id")
        parents = [key for _, key in path]
        if tag == LEG + "P3" and "p00779" in parents:
            require("section-1" in parents and "p00741" in parents, "original subsection changed")
            original.append(name)
            name = f"original-{len(original)}"
        if name == "p24020":
            require(para + "-b" in parents and path[-1][0] == LEG + "BlockAmendment",
                    "substitution has moved")
        if name in ("p00741", "p00779", "p24020", "original-1", para, para + "-b", para + "-c"):
            require(name not in notes, "duplicate example ID")
            notes[name] = ""
        path.append((tag, name))

    def text(content):
        for _, name in path:
            if name in notes:
                notes[name] += content

    parse(data, start, text, lambda _: path.pop())
    notes = {key: " ".join(value.split()) for key, value in notes.items()}
    require(original == [None, None] and notes["original-1"].startswith("a for successive rent periods")
            and "first day of the tenancy" in notes["original-1"], "missing original (a) or new ID")
    require(notes["p00741"].startswith("4A ") and notes["p00779"].startswith("5 Where terms")
            and notes["p24020"].startswith("a for successive rent periods")
            and "commencement date" in notes["p24020"], "provision numbers or timing changed")
    require("In relation to an existing tenancy" in notes[para] and "is to be read as if" in notes[para]
            and "in subsection (5), for paragraph (a)" in notes[para + "-b"]
            and "there were substituted" in notes[para + "-b"]
            and "first rent period provided for by subsection (5)(a)" in notes[para + "-c"],
            "tenancy context changed")
    return {
        "document": RENT, "indices": [1762, 1763],
        "source": "schedule-6-paragraph-2-c", "original_subsection": "p00779",
        "original_a_id": None, "replacement_a_id": "p24020", "replacement_host": para + "-b",
        "scope": "A reading of paragraph 2 for an existing tenancy. The Lean check concerns physical nesting only.",
    }


def tally(documents):
    total = Counter()
    records, flags = [], []
    for key, (rows, details) in documents.items():
        small = counts(rows)
        total.update(small)
        records.append({"key": key, **details, "counts": small or {"links": 0}})
        for row, pair, self_link in readings(rows):
            for name, outcome in (("pair", pair), ("self", self_link)):
                if outcome is not False:
                    continue
                context = [rows[row.index-2], row] if name == "pair" else [row]
                flags.append({
                    "key": key, "test": name, "source": row.source, "quoted": row.quoted,
                    "links": [{"index": r.index, "label": r.label, "ref": r.ref,
                               "span": [r.link.opening, r.link.closing],
                               "destination": [r.target.opening, r.target.closing]} for r in context],
                })
    return {"files": len(records), "nonempty": sum(bool(rows) for rows, _ in documents.values()),
            "totals": dict(sorted(total.items())), "documents": records, "flags": flags}


def material():
    docs = collect()
    report = tally(docs)
    program = standalone(docs)
    require(not re.search(rb"\b(sorry|admit|axiom|native_decide|unsafe)\b", program)
            and re.findall(rb"^import (.+)$", program, flags=re.MULTILINE) == [b"Init"],
            "unexpected dependencies in generated proof")
    # No result, row, tally or label from the original audit supplies a proof input.
    original = json.loads(gzip.decompress((ANNUAL / "links.json.gz").read_bytes()))
    compare(docs, original)
    recorded = json.loads((ANNUAL / "results.json").read_bytes())["counts"]
    for field, n in report["totals"].items():
        group = "quoted" if field.startswith("quoted_") else "all"
        require(recorded[group].get(field.removeprefix("quoted_"), 0) == n,
                f"published total differs for {field}")
    manifest = json.loads((ANNUAL / "evidence/manifest.json").read_bytes())
    example = tenancy(load(RENT, manifest[RENT], "evidence", "/data.xml", ".xml.gz"))
    first, second = docs[RENT][0][1761:1763]
    require([first.ref, second.ref] == [example["original_subsection"], example["replacement_a_id"]]
            and first.source == second.source == example["source"], "different worked pair")
    report.update({
        "credit": "Contains public sector information licensed under the Open Government Licence v3.0.",
        "licence": "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
        "example": example,
        "proof": {"source": ARCHIVE.name, "uncompressed_sha256": sha256(program).hexdigest(),
                  "lean": "4.36.0", "commit": LEAN_COMMIT, "theorems": list(PROOFS),
                  "scope": "Structural theorems for balanced forests and counts on projected rows. File selection, parsing, lookup, normalisation and interpretation are outside the proof."},
        "comparison": "The other pass agrees on each link, quotation marker, nearest source ID, resolved target ID and kind, adjacency, nesting and self-reference containment. Literal labels are a separate study.",
    })
    return docs, program, report


def controls(documents):
    """Perturb only the inputs. Keep the proposed result of the observed pair."""
    rows, info = documents[RENT]
    pair = rows[1761:1763]
    original = (HERE / "Check.lean").read_text() + "\n" + body({RENT: (pair, info)}, width=2)
    mutants = {}
    for name in ("anchor", "parent", "gap"):
        changed = deepcopy(pair)
        if name == "anchor":
            changed[0].target.id = "p24020"
        elif name == "parent":
            # Make the first destination enclose both intervals. Its endpoint
            # is not in the final state, so only the split count changes.
            changed[0].target.closing = changed[1].target.closing + 1
        else:
            changed[1].link.opening += 1
        old = ",\n".join(row_text(1, r) for r in pair)
        new = ",\n".join(row_text(1, r) for r in changed)
        require(old != new and original.count(old) == 1, "control design")
        mutants[name] = original.replace(old, new)
    return original, mutants


def statements():
    """Keep the three expected types fixed when offering the weaker proof."""
    text = (HERE / "Statements.lean").read_text(encoding="utf-8")
    require(re.findall(r"^import (.+)$", text, re.M) == ["Certificate"] and
            not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe)\b", text),
            "unexpected dependencies in statement checks")
    names = re.findall(r"^example : .*? := @?([\w.]+)$", text, re.M | re.S)
    require(names == list(PROOFS), "missing or changed statement checks")
    challenge = text.replace("import Certificate", "import Weaker").replace(
        " := Lexfold.Annual.annual", " := docOnly")
    return text.encode(), challenge.encode()


def check_lean(lean, program, documents):
    version = subprocess.run([lean, "--version"], capture_output=True, text=True, check=True).stdout
    require("version 4.36.0," in version and LEAN_COMMIT in version, "unexpected Lean toolchain")
    expected, challenge = statements()
    env = {k: v for k, v in os.environ.items() if k not in ("LEAN_PATH", "LEAN_SRC_PATH")}
    with TemporaryDirectory(prefix="proof-", dir=HERE) as folder:
        env["LEAN_PATH"] = folder

        def run(stem, source, *, module=False):
            file = Path(folder) / (stem + ".lean")
            file.write_bytes(source)
            output = ["-o", stem + ".olean"] if module else []
            process = subprocess.run([lean, "--json", "-j1", *output, file.name], cwd=folder, env=env,
                                     text=True, capture_output=True, timeout=360)
            require(not process.stderr, process.stderr[:500])
            messages = [json.loads(s) for s in process.stdout.splitlines()]
            return process.returncode, messages

        fixture, mutants = controls(documents)
        require(run("Pair", fixture.encode()) == (0, []), "original pair failed")
        for key, changed in mutants.items():
            code, errors = run("Change", changed.encode())
            require(code != 0 and len(errors) == 1 and errors[0]["severity"] == "error"
                    and "rfl" in errors[0]["data"] and
                    "theorem h1" in changed.splitlines()[errors[0]["pos"]["line"] - 1],
                    f"unexpected {key} diagnostic {errors!r}"[:600])
        code, messages = run("Certificate", program, module=True)
        require(code == 0 and all(m["severity"] == "information" for m in messages)
                and [m["data"] for m in messages] ==
                [f"'{name}' does not depend on any axioms" for name in PROOFS],
                f"unexpected checker response {messages!r}"[:600])
        code, messages = run("Statements", expected)
        require(code == 0 and not messages, f"public statement check failed {messages!r}"[:900])
        require(run("Weaker", DOC_ONLY, module=True) == (0, []), "document-only proof failed")
        code, errors = run("Challenge", challenge)
        require(code == 1 and len(errors) == 1 and errors[0]["severity"] == "error"
                and errors[0]["data"].startswith("Type mismatch\n  docOnly\nhas type\n  (scan captures start).doc = 67\n")
                and "(scan captures start).counts =" in errors[0]["data"],
                f"unexpected weakening diagnostic {errors!r}"[:900])
    print("Lean checked all three theorem types without axioms and rejected three row changes and a weaker claim.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, help="run Lean 4.36.0 on the projection and the controls")
    parser.add_argument("--record", action="store_true", help="replace the certificate and results after checking")
    args = parser.parse_args()
    require(not args.record or args.lean, "run the kernel before recording a proof")
    docs, program, result = material()
    print("Rebuilt", result["files"], "documents.", result["totals"], flush=True)
    if args.lean:
        check_lean(args.lean.resolve(), program, docs)
    if args.record:
        ARCHIVE.write_bytes(gzip.compress(program, mtime=0))
        RESULT.write_bytes(serial(result))
    require(gzip.decompress(ARCHIVE.read_bytes()) == program, "stale Lean source")
    require(json.loads(RESULT.read_bytes()) == result, "stale comparison")
    print("Source and data match the record.")


if __name__ == "__main__":
    main()
