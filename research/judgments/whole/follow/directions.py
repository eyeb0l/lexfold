"""Reconstruct the units, check the returned sheets and select the second reading."""
from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from references import phrases, verify as prior
    from locations.verify import canonical, load, require
finally:
    sys.path.pop(0)

PROTOCOL = "49f70e9f8ccf69fa70e35de729dd1e60367ff8ac82cde5d5beb9d7b94783742a"
PARTS = "113671958dec1ae9776c82fa5b4b57e1bff4c39992a1c68dd9deffc10304e775"
FINDER = "d7816726be883ea5ede066210ab1ed3a5752d3865ea5e5e12f56e9967f6766ed"
CLASSES = ("found", "near", "miss", "other", "open")
PREVIOUS = {"supported": "found", "wrong": "miss", "external": "other"}
LIMITS = {24: (11, 20, 26, 43), 25: (17, 29, 39, 49), 26: (8, 15, 24, 38)}


def batch(key):
    year, number = map(int, key.split(".")[:2])
    return str(year) + next(c for c, last in zip("abcd", LIMITS[year]) if number <= last)


def order(key):
    yy, case, source, ordinal = key.split(".")
    return (int(yy), int(case), int(source), ordinal.startswith("r"),
            int(ordinal.removeprefix("r")))


def address(code, labels, reverse):
    """Keep the distinction between lists, ranges and divisions of a single paragraph."""
    require(len(labels) == code.count("(x)") and all(
        isinstance(i, str) and re.fullmatch("[a-zA-Z0-9]{1,5}", i) for i in labels
    ), "Missing or extra subdivision")
    tokens = iter(labels)
    phrase = "".join(phrases.WORDS.get(c, c) for c in code)
    text = re.sub(r"\(x\)", lambda _: "(" + next(tokens) + ")", phrase)
    m = (phrases.REVERSE if reverse else phrases.PATTERN).fullmatch(text)
    require(m and phrases.encode(m) == code, "Bad subdivision")
    return m["items"]


def inventory():
    require(sha256((HERE / "protocol.md").read_bytes()).hexdigest() == PROTOCOL
            and (HERE / "protocol.sha256").read_text() == f"{PROTOCOL}  protocol.md\n",
            "Study plan changed")
    labels = load(HERE / "parts.json", PARTS)
    starts = load(HERE.parent / "finder/results.json", FINDER)["records"]
    first = load(prior.HERE / "readings.json", prior.STUDY["readings"])
    frame, records = prior.frame()
    evidence = prior.editions.unpack((prior.HERE / "phrases.json.xz").read_bytes())
    _, entries = prior.verify(frame, records, evidence)
    cases, table = {}, {}
    for group, geometry in zip(entries, starts, strict=True):
        sources = group["sources"]
        cite = sources["citation"]
        case = f"{cite[3:5]}.{cite.split()[-1]}"
        require(cite == geometry["citation"] and sources["pdf"] == geometry["pdf"]
                and sources["paragraphs"] == len(geometry["paragraphs"]), "Wrong page index")
        cases[case] = {**sources, "locations": geometry["paragraphs"]}
        for grammar in ("primary", "reverse"):
            reverse = grammar == "reverse"
            for m in group[grammar]:
                # A source can have a first hit of each kind. The ordinal belongs to one grammar.
                key = f"{case}.{m['source']}.{'r' if reverse else ''}{m['ordinal']}"
                require(key not in table, "Repeated reference")
                parts = labels.pop(key, [])
                row = dict(address=address(m["code"], parts, reverse), direction=m["direction"],
                           targets=m["html"], pages=m["pages"], block=m["block"], code=m["code"])
                if m["html"] != m["pdfium"]:
                    require(not parts, "Recheck the division in the other edition")
                    row.update(pdf=m["pdfium"], pdf_address=address(m["pdf_code"], [], reverse))
                if key in first:
                    row["previous"] = PREVIOUS[first.pop(key)["result"]]
                table[key] = row
    require(not labels and not first and len(table) == 1378 and len(cases) == 130,
            "Incomplete coverage")
    return cases, {k: table[k] for k in sorted(table, key=order)}


def answer(response, last):
    require(type(response) is list and len(response) == 3, "An answer needs three fields")
    label, better, reason = response
    require(label in CLASSES and type(better) is list and
            all(type(n) is int and 1 <= n <= last for n in better) and
            len(set(better)) == len(better) and (label in ("near", "miss") or not better),
            "Invalid reading or alternative")
    require(type(reason) is str and len(reason.strip()) >= 16 and reason == reason.strip()
            and "\n" not in reason, "Missing or malformed reason")
    return response


def return_sheets(root, cases, jobs, seal):
    paths = {batch + ".json" for batch in jobs}
    require(paths == {p.name for p in root.glob("*.json")}, "Missing or extra file")
    answers, digests = {}, {}
    for stem, keys in jobs.items():
        path = root / (stem + ".json")
        sheet = load(path)
        require(set(sheet) == set(keys), "Different case, source or ordinal in " + stem)
        for k in keys:
            require(k not in answers, "Repeated answer")
            case = cases[k.rsplit(".", 2)[0]]
            answers[k] = answer(sheet[k], case["paragraphs"])
        digests[stem] = sha256(path.read_bytes()).hexdigest()
    require(sha256(canonical(digests)).hexdigest() == seal, f"Changed {root.name} records")
    return answers, digests


def divide(keys, by):
    jobs = defaultdict(list)
    for key in keys:
        jobs[by(key)].append(key)
    return dict(jobs)


def select(rows, answers):
    """All flags, disagreements with the earlier study, then every tenth remainder by class."""
    require(set(rows) == set(answers), "Incomplete first reading")
    counts = Counter()
    picks = {}
    for k in sorted(rows, key=order):
        label = answers[k][0]
        if label in ("miss", "near", "open"):
            picks[k] = "flag"
        elif label != rows[k].get("previous", label):
            picks[k] = "disagreement"
        else:
            counts[label] += 1
            if counts[label] % 10 == 0:
                picks[k] = "tenth"
    return picks


def mix(picks):
    """Disperse adjacent readings within and between worksheets, after selection."""
    keys = sorted(picks, key=lambda k: sha256(k.encode()).digest())
    return {"check" + letter: keys[j::3] for j, letter in enumerate("abc")}


def worksheets(folder, rows, jobs):
    """Make fresh worksheets without including the selection or any answers."""
    require(not folder.resolve().is_relative_to(HERE.parents[3]), "Use a private directory")
    original = {}
    for stem, keys in divide(rows, batch).items():
        sheet = load(folder / (stem + ".json"))
        require(set(sheet) == set(keys), "Different worksheet")
        for k in keys:
            item, row = sheet[k], rows[k]
            match = (phrases.REVERSE if order(k)[3] else phrases.PATTERN).fullmatch(item["phrase"])
            require(match and match["items"].lower() == row["address"].lower()
                    and match["direction"].lower() == row["direction"]
                    and canonical(item["numbers"]) == canonical(row["targets"])
                    and item["case"] == k.rsplit(".", 2)[0] and item["source"] == order(k)[2],
                    "Address differs in private copy")
            original[k] = item
    for stem, keys in jobs.items():
        with (folder / (stem + ".json")).open("x") as f:
            json.dump({k: original[k] for k in keys}, f, ensure_ascii=False, indent=2)
