"""Verify the post hoc checks on the paired UKSC readings, keeping each assessment separate."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
WHOLE = HERE.parent
sys.path.insert(0, str(WHOLE))
try:
    from agreements import verify_agreements as agreements
    from editions import verify_editions as editions
    from referee import verify as referee
finally:
    sys.path.pop(0)

prior = editions.prior
require, load = prior.require, prior.load
INPUTS = "db65bcb4574a64545212a9cbf73e6d2dce6e202585fe6261138f145666792919"
ANSWERS = ("yes", "open", "none")
ARMS = ("web", "paper")
GROUPS = ("challenge", "objections")
PERIODS = ("primary", "comparison")
COMMON = {"citation", "reason", "support", "pin", "focus"}
GATWICK = ("[2026] UKSC 14", 61)


def sources():
    seals = load(HERE / "inputs.json", INPUTS)
    rows = {}
    for name, digest in seals.items():
        path = WHOLE / name
        if path.suffix == ".json":
            rows[name] = load(path, digest)
        else:
            require(sha256(path.read_bytes()).hexdigest() == digest, f"Method changed in {name}")
    return rows


def frame():
    # This validates the six answer files, manifests, methods, protocol, identities
    # and the locations from both prior studies before using a single coordinate.
    cases, previous = editions.frame()
    observations = editions.unpack((editions.HERE / "observations.json.xz").read_bytes())
    report = editions.verify(cases, previous, observations)
    require(prior.canonical(report) == prior.canonical(load(editions.HERE / "results.json")),
            "Edition report differs from its observations")
    return cases, previous, observations


def period(citation):
    return "primary" if citation.startswith("[2025]") else "comparison"


def check_record(group, row, case, count):
    cite = row["citation"]
    require(cite == case["web"]["citation"] == case["paper"]["citation"], "Different judgment")
    if group != "referee":
        extra = set(ARMS) if group == "objections" else {"answer", "authority"}
        if group == "paper":
            extra.add("page")
        require(row.keys() == COMMON | extra, f"Unexpected fields in {group} {cite}")
    for field in (("reason", "support") if group == "objections" else ("reason", "support", "authority")):
        value = row[field]
        require(type(value) is str and value and value.strip() == value and "\n" not in value,
                f"Check {field} in {group} {cite}")
    pin = row["pin"]
    require(type(pin) is list and pin and all(type(n) is int and 1 <= n <= count for n in pin)
            and pin == sorted(set(pin)), f"Check paragraph sequence in {group} {cite}")
    if group != "referee":
        require(type(row["focus"]) is int and row["focus"] in pin, f"Check focus in {group} {cite}")
    if group == "objections":
        for arm in ARMS:
            require(row[arm] in ("holds", "open") and case[arm]["focus"] in pin,
                    f"Check objection to the {arm} example in {cite}")
    else:
        require(row["answer"] in ANSWERS, f"Check answer in {group} {cite}")


def select(cases, previous, files):
    paired = {c["web"]["citation"]: (c, p) for c, p in zip(cases, previous, strict=True)}
    require(len(paired) == len(cases), "Repeated case")
    same = {label: {cite: pair for cite, pair in paired.items()
                    if pair[0]["web"]["answer"] == pair[0]["paper"]["answer"] == label}
            for label in ("yes", "none")}
    points = files["agreements/results.json"]
    agreements.check(same["yes"], points)
    comparison = {r["citation"]: r["overlap"] for r in points}
    reviews = {c: [] for c in paired}
    for group, answer in zip(GROUPS, ("none", "yes"), strict=True):
        for subset in PERIODS:
            key = f"{group}/{subset}/answers.json"
            rows = files[key]
            expected = [c for c in same[answer] if period(c) == subset]
            require(type(rows) is list and [r["citation"] for r in rows] == expected,
                    f"Wrong membership, order or repetition in {key}")
            for row in rows:
                reviews[row["citation"]].append((group, row))
    decisions = files["referee/results.json"]
    referee.verify(decisions)
    for row in decisions:
        reviews[row["citation"]].append(("referee", row))
    require(all(reviews.values()), "Gap between follow-up studies")
    return reviews, comparison


def pinpoints(row, old, observation):
    """Give the start sheet and preserve a different link to a continuation."""
    cite = row["citation"]
    earlier = {p["number"]: p for p in old["pins"]}
    offset, = {p["page"] - p["printed"] for p in earlier.values()}
    links = {n: int(link["url"].rsplit("#page=", 1)[1])
             for link in row.get("links", []) for n in link["pin"]}
    pins = []
    for n in row["pin"]:
        span = observation["passages"][n - 1]
        block, page, end = span[:3]
        require(0 < page - offset <= page <= end <= old["pages"], f"Bad folio in {cite} [{n}]")
        prior_pin = earlier.get(n)
        if prior_pin:
            require((block, page, page - offset) ==
                    (prior_pin["block"], prior_pin["page"], prior_pin["printed"]),
                    f"Earlier location moved in {cite} [{n}]")
        difference = editions.REVIEW.get(cite, {}).get(n, "list" if len(span) == 7 else "same")
        item = dict(number=n, block=block, page=page, printed=page - offset,
                    by=prior_pin["by"] if prior_pin else "neither", difference=difference)
        if links and links[n] != page:
            require((cite, n) == GATWICK and page == 18 and links[n] == 19 <= end,
                    f"Review continuation in {cite} [{n}]")
            item.update(intended_page=links[n], intended_printed=links[n] - offset)
        pins.append(item)
    return pins


def counts(rows, labels):
    return {label: sum(value == label for value in rows) for label in labels}


def matrix(rows, labels):
    # Rows are the web readings. Columns are the paper readings. Count zero cells too.
    return {label: counts([r["paper"] for r in rows if r["web"] == label], labels) for label in labels}


def hold_counts(rows):
    values = [r[arm] for r in rows for arm in ARMS]
    return dict(judgments=len(rows), examples=counts(values, ("holds", "open")),
                both=sum(r["web"] == r["paper"] == "holds" for r in rows),
                one=sum(r["web"] != r["paper"] for r in rows),
                neither=sum(r["web"] == r["paper"] == "open" for r in rows))


def summary(records):
    first = {r["citation"]: r["initial"] for r in records}
    challenge = [r["answer"] for r in records if r["group"] == "challenge"]
    objections = [r for r in records if r["group"] == "objections"]
    refs = [r for r in records if r["group"] == "referee"]
    pins = {(r["citation"], p["number"]): p for r in records for p in r["pins"]}
    more = {k: v for k, v in pins.items() if v["by"] == "neither"}
    focus = [(r["citation"], r["focus"]) for r in records if "focus" in r]
    added_by_group = {group: sum(p["by"] == "neither" for row in records if row["group"] == group
                                 for p in row["pins"]) for group in (*GROUPS, "referee")}
    return dict(judgments=len(first), assessments=len(records), initial=matrix(first.values(), ANSWERS),
                matched=sum(r["web"] == r["paper"] for r in first.values()),
                challenge=counts(challenge, ANSWERS),
                objections={**hold_counts(objections), "matrix": matrix(objections, ("holds", "open")),
                            "by_point": {k: hold_counts([r for r in objections if r["point"] == k])
                                         for k in ("same", "part", "distinct", "unclear")}},
                referee={k: counts([r["answer"] for r in refs if k in ("all", r["selection"])], ANSWERS)
                         for k in ("all", "different", "both open", "disjoint yes")},
                locations=dict(mentions=sum(len(r["pins"]) for r in records), distinct=len(pins),
                               new=len(more), new_by_group=added_by_group,
                               judgments_with_new=len({c for c, _ in more}),
                               focuses=len(focus), new_focus=sum(k in more for k in focus),
                               by=Counter(p["by"] for p in pins.values()),
                               differences=Counter(p["difference"] for p in pins.values()),
                               new_differences=Counter(p["difference"] for p in more.values())))


def project(cases, previous, observations, files):
    reviews, points = select(cases, previous, files)
    records = []
    for case, old, observation in zip(cases, previous, observations, strict=True):
        cite = old["citation"]
        require(cite == observation["citation"], "Wrong observation")
        year, number = int(cite[1:5]), int(cite.split()[-1])
        count = len(observation["passages"])
        for arm in ARMS:
            check_record(arm, case[arm], case, count)
        for group, note in reviews[cite]:
            check_record(group, note, case, count)
            record = dict(note, id=f"{group}-{year}-{number}", group=group, year=year,
                          period=period(cite), initial={a: case[a]["answer"] for a in ARMS},
                          html=old["html"], fragment=old["pins"][0]["fragment"], pdf=old["pdf"],
                          pins=pinpoints(note, old, observation))
            if group == "objections":
                record["point"] = points[cite]
            records.append(record)
    require(len({r["id"] for r in records}) == len(records), "Duplicate public ID")
    groups = {str(y): [r for r in records if r["year"] == y] for y in prior.YEARS}
    groups["comparison"] = [r for r in records if r["period"] == "comparison"]
    groups["all"] = records
    return dict(inputs_sha256=INPUTS, readings_sha256=prior.SEAL, editions_sha256=editions.PROOF,
                summary={k: summary(v) for k, v in groups.items()}, records=records)


def render(report):
    return (json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, help="Private root containing observed/ and editions/")
    parser.add_argument("--emit", action="store_true", help="Print the rebuilt register to standard output")
    args = parser.parse_args()
    cases, previous, observations = frame()
    data = project(cases, previous, observations, sources())
    if args.originals:
        from originals import check
        check(args.originals, cases, previous, observations, data["records"])
    raw = render(data)
    if args.emit:
        sys.stdout.buffer.write(raw)
        return
    require(raw == (HERE / "results.json").read_bytes(), "Changed post hoc register")
    summary_all = data["summary"]["all"]
    print(f"Verified {summary_all['assessments']} assessments of {summary_all['judgments']} judgments.")
    print("Originals checked." if args.originals else "Replayed the recorded observations only.")


if __name__ == "__main__":
    main()
