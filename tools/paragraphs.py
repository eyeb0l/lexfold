"""Publish precise UKSC locations while keeping distinct editions visible."""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import cache
from itertools import groupby

from library import RESEARCH, ROUTES, read

BASE = RESEARCH / "judgments/whole"
ED = BASE / "editions"


def index(rows):
    result = {r["citation"]: r for r in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicate neutral citation")
    return result


@cache
def books():
    finder = index(read(BASE / "finder/results.json")["records"])
    locations = index(read(BASE / "locations/results.json")["records"])
    contracts = index(read(BASE / "references/results.json")["cases"])
    if not finder.keys() == locations.keys() == contracts.keys():
        raise ValueError("Editions and readings cover different judgments")
    result = {}
    for cite, book in finder.items():
        entry = locations[cite]
        source = contracts[cite]
        rows = book["paragraphs"]
        if (book["pdf"] != source["pdf"] or source["pdf"] != entry["pdf"]
                or entry["html"] != source["html"]
                or set(rows) != {str(i) for i in range(1, source["paragraphs"]+1)}):
            raise ValueError("Check editions at " + cite)
        for pin in entry["pins"]:
            if rows[str(pin["number"])] != {k:pin[k] for k in ("page", "printed")}:
                raise ValueError("Different first page for " + cite)
        pages = [(rows[str(i)]["page"], rows[str(i)]["printed"]) for i in range(1,len(rows)+1)]
        if (not all(1 <= page <= entry["pages"] and printed > 0 for page, printed in pages)
                or pages != sorted(pages) or len(set(p for p, _ in pages)) != len(set(pages))):
            raise ValueError("Check PDF numbering at " + cite)
        groups = []
        for (page, printed), sequence in groupby(enumerate(pages, 1), key=lambda x:x[1]):
            numbers = [n for n, _ in sequence]
            groups.append((numbers[0], numbers[-1], page, printed))
        result[cite] = dict(html=source["html"], pdf=source["pdf"], pages=pages, groups=groups)
    return result


def key(cite):
    return cite[1:5]+"-"+cite.split()[-1]


@cache
def variants():
    context = ED / "context"
    titles = index(read(BASE.parent / "results.json")["records"])
    files = read(BASE.parent / "papers.json")["documents"]
    dates = read(context / "observations.json")["dates"]
    claims = read(context / "claims.json")
    sources = read(context / "sources.json")
    differences = {(row["citation"],row["n"]): row for row in read(ED / "results.json")["differences"]
                   if row["kind"] in {"reference","wording"}}
    captions = read(ED / "variants.json")
    cases = {}
    for assessment in claims:
        cite = assessment["citation"]
        doc = books()[cite]
        numbers = assessment["paragraphs"]
        slug = key(cite)+"-"+str(numbers[0])
        title, web, paper = captions[slug]
        links = []
        for n in numbers:
            diff = differences.pop((cite,n))
            # A difference may occur on a continuation page.
            physical = diff["pages"][0]
            links.append(dict(n=n, page=physical, start=doc["pages"][n-1][0]))
        label = {"match":"Direct check", "context":"Context only", "unresolved":"Open"}[assessment["status"]]
        support = {"html":"Web", "pdf":"PDF", None:None}[assessment["reading"]]
        cases[slug] = dict(slug=slug, key=key(cite), citation=cite, name=titles[cite]["short"], title=title,
                           web=web, paper=paper, pdf=doc["pdf"], html=doc["html"], marked=links, label=label,
                           support=support, evidence=[sources[k] for k in assessment["evidence"]],
                           why=assessment["conclusion"], limit=assessment["limit"],
                           listing=files[cite]["case"]["url"], date=dates[cite]["case_page_label"])
    if set(cases) != set(captions) or differences or len(claims) != len(cases):
        raise ValueError("Check the passage notes")
    return [cases[k] for k in captions]


def publish(pub, chapters, judgments):
    marks = defaultdict(dict)
    for item in variants():
        for pin in item["marked"]:
            marks[item["key"]][str(pin["n"])] = [item["slug"], item["title"], pin["page"]]
    appendix = read(BASE / "finder/appendix.json")
    separate = appendix["paragraphs"]
    if (appendix["citation"] != "[2024] UKSC 36" or appendix["pdf"] != books()[appendix["citation"]]["pdf"]
            or set(separate) != {str(i) for i in range(1,34)}
            or separate["1"]["html_number"] != 476
            or any(x["html_number"] != int(k) for k,x in separate.items() if k != "1")):
        raise ValueError("Check SkyKick Appendix")
    divisions = defaultdict(list)
    for item in read(BASE / "finder/divisions.json"):
        if item["pdf"] != books()[item["citation"]]["pdf"]:
            raise ValueError("Wrong judgment for " + item["title"])
        divisions[item["citation"]].append(item)
    if len(divisions)!=13 or sum(map(len,divisions.values()))!=14:
        raise ValueError("Check judgment attachments")
    rows = []
    offsets = Counter()
    for r in judgments:
        book = books()[r["citation"]]
        offsets.update(p-n for p,n in book["pages"])
        row = dict(key=r["key"], name=r["short"], citation=r["citation"], year=str(r["year"]),
                   directions=r["directions"],
                   html=book["html"], pdf=book["pdf"], groups=book["groups"], last=len(book["pages"]),
                   marked=marks.get(r["key"], {}), divisions=divisions.get(r["citation"], []))
        if r["citation"] == appendix["citation"]:
            row["appendix"] = [(int(n), loc["page"], loc["printed"], loc["html_number"])
                               for n,loc in sorted(separate.items(), key=lambda pair:int(pair[0]))]
        rows.append(row)
    if (len(rows)!=len(books()) or offsets != {0:1676, 1:14294, 2:702}
            or sum(len(r["groups"]) for r in rows)!=4914 or sum(len(r) for r in marks.values())!=23):
        raise ValueError("Check printed page counts")
    pub.page("paragraphs", ROUTES["paragraphs"], "paragraphs", current="report", scripts=["paragraphs"],
             chapters=chapters, rows=rows, years=["2024","2025","2026"],
             description="Find any main paragraph in 130 Supreme Court judgments, with the PDF page, the printed number and notes on differences between editions.",
             index=("Research", "Judgments", "Supreme Court page numbers, neutral citations, printed and PDF pages, paragraph finder and differences between editions."))
