"""Check the unused print packets against each other and the frozen statutory extracts."""

from argparse import ArgumentParser
from hashlib import sha256
from itertools import pairwise, permutations
from pathlib import Path
from xml.etree import ElementTree
import gzip
import json
import re
import subprocess
import sys
import unittest

import proof
import study
import test_study

HERE = Path(__file__).resolve().parent
FILES = [f"{form}{number}" for form in "AB" for number in range(1, 7)]
CODES = ["CFI", "ECFI", "F", "CFIR", "C", "CFI"]


def require(value, message):
    if not value:
        raise ValueError(message)


def amounts(text):
    return [int(v.replace(",", "")) for v in re.findall(r"£([0-9,]*[0-9])", text)]


def check_orders(protocol):
    rows = re.findall(r"^\| (\d) \| ([1-6 ]+) \|$", protocol, re.M)
    require([i for i, _ in rows] == list("123456"), "missing or reordered schedule row")
    orders = [s.split() for _, s in rows]
    require(tuple("".join(row) for row in orders) == study.ORDERS, "draw differs from protocol")
    for line in orders + list(zip(*orders, strict=True)):
        require(sorted(line) == list("123456"), "unbalanced case positions")
    neighbours = sorted(pair for row in orders for pair in pairwise(row))
    require(neighbours == list(permutations("123456", 2)), "unbalanced neighbours")


def check_law(sheet):
    evidence = HERE.parent / "formal/evidence"
    manifest = json.loads((evidence / "manifest.json").read_text(encoding="utf-8"))
    # Check both the original provisions and their separate amending instruments.
    anchors = {
        "gate": {
            "section-59A-1": "as regards the immediately preceding year",
            "section-59A-1-a": "assessed to income tax under section 9",
            "section-59A-1-b": "exceeds the amount of any income tax which has been deducted at source",
            "section-59A-1-c": "the amount of the excess (the relevant amount) is not less than",
            "section-59A-1-d": "is not less than such proportion",
            "section-59A-2": "50 per cent. of the relevant amount",
            "section-59A-2-a": "on or before the 31st January in that year",
            "section-59A-2-b": "on or before the next following 31st July",
            "section-59A-3": "deemed never to have been",
            "section-59A-4": "deemed always to have been, equal to 50 per cent. of the stated amount",
            "section-59A-4-a": "a stated amount which is less than the relevant amount",
            "section-59A-4-b": "grounds for that belief",
            "section-59A-4A": "his assessment to income tax under that section is amended after that date",
            "section-59A-4B": "assessed to income tax under section 29",
            "section-59A-8": "in respect of previous years",
            "section-59A-9": "this section shall not apply",
            "section-59A-10": "necessary adjustments",
        },
        "original": {
            "regulation-1": "the year 1997–98 and subsequent years of assessment",
            "regulation-2": "subsection (1) of section 59A of the Taxes Management Act 1970",
            "regulation-3": "paragraph (c) of subsection (1) is the amount of £500",
            "regulation-4": "one to four"},
        "money_change": {
            "regulation-1": "year 2009-10 and subsequent years of assessment",
            "regulation-2": "for “£500” substitute “£1,000”"},
        "fraction_change": {
            "regulation-1": "come into force on 7th November 1997",
            "regulation-2": "for the word “four” there shall be substituted the word “five”"},
    }
    for key, excerpts in anchors.items():
        record = manifest[key]
        url = record["url"].removesuffix("/data.xml")
        require(f"]({url})" in sheet, f"sheet no longer cites {url}")
        if key == "gate":
            require(url.endswith("/section/59A/2025-01-01"), "wrong legal baseline")
        raw = gzip.decompress((evidence / record["file"]).read_bytes())
        require(sha256(raw).hexdigest() == record["sha256"], f"changed evidence for {key}")
        doc = ElementTree.fromstring(raw)
        identifier = doc.findtext(".//{*}identifier")
        require(identifier == url.replace("https:", "http:"), f"wrong source identity {key}")
        if key == "gate":
            require(doc.get("RestrictExtent") == "E+W+S+N.I." and
                    doc.get("RestrictStartDate") <= "2025-01-01" < doc.get("RestrictEndDate"),
                    "unexpected extent or source interval")
            section = doc.find(".//*[@id='section-59A-4']")
            text = " ".join(" ".join(section.itertext()).split())
            require("before the 31st January next following the year of assessment" in text, "claim deadline")
        for anchor, phrase in excerpts.items():
            nodes = doc.findall(f".//*[@id='{anchor}']")
            require(len(nodes) == 1 and phrase in " ".join(" ".join(nodes[0].itertext()).split()),
                    f"missing or changed passage {key} {anchor}")


def check_materials(sheet, card):
    require(re.findall(r"^\*\*([ECFIR]) ·", sheet, re.M) == list("ECFIR"), "source letters")
    for text, passages in [
        (sheet, ("at least £1,000", "at least one fifth", "half the relevant amount",
                 "half the stated sum", "31 January 2025", "31 July 2025")),
        (card, ("Start with 2023–24", "at least £1,000", "at least the assessment divided by five",
                "Equality counts", "halve the excess", "halve the **2024–25 amount in the claim**",
                "Do not test that amount", "If the answer changes")),
    ]:
        require(all(p in text for p in passages), "check the printed instructions")


def check_case(row, question, answers):
    code = row["id"]
    n = int(code[1])
    assessed, deductions, claim = (row[k] for k in ("assessed", "deductions", "claim"))
    require(amounts(question) == [assessed, *deductions] + ([] if claim is None else [claim]),
            f"{code} question figures")
    require(("No claim." in question) == (claim is None) and
            ("valid, timely reduction claim" in question) == (claim is not None),
            f"{code} claim status")
    require((len(deductions) == 2) == ("Two records" in question), f"{code} ambiguity")
    require(assessed > 0 and assessed % 5 == 0, f"{code} inexact fifth")
    fifth = assessed // 5
    excess = [assessed - d for d in deductions]
    payments = []
    for balance in excess:
        # Use multiplication, independently of the card's comparison by division.
        eligible = balance >= 1000 and 5 * balance >= assessed
        if claim is not None:
            require(eligible and 0 < claim < balance, f"{code} inapplicable claim")
        basis = (claim or balance) if eligible else 0
        require(basis % 2 == 0, f"{code} inexact instalment")
        payments.append(basis // 2)
    decision = "hold" if len(set(payments)) > 1 else "pay" if payments[0] else "none"
    expected = (excess, fifth, payments, decision, CODES[n - 1])
    require(tuple(row[k] for k in ("excess", "fifth", "each", "decision", "sources")) == expected,
            f"{code} arithmetic or authority")
    # Preserve the intended distinction even if someone changes both key and question.
    targets = {
        1: excess == [1000] and fifth < 1000,
        2: sorted(excess) == [fifth - 10, fifth + 10] and min(excess) > 1000,
        3: sorted(excess) == [fifth - 4, fifth - 2] and min(excess) > 1000,
        4: excess == [1000] and fifth == 1000 and claim == 900,
        5: excess == [900] and fifth < 900,
        6: excess == [fifth] and fifth > 1000,
    }
    require(targets[n] and (n == 4) == (claim is not None), f"{code} lost control")
    require(question.count("Confidence, if you wish") == 1 and
            question.strip().splitlines()[-1].startswith("Confidence, if you wish") and
            "Decision and confidence" not in question, f"{code} confidence masking")
    lines = [line for line in answers.splitlines() if line.startswith("- **") and code in line]
    require(len(lines) == 1, f"{code} printed key")
    label = {"hold": "Hold", "none": "None", "pay": f"£{payments[0]:,} each"}[decision]
    require(f" — {label}.**" in lines[0], f"{code} printed decision")
    values = [payments[0]] if decision == "pay" else []
    if n == 2:
        values.append(fifth)
        for d, e, p in zip(deductions, excess, payments, strict=True):
            values.extend([d, e] + ([p] if p else []))
    elif n == 3:
        values.extend([fifth, *excess])
    else:
        values.extend([*excess, fifth] + ([] if claim is None else [claim]))
    require(amounts(lines[0]) == values, f"{code} printed working")


def check_packets():
    def read(name):
        return (HERE / name).read_text(encoding="utf-8")

    check_orders(read("README.md"))
    check_law(read("sources.md"))
    check_materials(read("sources.md"), read("card.md"))
    data = json.loads(read("keys.json"))
    cases = data.pop("cases")
    require(data == {"version": 1, "law_at": "2025-01-01", "assessment_year": "2023–24",
                     "payment_year": "2024–25", "unit": "GBP"}, "wrong problem or version")
    require([case["id"] for case in cases] == FILES, "unexpected key inventory")
    answers = read("assessor.md")
    codes = re.findall(r"^### [1-6] · .* · ([ECFIR ]+)$", answers, re.M)
    require([s.replace(" ", "") for s in codes] == CODES, "printed source codes")
    introductions = []
    for form in "AB":
        intro, *blocks = read(f"form-{form.lower()}.md").split("\n## ")
        introductions.append(intro.split("\n", 1)[1])
        require(all(x in intro for x in ("1 January 2025", "2023–24", "2024–25")), "form date")
        for row, block in zip([r for r in cases if r["id"][0] == form], blocks, strict=True):
            heading, question = block.split("\n", 1)
            require(heading == row["id"], f"wrong case number {heading}")
            check_case(row, question, answers)
        original = read(f"initial/form-{form.lower()}.md.txt")
        questions = re.compile(r"^Assessed .*", re.M)
        require(questions.findall(original) == questions.findall(read(f"form-{form.lower()}.md")),
                "The reviewed facts changed")
    require(introductions[0] == introductions[1], "different reader instructions")
    check_history()
    check_challenges(read("practice.md"), cases)


def check_history():
    audit = (HERE / "audit/README.md").read_text(encoding="utf-8")
    recorded = re.findall(r"^\| ([\w.-]+) \| `([a-f0-9]{64})` \|$", audit, re.M)
    require(len(recorded) == 8, "Review packet inventory")
    for name, expected in recorded:
        path = {"independent.tsv": HERE / "audit/independent.tsv", "keys.json": HERE / "keys.json"}.get(
            name, HERE / "initial" / (name + ".txt"))
        require(sha256(path.read_bytes()).hexdigest() == expected, f"Changed audit item {name}")


def check_challenges(text, cases):
    practice = [line.split("|")[1:-1] for line in text.splitlines() if re.match(r"^\| [AB][1-6] “", line)]
    require(len(practice) == 16, "Calibration inventory")
    for prompt, *marks in practice:
        study.validate_mark(prompt.strip()[:2], tuple(m.strip() for m in marks), False)

    def sign(x):
        return (x > 0) - (x < 0)

    def cell(a, d):
        e = a - d
        return sign(e - 1000), sign(5 * e - a)

    def pay(a, d, claim=None):
        if min(cell(a, d)) < 0:
            return 0
        e = a - d
        require(claim is None or 0 < claim < e, "Invalid challenge claim")
        return (claim or e) // 2

    plain = {cell(row["assessed"], d) for row in cases if row["claim"] is None for d in row["deductions"]}
    checks = [[s.strip() for s in line.split("|")[1:-1]] for line in text.splitlines()
              if re.match(r"^\| W[1-6] \|", line)]
    require([r[0] for r in checks] == [f"W{i}" for i in range(1, 7)], "Withheld inventory")
    for name, a, d, e, fifth, cash, fraction, answer in checks[:4]:
        a, d, e, fifth = (int(value.replace(",", "")) for value in (a, d, e, fifth))
        pair = cell(a, d)
        require(e == a - d and 5 * fifth == a and pair not in plain, f"Repeated or wrong challenge {name}")
        plain.add(pair)
        require([cash, fraction] == [["Below", "Equal", "Above"][s + 1] for s in pair],
                f"Comparison on {name}")
        require(answer == str(pay(a, d) or "None"), f"Payment on {name}")
    require(len(plain) == 9, "Incomplete grid")
    require("**£6,000 assessed**" in text and "**£4,600 or £4,700**" in text, "Conflict facts")
    for (name, wording, first, second, action), claim in zip(checks[4:], (None, 1100), strict=True):
        require(amounts(wording) == ([] if claim is None else [claim]), f"{name} claim")
        results = [pay(6000, d, claim) for d in (4600, 4700)]
        require(amounts(first + " " + second) == results and
                (action.startswith("Hold") if len(set(results)) > 1 else amounts(action) == results[:1]),
                f"{name} conditional instructions")


def register(count):
    paths = ["README.md", "assessor.md", "operations.md", "practice.md", "records.md", "sources.md",
             "card.md", "form-a.md", "form-b.md", "keys.json", "study.py", "verify.py", "proof.py",
             "test_study.py", "audit/check.py", "audit/README.md", "audit/independent.tsv",
             "initial/verify.py.txt", "../formal/verify.py", *(name + ".lean" for name in proof.MODULES)]
    shared = proof.tools()
    manifest = json.loads((HERE.parent / "formal/evidence/manifest.json").read_text(encoding="utf-8"))
    return dict(protocol_version=2, case_version=1, status="Unadministered. No participant data.",
                files=12, conditional_amounts=16, orders=6, calibration_examples=16, withheld_checks=6,
                synthetic_tests=count, six_mark_words=4 ** 6, nonempty_count_pairs=454 ** 2,
                lean=dict(version=shared.LEAN_VERSION, commit=shared.LEAN_COMMIT,
                          statements=list(proof.CLAIMS), checkers=list(shared.CHECKERS), negative_controls=2),
                source_sha256={k: manifest[k]["sha256"] for k in ("gate", "original", "fraction_change", "money_change")},
                sha256={name: sha256((HERE / name).read_bytes()).hexdigest() for name in sorted(paths)})


def verify(lean=None, record=False):
    require(lean or not record, "A proof run is required to replace the assurance record")
    check_packets()
    print("Verified 12 fictional files, 16 branches, six balanced orders, four source captures, "
          "16 calibration rows and six withheld checks.", flush=True)
    subprocess.run([sys.executable, "-B", "-S", str(HERE / "audit/check.py")], check=True)
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_study)
    results = unittest.TextTestRunner().run(suite)
    require(results.wasSuccessful() and not results.skipped, "Synthetic checks failed or skipped")
    proof.inventory()
    if lean:
        proof.replay(lean)
    else:
        print("No Lean run requested. Checking the stored proof receipt only.")
    receipt = register(results.testsRun)
    path = HERE / "assurance.json"
    if record:
        path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    require(json.loads(path.read_text(encoding="utf-8")) == receipt, "Changed material or proof receipt")
    print("Assurance record matches. No participant data read.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Path to the pinned Lean 4.36.0 executable")
    parser.add_argument("--record", action="store_true", help="Replace the material receipt after a full proof run")
    args = parser.parse_args()
    verify(args.lean, args.record)
