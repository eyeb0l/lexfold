"""Identify the named enactment using the text before reading addresses."""
from __future__ import annotations

from sources import require, single, words


# Catalogue mapping is an input to the comparison. No href from the instruction
# or its children is used to obtain either the section number or the title.
TITLES = {
    "anaw/2014/4": "Social Services and Well-being (Wales) Act 2014",
    "ukpga/1971/77": "Immigration Act 1971",
    "ukpga/1980/66": "Highways Act 1980",
    "ukpga/1981/14": "Public Passenger Vehicles Act 1981",
    "ukpga/1988/50": "Housing Act 1988",
    "ukpga/1989/29": "Electricity Act 1989",
    "ukpga/1990/8": "Town and Country Planning Act 1990",
    "ukpga/1991/22": "New Roads and Street Works Act 1991",
    "ukpga/1992/5": "Social Security Administration Act 1992",
    "ukpga/1992/52": "Trade Union and Labour Relations (Consolidation) Act 1992",
    "ukpga/1996/18": "Employment Rights Act 1996",
    "ukpga/1999/33": "Immigration and Asylum Act 1999",
    "ukpga/2000/38": "Transport Act 2000",
    "ukpga/2004/34": "Housing Act 2004",
    "ukpga/2007/3": "Income Tax Act 2007",
    "ukpga/2008/28": "Counter-Terrorism Act 2008",
    "ukpga/2008/29": "Planning Act 2008",
    "ukpga/2009/4": "Corporation Tax Act 2009",
    "ukpga/2016/19": "Immigration Act 2016",
}


def identify(root, row):
    if row["object"] != "section":
        return
    act = row["act"]
    title = TITLES[act]
    place = row["source"]
    direct = row["subject"]
    if title not in direct:
        if act in {"ukpga/2008/28", "ukpga/2008/29", "ukpga/1996/18"}:
            place = row["host"] + "-1"
            require(title in words(single(root, place)), "Wider enactment")
        elif act == "anaw/2014/4":
            place = "section-27"
            require("2014 Act" in words(single(root, row["host"] + "-1"))
                    and "“the 2014 Act” (“Deddf 2014”) means the " + title in words(single(root, place)),
                    "Reference to the 2014 Act")
        elif act == "ukpga/1988/50":
            place = "section-137"
            require("1988 Act" in direct and "“the 1988 Act” means the " + title in words(single(root, place)),
                    "Reference to the 1988 Act")
        else:
            place = "section-86"
            form = {"ukpga/2007/3": "ITA 2007", "ukpga/2009/4": "CTA 2009"}[act]
            lines = [[words(t) for t in n] for n in single(root, place).iter("{http://www.w3.org/1999/xhtml}tr")]
            require(lines.count([form, title]) == 1 and
                    (form in direct or form in words(single(root, row["host"] + "-1"))), "Abbreviation table")
    row.update(title=title, authority=place)
