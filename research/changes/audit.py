"""Replay the controls in the dated comparison and the close readings, offline."""

import argparse
import gzip
import json
import re
from collections import Counter
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

from collect import CONTROLS, DATES, HERE, HOST, LEG, sample
from compare import (
    DC, DCT, EVIDENCE, UKM, Incomparable, analyse, ancestry, inspect,
    normalise, read_evidence, same_url, stream,
)

EXTRA = HERE / "controls"
EARLIER = HERE.parent / "housing" / "evidence"


def check(condition, message):
    """These checks must also run under python -O."""
    if not condition:
        raise ValueError(message)


def one(items, label):
    items = list(items)
    check(len(items) == 1, f"Expected one {label}, found {len(items)}")
    return items[0]


def find(root, anchor):
    return one((n for n in root.iter() if n.get("id") == anchor), anchor)


def passage(node):
    return "\n".join(normalise("".join(n.itertext())) for n in node.iter(LEG + "Text"))


def load_documents(directory, keys):
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    check(set(manifest) == set(keys), f"Unexpected capture set at {directory.name}")
    check({r.get("file") for r in manifest.values() if not r.get("failure")} ==
          {f.name for f in directory.glob("*.xml.gz")}, f"Unpaired file in {directory.name}")
    docs = {}
    for key, receipt in sorted(manifest.items()):
        if receipt.get("failure"):
            continue
        root = read_evidence(directory, key, receipt)
        check(root.tag == LEG + "Legislation", key)
        meta = root.find(UKM + "Metadata")
        check(meta is not None and same_url(meta.findtext(DC + "identifier", ""), key), key)
        check(meta.findtext(DC + "language", "en") == ("cy" if key.endswith("/welsh") else "en"),
              f"Check the language of {key}")
        docs[key] = root
    return docs


def prior_capture(docs):
    """Hold the requested day and URL fixed. Change the retrieval date only."""
    data = json.loads((EARLIER / "manifest.json").read_text(encoding="utf-8"))
    manifest = json.loads((EVIDENCE / "manifest.json").read_text(encoding="utf-8"))
    entries = []
    for receipt in data["sources"]:
        if not receipt["url"].endswith("/" + DATES[0]):
            continue
        raw = gzip.decompress((EARLIER / receipt["snapshot"]).read_bytes())
        check(sha256(raw).hexdigest() == receipt["sha256_xml"], receipt["url"])
        locator = receipt["url"].removeprefix(HOST)
        key, date = locator.rsplit("/", 1)
        check(locator in manifest, locator)
        record = {"locator": locator, "bytes_match": None, "body": "unresolved"}
        if locator in docs:
            record["bytes_match"] = manifest[locator]["sha256"] == receipt["sha256_xml"]
            try:
                then = inspect(ET.fromstring(raw), key, date)
                now = inspect(docs[locator], key, date)
                if then["extents"] == now["extents"]:
                    record["body"] = "same" if stream(then["main"]) == stream(now["main"]) else "changed"
            except Incomparable as exc:
                record["reason"] = str(exc)
        entries.append(record)
    check(len({e["locator"] for e in entries}) == len(entries), "Duplicate earlier capture")
    return {
        "earlier_retrieval": data["retrieved_utc"],
        "total": len(entries),
        "bytes_match": sum(r["bytes_match"] is True for r in entries),
        "bytes_differ": sum(r["bytes_match"] is False for r in entries),
        "body": dict(Counter(r["body"] for r in entries)),
        "pairs": sorted(entries, key=lambda row: row["locator"]),
    }


def version_flags(docs, rows):
    """Show what a comparison of the unguarded text would have counted."""
    excluded = {}
    for row in rows:
        if row["status"] != "unresolved":
            continue
        key = row["before_url"].removeprefix(HOST).rsplit("/", 1)[0]
        strings, flags = [], []
        for day in DATES:
            root = docs.get(key + "/" + day)
            if root is None:
                break
            parents = {n: p for p in root.iter() for n in p}
            node = one((n for n in root.iter(LEG + "P1") if same_url(n.get("IdURI", ""), "id/" + key)), key)
            strings.append(passage(node))
            for n in ancestry(node, parents):
                if n.get("Match") == "false":
                    flags.append({"date": day, "element": n.tag.removeprefix(LEG),
                                  "status": n.get("Status"), "start": n.get("RestrictStartDate")})
                    break
        excluded[key] = {"flags": flags, "unguarded": ("unavailable" if len(strings) != 2 else
                                                      "same" if strings[0] == strings[1] else "changed")}
    return excluded


def measurement(docs, rows):
    usable = [row for row in rows if row["status"] != "unresolved"]
    cases = {row["id"] for row in usable if row["status"] == "changed"}
    signals = {row["id"] for row in usable if row["new_operative_links"]}
    modes = {}
    for mode in ("main", "all_text", "without_cells", "ignore_extent"):
        changed = {row["id"] for row in usable if row["sensitivity"][mode]}
        modes[mode] = {"changed": len(changed), "missed": sorted(cases - changed),
                       "added": sorted(changed - cases)}
    owners = sample()
    count = sum(len(ids) for group in owners.values() for ids in group.values())
    return {
        "source_uses": count,
        "instruments": len({"/".join(key.split("/")[:3]) for key in owners}),
        "unique_owners": {kind: len({n for v in owners.values() for n in v[kind]})
                          for kind in ("areas", "dossiers", "drafts")},
        "modes": modes,
        "unresolved": version_flags(docs, rows),
        "valid_predates_request": sum(
            root.findtext(".//" + DCT + "valid") < key.rsplit("/", 1)[-1]
            for key, root in docs.items()
        ),
        "annotation_check": {
            "comparable": len(usable),
            "both": len(cases & signals),
            "neither": len(usable) - len(cases | signals),
            "text_only": sorted(cases - signals), "links_only": sorted(signals - cases),
            "distinct_new_operative_links": len({u for r in usable for u in r["new_operative_links"]}),
        },
    }


def evidence_notices(root):
    """These are instrument-level annotations delivered with a particular fragment."""
    meta = root.find(UKM + "Metadata")
    outstanding = [{name: n.get(name) for name in (
        "AffectedProvisions", "AffectingProvisions", "AffectingURI", "Type",
    )} for n in meta.iter(UKM + "UnappliedEffect")]
    return {"correction_slips": [n.attrib for n in meta.iter(UKM + "CorrectionSlip")],
            "unapplied_effects": outstanding}


def target_notices(docs, rows):
    """List later records with a target URI at or below our locator, including range ends."""
    found = []
    for row in rows:
        locator = row["after_url"].removeprefix(HOST)
        if locator not in docs:
            continue
        key = locator.rsplit("/", 1)[0]
        prefix = HOST + "id/" + key + "/"
        for change in docs[locator].iter(UKM + "UnappliedEffect"):
            refs = change.findall(UKM + "AffectedProvisions//" + UKM + "Section")
            # Requiring the slash boundary prevents s 2 from also matching s 20.
            if not any((n.get("URI", "").replace("http://", "https://", 1) + "/").startswith(prefix)
                       for n in refs):
                continue
            found.append({
                "locator": key, "comparison": row["status"], "id": change.get("EffectId"),
                "target": change.get("AffectedProvisions"), "type": change.get("Type"),
                "authority": change.get("AffectingURI"), "provision": change.get("AffectingProvisions"),
                "in_force": [e.attrib for e in change.iter(UKM + "InForce")],
            })
    return found


def appeal(docs):
    """Check the amendment and the words of its neighbours without the comparison algorithm."""
    key = "ukpga/1988/33/section/133/"
    act = docs["ukpga/2026/24/enacted"]
    when = act.find(".//" + UKM + "EnactmentDate").get("Date")
    instruction = passage(find(act, "schedule-paragraph-4"))
    revised = "ukpga/2026/24/schedule/paragraph/4/" + DATES[1]
    check(instruction == passage(find(docs[revised], "schedule-paragraph-4")), revised)
    check("on the day on which it is passed" in passage(find(act, "section-7-1")), "Commencement")
    check("section 133(5)(h)" in instruction, "Amendment target")
    directive = re.search(r'after “([^”]+)” insert “([^”]+)”', instruction)
    check(directive is not None, "Insertion instruction")
    marker, addition = directive.groups()
    # The E+W+NI id lacks the parent subsection. Check the two paths separately.
    branches = []
    for anchor in ("section-133-h", "section-133-5-h"):
        before, after = (passage(find(docs[key + date], anchor)) for date in DATES)
        check(before.count(marker) == 1, anchor)
        replay = before.replace(marker, marker + " " + addition)
        check(replay == after, anchor)
        branches.append({"id": anchor, "before": before, "after": after})

    # In each territorial version collect *all* printed limbs using this formula.
    # The controlled vocabulary below is a hand reading for this section alone.
    named = {
        "section 7 of the Terrorism Act 2000": ("ukpga/2000/11/section/7", "section-7-2-a"),
        "Schedule 3 to the Terrorism Prevention and Investigation Measures Act 2011":
            ("ukpga/2011/23/schedule/3", "schedule-3-paragraph-1"),
        "Schedule 4 to the Counter-Terrorism and Security Act 2015":
            ("ukpga/2015/6/schedule/4", "schedule-4-paragraph-1"),
        "section 33D": ("ukpga/2023/32/section/33D", "section-33D-1"),
        "Schedule 9 to the National Security Act 2023": ("ukpga/2023/32/schedule/9", "schedule-9-paragraph-1"),
    }
    branch_count = 0
    for node in docs[key + DATES[1]].iter(LEG + "P1"):
        if node.get("id") != "section-133":
            continue
        branch_count += 1
        prefix = "on an appeal under "
        targets = []
        for part in node.iter(LEG + "P3"):
            body = passage(part)
            if body.startswith(prefix):
                body = re.sub(r"[;.](?: or| \.\.\.)?$", "", body.removeprefix(prefix))
                targets.extend(body.split(" or "))
        check(Counter(targets) == Counter(named.keys()), f"Unexpected destinations: {targets}")
    check(branch_count == 2, "Section 133 versions")

    readings = []
    for caption, (locator, anchor) in named.items():
        destination = docs[locator + "/" + DATES[1]]
        text = passage(find(destination, anchor))
        item = {"destination": locator, "anchor": anchor,
                "mentions_appeal_against_conviction": "appeal against the conviction" in text}
        if "/schedule/" in locator:
            provision = anchor.removesuffix("-1") + "-4-1"
            check("quash the conviction" in passage(find(destination, provision)), caption)
            item["quashing_direction"] = provision
        readings.append(item)
    related = "ukpga/2023/32/section/"
    design = docs[related + "33D/" + DATES[1]]
    conviction = docs[related + "33F/" + DATES[1]]
    check("appeal to the Proscribed Organisations Appeal Commission" in
          passage(find(design, "section-33D-1")), "Commission appeal")
    for number in (1, 2):
        check("an appeal under section 33D has been allowed" in
              passage(find(conviction, f"section-33F-{number}-a")), "Earlier appeal required")
    check("may appeal against the conviction" in passage(find(conviction, "section-33F-3")),
          "Later appeal")
    check("must allow the appeal and quash the conviction" in passage(find(conviction, "section-33F-5")),
          "Disposal")
    terror = docs["ukpga/2000/11/section/7/" + DATES[1]]
    check("the applicant may appeal to the Commission" in
          passage(find(docs["ukpga/2000/11/section/5/" + DATES[1]], "section-5-2")), "First appeal")
    check("section 5" in passage(find(terror, "section-7-1-a")), "Analogous condition")
    check("on an appeal under section 7" in passage(find(terror, "section-7-8")), "Parallel amendment")
    return {"enacted": when, "insertion": addition, "replayed": branches, "destinations": readings}


def consent(docs):
    """Compare the terms of art within each language, starting inside each insertion."""
    matrix = []
    for language, suffix, terms in (
        ("cy", "/welsh", ("gydsyniad heneb gofrestredig", "gydsyniad adeilad rhestredig",
                          "gydsyniad ardal gadwraeth")),
        ("en", "", ("scheduled monument consent", "listed building consent", "conservation area consent")),
    ):
        amendment = docs["asc/2024/3/schedule/3/paragraph/15/enacted" + suffix]
        rule = docs["asc/2024/3/section/20/enacted" + suffix]
        for para, sec, sub, limb in [(2, 11, 3, "i"), (4, 88, 4, "ii"), (6, 161, 6, "iii")]:
            identifier = f"section-{sec}-{sub}"
            revised = docs[f"asc/2023/3/section/{sec}/{DATES[1]}{suffix}"]
            instruction = find(amendment, f"schedule-3-paragraph-15-{para}")
            inserted = one(instruction.iter(LEG + "BlockAmendment"), identifier)
            source, current = passage(inserted), passage(find(revised, identifier))
            target = passage(find(rule, "section-20-1-c-" + limb))
            reference = f"20(1)(c)({limb})"
            check(reference in source and reference in current, reference)
            if language == "cy":
                revised_rule = docs[f"asc/2024/3/section/20/{DATES[1]}/welsh"]
                check(target == passage(find(revised_rule, "section-20-1-c-" + limb)), reference)
                revised_para = docs[f"asc/2024/3/schedule/3/paragraph/15/{DATES[1]}/welsh"]
                amended = find(revised_para, f"schedule-3-paragraph-15-{para}")
                check(source == passage(one(amended.iter(LEG + "BlockAmendment"), identifier)), reference)
            diagnosis = one((term for term in terms if term in source), identifier)
            check(diagnosis == one((term for term in terms if term in current), identifier), identifier)
            destination = one((term for term in terms if term in target), reference)
            matrix.append({
                "language": language, "inserted": identifier, "limb": reference,
                "from_term": diagnosis, "to_term": destination, "terms_match": diagnosis == destination,
                "insertion_equals_revision": source == current,
                "whole_instruction_contains_destination_term": destination in passage(instruction),
            })
    return matrix


def replacements(docs, key, rule, repetitions):
    """Check a short amending instruction against *every* compared block of its target."""
    before, after = [inspect(docs[key + "/" + day], key, day)["main"] for day in DATES]
    commands = re.findall(r'for “([^”]+)” substitute “([^”]+)”', rule)
    check(commands and len(commands) == len(repetitions), f"Unexpected instruction in {key}")
    output = [b.text for b in before]
    affected = []
    for (start, end), count in zip(commands, repetitions, strict=True):
        check(sum(text.count(start) for text in output) == count, f"Occurrence count in {key}")
        affected.extend([b.anchor + (", " + b.cell if b.cell else "")
                         for b, txt in zip(before, output, strict=True) if start in txt])
        output = [text.replace(start, end) for text in output]
    check(output == [b.text for b in after], f"Replacement does not explain all differences in {key}")
    return affected


def listed_targets(act, subsection):
    """Read the listed paragraph numbers from this particular Act's two parallel lists."""
    named = {}
    for line in find(act, subsection).iter(LEG + "P3"):
        text = passage(line)
        clause, title = text.split(" of the ", 1)
        # The UK FOI Act is named in prose. The other five destinations have CLML citations.
        if title.startswith("Freedom of Information Act 2000 ("):
            instrument = "ukpga/2000/36"
        else:
            ref = one(line.iter(LEG + "Citation"), clause)
            instrument = ref.get("URI").split("/id/")[-1]
        lead, num, tail = re.fullmatch(r"(section|regulation) (\d+)(.+)", clause).groups()
        key = f"{instrument}/{lead}/{num}"
        check(key not in named, f"Unexpected repeated destination {key}")
        targets = []
        for item in tail.split(" and "):
            check(re.fullmatch(r"(?:\([0-9A-Za-z]+\))+", item), clause)
            targets.append(f"{lead}-{num}-" + item[1:-1].replace(")(", "-"))
        named[key] = {"limb": line.findtext(LEG + "Pnumber"), "targets": targets}
    return named


def direction_result(pair, anchor, commands):
    """Compare a whole named subparagraph with both the original and the instructed text."""
    before, after = [passage(find(doc, anchor)) for doc in pair]
    predicted = before
    for old, new in commands:
        check(predicted.count(old) == 1, f"Check the original wording of {anchor}")
        predicted = predicted.replace(old, new)
    if predicted == after:
        return "substituted"
    if before == after:
        return "original"
    return "other"


def pending_88(doc, anchor):
    """Look up the specified effect, not every pending change to the instrument."""
    effects = []
    for node in doc.iter(UKM + "UnappliedEffect"):
        if (not same_url(node.get("AffectingURI", ""), "id/ukpga/2025/18")
                or node.get("AffectingProvisions") != "s. 88(11)(12)"
                or node.get("Type") != "words substituted"):
            continue
        refs = node.findall(UKM + "AffectedProvisions/" + UKM + "Section")
        if not any(ref.get("Ref") == anchor for ref in refs):
            continue
        marker = one(node.iter(UKM + "InForce"), anchor)
        effects.append({"id": node.get("EffectId"), "applied": marker.get("Applied"),
                        "prospective": marker.get("Prospective")})
    return one(effects, anchor) if effects else None


def masked(docs):
    """Check the entire s 88(12) list, using only the overlapping s 70(9) destinations."""
    earlier, later = DATES
    act = docs["ukpga/2025/18/section/88/enacted"]
    revised = docs["ukpga/2025/18/section/88/" + later]
    companion = docs["ukpga/2025/18/section/70/enacted"]
    for anchor in ("section-88-11", "section-88-12"):
        check(passage(find(act, anchor)) == passage(find(revised, anchor)), anchor)
    instructions = {}
    for doc, anchor, count in [(act, "section-88-11", 1), (companion, "section-70-8", 2)]:
        commands = re.findall(r'for “([^”]+)” substitute “([^”]+)”', passage(find(doc, anchor)))
        check(len(commands) == count, f"Check instructions in {anchor}")
        instructions[anchor] = commands
    first = docs["uksi/2025/996/made"]
    second = docs["uksi/2026/82/made"]
    made = date.fromisoformat(first.find(".//" + UKM + "Made").get("Date"))
    check("on the day after the day on which these Regulations are made" in
          passage(find(first, "regulation-2-1")), "Commencement by reference to date made")
    check(passage(find(first, "regulation-2-1-b")) == "section 88 (national security exemption).",
          "Check scope of commencement")
    check("under a section of that Chapter before the relevant time" in
          passage(find(first, "regulation-4-1-a")), "Earlier requests")
    check("certificate issued under section 79(1) before the relevant time" in
          passage(find(first, "regulation-4-2")), "Earlier certificates")
    check("5th February 2026" in passage(find(second, "regulation-2")) and
          "section 70 (lawfulness of processing)" in passage(find(second, "regulation-2-c")),
          "Matched control commencement")
    check("omit paragraph (d)" in passage(find(act, "section-88-4-a")), "Earlier ground omitted")
    check("national security" in passage(find(docs["ukpga/2018/12/section/45/" + earlier],
                                               "section-45-4-d")), "Earlier ground")
    check(not passage(find(docs["ukpga/2018/12/section/45/" + later],
                           "section-45-4-d")).strip(". "), "Later omission")
    check("Chapter 3 of this Part (rights of the data subject)" in
          passage(find(docs["ukpga/2018/12/section/78A/" + later], "section-78A-2-b")),
          "Rights covered by section 78A")
    hosts = listed_targets(act, "section-88-12")
    controls = listed_targets(companion, "section-70-9")
    observations = []
    for key, entry in hosts.items():
        pair = [docs[key + "/" + day] for day in DATES]
        views = [inspect(doc, key, day) for doc, day in zip(pair, DATES, strict=True)]
        check(views[0]["extents"] == views[1]["extents"] == [""], key)
        control = controls[key]
        check(entry["limb"] == control["limb"], f"Check order in {key}")
        other = one(control["targets"], key)
        targets = []
        for target in entry["targets"]:
            status = direction_result(pair, target, instructions["section-88-11"])
            flags = [pending_88(doc, target) for doc in pair]
            targets.append({"anchor": target, "text": status, "notice": flags[-1],
                            "same_notice_both_dates": bool(flags[0]) and flags[0] == flags[1]})
        observations.append({
            "locator": key, "limb": entry["limb"],
            "whole_text_changed": stream(views[0]["main"]) != stream(views[1]["main"]),
            "section_88": targets, "section_70_anchor": other,
            "section_70": direction_result(pair, other, instructions["section-70-8"]),
        })
    return {"commencement": str(made + timedelta(days=1)), "control_commencement": "2026-02-05",
            "instructions": instructions, "destinations": observations,
            "outside_control": sorted(controls.keys() - hosts.keys())}


def procurement(docs):
    """Trace the two saved lists, then check the timing predicates used in the examples."""
    first = docs["uksi/2025/1337/made"]
    second = docs["uksi/2026/297/made"]
    saving = docs["uksi/2024/716/regulation/5/" + DATES[1]]
    earlier = docs["uksi/2024/716/regulation/5/" + DATES[0]]
    repeals = docs["ukpga/2023/54/section/119/enacted"]
    schedule = docs["ukpga/2023/54/schedule/11/paragraph/5/enacted"]
    commencement = docs["uksi/2024/716/schedule/" + DATES[1]]
    check("Schedule 11 are repealed or revoked" in passage(find(repeals, "section-119-1")), "Power")
    check("Public Contracts Regulations 2015" in passage(schedule), "Revocation")
    check("Section 119" in passage(commencement) and "Schedule 11." in passage(commencement),
          "Commencement schedule")
    check("24th February 2025" in
          passage(find(docs["uksi/2024/959/regulation/2/made"], "regulation-2-7-a")), "Postponement")
    check("24th February 2025" in passage(find(saving, "regulation-5-3")), "Legacy cut-off")
    check("23rd February 2029" in passage(find(saving, "regulation-5-4-b")), "Expiry")
    check("30th March 2026" in passage(find(second, "regulation-1-2")), "March start")
    check("30th December 2025" in passage(find(first, "regulation-1-2")), "December start")
    original = docs["uksi/2015/102/schedule/4A/2025-02-23"]
    lists = {}
    for limb, instruction in (("d", "a"), ("e", "b")):
        anchor = "regulation-5-4-" + limb
        check(not any(n.get("id") == anchor for n in earlier.iter()), anchor)
        new = one((p for p in find(first, "regulation-3-2-b").iter(LEG + "P3")
                   if p.findtext(LEG + "Pnumber") == limb), anchor)
        add = one(find(second, "regulation-4-2-" + instruction).iter(LEG + "BlockAmendment"), limb)
        check("Republic of India" in passage(add) and passage(add) not in passage(original), anchor)
        check(passage(new) + "\n" + passage(add) == passage(find(saving, anchor)), anchor)
        lists[anchor] = {"first_additions": len(passage(new).splitlines()) - 1,
                         "further_additions": len(passage(add).splitlines())}
    # The trigger is an external fact. This transcription, not downloaded CLML,
    # supplies the treaty date. Future changes to the source need manual review.
    citation = json.loads((HERE / "treaty.json").read_text(encoding="utf-8"))
    match = re.fullmatch(r"\[The Agreement entered into force (\d+) July (\d{4})\]", citation["transcription"])
    check(match is not None, "Recheck the Treaty Series quotation")
    trigger = date(int(match[2]), 7, int(match[1]))
    check("contacted an economic operator" in passage(find(second, "regulation-6-3-b")),
          "Framework contact")
    check("do not affect any procurement commenced before" in passage(find(second, "regulation-6-2")),
          "Earlier procurement")
    check("request, made on or after" in passage(find(second, "regulation-6-4")),
          "Request, not evaluation")
    check("requesting to participate" in
          passage(find(docs["uksi/2015/102/regulation/34/2025-02-23"], "regulation-34-15")),
          "Participation request")
    # A genuine postponement. Compare the original direction, change to the start date,
    # revised direction and all three outstanding effect notices on the saved provision.
    later = docs["uksi/2026/360/made"]
    amendment = docs["uksi/2026/746/made"]
    revision = docs["uksi/2026/360/regulation/1/" + DATES[1]]
    start = passage(find(later, "regulation-1-4"))
    end = passage(find(revision, "regulation-1-4"))
    old, new = one(re.findall(r'for “([^”]+)”, substitute “([^”]+)”',
                              passage(find(amendment, "regulation-2"))), "Changed commencement")
    check((old, new) == ("1st October 2026", "1st May 2027") and start.count(old) == 1 and
          start.replace(old, new) == end, "Postponement of the publication amendments")
    check("central digital platform" in passage(find(later, "regulation-5")) and
          "central digital platform" not in passage(find(saving, "regulation-5")),
          "Check whether the amendment appears")
    check("on the day after the day on which these Regulations are made" in
          passage(find(amendment, "regulation-1-2")), "Postponement start")
    made = date.fromisoformat(amendment.find(".//" + UKM + "Made").get("Date"))
    dates = [entry.get("Date") for effect in saving.iter(UKM + "UnappliedEffect")
             if same_url(effect.get("AffectingURI", ""), "id/uksi/2026/360")
             for entry in effect.iter(UKM + "InForce")]
    check(dates == ["2027-05-01"] * 3, "Review commencement notices in the saving")
    return {"lists": lists, "entry_into_force": str(trigger),
            "postponement": {"before": start, "after": end, "changed_on": str(made + timedelta(days=1)),
                             "pending_dates": dates},
            "framework_contact_14_july_is_before": date(2026, 7, 14) < trigger,
            "request_15_july_is_on_or_after": date(2026, 7, 15) >= trigger}


def worked_examples(docs):
    housing = "ukpga/2004/34/section/213"
    order = "uksi/2007/797/article/2"
    act = docs["ukpga/2025/26/section/26/enacted"]
    instrument = docs["uksi/2026/325/made"]
    companies = docs["uksi/2024/1303/made"]
    replayed = {
        housing: replacements(docs, housing, passage(find(act, "section-26-3")), [4]),
        order: replacements(docs, order, passage(find(instrument, "regulation-7")), [1]),
    }
    for section, paragraph in ((382, 1), (383, 2)):
        k = f"ukpga/2006/46/section/{section}"
        operation = passage(find(companies, f"regulation-9-{paragraph}"))
        replayed[k] = replacements(docs, k, operation, [1, 1])

    sixes = []
    for day in DATES:
        root = docs[housing + "/" + day]
        sixes.append(passage(find(root, "section-213-6")))
        check("30 days" in sixes[-1], "Section 213 information period")
        check(not any(n.get("id") == "section-213-6A" for n in root.iter()), "Insertion point occupied")
    check(sixes[0] == sixes[1], "Housing insertion point differs")
    check("Omit section 215A." in passage(find(act, "section-26-6")), "Omission instruction")
    saving = docs["ukpga/2025/26/schedule/6/paragraph/11/enacted"]
    check("an assured tenancy other than an assured shorthold tenancy" in
          passage(find(saving, "schedule-6-paragraph-11")), "Saved tenancies")
    check("only in relation to private assured tenancies" in passage(find(instrument, "regulation-1-3")),
          "Private tenancy scope")
    check("revoked in relation to Wales" in
          passage(find(docs["wsi/2022/250/regulation/4/made"], "regulation-4")), "Welsh revocation")
    check("1st May 2026" in passage(find(docs["uksi/2026/421/regulation/2/made"], "regulation-2")),
          "Tenancy commencement")

    # Section 382(3) limb counts only. Do not generalise this to a filing or audit opinion.
    facts = (12_000_000, 6_000_000, 55)
    count = []
    for day in DATES:
        key = "ukpga/2006/46/section/382"
        readings = inspect(docs[key + "/" + day], key, day)["main"]
        cells = [b.text for b in readings if b.cell.endswith(", cell 2")]
        limits = []
        for value in cells[:2]:
            whole, _, fraction = value.removeprefix("Not more than £").removesuffix(" million").partition(".")
            check(len(fraction) <= 6, value)
            limits.append(int(whole + fraction.ljust(6, "0")))
        limits.append(int(cells[2].removeprefix("Not more than ")))
        count.append({"date": day, "ceilings": limits,
                      "limbs_met": sum(f <= t for f, t in zip(facts, limits, strict=True))})
    check("6th April 2025" in passage(find(companies, "regulation-2-2")), "Financial year start")
    # A late enactment in the reconstructed earlier version.
    article = "eur/2016/679/article/15/"
    data = docs["ukpga/2025/18/section/78/enacted"]
    when = data.find(".//" + UKM + "EnactmentDate").get("Date")
    insertion = passage(one(find(data, "section-78-1-a").iter(LEG + "BlockAmendment"), "Article 15(1A)"))
    check("1 January 2024" in passage(find(data, "section-78-5")), "Retrospective commencement")
    for date in DATES:
        check(insertion == passage(find(docs[article + date], "article-15-1A")), "Article 15(1A)")
    return {
        "replayed_substitutions": replayed,
        "housing_213_6_matches": True,
        "company": {"turnover_gbp": facts[0], "balance_sheet_gbp": facts[1],
                    "employees": facts[2], "observations": count},
        "access": {"enacted": when, "deemed": "2024-01-01", "article_15_1A_matches_both_dates": True},
    }


def audit():
    keys = [f"{k}/{date}" for k in sample() for date in DATES]
    observations = load_documents(EVIDENCE, keys)
    controls = load_documents(EXTRA, CONTROLS)
    check(len(controls) == len(CONTROLS), "Cannot check all controls")
    docs = observations | controls
    results = analyse(EVIDENCE)
    items = [
        "ukpga/1988/33/section/133/2026-12-01", "ukpga/2026/24/schedule/paragraph/4/2026-12-01",
        "ukpga/2023/32/section/33D/2026-12-01", "ukpga/2023/32/section/33F/2026-12-01",
        "asc/2023/3/section/88/2026-12-01", "asc/2023/3/section/88/2026-12-01/welsh",
        "asc/2024/3/section/20/2026-12-01/welsh", "asc/2024/3/schedule/3/paragraph/15/2026-12-01/welsh",
    ]
    return {
        "sample_responses": len(observations), "additional_responses": len(controls),
        "measurement": measurement(observations, results["rows"]),
        "target_notices": target_notices(observations, results["rows"]),
        "earlier_capture": prior_capture(observations),
        "procurement": procurement(docs),
        "worked_examples": worked_examples(docs),
        "appeals": appeal(docs), "consents": consent(docs), "masked": masked(docs),
        "notices": {key: evidence_notices(docs[key]) for key in items},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path, help="Write a new audit rather than checking the published copy")
    args = parser.parse_args()
    result = audit()
    output = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.write:
        args.write.write_text(output, encoding="utf-8")
    elif output != (HERE / "audit.json").read_text(encoding="utf-8"):
        raise SystemExit("The control results differ from audit.json")
    print("Checked", result["sample_responses"], "paired-source responses,",
          result["earlier_capture"]["total"], "prior captures and",
          result["additional_responses"], "additional controls.")


if __name__ == "__main__":
    main()
