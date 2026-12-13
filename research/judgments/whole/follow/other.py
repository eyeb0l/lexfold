"""Check the direction into the earlier text, including cases with no inspected original."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urldefrag, urlsplit

from directions import HERE, load, order, require
from places import READINGS

FOLDER = HERE / "whose"
PLAN = "7ffc00b409ec3afeb95d3ac2d39c2e2b547dda78178648405c2c5bd3e7fc469a"
GROUPS = "8e8a4ed5e1f9a2e94c089a37d719af7daa9e9c8bda8689ae9973ebea17ab1347"
ANSWERS = {
    "one": "180266f8b941e7cb644c6e8cb2111f6af4a2ce0215f35b46e9c7e190b762aa58",
    "two": "efd45525f380ad22245a82b1348fc9177bc6f0d5335294ccc90b8c8792377451",
    "three": "cf3dc4caab2da41a2f9675cea7e61cd2ee0d868bfdbd6d229f90cf765d158393",
}
DOCUMENTS = "35d026e5edae943bf1104d0a39a6222bef02ef1716616568de2f84856142eae1"
NOTES = "0b74e6096cc4da7c23b583cd7ed4af415f7bc34db5d2b5b026887982e4aee868"
FOLIOS = dict(caoguidance=24, perryNICA=61, mdacStankov=54, jcpcBroadmoor=38,
              taxbarNorthumbria=43, aarhusUN=26, mitchellCA=37, vealeOral=15, northumbriaUT=26)


def docs():
    result = load(HERE / "witnesses.json", DOCUMENTS)
    require(result.keys() == FOLIOS.keys(), "Wrong list of additional documents")
    return result


def word(s):
    return isinstance(s, str) and bool(s.strip())


def divisions(label):
    if label.startswith("Article "):
        return list(map(int, re.findall(r"\((\d+)\)", label)))
    return list(map(int, re.findall(r"\d+", label)))


def inspect(entry, earlier):
    require(set(entry) == {"owner", "from", "to", "status", "explanation", "sources"} and
            all(word(entry[v]) for v in ("owner", "from", "to", "explanation")), "Missing context")
    require(entry["status"] in ("found", "near", "miss", "open", "split", "local"), "Unknown answer")
    require(divisions(entry["from"]), "Missing earlier location")
    expected = earlier["targets"]
    reported = divisions(entry["to"])
    if entry["status"] == "split":
        require(len(reported) > len(expected), "Missing second reference")
        reported = reported[-len(expected):]
    require(reported == expected, "Different destination")
    refs = entry["sources"]
    require(isinstance(refs, list) and refs, "Unexplained source")
    sites = set()
    for url, title, evidence in refs:
        page = urlsplit(url)
        require(page.scheme == "https" and page.hostname == page.netloc and url not in sites and
                word(title) and word(evidence), "Invalid or repeated source")
        sites.add(url)


def join(items, allocations, submissions):
    required = {k: r for k, r in items.items() if r["reading"][0] == "other"}
    require(allocations.keys() == submissions.keys() == ANSWERS.keys(), "Wrong assignments")
    results, assigned = {}, {}
    for group, keys in allocations.items():
        answers = submissions[group]
        require(keys == list(answers), "Unmatched submission for " + group)
        for key, entry in answers.items():
            owner = key.rsplit(".", 2)[0]
            require(assigned.setdefault(owner, group) == group, "Split a judgment between assignments")
            require(key in required and key not in results, "Unknown or repeated key")
            inspect(entry, required[key])
            results[key] = entry
    require(results.keys() == required.keys(), "Incomplete follow-up")
    return {key: results[key] for key in required}


def report():
    require(sha256((FOLDER / "plan.md").read_bytes()).hexdigest() == PLAN and
            (FOLDER / "plan.sha256").read_text() == f"{PLAN}  plan.md\n{GROUPS}  groups.json\n",
            "Changed follow-up plan")
    allocations = load(FOLDER / "groups.json", GROUPS)
    submissions = {k: load(FOLDER / (k + ".json"), digest) for k, digest in ANSWERS.items()}
    rows = join(load(HERE / "results.json", READINGS)["rows"], allocations, submissions)
    counts = {name: dict(Counter(v["status"] for k, v in rows.items() if order(k)[3] == rev))
              for rev, name in ((False, "primary"), (True, "supplementary"))}
    sources = {urldefrag(s[0]).url for v in rows.values() for s in v["sources"]}
    further = load(HERE / "notes.json", NOTES)
    keys = [k for block in further for k in block["keys"]]
    require(len(keys) == len(set(keys)) and set(keys) <= load(HERE / "results.json", READINGS)["rows"].keys(),
            "Extra, duplicated or unknown keys in later checks")
    used = sources | {urldefrag(u).url for block in further for u, _ in block["sources"]}
    require(all(v["url"] in used for v in docs().values()), "Missing source note")
    return dict(counts=counts, sources=len(sources), rows=rows)


def documents(folder):
    import pypdf
    import pypdfium2
    for k, info in docs().items():
        path = folder / (k + ".pdf")
        require(sha256(path.read_bytes()).hexdigest() == info["sha256"], "Changed file " + k)
        with pypdfium2.PdfDocument(path) as doc:
            require(len(doc) == len(pypdf.PdfReader(path).pages) == FOLIOS[k], "Wrong length " + k)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    p.add_argument("--documents", type=Path)
    args = p.parse_args()
    data = report()
    if args.documents:
        documents(args.documents)
        print("Checked", len(FOLIOS), "document identities and page counts")
    raw = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
    path = FOLDER / "results.json"
    if args.write:
        path.write_bytes(raw)
    require(path.read_bytes() == raw, "Recheck the follow-up register")
    print(data["counts"], data["sources"], "distinct sources")
