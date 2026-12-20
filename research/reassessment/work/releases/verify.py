"""Reconcile the four earlier readings with two official exports and test reuse."""
import argparse
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import re

from extract import (API, CATALOGUE, CUTOFF, EAST, HERE, HULL, NHS, PROCESSES, ZIP_BASE,
                     extract, number, one, read, require)

TENDER = "007526-2024"
AWARD = "005205-2025"
BOOTCAMP = "057690-2025"
DPS = "024186-2023"
DATE_EDITS = ["010683-2024", "010684-2024", "005232-2025", "005233-2025", "005240-2025",
              "006136-2025", "006150-2025"]
VALUE_EDITS = ["005234-2025", "005237-2025", "005238-2025"]
PROCEDURES = {EAST: [TENDER, AWARD] + DATE_EDITS + VALUE_EDITS,
              HULL: [BOOTCAMP, "080117-2025"], NHS: [DPS, "000595-2026"]}
ORIGINALS = {TENDER: "F02", AWARD: "F03", BOOTCAMP: "F03", DPS: "F02"}
TARGETS = {**dict.fromkeys(DATE_EDITS, TENDER), **dict.fromkeys(VALUE_EDITS, AWARD),
           "080117-2025": BOOTCAMP, "000595-2026": DPS}


def file_receipt(item):
    return (item["http"] == 200 and not item.get("resolved") and item["bytes"] > 0
            and re.fullmatch("[0-9a-f]{64}", item["sha256"])
            and datetime.fromisoformat(item["observed"]).date().isoformat() == "2026-12-15"
            and item["file"] == Path(item["file"]).name and item["url"].startswith("https://"))


def check_manifest(manifest, days):
    require(set(manifest["archives"]) == days and len(days) == 8, "Eight daily archives")
    require(len(manifest["catalogues"]) == 7 and
            set(manifest["catalogues"]) == {r["catalogue"] for r in manifest["archives"].values()}, "Month list")
    for day, item in manifest["archives"].items():
        require(item["url"].startswith(ZIP_BASE + day[:7] + "/") and item["url"].endswith(".zip"),
                "XML archive month")
    require(set(manifest["notices"]) == set(ORIGINALS) | set(TARGETS) and
            set(manifest["packages"]) == set(PROCESSES), "No omitted package")
    for key, row in manifest["catalogues"].items():
        require(row["url"] == CATALOGUE + key, "Catalogue identity")
    for key, row in manifest["packages"].items():
        require(row["url"] == API + "ocds-h6vhtk-" + key + CUTOFF, "Process identity")
    for key, row in manifest["notices"].items():
        require(row["url"] == API + key + CUTOFF, "Release identity")
    files = [manifest[key] for key in ("policy", "manual", "releases")]
    for group in ("archives", "packages", "notices", "catalogues"):
        files.extend(manifest[group].values())
    require(all(map(file_receipt, files)) and len({f["file"] for f in files}) == len(files)
            and len({f["url"] for f in files}) == len(files), "Receipt identity")
    return len(files)


def as_ocds(value):
    # Only two local times occur here, at noon on the specified April 2024 days.
    if "time" in value:
        require(value["date"] in ("2024-04-12", "2024-04-26") and value["time"] == "12:00", "April dates")
        return {"date": value["date"] + "T12:00:00+01:00"}
    return value


def check_alignment(facts):
    records = facts["records"]
    require(set(records) == set(ORIGINALS) | set(TARGETS), "Selected notices")
    require(set(facts["processes"]) == set(PROCEDURES), "Selected procedures")
    for code, keys in PROCEDURES.items():
        desc = facts["processes"][code]
        require(desc["count"] == {EAST: 12, HULL: 88, NHS: 3}[code] and
                desc["selected"] == sorted(keys), "Selection boundary")
        for key in keys:
            xml, api = records[key]["xml"], records[key]["ocds"]
            require(api["ocid"] == "ocds-h6vhtk-" + code and xml["form"] == ORIGINALS.get(key, "F14"),
                    "Identity " + key)
            require(xml["title"] == api["title"] and xml["buyer"] == api["buyer"], "Purchaser/title " + key)
            require(xml["published"][:4] == key[-4:] and re.fullmatch("[0-9a-f]{64}", xml["sha256"]), "XML receipt")
            instant = datetime.fromisoformat(api["released"])
            require(instant.tzinfo is not None and (key == TENDER or xml["published"] == instant.date().isoformat()),
                    "Publication/release date " + key)
            if key in TARGETS:
                target = records[TARGETS[key]]["xml"]
                require(xml["target"] == number(TARGETS[key]) and xml["published"] >= target["published"]
                        and xml["buyer"] == target["buyer"] and xml["title"] == target["title"], "Original notice")
                change = xml["change"]
                where = dict(section=change["section"])
                if change["label"] is not None:
                    where["label"] = change["label"]
                expected = dict(oldValue=as_ocds(change["old"]), newValue=as_ocds(change["new"]), where=where)
                if change["lot"] is not None:
                    expected["relatedLot"] = change["lot"]
                require(api["tags"] == ["tenderUpdate"] and api["change"] == expected and api["note"] == change["note"],
                        "Amendment text " + key)
            elif xml["form"] == "F02":
                require(api["tags"] == ["tender"] and api["tender_end"] == "T".join(xml["closing"]) + ":00+01:00",
                        "Closing time " + key)
            else:
                require(api["tags"] == ["award", "contract"] and
                        [(a["title"], Decimal(a["total_gbp"])) for a in xml["awards"]] ==
                        [(a["title"], Decimal(a["gbp"])) for a in api["contracts"]], "Award values " + key)
    require(len({r["xml"]["sha256"] for r in records.values()}) == len(records), "Repeated XML file")


def old_readings(records, readings):
    require(set(readings) == {"005237-2025", "005238-2025", "080117-2025", "000595-2026"}, "Earlier notice list")
    for key, earlier in readings.items():
        xml, api = records[key]["xml"], records[key]["ocds"]
        change = xml["change"]
        require(earlier["original"] == xml["target"] and
                earlier["published"] == datetime.fromisoformat(api["released"]).strftime("%Y-%m-%d %H:%M"),
                "Earlier notice identity and minute")
        if key == "080117-2025":
            require(change["section"] == "5" and change["label"].startswith(earlier["field"] + ")")
                    and change["lot"] == "42", "Printed section and award")
            for part in ("old", "new"):
                amount = "£" + format(int(earlier[part]), ",")
                require(change[part] == {"text": "Initial estimated total value of the contract/lot: " + amount +
                                         "\nTotal value of the contract/lot: " + amount}, "Both amount lines")
            require(earlier["variation_gbp"] == int(earlier["new"]) - int(earlier["old"]) == 44000 and
                    change["note"] == "Uplift of £44,000 due to contract variation.", "Stated variation")
        else:
            value_type = "date" if key == "000595-2026" else "text"
            require(change["section"] == earlier["field"] and
                    all(change[k] == {value_type: earlier[k]} for k in ("old", "new")), "Earlier values " + key)
    return sorted(readings)


def group_instructions(records, keys):
    """Retain every ID. Never assume that two matching instructions have the same legal effect."""
    groups = defaultdict(list)
    for key in keys:
        row = records[key]["xml"]
        groups[(row["target"], json.dumps(row["change"], sort_keys=True))].append(key)
    result = []
    for (notice, payload), members in groups.items():
        hashes = {records[key]["xml"]["change_xml_sha256"] for key in members}
        block = one(hashes, "Identical CHANGES blocks in each group")
        require(re.fullmatch("[0-9a-f]{64}", block), "CHANGES digest")
        result.append(dict(target=notice, instruction=json.loads(payload), block_sha256=block, ids=members))
    return result


def east_suffolk(rows):
    original, award = rows[TENDER]["xml"], rows[AWARD]["xml"]
    require(original["published"] == "2024-03-08" and original["closing"] == ["2024-04-12", "12:00"]
            and rows[TENDER]["ocds"]["released"] == rows["006150-2025"]["ocds"]["released"]
            == "2025-02-20T12:10:21Z", "Tender release timestamp")
    require(award["published"] == "2025-02-14" and award["procurement_gbp"] == "777245.37" and
            award["awards"] == [dict(contract="2233-PPT-O", lot=None, title=None, estimate_gbp="5000000",
                                     total_gbp="777245.37")], "Award versus estimate")
    groups = group_instructions(rows, DATE_EDITS + VALUE_EDITS)
    require([r["ids"] for r in groups] == [DATE_EDITS, VALUE_EDITS[::2], [VALUE_EDITS[1]]], "Distinct instructions")
    deadline, contract, procurement = (g["instruction"] for g in groups)
    require(deadline == dict(section="IV.2.2", label=None, lot=None, note=None,
                             old=dict(date="2024-04-12", time="12:00"), new=dict(date="2024-04-26", time="12:00"))
            and {rows[k]["xml"]["published"] for k in DATE_EDITS} == {"2024-04-03", "2025-02-14", "2025-02-20"},
            "Seven deadline instructions")
    require(contract["section"] == "V.2.4" and contract["label"] == "Total value of contract."
            and contract["old"] == dict(text=award["awards"][0]["total_gbp"]) and
            procurement["section"] == "II.1.7" and procurement["label"] == "Total Value of Procurement"
            and procurement["old"] == dict(text="777.245.37") and
            contract["new"] == procurement["new"] == dict(text="5000000.00"), "Keep the invalid decimal")
    times = [datetime.fromisoformat(rows[k]["ocds"]["released"]) for k in VALUE_EDITS]
    require([t.strftime("%H:%M:%S%z") for t in times] == ["16:13:02+0000", "16:19:03+0000", "16:19:29+0000"],
            "Release times")
    # A deliberately bad rule gets the right count while both of its groups are wrong.
    by_minute = defaultdict(list)
    for k, stamp in zip(VALUE_EDITS, times):
        by_minute[stamp.isoformat(timespec="minutes")].append(k)
    require(len(by_minute) == len(groups[1:]) and sorted(by_minute.values()) != sorted(r["ids"] for r in groups[1:]),
            "Coincidental group count")
    return dict(instructions=groups, by_minute=dict(by_minute), seconds_apart=int((times[2]-times[1]).total_seconds()),
                original_total_matches={"V.2.4": True, "II.1.7": False}, instruction_count=len(groups),
                correction_count=len(DATE_EDITS + VALUE_EDITS))


def hull(rows):
    source, api = rows[BOOTCAMP]["xml"], rows[BOOTCAMP]["ocds"]
    lot = rows["080117-2025"]["xml"]["change"]["lot"]
    award = one((a for a in source["awards"] if a["lot"] == lot), "Printed award lot")
    obj = one((a for a in source["objects"] if a["title"] == award["title"]), "Work description by title")
    require(all(a["lot"] != lot for a in source["objects"]) and obj["lot"] == award["contract"] == "1"
            and award["title"] == "Lot 42 - Construction Plant Bootcamp"
            and award["total_gbp"] == award["estimate_gbp"] == "88000.00", "Award, contract and work")
    other = one((a for a in source["awards"] if a["lot"] != lot), "Other award")
    require(other["lot"] == "43" and other["contract"] == "5" and other["total_gbp"] == "76500.00"
            and source["procurement_gbp"] == "164500.00" and
            source["objects"] == [obj, dict(lot="4", title="Lot 43 - Logistics/Warehousing")]
            and other["title"] == source["objects"][1]["title"], "Other lot and procurement")
    require(api["lots"] == [dict(id=o["lot"], title=o["title"]) for o in source["objects"]]
            and all(a["lots"] is None for a in api["contracts"]), "No award-to-lot link in this export")
    return dict(correction="080117-2025", award_lot=lot, description_lot=obj["lot"], contract=award["contract"],
                title=award["title"], original_procurement_gbp=source["procurement_gbp"],
                changed_lines=["estimate", "total"], stated_variation_gbp=44000, corrected_procurement_gbp=None)


def nhs(rows):
    source, api = rows[DPS]["xml"], rows[DPS]["ocds"]
    require(source["duration"] == ["48", "MONTH"] and source["dated_end"] is None and
            source["closing"] == ["2027-09-03", "12:00"] and api["period"] == {"durationInDays": 1440},
            "Notice gives a duration and a different deadline")
    edit = rows["000595-2026"]["xml"]
    require(edit["published"] == "2026-01-06" and edit["change"]["old"] == dict(date="2026-03-26")
            and edit["change"]["new"] == dict(date="2028-03-27"), "Stated dates of validity")
    return dict(correction="000595-2026", date_in_original_duration_field=source["dated_end"],
                old_as_reported=edit["change"]["old"]["date"], new_as_reported=edit["change"]["new"]["date"],
                closing_date=source["closing"][0], legal_effect_determined=False)


def analyse(facts, manifest, earlier):
    check_alignment(facts)
    records = facts["records"]
    n = check_manifest(manifest, {r["xml"]["published"] for r in records.values()})
    return dict(observed="2026-12-15", cutoff_parameter=CUTOFF[1:], compared=old_readings(records, earlier),
                direct_receipts=n, selected=len(records), original_count=len(ORIGINALS), corrections=len(TARGETS),
                east_suffolk=east_suffolk(records), hull=hull(records), nhs=nhs(records),
                scope="Selected fields only. The XML and OCDS exports share a publisher. PDF pagination, "
                      "chronology of decisions, sums paid and legal effect have not been established.",
                evidence=facts, receipts=manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--copies", type=Path, help="directory of unmodified direct responses")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    manifest, facts = read(HERE/"receipts.json"), read(HERE/"fields.json")
    if args.copies:
        require(extract(args.copies, manifest) == facts, "Different field projection")
    result = analyse(facts, manifest, read(HERE.parent/"notices.json"))
    path = HERE/"results.json"
    if args.write:
        require(args.copies, "Regenerate only with the original downloads")
        path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    require(read(path) == result, "Stale notice reconciliation")
    print(f"{result['selected']} XML/JSON pairs, {result['corrections']} corrections, "
          f"{len(result['compared'])} earlier readings, 10 East Suffolk corrections in 3 groups"
          + (f", {result['direct_receipts']} downloads rechecked" if args.copies else " (selected fields only)"))


if __name__ == "__main__":
    main()
