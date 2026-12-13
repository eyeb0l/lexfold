"""Optional cross-check against the parent study’s independently recorded locations."""

from __future__ import annotations

from collections import Counter
import csv
import io
import re

from bylines import STUDY, digest, require

PINS_HASH = "631945cdc468497f7d8b13f0dca389894f58606efbf1e4c02fee4f90e70cdbcd"
PIN = re.compile(r"(\w+)@(h?)(\d+)(?:\(([A-Za-z0-9]+)\))?")


def check_pin(pin, hit, bounds, positions, lines=None):
    match = PIN.fullmatch(pin)
    require(match and match[1] == hit["family"], "Wrong occurrence family")
    heading, number, suffix = bool(match[2]), int(match[3]), match[4]
    owned = [b for b in bounds if b["first"] <= number <= b["last"]]
    require(len(owned) == 1 and number in positions, "No unique byline for pin")
    byline = owned[0]
    start = positions[number]
    block = hit["block"]
    if heading:
        require(not suffix and byline["heading"] < block == start - 1, "Wrong preceding heading")
    else:
        end = positions[number + 1] - 1 if number < byline["last"] else byline["text_end"]
        require(start <= block <= end, "Wrong paragraph interval")
    if lines is not None:
        require(digest(lines[block - 1].encode()) == hit["sha256"], "Wrong occurrence block")
        if suffix:
            require(subdivision(lines[start:block]) == suffix, "Wrong subdivision")
    return heading, bool(suffix)


def subdivision(fragments):
    """Nearest visible label since a numbered paragraph began, for these pins only."""
    for text in reversed(fragments):
        if match := re.match(r"^\(([a-z0-9]+)\)|^([a-z])\s*\.|^Ground (\d+):", text):
            return match[1] or match[2] or "G" + match[3]
    return None


def crosscheck(grouped, register, locations, originals=None):
    source = (STUDY / "second" / "decisions.tsv").read_bytes()
    require(digest(source) == PINS_HASH, "Earlier readings differ")
    rows = list(csv.DictReader(io.StringIO(source.decode()), delimiter="\t"))
    wanted = {key for key, group in grouped.items() if any(ed["matches"] for ed in group.values())}
    require(len(rows) == len(wanted) and {r["citation"] for r in rows} == wanted, "Pin coverage")
    count = Counter()
    for row in rows:
        key = row["citation"]
        case = register[key]
        pins = row["match_pins"].split(",")
        for url, edition in grouped[key].items():
            bounds = case["variants"].get(url, case)["bylines"]
            hits = edition["matches"]
            require(len(pins) == len(hits), "Occurrence count")
            lines = None
            if originals is not None:
                from read_html import Structure
                raw = (originals / edition["receipt"]["file"]).read_bytes()
                require(digest(raw) == edition["receipt"]["sha256"], "Different original")
                page = Structure()
                page.feed(raw.decode())
                page.close()
                lines = page.lines
            for pin, hit in zip(pins, hits):
                heading, suffix = check_pin(pin, hit, bounds, locations[url], lines)
                count["all"] += 1
                count["all_subdivisions"] += suffix
                if url == case["url"]:
                    count["reference"] += 1
                    count["headings"] += heading
                    count["subdivisions"] += suffix
    require(count == dict(all=391, all_subdivisions=31, reference=320, headings=6,
                          subdivisions=27), "Different pin totals")
    return count
