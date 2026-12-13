"""Recount canonical and XML links in a closed set of saved HTML heads, offline."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[3]
HOST = "www.legislation.gov.uk"
ORIGIN = "https://" + HOST
SELECTION = "867a7fdfe93c49df0456020eeec80e451366f3f6ae65f5c001a59fce9f256a86"
RECEIPTS = "53e10458d4f8b13993a08febb1d4eb222eb5a88eb3549bfe6c7188ec49016a6d"
PRIMARY = "bf4b2cec284727b33bec0437c0e47d5633aebcface2e7735b93ee5fb714b57a3"
EDITION = re.compile(r"/(\d{4}-\d\d-\d\d|enacted|made|original)(?=/welsh$|$)")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(data, digest, label):
    require(sha256(data).hexdigest() == digest, f"Digest mismatch for {label}")
    return data


class EndHead(Exception):
    pass


class Head(HTMLParser):
    """Read only link elements in the head. Body markup can contain named HTML entities."""
    def __init__(self, data):
        super().__init__()
        self.inside = False
        self.canonical = self.xml = None
        try:
            self.feed(data.decode("utf-8"))
        except EndHead:
            return
        raise ValueError("Missing complete head")

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            require(not self.inside, "Repeated head")
            self.inside = True
        if not self.inside or tag != "link":
            return
        fields = dict(attrs)
        require(len(fields) == len(attrs), "Repeated link attribute")
        rel = (fields.get("rel") or "").lower().split()
        href = fields.get("href")
        if "canonical" in rel:
            require(href and self.canonical is None, "Ambiguous or empty canonical")
            self.canonical = href
        if "alternate" in rel and fields.get("type") == "application/xml":
            require(href and self.xml is None, "Ambiguous or empty XML alternate")
            self.xml = href

    def handle_endtag(self, tag):
        if tag == "head" and self.inside:
            raise EndHead


def classify(path, head):
    """Distinguish the host from the choice to keep or omit an edition segment."""
    edition = EDITION.search(path)
    route = "plain"
    candidates = {"unchanged": path}
    if edition:
        route = "dated" if edition[1][0].isdigit() else edition[1]
        if path.endswith("/welsh"):
            route += "-welsh"
        candidates = {"retained": path, "omitted": path[:edition.start()] + path[edition.end():]}
    for kind in ("resources", "changes", "notes"):
        if kind in path.split("/"):
            route = kind
            break

    xml = "absent"
    if head.xml is not None:
        if head.xml == path + "/data.xml":
            xml = "same-path"
        elif route == "resources" and head.xml == path.replace("/resources", "") + "/data.xml":
            xml = "without-resources"
        else:
            xml = "other"

    result = dict(route=route, xml=xml, canonical="absent")
    if head.canonical is None:
        return result
    link = urlsplit(head.canonical)
    result.update(canonical="other", canonical_path=link.path)
    for version, base in candidates.items():
        if link.hostname == HOST and head.canonical == ORIGIN + base:
            result.update(canonical="official", edition=version)
        elif (base.startswith("/ni") and link.hostname != HOST
              and head.canonical == ORIGIN + base[3:]):
            result.update(canonical="deleted-/ni", edition=version,
                          host_extension=link.hostname.removeprefix(HOST))
    return result


def recorded_route(row):
    require(row["http"] == 200 and "failure" not in row, "Expected successful receipt")
    require(row["observed"].endswith("+00:00"), "Expected UTC observation time")
    effective = row.get("effective", row["url"])
    if "chain" in row:
        chain = row["chain"]
        require(chain and chain[0]["url"] == row["url"]
                and chain[-1] == dict(url=effective, http=200, observed=row["observed"]),
                "Chain does not match receipt")
    for address in (row["url"], effective):
        parts = urlsplit(address)
        require(parts.hostname == HOST and parts.netloc == HOST and parts.scheme == "https"
                and address == parts.geturl(), "Unexpected recorded address")
    return effective.removeprefix(ORIGIN).partition("#")[0]


def observations():
    selection = json.loads(pinned((HERE / "inputs.json").read_bytes(), SELECTION, "selection"))
    primary = HERE.parent / "evidence/manifest.json"
    main = json.loads(pinned(primary.read_bytes(), PRIMARY, "primary manifest"))
    main_routes = {r["url"].removeprefix(ORIGIN): r["sha256"] for r in main.values()}
    main_digests = set(main_routes.values())
    rows = []
    for folder, keys in selection.items():
        directory = RESEARCH / folder
        manifest = json.loads((directory / "manifest.json").read_bytes())
        for key in keys:
            rows.append((directory, key, manifest[key]))
    encoded = json.dumps([r for _, _, r in rows], sort_keys=True, separators=(",", ":")).encode()
    pinned(encoded, RECEIPTS, "selected manifest records")
    for directory, key, row in rows:
        require(row["file"] == key + ".gz", "Unexpected file name")
        file = directory / row["file"]
        body = pinned(gzip.decompress(file.read_bytes()), row["sha256"], file)
        route = recorded_route(row)
        path = urlsplit(route).path
        group = "nisr" if directory == HERE / "nisr" else "archive"
        if row["sha256"] in main_digests or route in main_routes:
            require(main_routes.get(route) == row["sha256"], "Partial overlap with primary set")
            group = "overlap"
        yield dict(group=group, file=str(file.relative_to(RESEARCH)), sha256=row["sha256"],
                   observed=row["observed"], chain_steps=len(row.get("chain", [])),
                   request=row["url"].removeprefix(ORIGIN), route_key=route,
                   series=path.split("/")[1], **classify(path, Head(body)))


def tabulate(rows, key):
    groups = defaultdict(Counter)
    for r in rows:
        groups[r[key]][r["canonical"]] += 1
    return groups


def summary(rows):
    repeats = defaultdict(list)
    for row in rows:
        repeats[row["route_key"]].append(row)
    unique = [group[0] for group in repeats.values()]
    return dict(
        captures=len(rows), routes=len(repeats), bodies=len({r["sha256"] for r in rows}),
        first_utc=min(r["observed"] for r in rows), last_utc=max(r["observed"] for r in rows),
        chains=Counter(r["chain_steps"] for r in rows),
        by_initial_segment=tabulate(rows, "series"), by_route=tabulate(rows, "route"),
        canonical=Counter(r["canonical"] for r in rows),
        edition_in_canonical=Counter(r["edition"] for r in rows if "edition" in r),
        canonical_once_per_route=Counter(r["canonical"] for r in unique),
        xml=Counter(r["xml"] for r in rows),
        repeats={route: dict(captures=len(group), bodies=len({r["sha256"] for r in group}),
                             observed=sorted(r["observed"] for r in group))
                 for route, group in repeats.items() if len(group) > 1},
        ni_paths=[r for r in rows if r["route_key"].startswith("/ni")],
    )


def study(rows):
    archive = [r for r in rows if r["group"] == "archive"]
    matched = [r for r in archive if re.fullmatch(r"/[a-z]+/2025/\d+/enacted(?:/welsh)?", r["route_key"])]
    return dict(archive=summary(archive), whole_2025_enacted=tabulate(matched, "series"),
                whole_2025_instruments=len({r["route_key"].removesuffix("/welsh") for r in matched}),
                nisr=summary([r for r in rows if r["group"] == "nisr"]),
                excluded_overlap=[r["file"] for r in rows if r["group"] == "overlap"])


def serial(obj):
    return json.dumps(obj, indent=2, sort_keys=True) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", action="store_true", help="Print per-capture evidence as JSON")
    args = parser.parse_args()
    records = list(observations())
    output = serial(study(records))
    require(output.encode() == (HERE / "results.json").read_bytes(), "Results changed")
    if args.rows:
        print(serial(records), end="")
    else:
        print(f"Verified {len(records)} archived responses and reproduced results.json offline.")
