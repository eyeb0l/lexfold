"""Check the direction study offline, or replay it on the frozen Court documents."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
import csv
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
try:
    import copies
    from editions import verify_editions as editions
    from phrases import movement, read
finally:
    del sys.path[:2]

require, integer, canonical = editions.require, editions.integer, editions.canonical
KNOWN = "[2026] UKSC 13"
CONTROL = "[2024] UKSC 24"
PROJECTION = "edfce1c4bc6704e7ecfa5d707bccf345e5ca5f037723dd9d14d5ea79372383df"
ALTERNATES = "82d88409aa2f123e4eadd7eab050cb2f2a6ac5aba8dc1bc1b601b600cf5422ae"
STUDY = {
    "protocol": "b9d3d7144a5d8a281a1d9b5633ee9a47e6dd4fec31ad07ee5f788012735621b6",
    "supplement": "9f03ad40bed51b99060ba20ee38e657eaf94ad7bac5b91d3a4bb874d774a6ea7",
    "readings": "f7a63c327521816d16275ec4fb377a0ae31bc544a5fb7557d4626f9fc143629d",
    "review": "647042c8b5c7e60cd19642b3f4451b02bc7744050d166820ca39d3d662b3d14b",
}
STREAMS = ("html", "pdfium", "pypdf")
OUTCOMES = ("as_stated", "same", "opposite", "absent")


def frame():
    cases, previous = editions.frame()
    records = editions.unpack((editions.HERE / "observations.json.xz").read_bytes())
    editions.verify(cases, previous, records)
    for name in ("protocol", "supplement"):
        text = (HERE / f"{name}.md").read_bytes()
        digest = sha256(text).hexdigest()
        require(digest == STUDY[name] and (HERE / f"{name}.sha256").read_bytes()
                == f"{digest}  {name}.md\n".encode(), "Study plan changed")
    return cases, records


def check_stream(data, low, high):
    """Positions refer to normalised text. Blocks and physical pages start at one."""
    primary, tails, count, reverse = data
    integer(count)
    # A direction can be shared by two matches in different grammars.
    require(count >= max(len(primary) + len(tails), len(reverse)), "Unaccounted directions")
    for hits, rev in ((primary, False), (reverse, True)):
        prev, place = -1, low
        for start, a, z, code, quote in hits:
            integer(start, a, z)
            require(prev < start and place <= a <= z <= high and type(quote) is bool,
                    "Invalid phrase coordinate or quotation marker")
            read(code, rev)
            prev, place = start, z
    prev, place = 0, low
    for end, loc in tails:
        integer(end, loc)
        require(prev < end and place <= loc <= high, "Invalid numeric tail")
        prev, place = end, loc


def gap_map(gaps, size):
    result = {}
    previous = 0
    for j, breaks in gaps:
        integer(j)
        require(previous < j <= size and breaks and set(breaks) <= {"digits", "direction", "label"},
                "Unexpected PDF omission")
        result[j] = breaks
        previous = j
    return result


def align(n, streams, gaps, reverse):
    """Retain both PDF readings. An extraction failure is never silently promoted to a hit."""
    i = 3 if reverse else 0
    web, paper, other = (s[i] for s in streams)
    omitted = gap_map(gaps[int(reverse)], len(paper))
    require(len(web) == len(paper) == len(other) + len(omitted), "Unpaired phrases")
    extra = iter(other)
    for j, (h, p) in enumerate(zip(web, paper, strict=True), 1):
        q = None if j in omitted else next(extra)
        if q:
            require(q[1:3] == p[1:3] and q[4] == p[4]
                    and q[3].replace(" ", "") == p[3].replace(" ", ""), "PDF readings diverge")
        hl, ht, hd = read(h[3], reverse)
        pl, pt, pd = read(p[3], reverse)
        require((hl, hd, h[4]) == (pl, pd, p[4]), "Changed label, direction or quotation")
        if ht == pt:
            require(h[3].replace(" ", "") == p[3].replace(" ", ""), "Changed list")
        yield dict(source=n, ordinal=j, html=ht, pdfium=pt, pypdf=pt if q else [],
                   direction=hd, block=h[1], pages=p[1:3], quote=h[4], gaps=omitted.get(j, []),
                   edition_space=ht == pt and h[3] != p[3], reader_space=bool(q and p[3] != q[3]),
                   code=h[3], pdf_code=p[3], other_code=q[3] if q else "")


def study_case(case, book, evidence):
    cite = case["html"]["citation"]
    require(evidence["citation"] == cite == book["citation"], "Different case")
    prefix = f"{cite[3:5]}.{cite.split()[-1]}"
    spans = book["passages"]
    rows = dict(primary=[], reverse=[])
    tails, directions, outside = [], Counter(), Counter()
    prior = 0
    for n, h, p, q, gaps in evidence["spans"]:
        integer(n)
        require(prior < n <= len(spans), "Span out of order")
        prior = n
        block, first, last = spans[n - 1][:3]
        top = spans[n][0] - 1 if n < len(spans) else case["article"]["blocks"]
        check_stream(h, block, top)
        check_stream(p, first, last)
        check_stream(q, first, last)
        require(h[2] == p[2] > 0 and len(h[1]) == len(p[1]) and len(gaps) == 2,
                "Web and PDF coverage differs")
        for key, stream in zip(STREAMS, (h, p, q), strict=True):
            directions[key] += stream[2]
            outside[key] += len(stream[1])
        for k, (_, b) in enumerate(h[1], 1):
            tails.append(dict(span=f"{prefix}.{n}", ordinal=k, block=b, page=p[1][k-1][1]))
        for name in rows:
            for row in align(n, (h, p, q), gaps, name == "reverse"):
                row["id"] = f"{prefix}.{n}.{row['ordinal']}"
                row["citation"] = cite
                row["last"] = len(spans)
                if row["html"] != row["pdfium"]:
                    require(len(spans[n-1]) == 7, "Mismatch outside an edition difference")
                rows[name].append(row)
    selected = []
    for row in rows["primary"]:
        if [row["source"], row["ordinal"]] in evidence["forward"]:
            require(row["direction"] == "below", "Unexpected direction in follow-up")
            selected.append([row["source"], row["ordinal"]])
            row["forward"] = True
    require(canonical(selected) == canonical(evidence["forward"]), "Unmatched follow-up")
    sources = dict(citation=cite, html=case["html"]["url"], pdf=case["pdf"]["url"],
                   paragraphs=len(spans), primary=len(rows["primary"]), reverse=len(rows["reverse"]))
    if cite == CONTROL:
        witnesses = evidence["headings"]
        require([w[:2] for w in witnesses] == [[2, 52], [3, 52], [4, 52], [5, 53], [6, 54], [16, 58]],
                "Statutory heading control changed")
        for number, n, offset, block, page in witnesses:
            integer(number, n, offset, block, page)
            start, low, high, size, _ = spans[n-1]
            require(0 <= offset < size and start <= block < spans[n][0] and low <= page <= high,
                    "Heading outside target")
        sources["headings"] = witnesses
    return dict(sources=sources, directions=directions, outside=outside, tails=tails, **rows)


def outcomes(row, stream):
    return [movement(row["source"], number, row["last"], row["direction"]) for number in row[stream]]


def numbers(rows, stream):
    included = [r for r in rows if r[stream]]
    tally = Counter(o for r in included for o in outcomes(r, stream))
    pairs = {(r["citation"], r["source"], t) for r in included for t in r[stream]}
    return dict(judgments=len({r["citation"] for r in included}), phrases=len(included),
                multiple=sum(len(r[stream]) > 1 for r in included),
                above=sum(r["direction"] == "above" for r in included),
                below=sum(r["direction"] == "below" for r in included),
                numbers=sum(tally.values()), pairs=len(pairs),
                flagged=sum(set(outcomes(r, stream)) != {"as_stated"} for r in included),
                **{kind: tally[kind] for kind in OUTCOMES})


def tabulate(rows):
    changes = [r for r in rows if r["html"] != r["pdfium"]]
    misses = [r for r in rows if r["gaps"]]
    return dict(**{key: numbers(rows, key) for key in STREAMS},
                edition_changes=len(changes), judgments_changed=len({r["citation"] for r in changes}),
                edition_spacing=sum(r["edition_space"] for r in rows),
                reader_spacing=sum(r["reader_space"] for r in rows),
                reader_missing=len(misses),
                missing_spans=len({(r["citation"], r["source"]) for r in misses}),
                reader_breaks=dict(Counter(b for r in misses for b in r["gaps"])))


def summarise(cases, readings, review):
    primary = [r for c in cases for r in c["primary"]]
    reverse = [r for c in cases for r in c["reverse"]]
    first = [c["primary"][0] for c in cases if c["primary"]]
    quoted = [r for r in primary if r["quote"]]
    return dict(
        judgments=len(cases), paragraphs=sum(c["sources"]["paragraphs"] for c in cases),
        directions={k: sum(c["directions"][k] for c in cases) for k in STREAMS},
        unmatched_tails={k: sum(c["outside"][k] for c in cases) for k in STREAMS},
        primary=tabulate(primary), reverse=tabulate(reverse),
        first=dict(phrases=len(first), numbers=sum(len(r["html"]) for r in first),
                   outcomes=dict(Counter(readings[r["id"]]["result"] for r in first))),
        quotation=dict(phrases=len(quoted),
                       external=sum(r["id"] in review["external"] for r in quoted),
                       insertion=sum(r["id"] in review["insertion"] for r in quoted)),
        forward=sum(bool(r.get("forward")) for r in primary),
        tails=dict(Counter(t["type"] for c in cases for t in c["tails"])),
    )


def audit(cases, readings, review):
    """Make the selection independently of the readers' answers."""
    primary = [r for c in cases for r in c["primary"]]
    reverse = [r for c in cases for r in c["reverse"]]
    selected = [c["primary"][0]["id"] for c in cases if c["primary"]]
    require(selected == list(readings), "First-phrase reading moved or missing")
    external, insertion = set(review["external"]), set(review["insertion"])
    require(external.isdisjoint(insertion)
            and external | insertion == {r["id"] for r in primary if r["quote"]},
            "Incomplete quotation review")
    equal = {r["id"] for r in primary if "same" in outcomes(r, "html")}
    require(equal == set(review["equal"]), "Missing same-paragraph reading")
    for key, answer in readings.items():
        require(answer["result"] in {"supported", "partial", "uncertain", "wrong", "external"}
                and answer["reason"].strip() and (key in external) == (answer["result"] == "external"),
                "Missing or inconsistent reading")
    require(set(review["forward"]) == {r["id"] for r in primary if r.get("forward")}
            and set(review["reverse"]) == {r["id"] for r in reverse}, "Unreviewed supplement")
    exceptions = [(s, k) for k, spans in review["tails"].items() for s in spans]
    labels = dict(exceptions)
    tails = [t for c in cases for t in c["tails"]]
    require(len(labels) == len(exceptions) and labels.keys() <= {t["span"] for t in tails},
            "Invalid numeric tail annotation")
    for tail in tails:
        tail["type"] = labels.get(tail["span"], "section")
    checks = {}
    for name, rows in (("primary", primary), ("reverse", reverse)):
        marked = {}
        for row in rows:
            key = row["id"]
            tags = [name] if name == "reverse" else []
            if name == "primary":
                if key in readings:
                    tags.append("first")
                tags.extend(k for k in ("external", "insertion", "equal", "forward") if key in review[k])
                if key in ("24.24.89.1", "24.24.100.1"):
                    tags.append("control")
            if set(outcomes(row, "html")) != {"as_stated"}:
                require(key in external | equal, "Additional flag requires manual review")
                tags.append("flag")
            if row["html"] != row["pdfium"]:
                tags.append("edition")
            for field in ("edition_space", "reader_space", "gaps"):
                if row[field]:
                    tags.append(field)
            if tags:
                item = {k: row[k] for k in ("source", "direction", "html", "pdfium", "block", "pages")}
                item["tags"] = tags
                if row["gaps"]:
                    item["breaks"] = row["gaps"]
                marked[key] = item
        checks[name] = marked
    return checks, tails


def project(cases, records, evidence, readings, review):
    require(len(cases) == len(records) == len(evidence), "Missing case")
    entries = [study_case(*args) for args in zip(cases, records, evidence, strict=True)]
    checks, tails = audit(entries, readings, review)
    groups = {"all": entries}
    for year in editions.prior.YEARS:
        groups[str(year)] = [c for c in entries if c["sources"]["citation"].startswith(f"[{year}]")]
    groups["without_known"] = [c for c in entries if c["sources"]["citation"] != KNOWN]
    report = dict(sha256={**STUDY, "phrases": editions.prior.digest(evidence),
                          "editions": editions.PROOF},
                  groups={k: summarise(g, readings, review) for k, g in groups.items()},
                  cases=[c["sources"] for c in entries], checks=checks, tails=tails)
    return report, entries


def verify(cases, records, evidence):
    readings, review = (editions.prior.load(HERE / f"{name}.json", STUDY[name])
                        for name in ("readings", "review"))
    report, entries = project(cases, records, evidence, readings, review)
    require(report["sha256"]["phrases"] == PROJECTION, "Direction evidence changed")
    return report, entries


def inventory(entries, output):
    columns = ["citation", "grammar", "id", "source", "ordinal", "block", "pages", "direction",
               "html", "pdfium", "pypdf", "order_html", "order_pdf", "quote", "gaps",
               "code", "pdf_code", "other_code"]
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(columns)
    for case in entries:
        for name in ("primary", "reverse"):
            for row in case[name]:
                data = dict(row, grammar=name, order_html=outcomes(row, "html"),
                            order_pdf=outcomes(row, "pdfium"))
                writer.writerow([" ".join(map(str, data[k])) if isinstance(data[k], list)
                                 else data[k] for k in columns])


def render(report):
    return (json.dumps(report, indent=2) + "\n").encode()


def check_copies(cases, records, evidence, root=None):
    report = copies.project(editions, cases, records, evidence, root)
    require(editions.prior.digest(report) == ALTERNATES, "Alternate directions changed")
    return report


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, help="Local directory with observed/ and editions/")
    parser.add_argument("--copies", type=Path, help="Check 31 additional HTML originals in observed/")
    parser.add_argument("--emit", choices=("results", "phrases", "inventory", "copies"))
    args = parser.parse_args()
    if args.emit == "phrases" and not args.originals:
        parser.error("Regenerating phrases requires --originals")
    cases, records = frame()
    if args.originals:
        sys.path.insert(0, str(HERE))
        try:
            from originals import assemble
        finally:
            sys.path.pop(0)
        data = assemble(args.originals, cases, records)
        if args.emit == "phrases":
            verify(cases, records, data)
            sys.stdout.buffer.write(lzma.compress(canonical(data)))
            return
    evidence = editions.unpack((HERE / "phrases.json.xz").read_bytes())
    if args.originals:
        require(canonical(data) == canonical(evidence), "Private replay differs")
    report, entries = verify(cases, records, evidence)
    extra = check_copies(cases, records, evidence, args.copies)
    if args.emit == "copies":
        sys.stdout.buffer.write(render(extra))
        return
    require(render(extra) == (HERE / "copies.json").read_bytes(), "Published copy check changed")
    if args.emit == "results":
        sys.stdout.buffer.write(render(report))
        return
    if args.emit == "inventory":
        inventory(entries, sys.stdout)
        return
    require(render(report) == (HERE / "results.json").read_bytes(), "Published results changed")
    print("Matched 130 pairs of originals" if args.originals else "Checked paired projection only")
    print("Matched 31 extra HTML originals" if args.copies else "Checked extra-copy projection only")
    for k, group in report["groups"].items():
        print(k, "primary web", json.dumps(group["primary"]["html"]), "first", json.dumps(group["first"]))


if __name__ == "__main__":
    main()
