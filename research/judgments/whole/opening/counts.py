"""Bind both sealed readings to the old searches. Enumerate choices without using Lean."""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
import lzma
from pathlib import Path
import re
import sys
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from locations.verify import cohort, load, require, unique
finally:
    sys.path.pop(0)

SOURCES = {
    "../../results.json": "3cb8793d8d4069f094c3cdc67079fd1b13bdf061c5e8338f8518b742aabb74ea",
    "../../readings.json": "944362053930f5179de49d67ea0646a7cf7ef0004116d3b79e3424467e0ec297",
    "../../papers.json": "3fad63b93c727c2bc0d78603b25620400e4df416b4fbf4bf416c7241996ebd20",
    "../../masks.json.xz": "53983e218e496b780da2fe543b2b4b85c5b23154e12cd262f8a226fe99563655",
    "../seals.json": "8b07d49938773feebaac460e93547143f8ea43d7dd8ef9651e2638416489c934",
}
YEARS = {2024: 43, 2025: 49, 2026: 38}
LABELS = {"none": "noneFound", "yes": "yes", "open": "unresolved"}
# A separate expression over the reduced texts. Their alphabet uses an ASCII
# hyphen for internal joiners and "x" for a word outside the search vocabulary.
PHRASE = re.compile(
    r"\b(?:(?P<overrule>overrule|overrules|overruled|overruling)"
    r"|(?P<disapprove>disapprove|disapproves|disapproved|disapproving)"
    r"|(?P<depart>(?:depart|departs|departed|departing)(?: [a-z-]+){0,3} from)"
    r"|(?P<wrong>wrongly decided)"
    r"|(?P<follow>should (?:no longer|not) be followed))\b"
)


class Row(NamedTuple):
    year: int
    number: int
    web: str
    paper: str
    terms: tuple[str, ...]

    @property
    def citation(self):
        return f"[{self.year}] UKSC {self.number}"

    @property
    def narrow(self):
        return "overrule" in self.terms

    @property
    def wide(self):
        return bool(self.terms)

    @property
    def key(self):
        return f"{self.year}{self.number:02d}{int(self.narrow) + int(self.wide)}"

    @property
    def status(self):
        if self.web == self.paper == "yes":
            return "+"
        if self.web == self.paper == "none":
            return "-"
        return "?"

    def trace(self):
        return "|".join([f"{self.year}-{self.number}", self.web, self.paper,
                         ",".join(self.terms), self.key, self.status,
                         str(self.narrow).lower(), str(self.wide).lower()])

    def literal(self):
        terms = ", ".join("." + term for term in self.terms)
        return f"  ⟨{self.year}, {self.number}, .{LABELS[self.web]}, .{LABELS[self.paper]}, [{terms}]⟩"


def classify(matches):
    labels = []
    for m in matches:
        found = PHRASE.fullmatch(m["expression"])
        require(found and found.lastgroup == m["family"], f"Check search label {m['expression']}")
        labels.append(found.lastgroup)
    return labels


def pair(year, number, case, search, paper, masks):
    """Require agreement on identity and the sequence of all occurrences before deduplication."""
    cite = f"[{year}] UKSC {number}"
    require(search["citation"] == case["web"]["citation"] == case["paper"]["citation"] == cite
            and search["year"] == year and search["key"] == f"{year}-{number}"
            and search["handed"] == case["html"]["handed"] == case["pdf"]["handed"]
            and search["html"][0] == case["html"]["url"] and search["pdf"] == case["pdf"]["url"],
            "Mismatched search or reading at " + cite)
    answers = [case[k]["answer"] for k in ("web", "paper")]
    require(all(a in LABELS for a in answers), "Unrecognised answer for " + cite)
    sequence = classify(search["matches"])
    for doc in (case["article"], paper):
        require(doc["sha256"] in masks, "Missing search projection at " + cite)
        replayed = [m.lastgroup for m in PHRASE.finditer(masks[doc["sha256"]])]
        require(sequence == classify(doc["matches"]) == replayed,
                "Check the ordered search families at " + cite)
    result = Row(year, number, *answers, tuple(sorted(set(sequence))))
    require(result.narrow is search["narrow"], "Narrow label differs at " + cite)
    return result


def project():
    for name, digest in SOURCES.items():
        require(sha256((HERE / name).read_bytes()).hexdigest() == digest, "Changed input " + name)
    search = load(HERE / "../../results.json")
    papers = load(HERE / "../../papers.json")["documents"]
    masks = json.loads(lzma.decompress((HERE / "../../masks.json.xz").read_bytes()),
                       object_pairs_hook=unique)
    require(search["primary_year"] == 2025 and search["end"] == "2026-12-01"
            and search["families"].keys() == PHRASE.groupindex.keys(), "Check study period or search")
    keys = [(year, n) for year, last in YEARS.items() for n in range(1, last + 1)]
    rows = []
    for (year, n), case, record in zip(keys, cohort(), search["records"], strict=True):
        doc = papers[case["web"]["citation"]]["reading"]
        rows.append(pair(year, n, case, record, doc, masks))
    require(len({r.key for r in rows}) == 130, "Repeated encoded citation")
    return rows, sum(len(r["matches"]) for r in search["records"])


def check_literals(rows, source):
    tables = re.findall(r"^def rows(\d{4}) : List Row := \[\n(.*?)\n\]$", source, re.M | re.S)
    expected = [(str(y), ",\n".join(r.literal() for r in rows if r.year == y)) for y in YEARS]
    require(tables == expected, "Compare the entire Lean table with the sealed judgments")


def choices(rows):
    """Retain the unresolved citation identities, even when their counts coincide."""
    fixed = [r for r in rows if r.status == "+"]
    free = [r for r in rows if r.status == "?"]
    for bits in product((False, True), repeat=len(free)):
        added = [r for r, keep in zip(free, bits, strict=True) if keep]
        selected = fixed + added
        yield added, (sum(r.narrow for r in selected), sum(r.wide for r in selected), len(selected))


def endpoints(points):
    """Find actual counts at both extrema without reducing the fractions."""
    least = min(points, key=lambda x: Fraction(*x))
    most = max(points, key=lambda x: Fraction(*x))
    require(least[0] == min(a for a, _ in points) and most[0] == max(a for a, _ in points),
            "Revisit the possible hit counts")
    return [list(least), list(most)]


def period(rows, label):
    n, w = sum(r.narrow for r in rows), sum(r.wide for r in rows)
    require(0 < n < w and any(r.status == "+" for r in rows), "Check the denominators")
    cases = list(choices(rows))
    points = {totals for _, totals in cases}
    bounds = {
        "narrow": endpoints({(a, k) for a, _, k in points}),
        "wide": endpoints({(b, k) for _, b, k in points}),
        "gain": endpoints({(b - a, k) for a, b, k in points}),
    }
    require(all(a < b < k and b * n < a * w for a, b, k in points),
            "Review the comparison for " + label)
    margin = min(a * w - b * n for a, b, _ in points)
    witness = [r for r in rows if r.status == "?" and r.wide and not r.narrow]
    require(any(included == witness and a * w - b * n == margin
                for included, (a, b, _) in cases), "Check joint attainment of the yield margin")
    trace = ["|".join([label, f"{len(rows)} {n} {w}", *(
        f"{lo}/{ld} {hi}/{hd}" for (lo, ld), (hi, hd) in bounds.values())])]
    trace.extend(",".join(r.key for r in included) + f"|{a} {b} {k}"
                 for included, (a, b, k) in cases)
    result = dict(judgments=len(rows), opened=dict(narrow=n, wide=w),
                  fixed_in=sum(r.status == "+" for r in rows),
                  fixed_out=sum(r.status == "-" for r in rows),
                  free=[r.citation for r in rows if r.status == "?"],
                  choices=len(cases), distinct_triples=len(points), coverage=bounds,
                  minimum_missed_by_wide=min(k - b for _, b, k in points),
                  minimum_yield_advantage=[margin, n * w],
                  attaining_inclusions=[r.citation for r in witness])
    return result, trace


def reference(rows):
    transcript = [row.trace() for row in rows]
    summaries = {}
    for key in (2025, 2024, 2026, "all"):
        selection = [r for r in rows if key == "all" or r.year == key]
        summaries[str(key)], trace = period(selection, str(key))
        transcript.extend(trace)
    return summaries, "\n".join(transcript) + "\n"
