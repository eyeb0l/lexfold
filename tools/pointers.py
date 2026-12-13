"""Give each annual text and each flagged occurrence a stable, citable address."""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlsplit

from library import RESEARCH, ROUTES, read

AREA = RESEARCH/"annual"
SERIES = {"ukpga":"UK Parliament", "asp":"Scottish Parliament",
          "nia":"Northern Ireland Assembly", "asc":"Senedd Cymru"}
CHECKS = {"label":"Different number", "self":"Outside its provision", "pair":"Split reference"}
STATUS = {"same":"Matches the XML target", "plain":"Plain text", "empty":"Empty link"}
COVERAGE = {"flagged":"Passages to check", "clear":"No flags", "none":"No marked links"}


def short_key(key):
    series, _, chapter, *_ = key.split("/")
    return f"{series}-{chapter}"


def reading_key(key):
    return "act-"+short_key(key)+("-cy" if key.endswith("/welsh") else "")


def flag_id(r):
    return short_key(r["key"])+"-"+str(r["index"])


def text_id(d):
    return "act-"+short_key(d["key"])+"-"+d["language"]


def location(identifier, address=None):
    """Keep anonymous XML ids distinct, even inside the same quoted amendment."""
    if re.fullmatch("p[0-9]+", identifier):
        if not address:
            return identifier
        path = urlsplit(address).path.strip("/").split("/")[3:-1]
        return location("-".join(path))+" · "+identifier
    parts = identifier.split("-")
    result = []
    while parts:
        unit = parts.pop(0)
        if unit in {"section","schedule","part","paragraph","chapter"} and parts:
            heading = unit.capitalize() if unit in {"schedule","part","chapter"} else unit
            result.append(heading+" "+parts.pop(0))
        else:
            result[-1] += "("+unit+")"
    return ", ".join(result)


def origins():
    data = read(AREA/"results.json")
    titles = {r["key"]:r["title"] for r in data["documents"]}
    for d in data["documents"]+read(AREA/"primary/results.json")["documents"]:
        yield "pointers#"+text_id(d), d["title"], [d["url"],d["xml"]]
    for r in data["flags"]:
        label = titles[r["key"]]+" · "+location(r["source"]["id"],r["source"]["address"])
        yield "pointers#"+flag_id(r), label+" · link "+str(r["index"]), [s["source"] for s in r["html"].values()]


def readings(data):
    lookup = {}
    for group in read(AREA/"readings.json"):
        for i in group["links"]:
            mark = group["act"]+"-"+str(i)
            if mark in lookup:
                raise ValueError("Two commentaries for "+mark)
            lookup[mark] = group
    if set(lookup) != {flag_id(r) for r in data["flags"]}:
        raise ValueError("Check the commentary against the current annual results")
    return lookup


def publish_pointers(pub, chapters):
    data = read(AREA/"results.json")
    notes = readings(data)
    docs = {d["key"]:d for d in data["documents"]}
    for d in docs.values():
        d["anchor"] = text_id(d)
        d["house"] = SERIES[d["series"]]
        d["findings"] = []
        d["coverage"] = ("flagged" if d["counts"].get("flagged") else
                         "clear" if d["counts"].get("links") else "none")
        d["search"] = " ".join((d["title"],d["act"],d["house"],"Welsh Cymraeg" if d["language"]=="cy" else "English"))
        d["reader"]=reading_key(d["key"])
        pub.include("Acts of 2025","pointers.html#"+d["anchor"],d["title"],d["search"],d["house"]+" · link checks")
    for r in data["flags"]:
        d = docs[r["key"]]
        r["anchor"] = flag_id(r)
        r["note"] = notes[r["anchor"]]
        r["doc"] = d
        r["place"] = location(r["source"]["id"], r["source"]["address"])
        r["where"] = location(r["ref"], r["target"]["address"])
        r["test"], = r["issues"]
        terms = [d["search"],r["place"],r["label"],r["where"],r["note"]["text"],
                 r["left"],r["right"],r["source"]["id"],r["ref"],CHECKS[r["test"]]]
        if "preceding" in r:
            p = r["preceding"]
            p["where"] = location(p["ref"],p["address"])
            terms.extend((p["where"],p["ref"]))
        for view in r["html"].values():
            for element in [view]+([view["preceding"]] if "preceding" in view else []):
                if element["status"] == "same":
                    element["destination"] = urljoin(view["source"], element["href"])
        r["search"] = " ".join(terms)
        d["findings"].append((r["anchor"],r["place"]+" · "+r["label"],r["index"]))
        pub.include("References in Acts","pointers.html#"+r["anchor"],
                    d["title"]+" · "+r["place"]+" · "+r["label"], r["search"], CHECKS[r["test"]])
    scope = [("test","Check",list(CHECKS.items())),("later","On 1 Dec 2026",list(STATUS.items()))]
    inventory = [("series","Legislature",list(SERIES.items())), ("coverage","Coverage",list(COVERAGE.items()))]
    rows = sorted(data["flags"],key=lambda r:list(CHECKS).index(r["test"]))
    extension = read(AREA/"primary/results.json")
    for d in extension["documents"]:
        d["anchor"] = text_id(d)
        number = int(d["act"].split("/")[-1])
        d["citation"] = (f"Local Act · 2025 c. {('i','ii')[number-1]}" if d["series"]=="ukla"
                         else f"Church Measure · 2025 No. {number}")
        d["reader"]=reading_key(d["key"])
        pub.include("Primary legislation","pointers.html#"+d["anchor"],d["title"],d["act"],d["citation"]+" · link checks")
    pub.page("pointers",ROUTES["pointers"],"pointers",current="report",data=data,rows=rows,extension=extension,
             scope=scope,inventory=inventory,checks=CHECKS,status=STATUS,chapters=chapters,
             description="Inspect 54 references and look up 2025 primary legislation, including local Acts and Church Measures.")
