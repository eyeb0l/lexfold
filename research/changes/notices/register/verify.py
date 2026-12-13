"""Build or verify the bounded register using only retained sources."""
from __future__ import annotations

import argparse
import json
from urllib.parse import urlsplit

from records import DATES, DIGESTS, HERE, OBSERVED, background, check, counts, frozen, screen
from substitutions import contrast

OUT = HERE / "results.json"

# Editorial labels. A group is a single source instrument at a single destination.
# These labels do not follow mechanically from editorial flags or date order.
SETTINGS = {
    (1, 2): "Repealed before the deferred start",
    (3, 4): "Historical exclusions",
    (5,): "Application provision repealed",
    (6,): "No appointment found",
    (7,): "Instruction deleted before commencement",
    (8,): "Commenced, destination disputed",
    (9, 10): "Commencement disputed",
    (11,): "No appointment found",
    (12,): "Excepted from two orders",
    (13, 14): "No appointment found",
    (15,): "Later omission for some tenancies",
    (16, 17): "Commenced, earlier wording still shown",
    (18, 19, 20): "Same changes by a different instrument",
    (21, 22, 23): "Postponed beyond the comparison date",
}


def join(notices, readings):
    """Every assignment must preserve the ordinal, source, destination and its alternatives."""
    check([e["ordinal"] for e in notices] == list(range(1, 24)), "Order of the effects")
    groups = sorted(readings, key=lambda record: record["ordinals"][0])
    check([tuple(r["ordinals"]) for r in groups] == list(SETTINGS), "Incomplete or overlapping readings")
    out, roles, authorities = [], {}, set()
    for reading in groups:
        start = reading["ordinals"][0]
        group = [notices[i - 1] for i in reading["ordinals"]]
        source, locator = group[0]["authority"], group[0]["locator"]
        check(source not in authorities and all(e["authority"] == source and e["locator"] == locator
                                                for e in group), "Keep the source groups together")
        authorities.add(source)
        roles.update((n, start) for n in reading["ordinals"])
        check(set(reading) == {"ordinals", "title", "conclusion", "reason", "test", "sources"}
              and all(reading[q].strip() for q in ("title", "conclusion", "reason", "test")),
              "Each reading needs a conclusion, reasons and a test")
        urls = set()
        for citation in reading["sources"]:
            url = citation["url"]
            parts = urlsplit(url)
            check(parts.scheme == "https" and parts.netloc and url not in urls and citation["label"].strip(),
                  "Missing or duplicate source")
            urls.add(url)
        target_url = group[0]["url"]
        source_url = source.replace("http://", "https://", 1).replace("/id/", "/") + "/"
        check(any(u in (target_url, target_url + "/data.xml") for u in urls)
              and any(u.startswith(source_url) for u in urls), "Missing target or affecting instrument")
        # Related is a list of group starts. The procurement pair concerns the 2015
        # regime and its saving. The other links are to the same target provision.
        related = [r["ordinals"][0] for r in groups if r is not reading and
                   (notices[r["ordinals"][0] - 1]["locator"] == locator or
                    {r["ordinals"][0], start} == {18, 21})]
        out.append(dict(**reading, setting=SETTINGS[tuple(reading["ordinals"])], related=related))
    rows = [dict(**item, reading=roles[item["ordinal"]]) for item in notices]
    return rows, out


def validate(rows, info, controls):
    check(info == dict(notices=23, targets=11, target_comparisons={"same": 7, "changed": 3, "unresolved": 1},
                       instructions_from=14, prospective=15, dated=9, dated_and_prospective=1,
                       modified_after_baseline=14, requires_applied={"true": 16, "false": 7},
                       explicit_unapplied=16, endpoint_visits=25, distinct_endpoints=23,
                       earlier_endpoints=19, later_endpoints=16), "Recheck register denominators")
    check([e["ordinal"] for e in rows if e["ranges"]] == [12, 23], "Endpoint ranges")
    check([e["ordinal"] for e in rows if any(p["earlier"] != p["later"] for p in e["endpoints"])]
          == [18, 19, 20], "Disappearing anchors")
    check([e["ordinal"] for e in rows if len(e["in_force"]) > 1] == [8]
          and rows[7]["in_force"][0].get("Prospective") == "true"
          and rows[7]["in_force"][1].get("Date") == "2014-04-06"
          and rows[7]["references"]["CommencingProvisions"][0]["Ref"] == "article-3-e",
          "Both fields of the 2014 appointment must survive")
    check([e["ordinal"] for e in rows if any(t.get("Date", "") > DATES[1] for t in e["in_force"])]
          == [21, 22, 23], "Dates after the comparison day")
    check(all(q["modified"][:10] == "2026-03-30" for q in rows[:2])
          and all(q["modified"][:10] == "2026-02-04" for q in rows[15:17]), "Matched metadata dates")
    check((controls["with_notices"], controls["appearances"], controls["effect_ids"],
           controls["effect_uris"], controls["uri_suffix_differs"], controls["stamped_uris"],
           controls["uri_dates_after_baseline"]) == (73, 1150, 475, 480, 20, 468, 382),
          "Recheck background counts by file, effect and URI")
    check(len(controls["late"]) == len(controls["repeated_ids"]) == 5
          and all(item["modified"] == "2026-12-07" for item in controls["late"])
          and not {e["effect_uri"] for e in rows} & {item["uri"] for item in controls["late"]}
          and not {e["id"] for e in rows} & {item["id"] for item in controls["repeated_ids"]},
          "Recheck cases outside the 23 notices")


def verify():
    frozen("notices/protocol.md")
    original = frozen("results.json")
    audit = frozen("audit.json")
    check([original["baseline"], original["comparison"]] == list(DATES), "Dates in the paired comparison")
    selected, pairs, appearances = screen(original["rows"], frozen("evidence/manifest.json"), audit["target_notices"])
    readings = [r for name in DIGESTS if name.endswith("/readings.json") for r in frozen(name)]
    rows, groups = join(selected, readings)
    summary, controls = counts(rows), background(appearances)
    validate(rows, summary, controls)
    summary.update(pairs=len(pairs), matched_notice_sequences=len(pairs),
                   source_urls=len({u["url"] for r in groups for u in r["sources"]}))
    return dict(baseline=DATES[0], comparison=DATES[1], observed=OBSERVED,
                summary=summary, notices=rows, readings=groups, contrasts=contrast(rows, pairs), controls=controls)


def serial(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the checked-in register after review")
    args = parser.parse_args()
    result = verify()
    body = serial(result)
    if args.write:
        OUT.write_bytes(body)
    check(OUT.read_bytes() == body, "Publication differs from the checked observations")
    print("125 pairs, 23 notices in 11 targets, 14 source instruments, five matching substitutions")
