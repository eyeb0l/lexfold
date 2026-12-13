"""Replay the paired citation study. All modes are local and make no requests."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
import lzma
from pathlib import Path

from breadth import table
from dictionary import challenge
from evidence import HERE, SEALS, inputs, project, read, require
from grouping import DIRECTIONS, experiment, sensitivities
from observations import DOCKETS, all_sites
from proof import check
from secondary import check as second_reading
from timing import timing

ARCHIVE = "02a20e678d8eb64d230327fc2ebe7da171361f95f96fbecf19bb0bac5de81ce0"
NOTES = "39708df29b4961b29ba5e5d6e70af9929fca193c740a564ce4d439fa43172204"


def tsv(rows):
    data = io.StringIO(newline="")
    fields = list(rows[0])
    writer = csv.DictWriter(data, delimiter="\t", fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        require(list(row) == fields, "Inconsistent table header")
        writer.writerow(row)
    return data.getvalue()


def register(sites, choices):
    choices = {entry["key"]: entry for entry in choices.values()}
    records = []
    for s in sites:
        m = s.mark
        item = choices[s.key]
        heading = s.pin == "front matter"
        records.append(dict(code=s.code, citation=item["citation"], case=item["short"],
                            date=item["handed"], opinion=s.opinion, writer=s.writer, pin=s.pin,
                            block=s.block, page=s.page, through=s.through,
                            category="front matter" if heading else m.status,
                            court=s.n.court if s.n else "", raw=m.raw,
                            neutral=s.n.label if s.n else "", report=s.r.label if s.r else "",
                            series=s.r.series if s.r else "", division=s.n.division if s.n else "",
                            direction=m.order, standard="yes" if m.standard else "no",
                            number_offset=m.start, report_offset=m.report_start,
                            url=item["html"][0], pdf=item["pdf"], marker=m.family,
                            marker_offset=m.marker, report_text=m.report_text, separator=repr(m.separator)))
    return records


def comparisons(data, sites, choices, sources):
    require(data["second"].keys() == choices.keys(), "Missing second PDF version")
    counts = Counter()
    omitted, spacing = {}, []
    wider = {"before": [], "after": []}
    for cite, item in choices.items():
        key, url = item["key"], item["html"][0]
        rows = [s for s in sites if s.key == key]
        body = [s for s in rows if s.pin != "front matter"]
        primary = data["pdf"][cite]
        tested, misses, changed = second_reading(data["second"][cite], primary)
        extras = DOCKETS.get(key, 0)
        require(len(tested) == len(body) + extras, "Secondary count disagrees")
        for i, recognised in tested.items():
            if i < extras:
                require(not recognised, "Docket mistaken for citation")
                continue
            s = body[i-extras]
            counts["observations"] += 1
            counts["raw_pairs"] += int(recognised and s.mark.complete)
            counts["all_divisions"] += int(recognised)
            if i in misses:
                omitted[s.code] = misses[i]
            if i in changed:
                spacing.append(s.code)
        page = data["html"][sources[cite][url]["sha256"]]
        for direction in wider:
            for at in page["neighbours"][direction]:
                row, = [s for s in rows if s.mark.marker == at]
                wider[direction].append(row.code)
    return dict(second=dict(**counts, missed=omitted, different_spacing=spacing), wider=wider)


def notes(sites, warnings):
    require(sha256((HERE/"readings.json").read_bytes()).hexdigest() == NOTES, "Edited readings")
    reviews = read(HERE/"readings.json")
    ids = {s.code for s in sites}
    require(len(reviews) == len({r["code"] for r in reviews}) and len(ids) == len(sites),
            "Repeated review or occurrence")
    for review in reviews:
        require(review["ids"] and set(review["ids"]) <= ids, "Review without source")
        require(all(s["url"].startswith("https://") and s["label"] for s in review["sources"]),
                "Unattributed evidence")
    for direction in DIRECTIONS:
        groups = sorted(entry["ids"] for entry in warnings["all"][direction])
        matched = sorted(r["ids"] for r in reviews if r["kind"] == direction)
        require(groups == matched, "Read each disputed pair")
    for candidate in warnings["allow_missing_division"][DIRECTIONS[0]]:
        require(any(r["ids"] == candidate["ids"] for r in reviews), "Check missing division")
    return dict(Counter(r["kind"] for r in reviews))


def material():
    raw = (HERE/"evidence.json.xz").read_bytes()
    require(sha256(raw).hexdigest() == ARCHIVE, "Evidence archive changed")
    return json.loads(lzma.decompress(raw))


def assemble(lean=None, originals=None):
    refs = inputs()
    choices, _, _, sources, _ = refs
    data = material()
    if originals:
        require(project(originals, refs) == data, "Re-extraction differs")
        print("All 161 HTML pages and both extractions of 130 PDFs agree with their records.", flush=True)
    sites, editions, gaps, forms = all_sites(data, refs)
    measures = table(sites, editions, forms)
    formats = comparisons(data, sites, choices, sources)
    profiles, warnings = sensitivities(sites)
    full = [s for s in sites if s.mark.complete]
    changes = {direction:experiment(full, direction) for direction in DIRECTIONS}
    model = challenge(sites, choices)
    times, decisions, peers = timing(sites, choices)
    readings = notes(sites, warnings)
    proofs = check(full, model["main"], lean)
    for record in decisions:
        record["paired"] = "yes" if record.pop("paired") else "no"
    files = {"occurrences.tsv":tsv(register(sites, choices)), "editions.tsv":tsv(editions),
             "decisions.tsv":tsv(decisions), "peers.tsv":tsv(peers)}
    digests = {k:sha256(v.encode()).hexdigest() for k,v in files.items()}
    used = ["grammar.py", "evidence.py", "observations.py", "secondary.py", "breadth.py",
            "grouping.py", "timing.py", "dictionary.py", "proof.py", "verify.py",
            "test_reports.py", "Pairs.lean", "Statements.lean", "Trace.lean", "../../formal/verify.py"]
    hashed = {k:sha256((HERE/k).read_bytes()).hexdigest() for k in used}
    result = dict(coverage=measures, comparisons=formats, report_only_differences=gaps,
                  scopes=profiles, warnings=warnings, readings=readings, timing=times,
                  mutations=changes, dictionary=model, proof=proofs,
                  files=dict(parent_and_plans=SEALS, evidence=ARCHIVE, readings=NOTES,
                             replay=hashed, tables=digests))
    files["results.json"] = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Lean 4.36.0 binary with the six pinned checkers")
    parser.add_argument("--originals", type=Path, help="Directory containing observed/ and editions/")
    parser.add_argument("--record", action="store_true", help="Replace derived tables after a full replay")
    args = parser.parse_args()
    if args.record and not (args.lean and args.originals):
        parser.error("--record requires --lean and --originals")
    files = assemble(args.lean, args.originals)
    for name, rendered in files.items():
        path = HERE/name
        if args.record:
            path.write_bytes(rendered.encode())
        require(path.read_bytes() == rendered.encode(), "Changed derived table " + name)
    print("Replayed 130 judgments, 1,490 complete pairs, 97 chronology sites and 16 minimum exclusion sets.")
    if not args.lean:
        print("Compared recorded proof inputs and Python predictions. Lean was not run.")
    if not args.originals:
        print("Used the reduced citation archive. Private originals were not read.")


if __name__ == "__main__":
    main()
