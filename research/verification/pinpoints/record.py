"""Project the requested identifiers and PDF lengths from dated responses. Offline only."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass
import gzip
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urldefrag
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))
from pinpoints import (
    ATLAS, EXHIBITS, FALLBACKS, LEG, OBSERVATIONS, RESULTS, bill_copy, can_substitute,
    classify, inventory, provision_id, require, serial, summary, verified_parent,
)


def read(path):
    return json.loads(path.read_bytes())


@dataclass(frozen=True)
class Source:
    file: Path
    sha256: str
    observed: str
    effective: str
    requested: str


def available(manifests, wanted):
    """Prefer a direct request. Reuse a terminal response at its actual address."""
    files = defaultdict(list)
    for manifest in sorted(manifests):
        data = read(manifest)
        if not isinstance(data, dict):
            continue
        for row in data.values():
            if not isinstance(row, dict) or row.get("http") != 200 or row.get("failure") or not row.get("file"):
                continue
            if not (manifest.parent / row["file"]).is_file():
                continue  # Some studies retain only a projection in the repository.
            requested = row["url"]
            effective = row.get("effective") or row.get("resolved") or requested
            terminal = urldefrag(effective).url
            for key in {requested, terminal} & wanted.keys():
                # A redirect that supplies its own fragment overrides the requested
                # one. Do not infer that the browser would reach our fragment.
                if key == requested and "#" in effective:
                    continue
                files[key].append(Source(manifest.parent / row["file"], row["sha256"],
                                         row["observed"], terminal, requested))
    return {key: max(rows, key=lambda row: (row.requested == key, row.observed, row.sha256))
            for key, rows in files.items()}


class Targets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = Counter()
        self.names = Counter()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if "id" in attributes:
            self.ids[attributes["id"]] += 1
        if tag == "a" and "name" in attributes:
            self.names[attributes["name"]] += 1


def identify(ids, names, wanted, nested=()):
    result = {}
    for label in wanted:
        if ids[label] > 1:
            result[label] = "nested" if label in nested else "repeated"
        elif ids[label]:
            result[label] = "id"
        elif names[label]:
            result[label] = "name" if names[label] == 1 else "repeated"
        else:
            result[label] = "missing"
    return result


def positions(root, groups):
    """Compare the enclosing line, or the next heading after a separate anchor."""
    parents = {child: node for node in root.iter() for child in node}

    def sample(node):
        p = parents[node]
        if node.get("class") == "LegAnchorID":
            i = list(p).index(node)
            line = p[i+1] if i+1 < len(p) else node
        else:
            line = p
            while line in parents and line.tag.endswith("}span"):
                line = parents[line]
        text = " ".join(" ".join(line.itertext()).split())
        opening = text if len(text) <= 100 else text[:100].rsplit(" ", 1)[0] + "…"
        return dict(container=line.tag.split("}")[-1], opening=opening,
                    text_sha256=sha256(text.encode()).hexdigest())

    return {label: [sample(n) for n in nodes] for label, nodes in groups.items()}


def html(raw, wanted, legislation):
    if legislation:
        root = ET.fromstring(raw)
        require(root.tag == "{http://www.w3.org/1999/xhtml}html", "Expected an XHTML text")
        found = defaultdict(list)
        names = Counter()
        for node in root.iter():
            if node.get("id") in wanted:
                found[node.get("id")].append(node)
            if node.tag == "{http://www.w3.org/1999/xhtml}a" and node.get("name") in wanted:
                names[node.get("name")] += 1
        nested = {k for k, group in found.items() if len(group) > 1
                  and set(group[1:]) <= set(group[0].iter())}
        targets = identify(Counter({k: len(v) for k, v in found.items()}), names, wanted, nested)
        repeats = {k: found[k] for k, result in targets.items() if result == "repeated"}
        return targets, positions(root, repeats) if repeats else {}
    source = raw.decode("utf-8-sig")
    require(re.search(r"<html[ >\r\n]", source, re.I) and not re.search(
        r"<title[^>]*>\s*(?:Just a moment|Page not found|Access denied|Security check)", source, re.I
    ), "Check the HTML response")
    parser = Targets()
    parser.feed(source)
    parser.close()
    return identify(parser.ids, parser.names, wanted), {}


def pages(raw):
    import pypdf
    import pypdfium2

    first = len(pypdf.PdfReader(BytesIO(raw)).pages)
    with closing(pypdfium2.PdfDocument(raw)) as pdf:
        require(len(pdf) == first and first > 0, "PDF page count disagreement")
    return first


def examine(base, source, wanted):
    raw = source.file.read_bytes()
    if source.file.suffix == ".gz":
        raw = gzip.decompress(raw)
    require(sha256(raw).hexdigest() == source.sha256, "Check the response for " + base)
    record = dict(sha256=source.sha256, observed=source.observed)
    if source.effective != base:
        record["effective"] = source.effective
    if source.requested != base:
        record["via"] = source.requested
    if b"%PDF-" in raw[:1024]:
        record["pages"] = pages(raw)
    else:
        parent = provision_id(base) if base.startswith(LEG) else ""
        requested = wanted | {parent} if parent else wanted
        targets, repeated = html(raw, requested, base.startswith(LEG))
        if parent and targets[parent] in {"id", "nested", "repeated"}:
            record["provision_id"] = parent
        record["targets"] = {k: targets[k] for k in wanted}
        repeated = {k: v for k, v in repeated.items() if k in wanted}
        if repeated:
            record["repeated"] = repeated
    return record


def earlier_counts():
    """A document length in an existing study carries a weaker replay claim."""
    authority = "research/authority/evidence/receipts.json"
    data = read(ROOT / authority)
    for key, row in data["judgments"].items():
        yield data["sources"][key]["url"], dict(sha256=row["sha256"], observed=data["observed"],
                                                pages=row["pages"], register=authority)
    for register in ("research/employment/evidence/observations.json",
                     "research/validation/rules/evidence/manifest.json"):
        data = read(ROOT / register)
        for row in data["sources"].values():
            if type(row.get("pages")) is int:
                yield row["url"], dict(sha256=row["sha256"], observed=data.get("observed_utc") or data["observed"],
                                       pages=row["pages"], register=register)


def project(links, supplements):
    wanted = defaultdict(set)
    for url in links:
        base, fragment = urldefrag(url)
        wanted[base].add(unquote(fragment, errors="strict"))
    manifests = set((ROOT / "research").rglob("manifest.json"))
    for directory in supplements:
        require(directory.is_dir(), "Missing directory " + str(directory))
        manifests.update(directory.rglob("manifest.json"))
    # Some sources redirect to a different host. Only reuse its document
    # if the original request independently records the very same bytes.
    aliases = {r["url"]: r for r in read(ROOT / "docs/source-access.json")["sources"]
               if r["url"] in wanted and r.get("resolved_url") and r.get("sha256")
               and "#" not in r["resolved_url"] and r["http"] == 200}
    bills = {key: bill_copy(key) for key in wanted if bill_copy(key)}
    extra = set(bills.values()) | {r["resolved_url"] for r in aliases.values()}
    files = available(manifests, {**wanted, **dict.fromkeys(extra)})
    for url, row in aliases.items():
        dest = row["resolved_url"]
        if url not in files and dest in files and files[dest].sha256 == row["sha256"]:
            files[url] = Source(files[dest].file, row["sha256"], row["checked_utc"], dest, url)
    records = {base: row for base, row in earlier_counts() if base in wanted}
    for base, source in sorted(files.items()):
        if base not in wanted:
            continue
        try:
            row = examine(base, source, wanted[base])
        except Exception as error:
            raise ValueError("Revisit " + base) from error
        if base in records:
            require(records[base]["pages"] == row["pages"], "Existing page count disagrees " + base)
        records[base] = row
    for base, download in bills.items():
        if base not in records and download in files:
            record = examine(download, files[download], wanted[base])
            records[base] = dict(record, alternative=download)
    return records


def extend(links, supplements, previous, digest):
    """Keep frozen observations when only a subset of the original files is available."""
    require(sha256(serial(previous)).hexdigest() == digest, "Previous observations changed")
    wanted = defaultdict(set)
    for url in links:
        base, fragment = urldefrag(url)
        wanted[base].add(unquote(fragment, errors="strict"))
    require(previous.keys() <= wanted.keys(), "Missing previously observed address")
    revisit = wanted.keys() - previous.keys()
    for base, row in previous.items():
        if "register" in row:
            revisit.add(base)
        if "targets" in row:
            old = set(row["targets"])
            require(old <= wanted[base], "Missing previously observed target " + base)
            if old < wanted[base]:
                revisit.add(base)
    records = previous.copy()
    new = project([u for u in links if urldefrag(u).url in revisit], supplements)
    for base, row in new.items():
        if base in previous:
            old = previous[base]
            require(row["sha256"] == old["sha256"], "Different document " + base)
            if "register" in old:
                require(row.get("pages") == old["pages"], "Different page count " + base)
                if "register" in row:
                    continue
            else:
                require(old["targets"].items() <= row.get("targets", {}).items()
                        and old.get("repeated", {}).items() <= row.get("repeated", {}).items()
                        and all(row.get(k) == old.get(k) for k in ("alternative", "provision_id")),
                        "Changed target evidence " + base)
                # Same bytes, newly inspected identifiers. Keep the original receipt.
                row = {**old, "targets": row["targets"]}
                if new[base].get("repeated"):
                    row["repeated"] = new[base]["repeated"]
        records[base] = row
    for base in revisit & previous.keys():
        if "targets" in previous[base]:
            require(set(records[base]["targets"]) == wanted[base], "Supply the original copy " + base)
    return records


def proposed(links, records):
    """Prepare provision fallbacks only for exact responses on the three templates."""
    changes = {}
    for url, uses in sorted(links.items()):
        if url in EXHIBITS or classify(url, records) != "missing":
            continue
        base = urldefrag(url).url
        require(verified_parent(url, records) and all(
            can_substitute(route, url) and role != "publisher" for route, role in uses),
            "Check this citation separately " + url)
        changes[url] = base
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=ROOT / "site")
    parser.add_argument("--supplement", type=Path, action="append", default=[])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--extend", action="store_true",
                      help="Write additional observations, preserving existing checked editions")
    mode.add_argument("--propose", action="store_true")
    args = parser.parse_args()
    links = inventory(args.site)
    if args.extend:
        records = extend(links, args.supplement, json.loads(gzip.decompress(OBSERVATIONS.read_bytes())),
                         read(RESULTS)["observations_sha256"])
    else:
        records = project(links, args.supplement)
    if OBSERVATIONS.exists():
        previous = json.loads(gzip.decompress(OBSERVATIONS.read_bytes()))
        dropped = sorted({urldefrag(url).url for url in links} & (previous.keys() - records.keys()))
        require(not dropped, f"Missing {len(dropped)} previous observations. Check supplements. {dropped[:2]}")
    if args.propose:
        changes = proposed(links, records)
        previous = read(FALLBACKS)
        require(set(previous) <= set(changes), "Existing fallback disappeared. Check the capture set.")
        print("New proposals:", len(changes) - len(previous))
        for key in sorted(set(changes) - set(previous)):
            print(key)
        if previous != changes:
            FALLBACKS.write_bytes(serial(changes))
        return
    result = summary(links, records, read(FALLBACKS), read(ATLAS))
    if args.write or args.extend:
        OBSERVATIONS.write_bytes(gzip.compress(serial(records), mtime=0))
        RESULTS.write_bytes(serial(result))
    require(serial(records) == gzip.decompress(OBSERVATIONS.read_bytes()), "Compare the observed responses")
    require(serial(result) == RESULTS.read_bytes(), "External links changed")
    print(len(records), "responses or earlier records", dict(sorted(result["distinct"].items())))


if __name__ == "__main__":
    main()
