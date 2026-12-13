"""Rebuild the instruction and inline quotation study from the archived texts."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
import csv
import gzip
from io import StringIO
import json
from pathlib import Path

import controls as cases
import crosscheck
import inline
import paper
import proof
import stress
from addressees import identify
from destinations import Edition
from scan import containment, scan
from sources import HERE, SEALS, ancestors, digest, documents, read, readings, require


def tally(items):
    return dict(sorted(Counter(items).items()))


def matrix(rows, condition):
    counts = Counter((r["direction"], condition(r)) for r in rows)
    return dict(accepted=counts[True, True], extra=counts[False, True],
                missed=counts[True, False], rejected=counts[False, False])


def totals(earlier, directions, sections):
    members = [m for s in sections for m in s["members"]]
    marks = [link for m in members for link in m["links"]]
    local = [link for m in members for link in m["local"]]
    arguments = [r for r in marks if r["role"] == "instruction"]
    seen = [r for r in arguments if "/ukpga/2025/8/section/27/" not in r["source"]]
    named = [d for d in directions if d["object"] == "section"]
    ends = [r for d in directions for r in d["endpoints"]]
    addresses = [(d["edition"], m) for d in directions for m in d["members"]]
    display = {(d["edition"], i) for d in directions for i in d["outward"]}
    require(len(earlier) == 181 and sum(r["original_section"] for r in earlier) == 24
            and sum(r["direction"] for r in earlier) == sum(r["original"] for r in directions) == 97,
            "Reconcile with the earlier sample")
    require(len(arguments) == 87 and len(seen) == 71 and all(m["agrees"] for m in seen), "Outside section 27")
    require(len(marks) == 125 and len(local) == 85 and len(members) == 127, "Section instruction sample")
    require([(s["edition"], mark["index"]) for s in sections for m in s["members"] for mark in m["local"]
             if mark["context"] == "instruction"] == [(cases.RENT, 1335), (cases.BORDER, 104)],
            "Two unquoted internal references")
    quoted = [(r["index"], r["href"].split("/")[-1]) for r in marks if r["role"] == "quoted" and r["short"]]
    require(quoted == [(734, "83"), (736, "84"), (755, "83"), (757, "84")], "Short citations in the quotation")
    return dict(
        earlier=dict(sample=len(earlier), purposes=tally(r["purpose"] for r in earlier),
                     same_host=matrix(earlier, lambda x: x["status"] == "host"),
                     complete=matrix(earlier, lambda x: x["siblings"]),
                     later=matrix(earlier, lambda x: x["later"])),
        directions=dict(total=len(directions), editions=len({r["edition"] for r in directions}),
                        hosts=len({(r["edition"], r["host"]) for r in directions}),
                        objects=tally(r["object"] for r in directions), levels=tally(r["tier"] for r in directions),
                        forms=tally(r["join"] for r in directions), memberships=len(addresses),
                        units=len(set(addresses)), outward=len(display), endpoints=len(ends),
                        delivery=tally("correct" if r.get("correct") else "elsewhere" if r["kind"] == "local"
                                       else r["kind"] for r in ends),
                        endpoint_patterns=tally(r["endpoint_result"] for r in directions)),
        sections=dict(total=len(named), editions=len({r["edition"] for r in named}),
                      distinct_addresses=len({(r["act"], r["section"]) for r in named}),
                      enactments=len({r["act"] for r in named}),
                      title_in_opening=sum(r["authority"] == r["source"] for r in named),
                      members=len(members), earlier_members=sum(len(s["members"]) for s in sections if s["in_previous_24"]),
                      with_outward=sum(bool(d["outward"]) for d in named),
                      members_with_outward=sum(bool(m["links"]) for m in members),
                      endpoint_patterns=tally(r["endpoint_result"] for r in named),
                      first=tally(m["lead"]["kind"] for m in members), local=tally(m["context"] for m in local),
                      outward=tally(m["context"] for m in marks), all_outward_meeting_section=sum(m["agrees"] for m in marks),
                      short_quoted=len(quoted), short_unquoted=len(arguments),
                      agree=sum(r["agrees"] for r in arguments), other_than_finance_27=len(seen)))


def collect():
    table = readings()
    views, previous = inline.aligned(), inline.earlier()
    data = {k: [] for k in ("earlier", "directions", "sections", "overlaps", "quoted", "residual", "stress", "inline")}
    roots, census, stats = {}, Counter(), Counter()
    for page, root, body in documents(raw=True):
        key = page["key"]
        parents = {child: parent for parent in root.iter() for child in parent}
        # The scope pass consumes labels, position and words, before link resolution.
        selected, old, quotes, residual = scan(key, root, parents, table, stats)
        owners = {n for _, _, members, _ in selected for n in members}
        require(all(a not in owners for n in owners for a in ancestors(n, parents)),
                "Check overlap across different levels")
        rows = [d for d, *_ in selected]
        for d in rows:
            identify(root, d)
        data["directions"].extend(rows)
        data["overlaps"].extend(containment(rows))
        data["quoted"].extend(quotes)
        data["residual"].extend(residual)
        data["stress"].extend(stress.compare(key, root, parents))
        edition = Edition(page, root, parents)
        view = views[key]
        require(view["xml"] == page["xml"] and view["page"] == page["page"], "Matched editions")
        sections = edition.compare(selected)
        crosscheck.compare(body, rows, sections)
        data["sections"].extend(sections)
        data["earlier"].extend(edition.earlier(*record) for record in old)
        require(not edition.prior and not edition.pairs, "Unaccounted original directions")
        data["inline"].extend(inline.inspect(edition, view, previous))
        census.update(editions=1, outward=len(edition.outward), internal=len(edition.local))
        if key in cases.ACTS:
            roots[key] = root
        if key == cases.FINANCE:
            finance = page
    require(census == {"editions": 73, "outward": 6040, "internal": 19976}, "Frame")
    require(set(table) == {(r["edition"], r["source"]) for r in data["earlier"]}, "Original addresses")
    summary = totals(data["earlier"], data["directions"], data["sections"])
    summary.update(frame=dict(census), screen=dict(stats), stress=stress.summary(data["stress"]),
                   landmarks=cases.landmarks(data["directions"], views),
                   inline=inline.annotate(data["inline"]))
    cases.routes(roots)
    cases.new_paragraphs(roots[cases.LAND])
    warnings = cases.local_checks(views, previous, data["directions"], data["sections"], data["inline"])
    summary["warnings"] = [r["code"] for r in warnings]
    controls = dict(notices=cases.notice_records(), housing=cases.housing(roots[cases.RENT]),
                    inherited=cases.inherited_numbers(), homeless=cases.homelessness(roots[cases.RENT], data["quoted"]),
                    finance=cases.comparison(finance, roots[cases.FINANCE], data["directions"], data["sections"]))
    return data, summary, controls, roots


def encode(data):
    return (json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()


def directory(rows):
    """A flat table suitable for searching or reading without the compressed register."""
    stream = StringIO()
    out = csv.writer(stream, delimiter="\t", lineterminator="\n")
    out.writerow(["source", "opening", "object", "receiver", "connector", "members",
                  "endpoint_status", "endpoint_hrefs", "outward_indices", "earlier_opening"])
    for d in rows:
        receiver = d["act"] + "/section/" + d["section"] if d["object"] == "section" else ""
        out.writerow([d["law"], d["text"], d["object"], receiver, d["join"], " ".join(d["members"]),
                      d["endpoint_result"], " ".join(e.get("href", "-") for e in d["endpoints"]),
                      " ".join(map(str, d["outward"])), "yes" if d["original"] else "no"])
    return stream.getvalue().encode()


def build(lean=None, pdf=False, originals=None):
    data, summary, controls, roots = collect()
    controls["bills"] = cases.bills(roots, originals)
    controls["print"] = paper.check_prints(pdf, originals)
    formal, encoded = proof.check(data["directions"], data["sections"], lean)
    data.update(encoding=encoded, controls=controls)
    ledger = encode(data)
    flat = directory(data["directions"])
    files = [*SEALS, "../../../formal/verify.py", "addressees.py", "controls.py", "crosscheck.py",
             "destinations.py", "encode.py", "inline.py", "paper.py", "proof.py", "scan.py", "sources.py",
             "stress.py", "test_ranges.py", "verify.py",
             *[m + ".lean" for m in proof.MODULES]]
    info = dict(counts=summary, proof=formal, register_sha256=digest(ledger), directions_sha256=digest(flat),
                inputs={name: digest(read(name)) for name in files})
    return ledger, encode(info), flat


def verify(lean=None, pdf=False, originals=None, record=False):
    require(not record or (lean and pdf), "Recording requires both the Lean and the PDF checks")
    ledger, results, flat = build(lean, pdf, originals)
    if record:
        (HERE / "register.json.gz").write_bytes(gzip.compress(ledger, mtime=0))
        (HERE / "results.json").write_bytes(results)
        (HERE / "directions.tsv").write_bytes(flat)
    require(flat == read("directions.tsv"), "Changed direction table")
    require(ledger == gzip.decompress(read("register.json.gz")), "Changed observation or comparison")
    require(results == read("results.json"), "Source, claim or summary changed")
    print("Rebuilt 172 directions, 127 single-section instructions, 831 inline links and nine new warnings.")
    print("Lean", "replayed" if lean else "not run", "· PDF text", "checked" if pdf else "not extracted",
          "· full Renters’ Rights Bills", "checked" if originals else "not supplied")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="pinned Lean 4.36 executable")
    parser.add_argument("--pdf", action="store_true", help="read the selected print pages with pypdf and pypdfium2")
    parser.add_argument("--originals", type=Path, help="directory of the optional Renters’ Rights Bill XML and PDFs")
    parser.add_argument("--record", action="store_true", help="write the register after the full local checks")
    verify(**vars(parser.parse_args()))
