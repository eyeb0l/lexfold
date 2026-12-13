"""Independent calculation from the earlier readers and the exact matched expressions."""

from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import re
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
FAMILIES = ("overrule", "depart", "disapprove", "wrong", "follow")
VIEWS = {
    "any": "Whether any of the five families occurs",
    "overrule": "Whether the overrule family occurs",
    "total": "Total matches",
    "two": "Total matches and number of overrule matches",
    "five": "Separate counts in the stated family order",
    "order": "Families in the order of occurrence",
    "wording": "Normalised matched expressions in the order of occurrence",
}
YEARS = {2024: 43, 2025: 49, 2026: 38}
DISPUTES = {"2024-40": "cobalt", "2026-37": "foodrise"}
CHOICES = ((False, False), (True, False), (False, True), (True, True))


def require(ok, message):
    if not ok:
        raise ValueError(message)


class Judgment(NamedTuple):
    key: str
    year: int
    vote: str
    families: tuple
    words: tuple


def inputs(study):
    """The wide direct vote is different from 'direct' (overrule) or 'context'."""
    expected = [f"{y}-{i}" for y, n in YEARS.items() for i in range(1, n + 1)]
    require(study["end"] == "2026-12-01", "Changed cut-off")
    require([r["key"] for r in study["records"]] == expected, "Changed judgment frame")
    rows = []
    for record in study["records"]:
        key = record["key"]
        year = record["year"]
        require(type(year) is int and str(year) == key[:4], f"Wrong year at {key}")
        hits = record["matches"]
        if not hits:
            require(record["group"] == "none" and "second" not in record, f"Unmatched vote at {key}")
            continue
        first = record["group"] == "decision"
        second = record["second"]["wide"]
        require(type(second) is bool and (not first or second), f"Invalid wide vote at {key}")
        require((first != second) == (key in DISPUTES), f"Changed disagreement at {key}")
        vote = DISPUTES.get(key, "both" if first else "neither")
        families = tuple(h["family"] for h in hits)
        words = tuple(h["expression"] for h in hits)
        require(set(families) <= set(FAMILIES) and all(words), f"Invalid expression at {key}")
        rows.append(Judgment(key, year, vote, families, words))
    require(len(rows) == 67 and sum(len(r.words) for r in rows) == 320, "Changed match coverage")
    require(Counter(r.vote for r in rows) == {"both": 11, "neither": 54, "cobalt": 1, "foodrise": 1},
            "Changed vote totals")
    return rows


def projection(rows, source):
    """Decode every integer in the Lean data against the publication's actual words."""
    lexicon = re.findall(r'\((\d+), "([^"]+)"\)', source.split("def lexicon", 1)[1].split("def sample", 1)[0])
    codes = {word: int(number) for number, word in lexicon}
    require(len(codes) == len(set(codes.values())) == len(lexicon) == 16, "Repeated or missing word")
    require(set(codes) == {w for r in rows for w in r.words}, "Changed vocabulary")
    lines = []
    for r in rows:
        numbers = [codes[w] for w in r.words]
        require([n // 10 for n in numbers] == [FAMILIES.index(f) + 1 for f in r.families],
                f"Wrong family in lexicon at {r.key}")
        citation = r.key.replace("-", ", ")
        lines.append(f"  ⟨{citation}, .{r.vote}, {numbers}⟩")
    expected = "def sample : List Reading := [\n" + ",\n".join(lines) + "]\n"
    require(source.count(expected) == 1, "Changed Lean projection, vote or order")
    return codes


def observe(r):
    counts = Counter(r.families)
    return {
        "any": (int(bool(r.words)),),
        "overrule": (int("overrule" in r.families),),
        "total": (len(r.words),),
        "two": (len(r.words), counts["overrule"]),
        "five": tuple(counts[f] for f in FAMILIES),
        "order": r.families,
        "wording": r.words,
    }


def csv(values):
    return ",".join(str(int(v)) for v in values)


def tally(rows, partition, positive):
    """Choose the cheaper constant answer per group. Ties go to no."""
    votes = {}
    mistakes = minimum = mixed = 0
    for members in partition.values():
        yes = len(positive.intersection(members))
        no = len(members) - yes
        mixed += int(bool(yes and no))
        mistakes += min(yes, no)
        if yes:
            minimum += len(members)
        for key in members:
            votes[key] = (yes, no)
    predictions = {k for k, (y, n) in votes.items() if y > n}
    opened = {k for k, (y, n) in votes.items() if y}
    differences = positive ^ predictions
    require(len(differences) == mistakes and len(opened) == minimum and positive <= opened,
            "Lower bound or coverage not attained")
    return votes, {
        "mixed_groups": mixed,
        "minimum_errors": mistakes,
        "majority_disagreements": [r.key for r in rows if r.key in differences],
        "minimum_opened": minimum,
    }


def withheld(rows, values, positive):
    """Build sets on two periods before testing membership in the omitted one."""
    reused, inclusive = set(), set()
    periods = {}
    for year in YEARS:
        training = [r.key for r in rows if r.year != year]
        test = {r.key for r in rows if r.year == year}
        seen = {values[k] for k in training}
        selected = {values[k] for k in training if k in positive}
        repeat = {k for k in test if values[k] in selected}
        expanded = repeat | {k for k in test if values[k] not in seen}
        reused.update(repeat)
        inclusive.update(expanded)
        periods[str(year)] = dict(matches=len(test), positives=len(test & positive),
                                  opened=len(repeat), found=len(repeat & positive),
                                  including_unseen=len(expanded), found_including_unseen=len(expanded & positive))
    periods["all"] = {k: sum(p[k] for p in periods.values()) for k in periods["2024"]}
    return reused, inclusive, periods


def calculate(rows, codes):
    features = {r.key: observe(r) for r in rows}
    partitions = {}
    catalogue = {}
    for view, meaning in VIEWS.items():
        cells = defaultdict(list)
        for r in rows:
            cells[features[r.key][view]].append(r.key)
        partitions[view] = cells
        catalogue[view] = dict(
            meaning=meaning, groups=len(cells), singletons=sum(len(g) == 1 for g in cells.values()),
            partition=[dict(value=list(v), judgments=g) for v, g in cells.items()],
        )

    lines = []
    assignments = []
    for cobalt, foodrise in CHOICES:
        choose = {"both": True, "neither": False, "cobalt": cobalt, "foodrise": foodrise}
        positive = {r.key for r in rows if choose[r.vote]}
        totals = {str(y): sorted({len(r.words) for r in rows if r.key in positive and r.year == y})
                  for y in YEARS}
        summaries = {}
        for index, view in enumerate(VIEWS):
            prefix = f"{int(cobalt)}{int(foodrise)}/{index}"
            cells = partitions[view]
            values = {r.key: features[r.key][view] for r in rows}
            sizes, summary = tally(rows, cells, positive)
            reused, inclusive, periods = withheld(rows, values, positive)
            summaries[view] = dict(**summary, withheld=periods)
            for r in rows:
                k = r.key
                v = values[k]
                if view == "order":
                    v = [FAMILIES.index(f) + 1 for f in v]
                if view == "wording":
                    v = [codes[w] for w in v]
                yes, no = sizes[k]
                flags = [k in positive, yes > no, yes > 0, k in reused, k in inclusive]
                lines.append(f"{prefix}/{k} {csv(v)} {yes},{no} {csv(flags)}")
            counts = [len(cells), summary["minimum_errors"], len(summary["majority_disagreements"]),
                      summary["minimum_opened"], len(reused)]
            lines.append(f"{prefix} {csv(counts)}")
        assignments.append(dict(cobalt=cobalt, foodrise=foodrise, positives=sorted(positive),
                                positive_totals=totals, views=summaries))
    transcript = "\n".join(lines) + "\n"
    sizes = dict(judgments=len(rows), views=len(VIEWS), resolutions=len(CHOICES),
                 decisions=len(rows) * len(VIEWS) * len(CHOICES), summaries=len(VIEWS) * len(CHOICES),
                 sha256=sha256(transcript.encode()).hexdigest())
    return dict(family_order=list(FAMILIES), features=catalogue,
                resolutions=assignments, comparisons=sizes), transcript
