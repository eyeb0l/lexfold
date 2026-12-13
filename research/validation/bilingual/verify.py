"""Reconstruct the frozen definitions ledger and test one additional label, without a network."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
from xml.etree import ElementTree as ET

if __package__:
    from . import scan, witnesses
else:
    import scan
    import witnesses

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"
WELSH = ("anaw/2016/1", "anaw/2016/3", "anaw/2019/4")
require = scan.require


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def document(raw, key):
    root = ET.fromstring(raw)
    require(root.tag == scan.LEG + "Legislation" and
            root.get("DocumentURI", "").replace("http:", "https:") == scan.SITE + key,
            "Unexpected capture for " + key)
    require((root.get(scan.LANG) == "cy") == key.endswith("/welsh"), "Wrong language " + key)
    return root


def parallel():
    folder = HERE / "evidence"
    files = read_json(folder / "manifest.json")
    require(set(files) == {f"{k}/{scan.DATE}/welsh" for k in WELSH}, "Wrong language controls")
    for key, receipt in files.items():
        require(receipt["http"] == 200 and receipt["url"] == scan.SITE + key + "/data.xml" and
                receipt["file"] == key.replace("/", "-") + ".xml.gz", "Mismatched receipt " + key)
        raw = scan.expand(folder / receipt["file"], receipt["sha256"])
        yield key.split("/" + scan.DATE)[0], document(raw, key), receipt["sha256"]


def inventory():
    """Rebuild all first-edition totals from original XML before looking at counterfactuals."""
    released = read_json(DATA / "definitions.json")
    original = {r["id"]: r for r in released["instruments"]}
    with (DATA / "instruments.csv").open(encoding="utf-8", newline="") as stream:
        sample = list(csv.DictReader(stream))
    require(len(original) == len(sample) == len(released["instruments"]) == 61 and
            [r["id"] for r in sample] == list(original) and released["cutoff"] == scan.DATE,
            "Changed baseline frame")
    require({k for k in original if k.startswith("anaw/")} == set(WELSH), "Changed Welsh frame")
    base, extra, outside = [], [], []
    all_counts = Counter()
    welsh = {}
    roots = {}
    for item in sample:
        act = item["id"]
        key = act + "/" + scan.DATE
        path = DATA / "raw" / (act.replace("/", "-") + ".xml.gz")
        root = document(scan.expand(path, item["sha256"]), key)
        require(item["source"] == original[act]["source"] == scan.SITE + key + "/data.xml" and
                item["sha256"] == original[act]["sha256"], "Ledger/source disagreement " + act)
        counts = Counter(textUnits=0, unitsWithQuotedBlocksExcluded=0, introductions=0,
                         openOrEllipticalIntroductions=0, retained=0)
        additional = Counter(quote_leading=0, unrecognised=0, added_open=0, added_retained=0)
        terms = set()
        for u in scan.units(root, act, counts):
            if not u.text.startswith(('"', '“')):
                continue
            additional["quote_leading"] += 1
            row = scan.introduction(u)
            if row is None:
                if act in WELSH:
                    outside.append(u)
                    additional["unrecognised"] += 1
            elif row.second:
                extra.append(row)
                additional["added_open" if row.incomplete else "added_retained"] += 1
            else:
                counts["introductions"] += 1
                if row.incomplete:
                    counts["openOrEllipticalIntroductions"] += 1
                else:
                    base.append(row)
                    terms.add(scan.label(row.first))
                    counts["retained"] += 1
        for k in ("textUnits", "unitsWithQuotedBlocksExcluded", "introductions",
                  "openOrEllipticalIntroductions", "retained"):
            require(counts[k] == original[act].get(k, 0), "Recheck " + act + " " + k)
        require(len(terms) == original[act]["distinctTerms"], "Term count mismatch " + act)
        all_counts.update(counts)
        if act in WELSH:
            roots[act] = root
            welsh[act] = dict(**counts, **additional, english_sha256=item["sha256"])
    metrics, ledger, _ = scan.measure(base)
    require(ledger == scan.published_ledger(released), "Shared formulas or source pins differ")
    computed = {**all_counts, **metrics, "instruments": len(sample)}
    require({k: computed[k] for k in released["metrics"]} == released["metrics"], "Metric mismatch")
    require(all(r.unit.act in WELSH for r in extra), "New pair outside the three Welsh Acts")
    return base, extra, outside, computed, welsh, roots


def residuals(units):
    with (HERE / "review.tsv").open(encoding="utf-8", newline="") as stream:
        reviewed = list(csv.DictReader(stream, delimiter="\t"))
    require(len(reviewed) == len(units), "Re-read the unmatched openings")
    by_pin = {(r["act"], int(r["unit"])): r for r in reviewed}
    result = []
    for u in units:
        row = by_pin.pop((u.act, u.number))
        require(u.text.startswith("“" + row["first"] + "”"), "Review pin moved")
        result.append(dict(unit=u.number, address=u.address, text=u.text, reason=row["reason"]))
    require(not by_pin, "Unused review row")
    return result


def pairings(extra, by_address):
    paired = []
    used = set()
    for row in extra:
        u = row.unit
        candidates = by_address[u.address]
        matches = scan.reverse(row, candidates)
        require(len(matches) <= 1, "More than one Welsh partner for " + row.first)
        if matches:
            cy = matches[0]
            token = u.act, cy["unit"], cy["first_quote"]
            require(token not in used, "Reused a Welsh partner")
            used.add(token)
        else:
            # Review exceptions individually. Never rewrite either quoted label to make it fit.
            cy = witnesses.irregular(row, candidates)
        paired.append(dict(address=u.address, unit=u.number, first=row.first, second=row.second,
                           text=u.text, formula=row.formula, incomplete=row.incomplete,
                           status=u.status, welsh=cy))
    return paired


def comparison(base, additions):
    before, a, old = scan.measure(base)
    after, b, new = scan.measure(base + additions)
    require(old <= new, "Adding labels unexpectedly erased matches")
    return dict(before=before, after=after,
                new_shared=sorted({k[0] for k in b} - {k[0] for k in a}),
                new_repeated=[dict(label=t, formula=f, occurrences=[
                    dict(address=p, status=s, count=n) for (_, p, s), n in sorted(b[t, f].items())
                ]) for t, f in sorted(new - old)])


def results():
    base, extra, outside, rebuilt, instruments, roots = inventory()
    welsh = {}
    by_address = defaultdict(list)
    for act, root, digest in parallel():
        welsh[act] = root
        counts = Counter()
        for u in scan.units(root, act, counts):
            by_address[u.address.removesuffix("/welsh")].append(u)
        instruments[act].update(welsh_sha256=digest, welsh_text_counts=dict(counts))
    rows = pairings(extra, by_address)
    added = [r for r in extra if not r.incomplete]
    residual = residuals(outside)
    controls = witnesses.controls(HERE, DATA, roots, welsh)
    return dict(date=scan.DATE, reconstructed=rebuilt, instruments=instruments,
                all_statuses=comparison(base, added),
                added_operators=Counter(r.formula.split()[0] for r in added),
                added_statuses=Counter(r.unit.status for r in added),
                without_prospective=comparison([r for r in base if r.unit.status != "Prospective"],
                                               [r for r in added if r.unit.status != "Prospective"]),
                welsh_checks=Counter(r["welsh"]["kind"] for r in rows if not r["incomplete"]),
                open_checks=Counter(r["welsh"]["kind"] for r in rows if r["incomplete"]),
                residual_reasons=Counter(r["reason"] for r in residual),
                added=rows, residual=residual, controls=controls)


def check(save=False):
    report = results()
    path = HERE / "results.json"
    text = json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if save:
        path.write_text(text, encoding="utf-8")
    require(path.read_text(encoding="utf-8") == text, "Bilingual study changed")
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--save", action="store_true", help="Replace the derived ledger after review")
    cli.add_argument("--pdf", action="store_true", help="Also read the two printed pages with pypdf")
    args = cli.parse_args()
    if args.pdf:
        witnesses.check_printed(HERE / "controls")
    report = check(args.save)
    print(report["all_statuses"]["after"])
    print(report["welsh_checks"])
