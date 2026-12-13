"""Read the period and claim conditions separately from the AP3 arithmetic."""
from __future__ import annotations

import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent / "inputs")]
import fields
from guidance import load
from observed import act, check, digest, legal, serial, unique

OUT = HERE / "results.json"
DAY = "2026-12-01"
CTA = "section-1179"
FA = "schedule-2-paragraph-"
CLAIM = "schedule-18-paragraph-83"


def conditions(ordinary, switch, claims):
    """Each entry checks the words a reading must deal with, not that reading."""
    texts = {
        CTA: (ordinary, "CTA 2009"),
        FA: (switch, "FA 2024"),
        CLAIM: (claims, "FA 1998"),
    }
    anchors = [
        (CTA, "B-1", "may elect in its company tax return"),
        (CTA, "C-1", "entitled to an expenditure credit for— the opt-in period"),
        (CTA, "C-5", "is entitled may be claimed"),
        (CTA, "BB-3-a", "as a debit, the difference between"),
        (CTA, "CA-1", "for all accounting periods up to and including the present one"),
        (CTA, "CA-1", "was the company’s qualifying expenditure to date"),
        (CTA, "CA-1", "last entitled to, and claimed, an expenditure credit"),
        (CTA, "CA-2-a", "under section 1179BB in calculating the profits of the separate production trade for that period"),
        (CTA, "CB-2", "entitled to, and claims, an expenditure credit"),
        (CTA, "CI-7", "one of their main purposes"),
        (CTA, "CI-8", "the policy objectives of those provisions"),
        (FA, "20-5", "corresponding amounts brought into account under section 1189, 1216BA or 1217BA"),
        (FA, "21-1-a", "a company is entitled to audiovisual expenditure credit or video game expenditure credit"),
        (FA, "21-1-b", "the company was entitled to, and claimed"),
        (FA, "21-2", "the earliest accounting period within sub-paragraph (1)(a) is “AP2”"),
        (FA, "21-3", "step 1 in section 1179CA(1) of CTA 2009 as it applies in relation to AP2"),
        (FA, "21-4", "step 4 in section 1179CA(1) of CTA 2009 as it applies in relation to AP2"),
        (FA, "24A-2", "in the opt-in period or any later accounting period"),
        (CLAIM, "S-za", "video game expenditure credit"),
        (CLAIM, "S-c", "video games tax relief"),
        (CLAIM, "T-1", "being included in the claimant company's tax return"),
        (CLAIM, "U", "amount quantified at the time the claim is made"),
        (CLAIM, "WA-a", "information to be provided"),
    ]
    # Preserve complete unit fingerprints as well as checking short anchors.
    ledger = {}
    for prefix, suffix, phrase in anchors:
        doc, title = texts[prefix]
        ref = prefix + suffix
        body = legal(unique(doc, ref))
        check(" ".join(body).count(phrase) == 1, f"Inspect {title} {ref}")
        ledger.setdefault(title, {})[ref] = digest(serial(body))
    return ledger


def reporting(lines, description):
    prior = lines[3]
    check("for any previous accounting periods" in prior and
          "claimed an expenditure credit, or made an additional deduction" in prior,
          "Table 1(i)(iv) previous periods and alternative evidence")
    lo = description.index("Qualifying expenditure for previous periods")
    hi = description.index("Qualifying expenditure for the period")
    selected = description[lo:hi]
    for phrase in ("most recent accounting period", "combined value of additional deductions",
                   "step 3 of the expenditure credit calculation", "QE8"):
        check(phrase in " ".join(selected), "Check CREC081400 " + phrase)
    return {"Table 1(i)(iv)": digest(serial(prior)), "CREC081400 QE8": digest(serial(selected))}


def basis(*periods):
    """Use the revised Step 2 for a single qualifying switch. Values are exact."""
    world = local = 0
    for amount, eligible in periods:
        check(type(amount) is int and type(eligible) is int and 0 <= eligible <= amount,
              "Enter worldwide and eligible costs in the same non-negative integer units")
        world += amount
        local += eligible
    return world, local, min(local, Fraction(4 * world, 5))


def branches(old, elected, later):
    _, _, old_e = basis(old)
    first = basis(old, elected)
    return {
        "old_E": old_e,
        "AP2": dict(world=first[0], eligible=first[1], capped=first[2], base=first[2] - old_e),
        "AP3": {
            label: dict(world=world, eligible=eligible, capped=capped,
                        claimed_AP2=capped - first[2], unclaimed_AP2=capped,
                        unclaimed_AP2_if_E_deducted=capped - old_e)
            for label, (world, eligible, capped) in (
                ("with_AP1", basis(old, elected, later)),
                ("without_AP1", basis(elected, later)))
        }
    }


def in_pounds(amounts):
    if isinstance(amounts, dict):
        return {k: in_pounds(v) for k, v in amounts.items()}
    check(amounts.denominator == 1, "Illustration must use exact whole pounds")
    return int(amounts)


def replay():
    cta = act("evidence", "later.xml", f"ukpga/2009/4/part/14A/{DAY}/data.xml")
    transition = act("procedure/transitions", "current.xml", f"ukpga/2024/3/schedule/2/part/5/{DAY}/data.xml")
    claims = act("timing/evidence", "claims-later.xml", f"ukpga/1998/36/schedule/18/part/9D/{DAY}/data.xml")
    table = act("procedure/evidence", "december.xml", f"uksi/2024/320/{DAY}/data.xml")
    ledger = conditions(cta, transition, claims)
    ledger["Reporting"] = reporting(fields.fields(table)[0], fields.description())
    guide = load()
    check("Step 1 and Step 4" in guide["crec092200"] and
          "across two accounting periods" in guide["crec061100"], "Check the extent of HMRC’s examples")
    source = json.loads((HERE.parent / "results.json").read_bytes())
    f = source["published"]
    old = (f["old_world"], f["old_europe"])
    elected = (f["new_world"], f["new_uk"])
    later = (1_000_000, 950_000)
    amounts = in_pounds(branches(old, elected, later))
    check((amounts["AP2"]["world"], amounts["AP2"]["eligible"], amounts["AP2"]["base"],
           amounts["old_E"]) == (f["first"], f["second"], source["derived"]["combined"],
                                 source["derived"]["previous"]), "Earlier illustration")
    return dict(as_at=DAY, legislation_and_reporting=ledger, units="GBP",
                costs=dict(AP1_global_European=old, AP2_global_UK=elected, AP3_global_UK=later),
                calculations=amounts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    data = serial(replay())
    if parser.parse_args().write:
        OUT.write_bytes(data)
    check(OUT.read_bytes() == data, "Inspect AP3 evidence and calculations")
    print("AP3 with and without a preceding claim", digest(data))
