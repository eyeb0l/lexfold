"""Re-extract neutral citation sites from private Court HTML. Retain no general text."""
from __future__ import annotations

from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from screen import Reader, digest, norm, require
finally:
    sys.path.pop(0)

# The wider search deliberately permits a space or stop inside the court marker.
# A final letter guard keeps the beginning of 'UK scope' out of the legal count.
MARKER = re.compile(r"U\.?\s*K\.?\s*S\.?\s*C", re.I)
FORM = re.compile(r"\[\s*([0-9]{4})\s*\]\s*(UKSC)\s*([0-9]+)\b")
DEFINITE = re.compile(r"\[([0-9]{4})\] UKSC ([1-9][0-9]*)")
JUDGE = r"(?:(?:Lord|Lady) [A-Z-]+|Sir Declan Morgan)"
BYLINE = re.compile(
    rf"({JUDGE}(?:(?:, | and ){JUDGE})*)(?: \(with whom [() a-z,-]+\))?"
    r"(?: \((concurring|dissenting)\))?:?", re.I)
PARA = re.compile(r"^([1-9][0-9]*)\.\s")
# Short contexts for forms which do not meet the main grammar. Cases are
# distinguished from report numbers and from docket numbers explicitly.
OTHER = (
    ("report", re.compile(r"(?:\[\d{4}\]|\d{4}) SC \(UKSC\) \d+")),
    ("docket", re.compile(r"UKSC \d{4}/\d+")),
    ("no number", re.compile(r"\[\d{4}\] UKSC; \[\d{4}\] NI \d+")),
    ("word", re.compile(r"UK scope")),
)
OUTPUT = HERE / "html.json"


class Links(Reader):
    """Use the same boundary as the parent study, recording actual a elements."""
    def __init__(self):
        super().__init__()
        self.link = None
        self.links = []

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if self.reading and not self.ignored and tag == "a":
            require(self.link is None, "Nested anchor")
            self.link = [dict(attrs).get("href"), "", len(self.lines) + 1]

    def handle_data(self, data):
        super().handle_data(data)
        if self.link and not self.ignored:
            self.link[1] += data

    def handle_endtag(self, tag):
        if tag == "a" and self.link:
            href, label, line = self.link
            self.links.append((href, norm(label), line))
            self.link = None
        super().handle_endtag(tag)


def describe_links(lines, links):
    domains = Counter()
    cases = []
    for href, label, block in links:
        domain = urlsplit(href or "").netloc
        domains[domain] += 1
        if domain == "caselaw.nationalarchives.gov.uk":
            require(label in lines[block-1], "Anchor text outside its recorded block")
            anchor = PARA.match(lines[block-1])
            require(anchor, "Locate the paragraph containing the case link")
            cases.append([int(anchor[1]), label, href])
    return {"hosts": dict(domains), "case_links": cases}


def unclassified(text, loc):
    for kind, pattern in OTHER:
        for match in pattern.finditer(text, max(0, loc-22), loc+32):
            if match.start() <= loc < match.end():
                return [kind, match.group()]
    raise ValueError(f"Examine unrecognised marker at {loc}")


def author(heading):
    match = BYLINE.fullmatch(heading)
    require(match, "Unrecognised authorship heading")
    label = re.sub(r"(?:LORD|LADY|SIR DECLAN) ", "", match[1], flags=re.I)
    return label.title().replace(" And ", " and "), (match[2] or "").lower()


def scan(lines, citation, cohort):
    offsets, total = [], 0
    para, byline = None, None
    pin, who, annex = [], [], []
    after_annex = False
    for n, line in enumerate(lines, 1):
        offsets.append(total)
        total += len(line) + 1
        if m := PARA.match(line):
            para = m[1]
        if BYLINE.fullmatch(line):
            byline = n
        if line == "ANNEX: KEY CASES":
            after_annex = True
        pin.append(para)
        who.append(byline)
        annex.append(after_annex)
    text = " ".join(lines)
    hits, extras, titles = [], [], {}
    exact = {m.start(2): m for m in FORM.finditer(text)}
    for m in MARKER.finditer(text):
        mark = m.start()
        if mark not in exact:
            extras.append([bisect_right(offsets, mark), mark, *unclassified(text, mark)])
            continue
        token = exact.pop(mark)
        i = bisect_right(offsets, token.start()) - 1
        j = bisect_right(offsets, token.end()-1) - 1
        key = f"{token[1]}-{int(token[3])}"
        entry = {"form": token[0], "offset": token.start(), "block": i+1}
        if i != j:
            entry["through"] = j + 1
        if (i < 3 and pin[i] is None and lines[i] == citation == token[0]):
            entry["heading"] = True
        elif annex[i]:
            entry["annex"] = True
        elif key in cohort:
            require(pin[i] and who[i], f"Check location in {citation} block {i+1}")
            # A numbered paragraph *precedes* this intervening heading.
            heading = lines[i].startswith("El-Khouri v Government of the United States of America") and (
                i+1 < len(lines) and lines[i+1].startswith("125. "))
            entry["pin"] = "heading before 125" if heading else pin[i]
            entry["byline"] = who[i]
            titles[str(who[i])] = lines[who[i]-1]
            entry["sha256"] = digest(" ".join(lines[i:j+1]))
        hits.append(entry)
    require(not exact, "Missed neutral citation")
    return {"hits": hits, "variants": extras, "titles": titles}


def read_json(file):
    def unique(items):
        obj = dict(items)
        require(len(obj) == len(items), f"Duplicate key in {file.name}")
        return obj
    return json.loads(file.read_bytes(), object_pairs_hook=unique)


def inputs():
    scope = read_json(HERE.parent / "results.json")["records"]
    pages = read_json(HERE.parent / "readings.json")["pages"]
    by_url = {v["receipt"]["url"]: v for v in pages}
    require(len(by_url) == len(pages), "Duplicate receipt")
    cohort = {row["key"]: row for row in scope}
    require(len(cohort) == len(scope) == 130, "Changed decision list")
    return cohort, by_url


def project(folder):
    cohort, pages = inputs()
    summaries = {}
    for key, row in cohort.items():
        for url in row["html"]:
            earlier = pages[url]
            record = earlier["receipt"]
            raw = (folder / record["file"]).read_bytes()
            require(sha256(raw).hexdigest() == record["sha256"], f"Changed HTML for {url}")
            p = Links()
            p.feed(raw.decode())
            p.close()
            require(p.starts == p.stops == 1 and p.link is None, "Check article or link boundary")
            require(norm(p.values["neutral-citation-number"]) == earlier["citation"] == row["citation"],
                    "Page identity mismatch")
            require(norm(p.values["case-id"]) == earlier["case"], "Wrong docket")
            require(len(p.lines) == earlier["blocks"] and digest(" ".join(p.lines)) == earlier["sha256"],
                    "Unexpected text")
            result = dict(key=key, **scan(p.lines, row["citation"], cohort), **describe_links(p.lines, p.links))
            # Only collapse a duplicate after checking the hyperlinks as well as the text.
            prior = summaries.setdefault(earlier["sha256"], result)
            require(prior == result, f"Same body, different links at {url}")
    return summaries


def canonical(data):
    cohort, pages = inputs()
    seen, by_key = set(), {}
    for key, row in cohort.items():
        for url in row["html"]:
            edition = pages[url]
            fingerprint = edition["sha256"]
            here = data[fingerprint]
            seen.add(fingerprint)
            require(here["key"] == key and edition["citation"] == row["citation"],
                    "Wrong decision for marked text")
            primary = by_key.setdefault(key, here)
            require(here["hosts"] == primary["hosts"] and here["case_links"] == primary["case_links"],
                    "Links differ across dockets")
            require(sequence(here) == sequence(primary), "Check alternative citation sequence")
            require([x[2:] for x in here["variants"]] == [x[2:] for x in primary["variants"]],
                    "Check alternative spellings")
            previous = -1
            for mention in here["hits"]:
                offset, block = mention["offset"], mention["block"]
                require(0 < block <= mention.get("through", block) <= edition["blocks"], "Bad block")
                require(previous < offset <= edition["characters"] - len(mention["form"]), "Bad position")
                previous = offset
                if mention.get("heading"):
                    require(mention["form"] == row["citation"] and block <= 3, "Wrong headnote")
                if mention.get("pin"):
                    require(re.fullmatch("[a-f0-9]{64}", mention["sha256"]), "Missing location hash")
                    require(1 <= mention["byline"] < block, "Check authorship")
            for block, offset, kind, evidence in here["variants"]:
                require(1 <= block <= edition["blocks"] and 0 <= offset < edition["characters"],
                        "Unlocated marker")
                require(unclassified(evidence, MARKER.search(evidence).start()) == [kind, evidence],
                        "Unexpected secondary marker")
    require(set(data) == seen, "Unreferenced copy")
    return by_key


def sequence(result):
    values = []
    for hit in result["hits"]:
        match = DEFINITE.fullmatch(hit["form"])
        require(match, "Examine non-standard form")
        if not hit.get("heading"):
            names = author(result["titles"][str(hit["byline"])]) if hit.get("pin") else None
            values.append((f"{match[1]}-{match[2]}", hit.get("pin"), hit.get("annex", False), names))
    return values


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--originals", type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if args.out and not args.originals:
        cli.error("--out requires --originals")
    data = project(args.originals) if args.originals else read_json(OUTPUT)
    primary = canonical(data)
    if args.out:
        with args.out.open("x") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write("\n")
    elif args.originals:
        require(data == read_json(OUTPUT), "Changed HTML evidence")
    print(len(data), "distinct bodies,", len(primary), "judgments,",
          sum(len(sequence(row)) for row in primary.values()), "body citations including annexes")
