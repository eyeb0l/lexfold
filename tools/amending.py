"""Read the initial sentence and link each of its short references to the Act reader."""
from collections import defaultdict
import gzip
import json

from act_text import readouts
from library import RESEARCH
from pointers import reading_key, location

AREA = RESEARCH / "annual/company/ranges"
RENT = "ukpga/2025/26/enacted"
TARGETS = {
    "ukpga/1981/14": "Public Passenger Vehicles Act 1981",
    "ukpga/1988/50": "Housing Act 1988",
    "ukpga/1990/8": "Town and Country Planning Act 1990",
    "ukpga/1991/22": "New Roads and Street Works Act 1991",
    "ukpga/2000/38": "Transport Act 2000",
    "ukpga/2004/34": "Housing Act 2004",
    "ukpga/2007/3": "Income Tax Act 2007",
    "ukpga/2009/4": "Corporation Tax Act 2009",
}


def figures():
    with gzip.open(AREA / "register.json.gz") as file:
        register = json.load(file)
    directions = {(d["edition"], d["source"]): d for d in register["directions"]}
    pair = []
    for section in ("62", "105"):
        start = "section-" + section + "-"
        d = directions[RENT, start + "1"]
        pair.append(dict(section=section, join=d["join"], url=reading_key(RENT) + ".html#" + start,
                         members=[int(m.removeprefix(start)) for m in d["members"]]))
    if [(d["members"], d["join"]) for d in pair] != [([2,4], "and"), ([2,3,4], "to")]:
        raise ValueError("Check the two directions in the Renters’ Rights Act")
    pages = readouts()
    groups = defaultdict(list)
    ordered = sorted(register["sections"], key=lambda s: int(s["edition"].split("/")[2]))
    for section in ordered:
        key = section["edition"]
        start = section["source"]
        root = reading_key(key) + ".html#"
        title = TARGETS.get(section["act"])
        links = []
        for member in section["members"]:
            for link in member["links"]:
                if link["role"] != "instruction":
                    continue
                prefix = "https://www.legislation.gov.uk/" + section["act"] + "/section/"
                dest = link["href"].removeprefix(prefix)
                if (not title or not link["short"] or "/" in dest
                        or link["agrees"] != (dest == section["section"])):
                    raise ValueError(f"Check the address at {link['source']}")
                links.append(dict(source=location(member["address"]), text=link["label"],
                                  destination=dest, number=link["index"],
                                  reader=root + "out-" + str(link["index"])))
        if links:
            common, = {link["destination"] for link in links}
            groups[pages[key]["title"]].append(dict(title=title, source=location(start),
                text=directions[key, start]["text"], url=root + start, links=links,
                section=section["section"], reached=common))
    return pair, groups
