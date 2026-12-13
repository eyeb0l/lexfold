"""Rebuild the post hoc comparison of the paired examples by neutral citation."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
WHOLE = HERE.parent
YEARS = {2024: 43, 2025: 49, 2026: 38}
ARMS = ("web", "paper")
READINGS = "8b07d49938773feebaac460e93547143f8ea43d7dd8ef9651e2638416489c934"
FOLLOW_UP = "db65bcb4574a64545212a9cbf73e6d2dce6e202585fe6261138f145666792919"
REVIEW = "b656ee116da1192123a25fa8a55d64697f9216a6cb93252e2e7758e9a89c66a8"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sources(root=WHOLE):
    def read(name, digest):
        raw = (root / name).read_bytes()
        require(sha256(raw).hexdigest() == digest, f"Changed input {name}")
        if name.endswith(".json"):
            return json.loads(raw)

    seals = read("seals.json", READINGS)
    read("protocol.md", seals["protocol"])
    files = {}
    for name, lock in seals["readings"].items():
        read(f"{name}/method.md", lock["method"])
        for part in ("answers", "manifest"):
            key = f"{name}/{part}.json"
            files[key] = read(key, lock[part])
    locks = read("review/inputs.json", FOLLOW_UP)
    for key, digest in locks.items():
        if key.startswith(("agreements/", "objections/")):
            files[key] = read(key, digest)
    review = read("review/results.json", REVIEW)
    require(review["readings_sha256"] == READINGS and review["inputs_sha256"] == FOLLOW_UP,
            "Different source registers in the review")
    files["review/results.json"] = review["records"]
    return files


def index(rows, expected, name):
    by_citation = {row["citation"]: row for row in rows}
    require(len(by_citation) == len(rows), f"Repeated citation in {name}")
    require(by_citation.keys() == set(expected), f"Wrong membership in {name}")
    return by_citation


def select(files):
    """Recover the denominator from both readings before looking at the later checks."""
    pairs = {}
    for year, size in YEARS.items():
        citations = [f"[{year}] UKSC {n}" for n in range(1, size + 1)]
        answers, manifests = {}, {}
        for arm in ARMS:
            for label, dest in (("answers", answers), ("manifest", manifests)):
                key = f"{arm}{year}/{label}.json"
                dest[arm] = index(files[key], citations, key)
        for cite in citations:
            web, paper = (manifests[arm][cite] for arm in ARMS)
            require(web["handed"] == paper["handed"] <= "2026-12-01"
                    and Path(web["file"]).stem == Path(paper["file"]).stem,
                    f"Mismatched editions in {cite}")
            pair = {arm: answers[arm][cite] for arm in ARMS}
            require(all(r["answer"] in ("yes", "none", "open") for r in pair.values()),
                    f"Unknown initial answer in {cite}")
            if all(r["answer"] == "yes" for r in pair.values()):
                pairs[cite] = pair
    return pairs


def join(files):
    pairs = select(files)
    points = index(files["agreements/results.json"], pairs, "agreements")
    checks = {}
    for period in ("primary", "comparison"):
        key = f"objections/{period}/answers.json"
        expected = [c for c in pairs if c.startswith("[2025]") == (period == "primary")]
        checks.update(index(files[key], expected, key))
    reviews = index([r for r in files["review/results.json"] if r["group"] == "objections"],
                    pairs, "review objections")
    records = []
    for cite, pair in pairs.items():
        point, check, review = points[cite], checks[cite], reviews[cite]
        year, number = int(cite[1:5]), int(cite.split()[-1])
        require(point["overlap"] in ("same", "part", "distinct", "unclear")
                and point["authority"] in ("shared", "line", "different", "unclear"),
                f"Unknown comparison in {cite}")
        require(all(check[a] in ("holds", "open") for a in ARMS),
                f"Unknown objection answer in {cite}")
        for arm, reading in pair.items():
            focus = reading["focus"]
            require(type(focus) is int and focus > 0 and focus in reading["pin"]
                    and focus in point["pin"] and focus in check["pin"],
                    f"Missing {arm} focus in {cite}")
        require(review["initial"] == {a: pair[a]["answer"] for a in ARMS}
                and review["point"] == point["overlap"]
                and review["year"] == year and review["id"] == f"objections-{year}-{number}"
                and all(review[k] == v for k, v in check.items()),
                f"Review does not match source records in {cite}")
        records.append(dict(citation=cite, case=point["case"], overlap=point["overlap"],
                            authority=point["authority"], web=check["web"], paper=check["paper"],
                            web_focus=pair["web"]["focus"], paper_focus=pair["paper"]["focus"],
                            review_id=review["id"]))
    return records


def bounds(size, first, second):
    """Sharp overlap given two subset sizes within a common population."""
    require(0 <= first <= size and 0 <= second <= size, "Impossible margins")
    return [max(0, first + second - size), min(first, second)]


def summary(rows):
    same = {r["citation"] for r in rows if r["overlap"] == "same"}
    shared = {r["citation"] for r in rows if r["authority"] == "shared"}
    held = {r["citation"] for r in rows if r["web"] == r["paper"] == "holds"}
    return dict(both_yes=len(rows), same_point=len(same), shared_target=len(shared),
                both_held=len(held), same_shared=len(same & shared), same_held=len(same & held),
                shared_held=len(shared & held), all_three=len(same & shared & held),
                bounds=bounds(len(same), len(same & shared), len(same & held)))


def project(files):
    records = join(files)
    totals = {str(y): summary([r for r in records if r["citation"].startswith(f"[{y}]")])
              for y in YEARS}
    stratified = [sum(t["bounds"][i] for t in totals.values()) for i in (0, 1)]
    totals["all"] = summary(records)
    return dict(readings_sha256=READINGS, inputs_sha256=FOLLOW_UP, review_sha256=REVIEW,
                summary=totals, stratified_bounds=stratified, records=records)


def render(report):
    return (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def check(report):
    require(render(report) == (HERE / "results.json").read_bytes(), "Changed intersection register")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--emit", action="store_true", help="Write rebuilt JSON to standard output")
    args = parser.parse_args()
    report = project(sources())
    if args.emit:
        sys.stdout.buffer.write(render(report))
        return
    check(report)
    all_rows = report["summary"]["all"]
    print(f"Verified {all_rows['all_three']} of {all_rows['both_yes']} pairs across the three checks.")


if __name__ == "__main__":
    main()
