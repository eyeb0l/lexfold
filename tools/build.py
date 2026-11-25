"""Build the static research publication from editable evidence records."""

import collections
import gzip
import hashlib
import html
import json
import re
import shutil
import zipfile
from pathlib import Path
from urllib.parse import urlsplit
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markdown_it import MarkdownIt
from figures import chart

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site"
DOWNLOAD = OUT / "downloads"
env = Environment(
    loader=FileSystemLoader(ROOT / "web/templates"), autoescape=select_autoescape()
)
md = MarkdownIt("commonmark", {"html": False}).enable("table")
nav = [
    ("Report", "report.html"),
    ("Areas of law", "areas.html"),
    ("Proposals", "catalogue.html"),
    ("Drafts", "drafts.html"),
    ("Atlas", "atlas.html"),
    ("Sources", "sources.html"),
]
groups = {
    "A": "Repeal",
    "B": "Consolidation",
    "C": "Harmonisation",
    "D": "Simplification",
    "E": "Administrative reform",
    "F": "Substantive policy reform",
}
fields = {
    "problem": "The decision at stake",
    "law": "Applicable law",
    "evidence": "Evidence",
    "proposal": "Proposed intervention",
    "effects": "Rights, duties and powers",
    "distribution": "Who bears the costs?",
    "implementation": "Implementation and scope",
    "objection": "The strongest objection",
    "confidence": "Confidence and uncertainty",
}
draftfields = {
    "notes": "Explanatory notes",
    "correspondence": "Provision correspondence",
    "consequences": "Consequential changes",
    "savings": "Transition and savings",
    "tests": "Cases under both texts",
    "limitations": "Limits of equivalence",
}
chapters = {
    "summary": "Executive summary",
    "history": "Previous reforms and comparators",
    "graph": "Testing the dependency graph",
    "definitions": "Comparing statutory definitions",
    "method": "Methodology and limitations",
    "impact": "Costs and distribution",
    "roadmap": "Implementation roadmap",
    "review": "Critical review",
    "repeal": "A repeal under scrutiny",
    "outcomes": "Observed outcomes",
    "timeliness": "Information request outcomes",
    "updates": "Changes since the baseline",
}


def esc(v):
    return html.escape(str(v), quote=True)


def slug(value):
    return re.sub("[^a-z0-9]+", "-", value.lower()).strip("-")


def a(href, label, cls=""):
    return f'<a class="{cls}" href="{esc(href)}">{esc(label)}</a>'


def load(p):
    return json.loads(p.read_text())


def page(file, title, body, description="", current=""):
    template = env.get_template("base.html")
    (OUT / file).write_text(
        template.render(
            title=title,
            description=description
            or title + " in Project Lexfold’s historical research edition.",
            base="",
            content=body,
            nav=nav,
            current=current or file,
        )
    )


def head(k, title, lede=""):
    return (
        f'<div class="bodyhead"><div class="eyebrow">{esc(k)}</div><h1>{esc(title)}</h1>'
        + (f'<p class="lede">{esc(lede)}</p>' if lede else "")
        + "</div>"
    )


def fieldfile(area):
    return "area-" + slug(area) + ".html"


def chapterlist():
    return [
        (k, v)
        for k, v in chapters.items()
        if (ROOT / f"research/chapters/{k}.md").exists()
    ]


def article(file):
    source = file.read_text()
    return (
        md.render(source.split("\n", 1)[1])
        .replace(
            "<table>",
            '<div class="tablewrap" tabindex="0" role="region" aria-label="Scrollable data table"><table>',
        )
        .replace("</table>", "</table></div>")
    )


def section(label, content):
    return f'<section id="{slug(label)}"><h2>{esc(label)}</h2><p>{esc(content)}</p></section>'


def tools(target, options=None, placeholder="Search"):
    pieces = [
        f'<form class="tools" onsubmit="return false" data-filter="{target}"><label>{esc(placeholder)}<input type="search" placeholder="Enter a word or reference"></label>'
    ]
    for key, label, opts in options or []:
        pieces.append(
            f'<label>{esc(label)}<select name="{key}"><option value="">Show all</option>'
            + "".join(f'<option value="{esc(v)}">{esc(n)}</option>' for v, n in opts)
            + "</select></label>"
        )
    return (
        "".join(pieces)
        + '<button type="reset">Clear</button><span class="catalogue-count" role="status" aria-live="polite"></span></form>'
    )


def entry(link, title, meta="", side="", attrs=""):
    return f'<article class="entry" data-item {attrs}><span class="meta">{esc(meta)}</span><h2>{a(link, title, "rowtitle")}</h2><small>{esc(side)}</small></article>'


def zipfiles(dest, paths):
    with zipfile.ZipFile(
        dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=4
    ) as z:
        for path in sorted(paths):
            if (
                path.is_file()
                and "__pycache__" not in path.parts
                and not any(s.startswith(".") for s in path.relative_to(ROOT).parts)
            ):
                info = zipfile.ZipInfo(
                    path.relative_to(ROOT).as_posix(), (2025, 1, 1, 0, 0, 0)
                )
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, path.read_bytes())


def main():
    OUT.mkdir(exist_ok=True)
    DOWNLOAD.mkdir(exist_ok=True)
    shutil.copytree(ROOT / "web/assets", OUT / "assets", dirs_exist_ok=True)
    sets = [load(f) for f in sorted((ROOT / "research").glob("*/data.json"))]
    areas = [x for s in sets for x in s["areas"]]
    ds = [x for s in sets for x in s["dossiers"]]
    drafts = [x for s in sets for x in s["drafts"]]
    byid = {x["id"]: x for x in ds + drafts}
    assert len(byid) == len(ds) + len(drafts)
    reviews = [
        x for f in sorted((ROOT / "research/reviews").glob("*.json")) for x in load(f)
    ]
    sources = load(ROOT / "data/sources.json")
    src = {r["url"]: r for r in sources}

    def refs(urls):
        return (
            '<ol class="refs">'
            + "".join(
                "<li>" + a(u, src.get(u, {}).get("title", u)) + "</li>" for u in urls
            )
            + "</ol>"
        )

    def review(item):
        rows = [r for r in reviews if r["id"] == item]
        if not rows:
            return "<p>Separate review is outstanding.</p>"
        return "".join(
            "<details><summary>Independent AI review · "
            + esc(r["id"])
            + "</summary>"
            + "".join(
                f"<p><strong>{l}.</strong> {esc(r[k])}</p>"
                for k, l in [
                    ("objection", "Objection"),
                    ("evidence", "Check"),
                    ("disposition", "Review finding"),
                ]
            )
            + refs(r.get("sources", []))
            + "</details>"
            for r in rows
        )

    corpus = load(ROOT / "data/analysis.json")
    ins = corpus["summary"]
    g = corpus["graph"]
    ol = corpus["overlap"]
    total = sum(ol.values())
    only = ol["namedOnly"]
    plate = f'<figure class="plate"><div class="kicker">Corpus study · cross-references</div><h2>What the title search found</h2><span class="big">{only}</span><p>of {total} detected pairs of sampled instruments appeared only in the title search. Some matches are mentions rather than legal dependencies.</p><div class="chartbar" aria-hidden="true"><span style="width:{100 * only / total:.3f}%"></span></div><figcaption class="legend">{only} title only &nbsp; / &nbsp; {ol["both"]} both methods &nbsp; / &nbsp; {ol["taggedOnly"]} tags only</figcaption><p>{a("graph.html", "Read the comparison →")}</p></figure>'
    intro = (
        '<div class="hero"><div><div class="eyebrow">The United Kingdom’s legislative architecture</div><h1>Which law applies?</h1><p class="lede">An investigation into the rules people must piece together, the protections those rules provide, and what can safely be rewritten.</p><div class="links">'
        + a("summary.html", "Read the findings →", "button")
        + a("catalogue.html", "Explore the proposals")
        + "</div></div>"
        + plate
        + "</div>"
    )
    featured = [
        (
            "TX-01",
            "Taxation",
            "At the boundary, £1,000 is enough",
            "Two amending instruments and two different formulations in official manuals lead to a test with an exact answer.",
        ),
        (
            "HOU-01",
            "Housing",
            "One deposit, two receipt dates",
            "A transfer from a holding deposit can start a legal clock for only part of the sum a tenant pays.",
        ),
        (
            "CJ-01",
            "Civil procedure",
            "Where three words are placed",
            "An instruction to amend a court rule and a dated consolidation place the territorial qualification in different positions.",
        ),
    ]
    features = "".join(
        f'<article class="feature"><span class="meta">{esc(k)}</span><h3>{a(i + ".html", t)}</h3><p>{esc(v)}</p></article>'
        for i, k, t, v in featured
    )
    intro += (
        '<div class="sectiontop"><h2>Findings in focus</h2>'
        + a("report.html", "Full report →")
        + '</div><div class="features">'
        + features
        + "</div>"
    )
    intro += '<div class="sectiontop"><h2>Explore the research</h2></div>' + "".join(
        entry(link, title, meta, sub)
        for link, title, meta, sub in [
            (
                "areas.html",
                "Investigations by area of law",
                "Survey",
                f"{len(areas)} area studies",
            ),
            (
                "drafts.html",
                "Read the law beside a proposed revision",
                "Drafting",
                f"{len(drafts)} exercises",
            ),
            (
                "atlas.html",
                "Follow a provision to the law it cites",
                "Atlas",
                f"{len(ins)} instruments",
            ),
            (
                "review.html",
                "Examine objections and rejected options",
                "Review",
                "AI-assisted scrutiny",
            ),
            (
                "downloads.html",
                "Download the evidence and reproduce the analysis",
                "Archive",
                "Data, source and drafts",
            ),
        ]
    )
    page(
        "index.html",
        "Which law applies?",
        intro,
        "Independent research into the complexity of UK legislation, with evidence, proposed legal text and reproducible data.",
    )
    area_names = {x["name"] for x in areas}
    seen = {d["area"] for d in ds}
    if seen - area_names:
        raise ValueError(seen - area_names)
    priorities = load(ROOT / "data/priorities.json")
    stage = {i: r["stage"] for r in priorities for i in r["ids"]}
    assert set(stage) == {d["id"] for d in ds}
    paths = load(ROOT / "data/pathways.json")
    excerpts = load(ROOT / "data/comparisons.json")
    crosswalks = load(ROOT / "data/crosswalks.json")
    rows = ""
    for d in ds:
        classes = re.findall(r"\b[A-F]\b", d["classification"])
        attr = f'data-area="{esc(d["area"])}" data-kind="{esc("|".join(classes))}" data-search="{esc(" ".join(str(d[k]) for k in ["id", "title", "area", "proposal", "law"]))}"'
        rows += entry(d["id"] + ".html", d["title"], d["id"], d["area"], attr)
        scope = " · ".join(groups[k] for k in classes)
        links = "".join(
            a(t["id"] + ".html", t["title"]) for t in drafts if t["dossier"] == d["id"]
        )
        aside = (
            '<aside class="aside"><div class="kicker">In the catalogue</div>'
            + a(fieldfile(d["area"]), d["area"])
            + a("catalogue.html", "All proposals")
            + links
            + a("#evidence", "Supporting sources")
            + a("#scrutiny", "Critical review")
            + "</aside>"
        )
        # Anchor evidence sources separately from narrative evidence.
        content = (
            "".join(section(label, d[k]) for k, label in fields.items())
            + section("Priority", stage[d["id"]])
            + a("roadmap.html", "See the implementation conditions →")
        )
        route = next((r for r in paths if d["id"] in r["ids"]), None)
        if route:
            content += (
                "<section><h2>"
                + esc(route["title"])
                + "</h2><p>"
                + esc(route["reason"])
                + "</p><ul>"
                + "".join(
                    "<li>" + a(i + ".html", byid[i]["title"]) + "</li>"
                    for i in route["ids"]
                    if i != d["id"]
                )
                + "</ul></section>"
            )
        page(
            d["id"] + ".html",
            d["title"],
            head(d["id"] + " · " + scope, d["title"])
            + f'<div class="layout">{aside.replace("#evidence", "#source-list")}<div class="study">{content}<section id="scrutiny"><h2>Critical review</h2>{review(d["id"])}</section><section id="source-list"><h2>Supporting sources</h2>{refs(d["sources"])}</section></div></div>',
            current="catalogue.html",
        )
    page(
        "catalogue.html",
        "Reform catalogue",
        head(
            "Reform programme",
            "Reform catalogue",
            f"{len(ds)} interventions, including conditional trials and options for legislation. Each identifies its legal effect, affected groups and strongest objection.",
        )
        + tools(
            "catalogue",
            [
                ("area", "Area", [(x, x) for x in sorted(area_names)]),
                ("kind", "Intended effect", list(groups.items())),
            ],
            "Search proposals",
        )
        + '<div class="list" id="catalogue">'
        + rows
        + "</div>",
    )
    rows = ""
    for x in sorted(areas, key=lambda r: r["name"]):
        linked = [d for d in ds if d["area"] == x["name"]]
        rows += entry(
            fieldfile(x["name"]),
            x["name"],
            "Area study",
            f"{len(linked)} proposal" + ("s" if len(linked) != 1 else ""),
        )
        page(
            fieldfile(x["name"]),
            x["name"],
            head("Area of law", x["name"])
            + '<div class="layout"><aside class="aside">'
            + a("areas.html", "All areas of law")
            + '</aside><div><div class="prose"><p>'
            + esc(x["analysis"])
            + "</p></div><h2>Reform proposals</h2>"
            + "".join(entry(d["id"] + ".html", d["title"], d["id"]) for d in linked)
            + "<h2>Evidence</h2>"
            + refs(x["sources"])
            + "</div></div>",
            current="areas.html",
        )
    page(
        "areas.html",
        "Areas of law",
        head(
            "Sector investigations",
            "Areas of law",
            "Each study begins with a legal decision and identifies who has to take it, under which law and in which jurisdiction.",
        )
        + '<div class="list">'
        + rows
        + "</div>",
    )
    rows = ""
    for d in drafts:
        parent = byid[d["dossier"]]
        rows += entry(d["id"] + ".html", d["title"], d["id"], parent["area"])
        before = parent["law"]
        excerpt = excerpts[d["id"]]
        oldtext = (
            '<details class="comparison-source" open><summary>'
            + esc(excerpt["label"])
            + "</summary><blockquote>"
            + esc(excerpt["text"])
            + "</blockquote>"
            + a(excerpt["source"], "Read this provision in context →")
            + "</details>"
        )
        body = (
            head(
                "Exposure draft · " + d["id"],
                d["title"],
                "A worked legislative comparison. The proposed text has no legal effect.",
            )
            + "<p>"
            + a(parent["id"] + ".html", "Read the underlying proposal →")
            + "</p>"
        )
        body += (
            '<div class="two"><div class="sheet"><h2>Existing framework</h2>'
            + esc(before)
            + oldtext
            + '</div><div class="sheet proposal"><h2>Proposed wording</h2>'
            + esc(d["text"])
            + '</div></div><div class="study">'
            + "".join(section(label, d[k]) for k, label in draftfields.items())
            + "<section><h2>Separate scrutiny</h2>"
            + review(d["id"])
            + "</section><section><h2>Sources</h2>"
            + refs(d["sources"])
            + "</section></div>"
        )
        table = (
            '<div class="tablewrap" role="region" aria-label="Provision correspondence" tabindex="0"><table><thead><tr><th>Existing provision</th><th>Destination</th><th>Function</th></tr></thead><tbody>'
            + "".join(
                "<tr>" + "".join("<td>" + esc(cell) + "</td>" for cell in row) + "</tr>"
                for row in crosswalks[d["id"]]
            )
            + "</tbody></table></div>"
        )
        body = body.replace(
            "<h2>Provision correspondence</h2>",
            "<h2>Provision correspondence</h2>" + table,
        )
        page(d["id"] + ".html", d["title"], body, current="drafts.html")
    page(
        "drafts.html",
        "Legislative drafting",
        head(
            "Text and legal effect",
            "Legislative drafting",
            f"{len(drafts)} exercises set proposed clauses beside the existing framework, trace the source provisions and test where outcomes might diverge.",
        )
        + '<div class="list">'
        + rows
        + "</div>",
    )
    for k, title in chapterlist():
        if k == "review":
            continue
        file = ROOT / f"research/chapters/{k}.md"
        title = file.read_text().splitlines()[0][2:]
        schedule = ""
        if k == "roadmap":
            schedule = (
                '<div class="sectiontop"><h2>Programme by proposal</h2></div>'
                + "".join(
                    "<h3>"
                    + esc(r["stage"])
                    + "</h3><p>"
                    + esc(r["gate"])
                    + "</p><ul>"
                    + "".join(
                        "<li>" + a(i + ".html", i + " · " + byid[i]["title"]) + "</li>"
                        for i in r["ids"]
                    )
                    + "</ul>"
                    for r in priorities
                )
            )
        page(
            k + ".html",
            title,
            head("Research report", title)
            + '<div class="layout"><aside class="aside">'
            + a("report.html", "Report contents")
            + "".join(a(n + ".html", v) for n, v in chapterlist() if n != k)
            + '</aside><div class="prose">'
            + chart(k)
            + article(file)
            + schedule
            + "</div></div>",
            current="report.html",
        )
    report = (
        head(
            "Research publication",
            "The Lexfold report",
            "An investigation of where legislative complexity changes a practical answer, where it protects a legitimate distinction, and how to tell the difference.",
        )
        + '<div class="links">'
        + a("summary.html", "Executive summary", "button")
        + a("downloads/report.md", "Download the complete report")
        + '</div><div class="sectiontop"><h2>Analysis</h2></div>'
    )
    report += (
        "".join(entry(k + ".html", v, "Chapter") for k, v in chapterlist())
        + entry("areas.html", "Sector findings and proposals", "Research")
        + entry("drafts.html", "Legislative text and outcome tests", "Drafting")
    )
    page("report.html", "Research report", report)
    revfile = ROOT / "research/chapters/review.md"
    reviewintro = (
        article(revfile)
        if revfile.exists()
        else "<p>Investigators challenged proposals prepared by a different investigator. This is AI-assisted scrutiny.</p>"
    )
    page(
        "review.html",
        "Critical review",
        head("Research assurance", "Critical review")
        + '<div class="prose">'
        + reviewintro
        + '</div><div class="sectiontop"><h2>Findings by proposal and draft</h2></div>'
        + "".join(
            "<div>" + a(i + ".html", byid[i]["title"]) + review(i) + "</div>"
            for i in byid
        ),
    )
    access = {r["url"]: r for r in load(ROOT / "docs/source-access.json")["sources"]}
    sourceitems = ""
    for r in sorted(sources, key=lambda x: (x["kind"], x["title"])):
        sourceitems += (
            f'<li data-item data-kind="{esc(r["kind"])}" data-search="{esc(r["title"] + " " + r["url"] + " " + " ".join(r["usedBy"]))}"><span class="kicker">{esc(r["publisherHost"])}</span><strong>{a(r["url"], r["title"])}</strong><small>Used in '
            + ", ".join(
                a(t + ".html", t)
                if t in byid or t in chapters
                else a(fieldfile(t), t)
                if t in area_names
                else esc(t)
                for t in r["usedBy"]
            )
            + "</small>"
            + (
                "<small>Access note. " + esc(access[r["url"]]["judgement"]) + "</small>"
                if access.get(r["url"], {}).get("judgement")
                else ""
            )
            + "</li>"
        )
    page(
        "sources.html",
        "Source library",
        head(
            "Evidence register",
            "Source library",
            f"{len(sources)} distinct source links cited in the research. Search by provision, title, publisher or proposal identifier.",
        )
        + tools(
            "sources",
            [
                (
                    "kind",
                    "Source type",
                    [(k, k) for k in sorted({r["kind"] for r in sources})],
                )
            ],
            "Search sources",
        )
        + '<ul class="sourcegrid" id="sources">'
        + sourceitems
        + "</ul>",
    )
    atlas(ins, g)
    definition_index()
    publish_files(ds, drafts, areas, reviews, src)
    print(
        f"{len(ds)} proposals, {len(areas)} areas, {len(drafts)} drafts, {len(reviews)} separate review records, {len(sources)} sources."
    )


def atlas(instruments, graph):
    lookup = {d["id"]: d for d in instruments}
    names = {k: d["title"] for k, d in lookup.items()}

    def filename(k):
        return "atlas-" + k.replace("/", "-") + ".html"

    def leg(k):
        return "https://www.legislation.gov.uk/" + k + "/2025-01-01"

    rows = ""
    for r in sorted(instruments, key=lambda x: x["title"]):
        k = r["id"]
        rows += entry(
            filename(k),
            r["title"],
            k.replace("/", " / "),
            f"{r['provisions']:,} provisions",
            f'data-field="{esc(r["field"])}"',
        )
        outgoing = [e for e in graph if e["source"] == k]
        incoming = [e for e in graph if e["target"] == k]
        body = (
            head(
                "Legislative atlas · " + k,
                r["title"],
                f"{r['provisions']:,} addressable provision occurrences. The source contains {r['tagged']:,} extracted tagged references and {r['named']:,} full-title matches to other sampled instruments.",
            )
            + '<div class="links">'
            + a(leg(k), "Read the dated legislation →")
            + a("atlas.html", "Choose an instrument")
            + "</div>"
        )
        body += '<div class="sectiontop"><h2>Outgoing references</h2></div><p>Open a target to see the provisions where its reference was found. A reference can be an amendment, an exception or a mention.</p>'
        if outgoing:
            body += (
                tools("targets", placeholder="Filter targets") + '<div id="targets">'
            )
            for e in sorted(
                outgoing, key=lambda x: names.get(x["target"], x["target"])
            ):
                target = e["target"]
                nt = names.get(target, target)
                body += (
                    "<details data-item><summary>"
                    + esc(nt)
                    + "</summary><p>"
                    + a(filename(target), "Explore the sampled target")
                    + "</p>"
                    if target in names
                    else "<details data-item><summary>"
                    + esc(nt)
                    + "</summary><p>"
                    + a(
                        "https://www.legislation.gov.uk/" + target,
                        "Target outside sample →",
                    )
                    + "</p>"
                )
                for method, provs in e["methods"].items():
                    body += (
                        f"<p><strong>{esc(method)}</strong> · "
                        + ", ".join(a(leg(p), p[len(k) + 1 :]) for p in provs)
                        + "</p>"
                    )
                body += "</details>"
            body += "</div>"
        else:
            body += "<p>No outgoing instrument target resolved by these methods.</p>"
        body += "<h2>References from the sample</h2>" + (
            "".join(
                "<p>" + a(filename(e["source"]), names[e["source"]]) + "</p>"
                for e in incoming
            )
            or "<p>No incoming target identified in this sample.</p>"
        )
        page(filename(k), r["title"], body, current="atlas.html")
    body = (
        head(
            "Data and dependencies",
            "Legislative atlas",
            f"{len(instruments)} selected instruments, {sum(x['provisions'] for x in instruments):,} provision occurrences. Follow an instrument to the provisions behind its measured links.",
        )
        + "<p>"
        + a("graph.html", "How to interpret a missing link →")
        + " &nbsp; "
        + a("terms.html", "Compare defined terms →")
        + "</p>"
    )
    body += (
        tools(
            "instruments",
            [
                (
                    "field",
                    "Field",
                    [(s, s.title()) for s in sorted({x["field"] for x in instruments})],
                )
            ],
            "Search instruments",
        )
        + '<div class="list" id="instruments">'
        + rows
        + "</div>"
    )
    page("atlas.html", "Legislative atlas", body)


def definition_index():
    dataset = load(ROOT / "data/definitions.json")
    rows = []
    for term in dataset["sharedTerms"]:
        variants = []
        for version in term["variants"]:
            pins = ", ".join(
                a(
                    row["pin"],
                    row["instrument"]
                    + " · "
                    + urlsplit(row["pin"])
                    .path.partition(row["instrument"] + "/")[2]
                    .removesuffix("/2025-01-01"),
                )
                for row in version["occurrences"]
            )
            variants.append(
                "<li><p>"
                + esc(version["formula"])
                + "</p><small>"
                + pins
                + "</small></li>"
            )
        rows.append(
            '<details data-item data-search="'
            + esc(term["term"])
            + '"><summary>'
            + esc(term["term"])
            + " · "
            + str(term["instruments"])
            + " instruments</summary><ol>"
            + "".join(variants)
            + "</ol></details>"
        )
    page(
        "terms.html",
        "Statutory definitions",
        head(
            "Corpus study",
            "Statutory definitions",
            f"{len(rows)} labels recovered in multiple sampled instruments. Inspect the wording and follow its source before drawing conclusions about its scope.",
        )
        + "<p>"
        + a("definitions.html", "Read the study and its counterexamples →")
        + "</p>"
        + tools("terms", placeholder="Search defined terms")
        + '<div id="terms">'
        + "".join(rows)
        + "</div>",
        current="atlas.html",
    )


def publish_files(ds, drafts, areas, reviews, src):
    priorities = load(ROOT / "data/priorities.json")
    pathways = load(ROOT / "data/pathways.json")
    crosswalks = load(ROOT / "data/crosswalks.json")
    for f in [
        "instruments.csv",
        "analysis.json",
        "sources.json",
        "corpus.json.gz",
        "sensitivity.json",
        "definitions.json",
    ]:
        shutil.copyfile(ROOT / "data" / f, DOWNLOAD / f)

    def dump(name, content):
        (DOWNLOAD / name).write_text(
            json.dumps(content, ensure_ascii=False, indent=2) + "\n"
        )

    dump(
        "catalogue.json",
        [
            dict(
                d,
                priority=next(p["stage"] for p in priorities if d["id"] in p["ids"]),
                related=next(
                    (
                        [i for i in p["ids"] if i != d["id"]]
                        for p in pathways
                        if d["id"] in p["ids"]
                    ),
                    [],
                ),
            )
            for d in ds
        ],
    )
    dump(
        "drafts.json",
        [dict(d, table=crosswalks[d["id"]]) for d in drafts],
    )
    dump("areas.json", areas)
    dump("reviews.json", reviews)

    def refs(row):
        return "\n".join(
            f"- [{src.get(u, {}).get('title', u)}]({u})" for u in row["sources"]
        )

    def textrecord(r, keys):
        return "\n\n".join(
            [f"## {r['id']} · {r['title']}"]
            + [f"### {label}\n\n{r[k]}" for k, label in keys.items()]
            + ["### Sources\n\n" + refs(r)]
        )

    drafttext = "\n\n".join(
        textrecord(r, {"text": "Draft provisions", **draftfields})
        + "\n\n### Correspondence table\n\n| Existing provision | Draft destination | Function |\n|---|---|---|\n"
        + "\n".join("| " + " | ".join(row) + " |" for row in crosswalks[r["id"]])
        for r in drafts
    )
    (DOWNLOAD / "draft-legislation.md").write_text(
        "# Proposed legislative text and legal-effect assessments\n\nHistorical baseline, 1 January 2025. These are illustrative drafts.\n\n"
        + drafttext
    )
    chapters_text = [
        (ROOT / f"research/chapters/{k}.md").read_text() for k, _ in chapterlist()
    ]
    report = "\n\n".join(
        [
            "# Project Lexfold · Research report",
            "Independent AI-assisted research. UK historical baseline, 1 January 2025.",
        ]
        + chapters_text
        + ["# Area investigations"]
        + [f"## {r['name']}\n\n{r['analysis']}\n\n" + refs(r) for r in areas]
        + ["# Reform dossiers"]
        + [textrecord(r, {"classification": "Classification", **fields}) for r in ds]
        + ["# Draft legislation", drafttext, "# Objections and decisions"]
        + [
            f"## {r['id']}\n\n{r['objection']}\n\n{r['evidence']}\n\n{r['disposition']}\n\n"
            + refs(r)
            for r in reviews
        ]
    )
    # Standalone report uses internal section targets for publication-page links.
    bylabels = {**chapters, **{r["id"]: r["id"] for r in ds + drafts}}

    def internal(match):
        label, destination = match.groups()
        return label + " (see " + bylabels.get(destination, destination) + ")"

    (DOWNLOAD / "report.md").write_text(
        re.sub(r"\[([^\]]+)\]\(([\w-]+)\.html\)", internal, report)
    )
    (DOWNLOAD / "executive-summary.md").write_text(
        re.sub(r"\[([^\]]+)\]\(([\w-]+)\.html\)", internal, chapters_text[0])
    )
    zipfiles(DOWNLOAD / "official-captures.zip", (ROOT / "data/raw").glob("*"))
    paths = []
    for folder in ["tools", "research", "web", "tests", "docs"]:
        paths.extend((ROOT / folder).rglob("*"))
    paths += [
        ROOT / "data" / n
        for n in [
            "sample.txt",
            "sources.json",
            "pathways.json",
            "comparisons.json",
            "crosswalks.json",
            "priorities.json",
            "sensitivity.json",
            "definitions.json",
        ]
        if (ROOT / "data" / n).exists()
    ] + [ROOT / "README.md", ROOT / "requirements.txt"]
    zipfiles(DOWNLOAD / "research-materials.zip", paths)
    shutil.copyfile(ROOT / "docs/source-access.json", DOWNLOAD / "source-access.json")
    shutil.copyfile(ROOT / "research/chapters/roadmap.md", DOWNLOAD / "roadmap.md")
    reviewtext = (
        (ROOT / "research/chapters/review.md").read_text()
        + "\n\n"
        + "\n\n".join(
            f"## {r['id']}\n\n{r['objection']}\n\n{r['evidence']}\n\n{r['disposition']}\n\n"
            + refs(r)
            for r in reviews
        )
    )
    (DOWNLOAD / "adversarial-review.md").write_text(
        re.sub(r"\[([^\]]+)\]\(([\w-]+)\.html\)", internal, reviewtext)
    )
    with (DOWNLOAD / "roadmap.md").open("a") as out:
        for stage in load(ROOT / "data/priorities.json"):
            out.write(
                "\n## "
                + stage["stage"]
                + "\n\n"
                + stage["gate"]
                + "\n\n"
                + "\n".join(
                    "- " + i + " · " + next(d["title"] for d in ds if d["id"] == i)
                    for i in stage["ids"]
                )
                + "\n"
            )
    items = [
        (
            "definitions.json",
            "Shared definitions",
            "Normalised wording, scope of extraction and links to each observed provision.",
        ),
        (
            "source-access.json",
            "External source checks",
            "Retrieval status, identifiers and limitations recorded for registered links.",
        ),
        (
            "roadmap.md",
            "Implementation roadmap",
            "Priorities, decision conditions and proposals by stage.",
        ),
        (
            "adversarial-review.md",
            "Adversarial review report",
            "Separate objections, primary-source checks and outcomes.",
        ),
        (
            "report.md",
            "Complete research report",
            "Chapters, field studies, full dossiers, draft legislation and objections.",
        ),
        (
            "executive-summary.md",
            "Executive summary",
            "The main findings and decisions in a standalone text.",
        ),
        (
            "catalogue.json",
            "Structured reform catalogue",
            "Stable identifiers, legal effects, confidence and source links.",
        ),
        (
            "draft-legislation.md",
            "Draft legislation and explanatory material",
            "Clauses, provision correspondence, savings and test cases.",
        ),
        (
            "drafts.json",
            "Machine-readable drafts",
            "Structured legislative exercises and references.",
        ),
        (
            "reviews.json",
            "Adversarial review records",
            "Objections, evidence checks and recommendations from separate AI reviewers.",
        ),
        (
            "sources.json",
            "Source and citation registry",
            "Source links, titles, publisher domains and uses.",
        ),
        (
            "instruments.csv",
            "Instrument inventory",
            "Per-instrument metrics and SHA-256 digests of the official XML.",
        ),
        (
            "sensitivity.json",
            "Table sensitivity analysis",
            "Additional matches inside and outside addressable provisions, kept separate from the baseline.",
        ),
        (
            "analysis.json",
            "Dependency graph",
            "Source and target pairs, detection channels and provision addresses.",
        ),
        (
            "corpus.json.gz",
            "Provision and reference dataset",
            "Gzipped JSON including unresolved targets, extent metadata and editorial effects.",
        ),
        (
            "official-captures.zip",
            "Official source captures",
            "The frozen, compressed CLML inputs for offline reconstruction.",
        ),
        (
            "research-materials.zip",
            "Research materials and tools",
            "Field evidence, analysis scripts, tests, methodology, publication templates and build instructions.",
        ),
    ]
    body = (
        head(
            "Research archive",
            "Downloads",
            "Open formats for independent inspection. Download both archives and extract them into the same directory to reproduce the publication offline with the build dependencies installed.",
        )
        + '<div class="list">'
    )
    for f, label, description in items:
        size = (DOWNLOAD / f).stat().st_size
        body += f'<article class="entry"><span class="meta">{esc(f.split(".")[-1])} · {size / 1024:,.0f} KB</span><div><h2><a class="rowtitle" download href="downloads/{f}">{esc(label)} ↓</a></h2><small>{esc(description)}</small></div></article>'
    page(
        "downloads.html",
        "Data and downloads",
        body
        + "</div><p>Contains public sector information licensed under the "
        + a(
            "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
            "Open Government Licence v3.0",
        )
        + ". Source documents retain their own notices.</p>",
    )


if __name__ == "__main__":
    main()
