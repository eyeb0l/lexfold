"""Dated checks of the legislative premises and case references. No network requests."""
from argparse import ArgumentParser
from datetime import date
import gzip
from itertools import combinations, product
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

if __package__:
    from .counts import assess, default_interval, invitation
else:
    from counts import assess, default_interval, invitation

HERE = Path(__file__).resolve().parent
LEG = "https://www.legislation.gov.uk/"
NS = "{http://www.legislation.gov.uk/namespaces/legislation}"
CHAPTER = "ukpga/2002/15/part/2/chapter/1/"
ARTICLES = "uksi/2009/2767/"
COMPANY = "ukpga/2006/46/section/"
CLAIM = "2022-01-21"
DATES = (CLAIM, "2023-07-04", "2023-08-01", "2025-04-15")
PROVISIONS = ("72-1", "74-1", "75", "78-1", "79-1", "79-2", "79-3", "79-4", "79-5",
              "79-6", "79-7", "79-8", "80-3", "81-2", "84-1", "84-2", "107-2", "111-1", "112-4", "112-5")
MODEL = ("26-4", "26-5", "26-6", "27-4", "33-2", "33-4")


def load(path):
    return json.loads(path.read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(node):
    return " ".join(" ".join(node.itertext()).split())


def element(root, key):
    hits = root.findall('.//*[@id="' + key + '"]')
    require(len(hits) == 1, "Missing or repeated identifier " + key)
    return hits[0]


def read_law(directory, key, row):
    raw = gzip.decompress((directory / row["file"]).read_bytes())
    require(row["http"] == 200 and row["url"] == LEG + key + "/data.xml"
            and (directory != HERE / "evidence" or len(raw) == row["bytes"])
            and sha256(raw).hexdigest() == row["sha256"], "Check receipt " + key)
    root = ET.fromstring(raw)
    identity = root.findtext(".//{http://purl.org/dc/elements/1.1/}identifier")
    require(root.tag == NS + "Legislation" and identity == "http://www.legislation.gov.uk/" + key,
            "Wrong resource " + key)
    when = key.split("/")[-1]
    if when not in {"enacted", "made"}:
        date.fromisoformat(when)
        require(root.get("RestrictStartDate") and root.get("RestrictStartDate") <= when
                and when < root.get("RestrictEndDate", "9999-12-31"), "Check version " + key)
    return root


def provisions(root):
    return {key: text(element(root, "section-" + key)) for key in PROVISIONS}


def membership(root):
    # In this edition (1) and (3) share an XML id and URI. Use the printed
    # number within the right section, never a first-match id lookup.
    nodes = element(root, "section-112").findall(f"./{NS}P1para/{NS}P2")
    rows = [(text(e.find(NS + "Pnumber")), e) for e in nodes]
    require([n for n, e in rows][:3] == ["1", "2", "3"] and len(dict(rows)) == len(rows),
            "Check section 112 numbering")
    require([e.get("id") for n, e in rows[:3]] == ["section-112-1", "section-112-2", "section-112-1"],
            "Revisit section 112 duplicate")
    return {n: text(e) for n, e in rows[:3]}


def legislation():
    directory = HERE / "evidence"
    manifest = load(directory / "manifest.json")
    expected = {base + d for base in (CHAPTER, ARTICLES, COMPANY + "112/") for d in DATES}
    expected.update(COMPANY + s + "/" + CLAIM for s in ("113", "125", "127"))
    expected.update({COMPANY + "127/2023-08-01", "ukpga/2024/22/section/51/enacted",
                     "uksi/2025/131/made", "ukpga/2002/15/section/107/2025-03-02",
                     "ukpga/2002/15/section/107/2025-03-03"})
    require(manifest.keys() == expected and {p.name for p in directory.glob("*.gz")}
            == {v["file"] for v in manifest.values()} and len(expected) == len(list(directory.glob("*.gz"))),
            "Check evidence coverage")
    roots = {k: read_law(directory, k, r) for k, r in manifest.items()}
    old = HERE.parent / "evidence"
    original = load(old / "manifest.json")
    def earlier(when):
        k = CHAPTER + when
        return read_law(old, k, original[k])

    counts = provisions(earlier(CLAIM))
    compare = [*DATES, "2026-12-01"]
    require(all(provisions(roots[CHAPTER + d] if d in DATES else earlier(d)) == counts for d in compare),
            "Count, invitation or time wording changed")
    model = {k: text(element(roots[ARTICLES + CLAIM], "schedule-paragraph-" + k)) for k in MODEL}
    members = membership(roots[COMPANY + "112/" + CLAIM])
    for d in DATES:
        instrument = roots[ARTICLES + d]
        require("whether or not they are adopted" in text(element(instrument, "regulation-2"))
                and all(text(element(instrument, "schedule-paragraph-" + k)) == v for k, v in model.items()),
                "Model articles " + d)
        require(membership(roots[COMPANY + "112/" + d]) == members, "Company membership " + d)
    require("30th September 2010" in text(element(roots[ARTICLES + CLAIM], "regulation-3")),
            "Review transition")
    register = text(element(roots[COMPANY + "127/" + CLAIM], "section-127"))
    require("prima facie evidence" in register
            and register == text(element(roots[COMPANY + "127/2023-08-01"], "section-127"))
            and "rectification" in text(element(roots[COMPANY + "125/" + CLAIM], "section-125-1"))
            and "register of its members" in text(element(roots[COMPANY + "113/" + CLAIM], "section-113-1")),
            "Company register evidence")
    require("at least 14 days" in counts["79-2"] and "more than 14 days" in counts["107-2"],
            "Check the intervals separately")
    change = text(element(roots["ukpga/2024/22/section/51/enacted"], "section-51-2"))
    order = element(roots["uksi/2025/131/made"], "regulation-2")
    require("county court" in change and "appropriate tribunal" in change
            and "3rd March 2025" in text(order)
            and "section 51" in text(element(order, "regulation-2-c")), "Transfer and commencement")
    before, after = (roots["ukpga/2002/15/section/107/" + d] for d in ("2025-03-02", "2025-03-03"))
    require(text(element(before, "section-107-1")) == text(element(earlier(CLAIM), "section-107-1"))
            and text(element(before, "section-107-1")).replace("county court", "appropriate tribunal")
            == text(element(after, "section-107-1"))
            and text(element(before, "section-107-2")) == text(element(after, "section-107-2"))
            == counts["107-2"], "Different authority or interval")
    enforcement = text(element(after, "section-107-3"))
    require("other than an order to pay a sum of money" in enforcement
            and "county court for enforcement" in enforcement, "Check enforcement separately")
    require("must be in writing" in counts["111-1"] and "section 79(6)" in counts["84-1"]
            and "not so entitled" in counts["84-2"], "Notice and counter-notice")
    return dict(checked_dates=compare, sections=counts, articles=model, companies=members,
                companies_dates=list(DATES), duplicated_identifier="section-112-1",
                change=dict(day="2025-03-03", before=text(element(before, "section-107-1")),
                            after=text(element(after, "section-107-1")), enforcement=enforcement),
                captures={k: v["sha256"] for k, v in manifest.items()},
                originals={k: original[k]["sha256"] for k in (CHAPTER + CLAIM, CHAPTER + "2026-12-01")})


def check_documents(documents, copies=None, pages=False):
    whole = HERE.parents[1] / "whole"
    finder = {c["citation"]: c for c in load(whole / "finder/results.json")["records"]}
    papers = {v["citation"]: v for year in (2024, 2026) for v in load(whole / f"paper{year}/manifest.json")}
    require(set(documents) == {"banff", "rich", "richcosts", "joint26", "oakct", "avon", "a1", "lawcom-rtm"},
            "Check the case list")
    for key, d in documents.items():
        starts = list(d["starts"].values())
        require(d["http"] == 200 and d["url"].startswith("https://") and re.fullmatch("[0-9a-f]{64}", d["sha256"])
                and starts == sorted(starts) and 1 <= min(starts) <= max(starts) <= d["pages"], "Record " + key)
        if key in {"a1", "avon"}:
            paper, volume = papers[d["citation"]], finder[d["citation"]]
            require(d["url"] == volume["pdf"] == paper["url"] and d["date"] == paper["handed"]
                    and d["sha256"] == paper["sha256"]
                    and all(volume["paragraphs"][n]["page"] == p for n, p in d["starts"].items()), "Edition " + key)
        if copies:
            body = (copies / (key + ".pdf")).read_bytes()
            require(body.startswith(b"%PDF-") and sha256(body).hexdigest() == d["sha256"]
                    and len(body) == d["bytes"], "Different PDF " + key)
            if pages:
                from pypdf import PdfReader
                reader = PdfReader(copies / (key + ".pdf"))
                require(len(reader.pages) == d["pages"], "Page count " + key)
                selected = {n: reader.pages[n - 1].extract_text() for n in set(starts)}
                for n, page in d["starts"].items():
                    pattern = r"^\s*" + re.escape(n) + r"[.\s]"
                    require(re.search(pattern, selected[page], re.M), f"Paragraph start {key} {n}")


def incomplete(cases):
    """All partial membership records, retaining the link between A's two flats."""
    gaps = {}
    for positions in product("01?", repeat=4):
        if "?" not in positions:
            continue
        missing = [i for i, bit in enumerate(positions) if bit == "?"]
        choices = {k: row for k, row in cases.items() if all(p in ("?", b) for p, b in zip(positions, k, strict=True))}
        require(len(choices) == 2**len(missing), "All independent completions")
        credits = list(zip(*(c["credit"] for c in choices.values()), strict=True))
        counts = sorted({c["represented"] for c in choices.values()})
        outcomes = {c["membership"] for c in choices.values()}

        def sufficient(value):
            # A certificate gives the same answer however the other gaps close.
            found = []
            for n in range(1, len(missing)+1):
                for checks in combinations(missing, n):
                    if any(set(old).issubset(checks) for old in found):
                        continue
                    possible = [row for key, row in choices.items() if all(int(key[i]) == value for i in checks)]
                    if possible and all(row["membership"] == value for row in possible):
                        found.append(checks)
            return ["".join("ABCD"[i] for i in group) for group in found]

        fixed = len(outcomes) == 1
        result = dict(counts=counts, credit=[all(v) if all(v) == any(v) else None for v in credits],
                      membership=next(iter(outcomes)) if fixed else None,
                      pass_if=[] if fixed else sufficient(True), fail_if=[] if fixed else sufficient(False))
        require(fixed or result["pass_if"] and result["fail_if"], "Missing way to resolve the file")
        gaps["".join(positions)] = result
    require(len(gaps) == 65, "Missing a partial record")
    return gaps


def exercise():
    # Interests and status fixed from before invitations until the claim. One
    # entry for each possible combination of memberships. Agreement and receipt
    # have separate effects. No case finding is inferred from a timing result.
    cases = {}
    for bits in product((False, True), repeat=4):
        joined = dict(zip("ABCD", bits))
        rows = [{name: joined[name] for name in group} for group in ("A", "A", "BC", "D", "")]
        key = "".join(str(int(b)) for b in bits)
        cases[key] = {**assess(rows), "credit": [bool(r) and all(r.values()) for r in rows]}
    options = []
    for label, member, agreed, days in (
        ("Member", True, True, None), ("Agreed only", False, True, None),
        ("Invited 14 days before", False, False, 14), ("Invited 13 days before", False, False, 13),
        ("No invitation", False, False, None),
    ):
        outcome = invitation(member=member, agreed=agreed, days=days)
        options.append(dict(label=label, member=member, agreed=agreed, days=days, outcome=outcome))
    # Only admission is unknown. Agreement is established, so this does not
    # change the invitation question. The two interests held by A move together.
    options.append(dict(label="Agreed, membership unclear", member=None, agreed=True, days=None, outcome="uncertain"))
    return dict(cases=cases, options=options, unresolved=incomplete(cases))


def examples():
    # Vary the unknown holdings. There is no need to infer a precise number
    # of qualifying tenants in Banff House from the fact that the claim succeeded.
    banff = []
    for n in range(5):
        rows = [{"A": True}, {"B": True}, {}, {}, {"A": True}, {}, {"B": True}, {}]
        for i in (2, 3, 5, 7)[:n]:
            rows[i] = {f"other-{i}": False}
        banff.append(assess(rows))
    rich = [{str(i): i in (1, 2, 5, 6, 7, 8, 9, 10, 11, 14)} for i in range(1, 15)]
    for i in (5, 6, 9, 10):
        rich[i-1][f"joint-{i}"] = False
    richmond = assess(rich)
    require(all(x["represented"] == 4 and x["people"] == 2 and x["membership"] for x in banff)
            and sum(x["premises"] for x in banff) == 3, "Banff House")
    require(richmond["represented"] == 6 and richmond["people"] == 10 and richmond["qualifying"] == 14
            and not richmond["membership"] and not richmond["enough"], "Upper Richmond Road")
    times = [dict(days=d, invitation=invitation(days=d, member=False, agreed=False),
                  default_interval=default_interval(d)) for d in (13, 14, 15)]
    return dict(banff_completions=banff, upper_richmond_road=richmond,
                separate_intervals=times, exercise=exercise())


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--copies", type=Path, help="Check eight separately obtained PDFs")
    parser.add_argument("--pages", action="store_true", help="Also check page starts in those PDFs with pypdf")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    documents = load(HERE / "documents.json")
    if args.pages and not args.copies:
        parser.error("--pages needs --copies")
    check_documents(documents, args.copies, args.pages)
    record = dict(study="English right to manage. Counts assume a qualifying tenant established for each "
                        "marked flat, and membership in the capacity shown. No conclusion on entitlement.",
                  legislation=legislation(), documents=documents, examples=examples(),
                  readings=load(HERE / "readings.json"), proof=load(HERE / "results.json"))
    require(record["readings"].keys() == documents.keys(), "Match readings to authorities")
    result = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    path = HERE / "law.json"
    if args.write:
        path.write_text(result, encoding="utf-8")
    require(result == path.read_text(encoding="utf-8"), "Compare the legal inputs")
    print(len(documents), "publications and", len(record["legislation"]["captures"]), "new XML captures")


if __name__ == "__main__":
    main()
