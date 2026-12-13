"""Replay the UKSC byline register from names and structural markers, offline."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1]
PREFIX = "https://supremecourt.uk/cases/judgments/"
PANEL_FORMS = {
    "Lord Lloyd Jones": "Lord Lloyd-Jones",
    "Rt Hon Sir Declan Morgan": "Sir Declan Morgan",
}
# A closed vocabulary for these observations, never a source of missing names.
NAMES = frozenset(
    "Lord " + surname
    for surname in (
        "Briggs Burnett Burrows Carloway Doherty Hamblen Hodge Kitchin Leggatt "
        "Lloyd-Jones Reed Richards Sales Snowden Stephens"
    ).split()
) | {"Lady Rose", "Lady Simler", "Sir Declan Morgan", "Dame Siobhan Keegan"}

# Competing complete runs of paragraph labels. The earlier numbers are in a
# quotation, an unstyled section heading and a quotation respectively.
NUMBER_EXCLUSIONS = {
    "[2024] UKSC 9": {33: 11, 34: 12},
    "[2025] UKSC 15": {3: 1},
    "[2026] UKSC 16": {12: 4, 13: 5},
}
# A heading in quoted material, followed by more numbered reasons.
INLINE_ANNEX = {"[2026] UKSC 4": [26]}
# These styled headings triggered a second look. They are not bylines.
OTHER_HEADINGS = {
    "[2024] UKSC 1": {383: "discussion of another opinion"},
    "[2024] UKSC 11": {100: "lower-court dissent"},
    "[2024] UKSC 36": {4: "contents entry", 83: "contents entry"},
    "[2025] UKSC 44": {50: "quoted legislative heading"},
    "[2025] UKSC 47": {169: "lower-court dissent"},
    "[2026] UKSC 33": {52: "question about another judge’s reasoning"},
}
EXPLANATIONS = {
    "[2024] UKSC 9": "Blocks 33–34 quote numbers 11–12. The Court’s own run resumes at block 35.",
    "[2024] UKSC 24": "The annex before the second byline is excluded. Neither later byline labels its author’s position.",
    "[2024] UKSC 36": "The contents give 1–475 and 476–514. Block 894 also bears 476 inside the intervening appendix. Lord Reed’s paragraph 476 starts at block 994.",
    "[2025] UKSC 10": "Blocks 383–391 continue paragraph 238 before the third byline.",
    "[2025] UKSC 15": "Block 3 is a section heading. Blocks 253–271 follow paragraph 182 before the second byline.",
    "[2025] UKSC 29": "The other edition omits a section heading at block 388. From paragraph 212 the block numbers differ by one.",
    "[2026] UKSC 4": "Block 26 is a heading in quoted material. Numbered reasons continue.",
    "[2026] UKSC 16": "Blocks 12–13 quote numbers 4–5. The Court’s own run resumes at block 14.",
    "[2026] UKSC 28": "Blocks 180–181 continue paragraph 68.",
}


def require(test, why):
    if not test:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def roster(panel):
    names = [PANEL_FORMS.get(name, name) for name in panel]
    require(len(names) == len(set(names)) and names and set(names) <= NAMES, "Invalid panel")
    return names


def sources(pages):
    """One entry per included URL, independently grouped by neutral citation."""
    grouped = defaultdict(dict)
    seen = set()
    for row in pages:
        handed = date.fromisoformat(row["handed"])
        if not date(2024, 1, 1) <= handed <= date(2026, 12, 1):
            continue
        key = row["citation"]
        receipt = row["receipt"]
        url = receipt["url"]
        slug = url.removeprefix(PREFIX)
        require(re.fullmatch(rf"\[{handed.year}\] UKSC [1-9]\d*", key), "Citation or date")
        require(url.startswith(PREFIX) and re.fullmatch(r"uksc-\d{4}-\d{4}(?:-[a-z])?", slug), "Court URL")
        require(receipt["http"] == 200 and receipt["file"] == slug + ".html", "Receipt mismatch")
        require(url not in seen, "Duplicate URL")
        grouped[key][url] = row
        seen.add(url)
    for editions in grouped.values():
        require(len({e["handed"] for e in editions.values()}) == 1, "Conflicting dates")
    return dict(sorted(grouped.items(), key=lambda kv: tuple(map(int, re.findall(r"\d+", kv[0])))))


JUDGES = r"j(?:, j)*(?: and j)?"
BYLINE = re.compile(rf"(?P<authors>{JUDGES})(?: \((?P<detail>[^()]+)\))?:?")
AGREEMENT = re.compile(
    rf"with whom (?P<agree>{JUDGES}) agrees?(?P<limit> in part| as to the result)?"
)
LABELS = {"dissenting", "dissenting on one appeal", "concurring"}


def roles(signature, names):
    """A j stands for one named panel member. No extrapolation from silence."""
    require(len(set(names)) == len(names), "Repeated name within a byline")
    court = signature.rstrip(":") in {"the court", "judgment of the court"}
    notes = []
    mark, authors, agree, qualified = "", [], [], []
    if court:
        require(not names, "Unnamed Court heading with named judges")
    else:
        match = BYLINE.fullmatch(signature)
        require(match and len(names) == signature.count("j"), "Unrecognised byline")
        authors = names[: match["authors"].count("j")]
        detail = match["detail"]
        if detail:
            first, sep, rest = detail.partition(", ")
            if first in LABELS:
                mark = first
                if sep:
                    require(rest, "Missing agreement")
                detail = rest
            if detail:
                clause = AGREEMENT.fullmatch(detail)
                require(clause, "Unrecognised agreement or qualification")
                joined = names[len(authors):]
                if clause["limit"]:
                    qualified = joined
                    notes.append("Agreement" + clause["limit"] + ".")
                else:
                    agree = joined
    if mark == "dissenting on one appeal":
        notes.append("The dissent label is limited to one appeal.")
    return dict(authors=authors, agree=agree, qualified=qualified, court=court,
                dissent=mark.startswith("dissenting"), concurring=mark == "concurring",
                notes=notes)


def run(numbers, previous):
    """Trace both the earliest and latest possible positions for a 1-step run."""
    positions = {}
    n = previous
    for index, label in numbers:
        if label == n + 1:
            n = label
            positions[n] = index
    require(positions, "No consecutive numbered paragraph after byline")
    for index, label in reversed(numbers):
        if label == n and n > previous:
            require(positions[n] == index, f"Ambiguous paragraph {n}")
            n -= 1
    return positions


def analyse(key, evidence):
    """Return one edition's register entry and a number-to-block index."""
    panel = roster(evidence["panel"])
    blocks = evidence["blocks"]
    numeric = evidence["numbers"]
    items = evidence["bylines"]
    at = [entry[0] for entry in items]
    extra = evidence["other"]
    require(at and at == sorted(set(at)) and 1 <= at[0] and at[-1] < blocks, "Heading order")
    require(extra == list(OTHER_HEADINGS.get(key, {})), f"Review other headings in {key}")
    require(all(1 <= i <= blocks and 1 <= n <= 999 for i, n in numeric), "Invalid numbers")
    require([i for i, n in numeric] == sorted({i for i, n in numeric}), "Number order")
    exclusions = NUMBER_EXCLUSIONS.get(key, {})
    require(exclusions.items() <= dict(numeric).items(), "Expected competing labels")
    annexes = evidence["annexes"]
    inline = INLINE_ANNEX.get(key, [])
    require(annexes == sorted(set(annexes)) and set(inline) <= set(annexes), "Annex order")
    require(all(at[0] < i <= blocks and i not in at for i in annexes), "Annex location")
    notes = []
    if key in EXPLANATIONS:
        notes.append(EXPLANATIONS[key])
    for raw, normal in zip(evidence["panel"], panel):
        if raw != normal:
            notes.append(f"The panel prints {raw}. The byline uses {normal}.")
    covered, bylines, positions = Counter(), [], {}
    omitted = [[1, at[0] - 1, "front matter"]] if at[0] > 1 else []
    for entry, stop in zip(items, at[1:] + [blocks + 1]):
        h, style, checksum, signature, indices = entry
        require(style in {"b", "h3", "h4"}, "Unreviewed byline formatting")
        require(re.fullmatch(r"[0-9a-f]{64}", checksum), "Missing heading digest")
        require(all(type(i) is int and 1 <= i <= len(panel) for i in indices), "Unknown panel member")
        names = [panel[i - 1] for i in indices]
        membership = roles(signature, names)
        covered.update(names)
        annex = next((i for i in annexes if h < i < stop and i not in inline), stop)
        if annex < stop:
            omitted.append([annex, stop - 1, "annex or appendix"])
        labels = [(i, n) for i, n in numeric if h < i < annex and i not in exclusions]
        mapped = run(labels, len(positions))
        first, last = min(mapped), max(mapped)
        # This closed set ends in a numbered block, except for three inspected
        # continuations. Do not silently truncate at a skipped or malformed label.
        tails = {("[2025] UKSC 10", 152): 9, ("[2025] UKSC 15", 2): 19,
                 ("[2026] UKSC 28", 3): 2}
        require(annex - 1 - mapped[last] == tails.get((key, h), 0), f"Unresolved tail in {key}")
        require(not any(i > mapped[last] for i, n in labels), "Unresolved final numbering")
        positions.update(mapped)
        bylines.append(dict(heading=h, end=stop - 1, text_end=annex - 1,
                            first=first, last=last, first_block=mapped[first],
                            last_block=mapped[last], gaps=sorted(set(range(first, last + 1)) - mapped.keys()),
                            **membership))
    missing = [name for name in panel if name not in covered]
    repeated = [name for name in panel if covered[name] > 1]
    return dict(panel=panel, bylines=bylines, omitted=omitted, repeated=repeated,
                unassigned=missing, notes=notes), positions


def rebuild(grouped, markers):
    """Use the first URL as reference and compare every other recorded URL."""
    require(set(markers) == {u for group in grouped.values() for u in group}, "Edition coverage")
    register, locations = {}, {}
    for key, group in grouped.items():
        urls = sorted(group)
        primary = urls[0]
        variants = {}
        for url in urls:
            evidence, source = markers[url], group[url]
            require(evidence["sha256"] == source["receipt"]["sha256"]
                    and evidence["blocks"] == source["blocks"], "Edition identity")
            entry, locations[url] = analyse(key, evidence)
            if url == primary:
                base = entry
                continue
            require(evidence["panel"] == markers[primary]["panel"]
                    and evidence["bylines"] == markers[primary]["bylines"],
                    f"Different panel or bylines in {key}")
            if locations[url] != locations[primary] or entry != base:
                require(key == "[2025] UKSC 29", "Unexpected variant")
                expected = {n: block - (n >= 212) for n, block in locations[primary].items()}
                require(locations[url] == expected, "Different variant numbering")
                variants[url] = {"bylines": entry["bylines"], "omitted": entry["omitted"]}
        register[key] = dict(url=primary, editions=urls, **base, variants=variants)
    return register, locations


def load():
    """Return the derived register and {edition URL: {paragraph: HTML block}}."""
    import json
    import lzma

    grouped = sources(json.loads((STUDY / "readings.json").read_bytes())["pages"])
    markers = json.loads(lzma.decompress((HERE / "markers.json.xz").read_bytes()))
    return rebuild(grouped, markers)
