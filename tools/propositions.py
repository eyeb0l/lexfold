"""Bind the public proof guide to the registered Lean statements and reading copies."""
from __future__ import annotations

from functools import cache
from hashlib import sha256
import json

from library import ROOT, slug
from proofs import BUNDLES, studies
from standalone import inventory

DATA = ROOT / "data/propositions"


def distinct(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate entry in the proof guide " + key)
        result[key] = value
    return result


def read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"), object_pairs_hook=distinct)


TOPICS = read("topics.json")


def descriptions():
    guides = distinct((folder, claims) for name in ("company.json", "courts.json", "other.json")
                      for folder, claims in read(name).items())
    # Keep one editorial text for the seven draft studies and their claims.
    drafts = {}
    for study in studies():
        folder = BUNDLES[study["chapter"]][0]
        drafts.setdefault(folder, []).extend((c["name"], c["statement"]) for c in study["claims"])
    own_guides = ("judgments/management/model", "judgments/management/holdings",
                  "judgments/management/capacity",
                  "verification/pinpoints/reading/detours", "judgments/whole/opening",
                  "judgments/whole/contribution/model", "verification/intervals/destinations/model")
    return distinct([*guides.items(), *((folder, read_study(folder)) for folder in own_guides),
                     *((k, distinct(v)) for k, v in drafts.items())])


def read_study(folder):
    path = ROOT / "research" / folder / "descriptions.json"
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=distinct)


def combine(files, guides, topics):
    if files.keys() != guides.keys():
        raise ValueError("Missing or extra proof guides")
    by_name = distinct((entry["download"], folder) for folder, entry in files.items())
    ids, result = set(), []
    for topic, entries in topics.items():
        for entry in entries:
            folder = by_name.pop(entry["file"])
            parts = files[folder]
            expected = [c["name"] for c in parts["claims"]]
            readings = guides[folder]
            if len(expected) != len(readings) or set(expected) != set(readings):
                raise ValueError(f"Check the list of statements for {folder}")
            if any(not t or t != t.strip() for t in readings.values()):
                raise ValueError(f"Missing reading in {folder}")
            anchor = slug(entry["file"][:-5])
            if anchor in ids:
                raise ValueError(f"Duplicate study anchor {anchor}")
            ids.add(anchor)
            claims = []
            for claim in parts["claims"]:
                key = slug(claim["name"])
                if not key or key in ids:
                    raise ValueError(f"Duplicate proof anchor {key}")
                ids.add(key)
                claims.append(dict(**claim, anchor=key, statement=readings[claim["name"]]))
            raw = parts["text"].encode()
            result.append(dict(**entry, anchor=anchor, topic=topic, folder=folder, claims=claims,
                               bytes=len(raw), sha256=sha256(raw).hexdigest(), profile=parts["profile"],
                               sources=parts["sources"], checkers=parts["checkers"]))
    if by_name:
        raise ValueError(f"Missing entries for {by_name}")
    return result


@cache
def publication():
    files = inventory()
    index = combine(files, descriptions(), TOPICS)
    return index, {v["download"]: v["text"].encode() for v in files.values()}


def related(chapter):
    return [("proof-library.html#" + slug(item["file"][:-5]), "Inspect " + item["file"])
            for entries in TOPICS.values() for item in entries if item["article"].split("#")[0] == chapter]


def publish(pub):
    index, _ = publication()
    count = sum(len(s["claims"]) for s in index)
    extra = [s for s in index if s["checkers"]]
    if len({tuple(s["checkers"]) for s in extra}) != 1:
        raise ValueError("Review the accounts of export checking")
    drafts = {s[0] for s in BUNDLES.values()}
    for study in index:
        base = "proof-library.html#"
        pub.include("Proofs", base + study["anchor"], study["question"],
                    " ".join(study[f] for f in ("file", "example", "limit")), study["topic"])
        if study["folder"] in drafts:
            continue  # Already indexed with the seven comparisons.
        for claim in study["claims"]:
            pub.include("Proofs", base + claim["anchor"], claim["statement"],
                        claim["name"] + " " + claim["formal"], study["file"])
    pub.page("proof-library", "The proof library", "proof_library", current="report",
             scripts=["proof_library"],
             index=("Proofs", "Research", "Find a proof by its conclusion, study or theorem name."),
             subjects=["Lean", "theorem", "proofs", "formal verification", "formalisation", "formalization"],
             description=f"Read {count} statements in ordinary language, inspect the Lean and check each file independently.",
             outline=[(slug(k), k) for k in TOPICS] + [("checking", "Check a file")],
             topics=TOPICS, index_rows=index, count=count, extras=extra)


def proof_kit():
    """The exact files, index and an offline guide for a reader without the site."""
    studies, files = publication()
    outline = [
        "# Lexfold · The proof library", "December 2026 edition",
        "Each Lean file stands alone. In this directory, run `lean Review.lean` using Lean 4.36.0 "
        "to check the first study. Substitute any other filename to check a different study. "
        "A successful run exits with status zero and may print nothing.",
        "The lines below refer to these copies. The headers use the definitions, variables and "
        "namespaces in the file. An English reading is an interpretation of a formal statement. "
        "Checking the proof does not check the reading, the legal assumptions or the source data.",
        "The full research archives include the evidence, original modules, separate statement "
        "checks and instructions for the study replays. The profile and source paths in "
        "`proof-index.json` are relative to `research/` in those archives. "
        "The article identifiers refer to pages in the web edition.",
    ]
    for study in studies:
        filename = study["file"]
        outline += ["## " + study["question"], study["example"], study["limit"],
                    f"[{filename}]({filename}) · {len(study['claims'])} statements",
                    "SHA-256 `" + study["sha256"] + "`"]
        for c in study["claims"]:
            outline.extend([f"### Line {c['line']} · `{c['name']}`", c["statement"], "```lean\n" + c["formal"] + "\n```"])
    return {
        "README.md": ("\n\n".join(outline) + "\n").encode(),
        "proof-index.json": (json.dumps(studies, ensure_ascii=False, indent=2) + "\n").encode(),
        **files,
    }
