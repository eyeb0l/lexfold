"""Calculate support by person. Keep attribution and hypothetical assignments separate."""
from collections import Counter
from itertools import combinations, product

from page_map import CITATION, HERE, read, require

WRITERS = ("Lord Briggs", "Lord Leggatt", "Lord Burrows", "Lady Rose")
JOINERS = ("Lord Reed", "Lord Hodge", "Lord Richards")
ANSWERS = ("yes", "no", "qualified", "inferred", "reserved", "silent")
PREFERENCES = ("yes", "no", "reserved")
RESULTS = ("enforcement", "remedy", "neither")
VARIABLES = {
    "order": "dismissal", "departure": "departure", "duty": "duty",
    "remedial-effect": "remedialEffect", "connection": "connection",
    "causal-role": "causalRole", "but-for": "butFor", "consent": "consent",
    "profit-share": "profitShare", "murad": "murad", "allowance": "allowance",
    "rate": "rate", "directors": "directors",
}


def bylines(entry):
    """The fixed expansion below has no rule for partial or overlapping joinders."""
    authors = {}
    for section in entry["bylines"]:
        writer, = section["authors"]
        require(not any(section[k] for k in ("qualified", "court", "dissent", "gaps"))
                and section["concurring"] == (writer != WRITERS[0]), "Different form of agreement")
        for judge in (writer, *section["agree"]):
            require(judge not in authors, "Repeated judge")
            authors[judge] = writer
    require(tuple(r["authors"][0] for r in entry["bylines"]) == WRITERS
            and entry["bylines"][0]["agree"] == list(JOINERS)
            and sorted(entry["panel"]) == sorted(authors) == sorted(WRITERS + JOINERS),
            "Unexpected panel or agreement")
    return authors


def readings(entry, data):
    require(data["citation"] == CITATION and [r["id"] for r in data["issues"]] == list(VARIABLES),
            "Missing, duplicated or reordered issue")
    groups = bylines(entry)
    direct, panel, pins = {}, {}, []
    for issue in data["issues"]:
        key, row = issue["id"], issue["readings"]
        require(set(issue) == {"id", "statement", "readings"} and issue["statement"].strip()
                and set(row) == set(WRITERS), f"{key}: statement or author missing")
        for author, section in zip(WRITERS, entry["bylines"]):
            cell = row[author]
            require(set(cell) == {"answer", "pins", "reason"} and cell["answer"] in ANSWERS
                    and cell["reason"].strip(), f"{key}, {author}: invalid reading")
            cites = cell["pins"]
            require(isinstance(cites, list) and cites == sorted(set(cites))
                    and all(type(p) is int and section["first"] <= p <= section["last"] for p in cites),
                    f"{key}, {author}: repeated or misplaced paragraph")
            require(cites or cell["answer"] == "silent", f"{key}, {author}: missing reference")
            pins.extend(cites)
        direct[key] = tuple(row[name]["answer"] for name in WRITERS)
        panel[key] = tuple(row[groups[name]]["answer"] for name in WRITERS + JOINERS)
        require(("inferred" in direct[key]) == (key == "profit-share"), "Review the inference test")
    return direct, panel, pins


def orders(data, records):
    """The earlier passes addressed the order alone. Check only those four answers."""
    order = data["issues"][0]["readings"]
    case = [r for r in records if r["citation"] == CITATION]
    require(len(case) == 4, "Expected four orders")
    for i, (r, author, pin) in enumerate(zip(case, WRITERS, (76, 77, 301, 302)), 1):
        require(r["order"] == i and r["authors"] == [author] and r["basis"] == "express"
                and r["result"] == "dismiss" and order[author]["answer"] == "yes"
                and pin in r["pins"] and pin in order[author]["pins"], "Order cross-check")


def decision(votes):
    require(len(votes) == 7 and set(votes) <= set(PREFERENCES), "Incomplete duty comparison")
    for answer, result in zip(PREFERENCES[:2], RESULTS[:2]):
        if votes.count(answer) >= 4:
            return result
    return "neither"


def completions(fixed):
    """Enumerate by *named* seat and count for every subset of the actual joins."""
    require(len(fixed) == 4, "Keep all four writers fixed")
    worlds = {}
    for hidden in product(PREFERENCES, repeat=3):
        votes = fixed + hidden
        worlds[votes] = decision(votes)
    rows = {}
    for k in range(4):
        distributions = set()
        for known in combinations(range(4, 7), k):
            counts = Counter(r for votes, r in worlds.items() if all(votes[i] == "yes" for i in known))
            distributions.add(tuple(counts[result] for result in RESULTS))
        require(len(distributions) == 1, "Knowing different joins changes the count")
        tally, = distributions
        require(sum(tally) == 3 ** (3 - k), "Incomplete assignments")
        rows[str(k)] = dict(zip(RESULTS, tally))
    return worlds, rows


def tally(answers):
    return {a: answers.count(a) for a in ANSWERS if a in answers}


def applications(entry, votes):
    groups = bylines(entry)
    for names in ((), ("Lady Rose",), ("Lord Briggs",), ("Lord Briggs", "Lady Rose")):
        counts = tuple("yes" if groups[judge] in names and a == "inferred" else a
                       for judge, a in zip(WRITERS + JOINERS, votes))
        yield names, counts


def summarise(entry, data):
    direct, panel, pins = readings(entry, data)
    for name in ("blue", "green"):
        orders(data, read(HERE.parent / (name + ".json")))
    worlds, joins = completions(direct["duty"])
    require([k for k, v in worlds.items() if v == "enforcement"] == [panel["duty"]],
            "Check the unique majority")
    # The first change removes a condition. The second expressly allows
    # an inference about application of a general rule to the suggested deal.
    erroneous = tuple("no" if name in (WRITERS[0], *JOINERS) else a
                      for name, a in zip(WRITERS + JOINERS, panel["duty"]))
    broad = tuple("yes" if a == "inferred" else a for a in panel["profit-share"])
    require(decision(erroneous) == "remedy" and erroneous.count("no") == 6, "Expected reversal")
    require(panel["profit-share"].count("yes") == 2 and broad.count("yes") == 7, "Application test")

    def line(xs):
        return " ".join(xs)

    observations = [line(direct[k]) + "|" + line(panel[k]) for k in VARIABLES]
    observations.extend(line(votes) + "|" + result for votes, result in worlds.items())
    observations.extend([line(erroneous) + "|" + decision(erroneous), line(broad)])
    assumptions = []
    for names, answers in applications(entry, panel["profit-share"]):
        observations.append(line(answers))
        assumptions.append(dict(infer_from=list(names), support=answers.count("yes")))
    table = "".join(f"def {v} : Opinions := ⟨.{', .'.join(direct[k])}⟩\n" for k, v in VARIABLES.items())
    summary = dict(
        writers=list(WRITERS), joiners=list(JOINERS), majority=4,
        readings=len(direct) * len(WRITERS), pins=len(pins), distinct_paragraphs=len(set(pins)),
        support={k: dict(writers=tally(direct[k]), panel=tally(panel[k])) for k in VARIABLES},
        known_joins=joins, misread_condition=tally(erroneous), with_inference=tally(broad),
        profit_share=assumptions,
        contradicted_if_all_yes=[k for k in VARIABLES if "no" in panel[k]],
        unsupported_unanimity=[k for k in VARIABLES if panel[k].count("yes") < 7],
    )
    return summary, table, "\n".join(observations) + "\n"
