"""Offline comparison of the delivered paragraphs and the complete dated files."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import gzip
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import navigation
from routes import HERE, BASE, DATE, selection, routes, existing, remaining

REPO = HERE.parents[2]
DC = "{http://purl.org/dc/elements/1.1/}"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
LEVELS = {LEG + "P" + str(i) for i in range(1, 8)}
ORIGIN = BASE.replace("https:", "http:")


def require(condition, label):
    if not condition:
        raise ValueError(label)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sealed():
    for file in ("protocol", "extension", "follow", "continuation"):
        for line in (HERE / (file + ".sha256")).read_text().splitlines():
            digest, name = line.split()
            require(sha256((HERE / name).read_bytes()).hexdigest() == digest,
                    "Selection or protocol changed: " + name)


def request(address):
    return BASE + address + "/" + DATE + "/data.xml"


def identifier(url):
    require(url.startswith(BASE) and url.endswith("/" + DATE + "/data.xml"), "Bad dated request")
    return ORIGIN + url[len(BASE):-len("/data.xml")]


def extension():
    for group in read(HERE / "extension.json"):
        def urls(key):
            return [request((group["prefix"] + "/" + part).rstrip("/")) for part in group[key]]
        shared, contexts, guesses = map(urls, ("shared", "parents", "other"))
        for i, url in enumerate(shared):
            guesses_here = guesses[i:i+1] if len(shared) > 1 else guesses
            yield group["title"], {"DocumentURI": url, "context-1": contexts[0],
                                   "context-2": contexts[1],
                                   **{f"other-{j}": u for j, u in enumerate(guesses_here, 1)}}


def expected_outer():
    return [request((group["prefix"] + "/" + part).rstrip("/"))
            for group in read(HERE / "extension.json")
            for k in ("shared", "parents", "other") for part in group[k]]


def receipts(directory, urls):
    ledger = read(directory / "manifest.json")
    require(len(ledger) == len(urls) == len(set(urls)), "Check request count in " + directory.name)
    for index, url in enumerate(urls, 1):
        name = f"{index}.xml"
        record = ledger[name]
        check_chain(record, url)
        require(record.get("file", name + ".gz") == name + ".gz", "Unexpected saved filename")
        yield url, (directory, record)


def check_chain(record, url):
    chain = record["chain"]
    require(chain and record["url"] == url == chain[0]["url"], "Unexpected original request")
    require(record["effective"] == chain[-1]["url"] and
            record["http"] == chain[-1]["http"] and record["observed"] == chain[-1]["observed"],
            "Inconsistent final hop")
    for i, hop in enumerate(chain):
        require(hop["url"].startswith(BASE) and (i == len(chain)-1 or 300 <= hop["http"] < 400),
                "Unexpected redirect")
        when = datetime.fromisoformat(hop["observed"])
        require(when.utcoffset() is not None, "Undated request")
    if record["http"] == 200:
        require("file" in record and "failure" not in record, "Missing response bytes")
    else:
        require(record.get("failure") and "file" not in record and "sha256" not in record,
                "Non-success must be marked and kept separate")


def norm(text):
    return " ".join(text.split())


def transcription(node):
    """Present the numbered entry on its own, preserving subordinate clauses."""
    def blocks(parent, depth):
        for child in parent:
            if child.tag in LEVELS:
                yield from blocks(child, depth+1)
            elif child.tag == LEG+"Pnumber":
                if depth:
                    yield {"depth": depth, "mark": norm("".join(child.itertext()))}
            elif child.tag == LEG+"Text":
                yield {"depth": depth, "words": norm("".join(child.itertext()))}
            else:
                yield from blocks(child, depth)
    return list(blocks(node, 0))


def witness(node, parents):
    numbers = node.findall(LEG + "Pnumber")
    require(len(numbers) == 1, "Unnumbered or ambiguous numbered node")
    number, = numbers
    # Keep inline text joined and put a boundary between structural children.
    # Unlike a stripped-text search, this includes subordinate lists and quotations.
    text = norm(" ".join("".join(child.itertext()) for child in node if child is not number))
    chain = []
    ancestor = node
    while ancestor in parents:
        ancestor = parents[ancestor]
        if ancestor.get("DocumentURI") and ancestor.tag not in (LEG+"Legislation", LEG+"Body"):
            chain.append(ancestor.get("DocumentURI"))
    return dict(level=node.tag[len(LEG):], number=norm("".join(number.itertext())), id=node.get("id"),
                IdURI=node.get("IdURI"), DocumentURI=node.get("DocumentURI"),
                text=text, ancestry=chain, lines=transcription(node))


def occurrences(root, targets):
    parents = {c: e for e in root.iter() for c in e}
    result = {uri: [] for uri in targets}
    for node in root.iter():
        if node.tag in LEVELS and node.get("DocumentURI") in result:
            result[node.get("DocumentURI")].append(witness(node, parents))
    return result


def signature(row):
    return row["level"], row["number"], row["text"]


def abbreviated(row):
    text = row["text"]
    visible = "".join(block.get("words", block.get("mark")) for block in row["lines"])
    require("".join(visible.split()) == "".join(text.split()), "Transcription lost words")
    return {**{k: v for k, v in row.items() if k not in ("text", "ancestry")},
            "opening": text if len(text) <= 140 else text[:136].rsplit(" ", 1)[0] + "…",
            "digest": sha256(text.encode()).hexdigest(), "ancestry": row["ancestry"]}


def compare(full, returned):
    """Match text AND number. Preserve repeated identical witnesses and their order."""
    expected = list(map(signature, full))
    received = list(map(signature, returned))
    matches = [[i for i, item in enumerate(expected, 1) if item == candidate] for candidate in received]
    if received == expected:
        outcome = "complete"
    elif not received:
        outcome = "absent"
    elif any(not coords for coords in matches):
        outcome = "different"
    elif len(matches) == 1:
        outcome = "ambiguous" if len(matches[0]) > 1 else (
            "first" if matches[0] == [1] else "last" if matches[0] == [len(full)] else "middle")
    else:
        outcome = "other sequence"
    return {"outcome": outcome, "matches": matches, "received": len(received)}


def requested(record, directory, target, full):
    url = record["url"]
    result = dict(url=url, status=record["http"], observed=record["observed"])
    if record.get("effective", url) != url:
        result["effective"] = record["effective"]
    if record["http"] != 200:
        result.update(outcome="unavailable", received=None, matches=[])
        return result, []
    file = directory / record["file"]
    data = gzip.decompress(file.read_bytes())
    require(sha256(data).hexdigest() == record["sha256"], "Changed capture " + str(file))
    root = ET.fromstring(data)
    ids = root.findall(".//" + DC + "identifier")
    require(root.tag == LEG + "Legislation" and len(ids) == 1 and ids[0].text, "Missing identifier")
    declared = ids[0].text
    next_links = [e.get("href") for e in root.findall(".//{*}link[@rel='next']")]
    previous = [e.get("href") for e in root.findall(".//{*}link[@rel='prev']")]
    rows = occurrences(root, {target, declared})
    returned = rows[target]
    result.update(archive=str(file.relative_to(REPO)), identifier=declared,
                  matches_request=declared == identifier(url), modified=root.findtext(".//" + DC + "modified"),
                  valid=root.findtext(".//{http://purl.org/dc/terms/}valid"),
                  following=next_links, previous=previous, next_is_self=identifier(url) in next_links,
                  **compare(full, returned))
    # A response can carry words at a different address. Retain that possible counterexample.
    if target != declared and not returned:
        result["at_declared_address"] = [abbreviated(n) for n in rows[declared]]
        result["text_at_declared_address"] = compare(full, rows[declared])
    result["ancestors"] = [n["ancestry"] for n in returned]
    result["context_matches"] = [
        [i for i in coords if set(full[i-1]["ancestry"]) & set(actual["ancestry"]) and
         full[i-1]["ancestry"][:1] == actual["ancestry"][:1]]
        for coords, actual in zip(result["matches"], returned, strict=True)
    ]
    if result["outcome"] in ("different", "other sequence"):
        result["returned"] = [abbreviated(n) for n in returned]
    return result, returned


def references(requests):
    targets = set()
    for group in requests:
        targets.add(identifier(group["DocumentURI"]))
        if "neighbour" in group:
            targets.add(identifier(group["neighbour"]))
    result, dates = {}, {}
    for item in read(REPO / "data/analysis.json")["summary"]:
        instrument = item["id"]
        wanted = {url for url in targets if url.startswith(ORIGIN + instrument + "/")}
        if not wanted:
            continue
        file = REPO / "data/raw" / (instrument.replace("/", "-") + ".xml.gz")
        data = gzip.decompress(file.read_bytes())
        root = ET.fromstring(data)
        require(root.get("DocumentURI") == ORIGIN + instrument + "/" + DATE and
                sha256(data).hexdigest() == item["sha256"], "Wrong instrument or edition")
        dates[instrument] = {"modified": root.findtext(".//" + DC + "modified"),
                             "valid": root.findtext(".//{http://purl.org/dc/terms/}valid"),
                             "sha256": item["sha256"]}
        result.update(occurrences(root, wanted))
    require(set(result) == targets and all(result.values()), "Not all target addresses found")
    return result, dates


def validate_selection(selected, extra, reference):
    cases = read(HERE.parent / "repeated/results.json")["cases"]
    groups = {row["occurrences"][0]["DocumentURI"]: row for row in cases}
    inside = [row["DocumentURI"] for row in selected]
    outside = [identifier(group["DocumentURI"]) for title, group in extra]
    require(len(inside) == 18 and len(outside) == 5 and len(groups) == len(cases) == 23 and
            set(inside + outside) == set(groups), "Incomplete comparison with the full census")
    for uri, row in groups.items():
        require((uri in inside) == (row["p1"] == "one_p1"), "Unexpected family")
        require([n["number"] for n in reference[uri]] == [n["number"] for n in row["occurrences"]],
                "Independent numbered sequence mismatch")
    for row in selected:
        uri = row["DocumentURI"]
        entries = reference[uri]
        require([n["number"] for n in entries] == row["labels"] and
                all(row[k] == n[k] for n in entries for k in ["id", "IdURI", "DocumentURI"]),
                "Selected numbers and identities must agree with the whole file")
        require(all(row[k] in n["ancestry"] for n in entries for k in ("p1", "parent")),
                "Selected parent is not shared")
        neighbours = reference[row["neighbour"]]
        require(groups[uri]["neighbour"]["DocumentURI"] == row["neighbour"] and
                [n["number"] for n in neighbours] == [row["neighbour_label"]], "Neighbour mismatch")


def study_group(group, recorded, reference, title=None):
    target = identifier(group["DocumentURI"])
    full = reference[target]
    collected, replies = {}, {}
    for role, url in group.items():
        directory, record = recorded[url]
        require(record["url"] == url, "Wrong route " + role)
        desired = identifier(url) if role == "neighbour" else target
        replies[role], collected[role] = requested(record, directory, desired, reference[desired])
    report = {"address": target, "original": [abbreviated(n) for n in full], "routes": replies}
    if title:
        report["title"] = title
        if all(n["DocumentURI"] == target and n["level"] == "P1" for n in full):
            report["contexts"] = [compare(full, collected[role]) for role in ("context-1", "context-2")]
        else:
            report["contexts"] = [compare(full, collected["context-1"] + collected["context-2"])]
    return report


def distribution(series, key):
    return dict(sorted(Counter(row[key] for row in series).items()))


def summarise(cases, family, dates):
    unique = {row["url"]: row for case in cases for row in case["routes"].values()}
    narrow = [case["routes"]["DocumentURI"] for case in cases]
    changes = {"valid": set(), "modified": set()}
    for entry in unique.values():
        if entry["status"] != 200:
            continue
        key = "/".join(entry["url"][len(BASE):].split("/")[:3])
        for tag in changes:
            if entry[tag] != dates[key][tag]:
                changes[tag].add(key)
    stops = Counter()
    for case in cases:
        steps = case["navigation"]
        stops[steps["stop"] + ("-" + str(steps["period"]) if steps["stop"] == "cycle" else "")] += 1
    summary = {"groups": len(cases), "addresses": len(unique),
               "original_occurrences": sum(len(case["original"]) for case in cases),
               "narrow_occurrences": sum(row["received"] or 0 for row in narrow),
               "narrow": distribution(narrow, "outcome"),
               "next_is_self": sum(bool(row.get("next_is_self")) for row in narrow),
               "status": {str(k): v for k, v in distribution(unique.values(), "status").items()},
               "successful_identifier_mismatch": [r["url"] for r in unique.values()
                                                    if r.get("matches_request") is False],
               "compared_with_full_files": {k: sorted(v) for k, v in changes.items()},
               "navigation": dict(sorted(stops.items()))}
    if family == "inner":
        for role in ("parent", "p1", "neighbour"):
            rows = [case["routes"][role] for case in cases]
            summary[role] = {"per_group": distribution(rows, "outcome"),
                             "distinct": distribution({r["url"]: r for r in rows}.values(), "outcome")}
        summary["spelling"] = distribution([record for case in cases for role, record in
                                             case["routes"].items() if role.startswith("spelling-")], "status")
        summary["spelling"] = {str(k): v for k, v in summary["spelling"].items()}
    else:
        summary["both_contexts"] = sum(all(o["outcome"] == "complete" for o in case["contexts"])
                                       for case in cases)
        alt = [r for case in cases for k, r in case["routes"].items() if k.startswith("other-")]
        summary["other"] = {str(k): v for k, v in distribution(alt, "status").items()}
    return summary


def continue_once(rows):
    limited = [row for row in rows if row["navigation"]["stop"] == "limit"]
    require(len(limited) == 1 and limited[0]["address"].endswith("/rule/65.11/2/b/" + DATE),
            "Revisit the follow-up selection")
    path = limited[0]["navigation"]
    link = path["next"]
    folder = HERE / "continuation"
    record = read(folder / "manifest.json")["link5.xml"]
    require(record["url"] == link.replace("http:", "https:", 1) + "/data.xml",
            "Unexpected follow-up address")
    body = navigation.open_record(folder, record)
    require(record["http"] == 200 and body.findtext(".//"+DC+"identifier") == link,
            "Unexpected follow-up body")
    next_uri = navigation.next_step(body)
    return {"url": record["url"], "chain": path["path"] + [link], "next": next_uri,
            "back_to_start": next_uri == path["path"][0]}


def study():
    sealed()
    selected, extra = selection(), list(extension())
    inside = list(map(routes, selected))
    reference, dates = references(inside + [options for title, options in extra])
    validate_selection(selected, extra, reference)
    recorded = dict(existing())
    recorded.update(receipts(HERE / "evidence", remaining()))
    recorded.update(receipts(HERE / "outer", expected_outer()))
    main = [study_group(options, recorded, reference) for options in inside]
    other = [study_group(options, recorded, reference, title) for title, options in extra]
    directory = HERE / "navigation"
    ledger = read(directory / "manifest.json")
    paths = [ledger[str(i) + ".xml"]["url"] for i in range(1, len(ledger)+1)]
    require(len(paths) == 10 and not set(paths).intersection(recorded), "Unexpected navigation sample")
    navigation.attach(main + other, recorded, dict(receipts(directory, paths)))
    return {"requested_date": DATE, "whole_files": dates,
            "summary": {"inner": summarise(main, "inner", dates), "after_discovery": summarise(main[1:], "inner", dates),
                        "outer": summarise(other, "outer", dates)},
            "inner": main, "outer": other, "follow_up": continue_once(main+other)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    results = study()
    target = HERE / "results.json"
    if args.write:
        target.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    require(read(target) == results, "Published comparison has changed")
    print(json.dumps(results["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
