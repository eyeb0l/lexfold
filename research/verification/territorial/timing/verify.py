"""Offline source checks for the commencement note. No entitlement or start-date inference."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

EVIDENCE = Path(__file__).resolve().parents[1] / "evidence"
HOST = "https://www.legislation.gov.uk/"
URI = HOST.replace("https:", "http:")
L = "{http://www.legislation.gov.uk/namespaces/legislation}"
M = "{http://www.legislation.gov.uk/namespaces/metadata}"
DC = "{http://purl.org/dc/elements/1.1/}"
SOURCES = {
    "gb-start": "uksi/2013/630/regulation/1/made",
    "uc-commence": "nisi/2015/2006/article/2/made",
    "uc-power": "nisi/2015/2006/article/6/2025-01-01",
    "trigger": "nisr/2016/216/regulation/1/made",
    "trigger-revised": "nisr/2016/216/regulation/1/2025-01-01",
    "rule-start": "nisr/2016/236/regulation/1/made",
    "claims": "nisr/2016/220/regulation/1/made",
    "transitional-start": "nisr/2017/79/regulation/1/made",
    "transitional": "nisr/2017/79/regulation/3/made",
    "trigger-order": "nisr/2017/190/made",
    "repeal": "nisr/2019/3/made",
    "expansion": "nisr/2019/7/made",
    "final-order": "nisr/2022/132/made",
    "paye": "uksi/2003/2682/regulation/148/2017-09-27",
}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def one(items, why):
    items = list(items)
    check(len(items) == 1, f"Expected one {why}, found {len(items)}")
    return items[0]


def words(node):
    return " ".join("".join(node.itertext()).split())


def load(folder=EVIDENCE):
    manifest = json.loads((folder / "manifest.json").read_bytes())
    roots = {}
    for key, path in SOURCES.items():
        name = key + ".xml"
        row = manifest[name]
        url = HOST + path + "/data.xml"
        check(row["http"] == 200 and row["url"] == row.get("effective", url) == url
              and row["file"] == name + ".gz" and "failure" not in row, "receipt " + key)
        raw = gzip.decompress((folder / row["file"]).read_bytes())
        check(sha256(raw).hexdigest() == row["sha256"], "digest " + key)
        root = ET.fromstring(raw)
        dc = one(root.iterfind(M + "Metadata/" + DC + "identifier"), "identifier " + key)
        parts = path.split("/")
        check(root.tag == L + "Legislation" and dc.text == URI + path
              and root.get("DocumentURI") == URI + "/".join(parts[:3] + parts[-1:]), "edition " + key)
        roots[key] = root
    return roots


def provision(root, key):
    """A date in an explanatory note or detached metadata cannot stand in for an appointment."""
    container = "Schedules" if key.startswith("schedule-") else "Body"
    n = one(root.iterfind(f"{L}Secondary/{L}{container}//*[@id='{key}']"), key)
    base, version = root.get("DocumentURI").rsplit("/", 1)
    path = base + "/" + key.replace("-", "/")
    check(n.get("DocumentURI") == path + "/" + version and n.get("IdURI") == path.replace(URI, URI + "id/")
          and words(one(n.findall(L + "Pnumber"), "number " + key)) == key.split("-")[-1],
          "address " + key)
    return n


def require(root, key, *terms):
    content = words(provision(root, key))
    for term in terms:
        check(term in content, f"{key} missing {term!r}")
    return content


def footnotes(root, node):
    return [words(one(root.iterfind(f"{L}Footnotes/{L}Footnote[@id='{ref.get('Ref')}']"), "footnote"))
            for ref in node.iter(L + "FootnoteRef")]


def annotations(root):
    """Record the publisher's qualified index separately from the instruments below."""
    article = provision(root, "article-6")
    paths = []
    for ref in article.iterfind(L + "Pnumber/" + L + "CommentaryRef"):
        note = one(root.iterfind(f"{L}Commentaries/{L}Commentary[@id='{ref.get('Ref')}']"), "linked note")
        check(note.get("Type") == "I" and words(note).startswith("Art. 6 "), "commencement note")
        link = one(note.iterfind(f".//{L}CitationSubRef[@Operative='true']"), "operative link")
        qualification = "for specified purposes" if len(paths) < 6 else "in so far as not already in operation"
        check(qualification in words(note), "editorial qualification")
        paths.append(link.get("URI"))
    expected = ["2017/190/schedule/1", "2017/216/article/3", "2018/1/article/3",
                "2018/97/article/3", "2018/138/article/3", "2019/7/article/2/2", "2022/132/article/3"]
    check(paths == [URI + "id/nisr/" + p for p in expected], "article 6 commencement links")


def paye_notes(root):
    """Comparator only. Follow the editorial references attached to the nested PAYE amendment."""
    reg = provision(root, "regulation-148")
    clause = one(reg.iterfind(f".//{L}ListItem[@NumberOverride='(ii)']"), "PAYE subparagraph")
    check("Jobseeker’s Allowance Regulations 2013 or Jobseeker’s Allowance Regulations (Northern Ireland) 2016"
          in words(clause), "PAYE wording")
    gb = one((n for n in clause.iter(L + "Substitution") if n.find(L + "Addition") is not None),
             "PAYE substitution with insertion")
    ni = one(gb.findall(L + "Addition"), "PAYE insertion")
    for change, description, origin, start, op in [
        (gb, "substituted (29.4.2013)", "uksi/2013/630", "1/2", "83"),
        (ni, "inserted (N.I.) (27.9.2017)", "nisr/2016/236", "1/1", "59"),
    ]:
        ref = change.get("CommentaryRef")
        note = one(root.iterfind(f"{L}Commentaries/{L}Commentary[@id='{ref}']"), "PAYE note")
        check(note.get("Type") == "F" and words(note).startswith("Words in reg. 148 " + description),
              "PAYE note date or effect")
        refs = [(n.get("URI"), n.get("Operative")) for n in note.iter(L + "CitationSubRef")
                if n.get("CitationRef")]
        base = URI + "id/" + origin + "/regulation/"
        check(refs == [(base + start, None), (base + op, "true")], "PAYE amendment references")


def verify(roots):
    gb = roots["gb-start"]
    require(gb, "regulation-1-2", "come into force on 29th April 2013.")
    require(gb, "regulation-1-3", "same extent and application as the provision amended")
    exceptions = [words(provision(gb, f"regulation-1-{i}")) for i in (4, 5, 6)]
    check([re.findall(r"\d+", s)[1:] for s in exceptions]
          == [["18", "55", "56", "57", "68", "69"], ["21"], ["51"]], "extent exceptions")

    require(roots["uc-commence"], "article-2-3", "different days for different areas", "Part 2")
    require(roots["uc-power"], "article-6-1", "A benefit known as universal credit")
    trigger = provision(roots["trigger"], "regulation-1")
    revised = provision(roots["trigger-revised"], "regulation-1")
    start = words(one(trigger.iter(L + "Text"), "trigger text"))
    check(start == words(one(revised.iter(L + "Text"), "revised trigger text"))
          and "on the day on which Article 6" in start
          and start.endswith("for all purposes in respect of the whole or any part of Northern Ireland."),
          "all-purpose trigger or revised wording")
    immediately = "immediately after the coming into operation of the Universal Credit Regulations"
    rule = roots["rule-start"]
    require(rule, "regulation-1-1", immediately)
    check(footnotes(rule, provision(rule, "regulation-1-1")) == ["S.R. 2016 No. 216"], "rule cross-reference")
    require(roots["claims"], "regulation-1-3", "For the purposes of universal credit", immediately)

    first = roots["trigger-order"]
    require(first, "article-2-2", "Claims and Payments Regulations 2016", "the date on which")
    check("Article 6 " not in words(provision(first, "article-4-2")), "fixed-day list")
    require(first, "schedule-1-paragraph-1", "Article 6 (universal credit).")
    require(first, "article-4-3", "listed in Schedule 1", "case of a claim referred to in paragraph (4)",
            "any award", "in accordance with paragraph (5)")
    for case in ("a", "b"):
        clause = require(first, "article-4-4-" + case, "No. 1 relevant districts")
        check(clause.count("on or after 27th September 2017") == 2, "claim and period thresholds")
    require(first, "article-4-4-b", "one or more payments", "discovers that incorrect information")
    require(first, "article-4-5", "first day of the period in respect of which the claim is made")
    require(first, "article-4-6", "regulation 25(2)", "timeously made or treated as made")
    require(first, "article-24-1", "under the Universal Credit Regulations", "Article 4(3) and (4)(a)")
    require(first, "article-24-2", "regulation 40 of the 2016 Transitional Regulations")

    require(roots["transitional-start"], "regulation-1-3", "Regulations 2 and 3", immediately)
    insertion = provision(roots["transitional"], "regulation-3-3")
    reg40 = one((r for r in insertion.iter(L + "P1") if r.findtext(L + "Pnumber") == "40"), "inserted reg 40")
    limit = one((r for r in reg40.iter(L + "P2") if r.findtext(L + "Pnumber") == "2"), "interim period")
    check("including the day on which the Universal Credit Regulations" in words(limit)
          and "ending with 31st October 2018, but may be extended" in words(limit), "interim period")
    require(roots["repeal"], "regulation-1-2", "1st February 2019")
    require(roots["repeal"], "regulation-3-2", "Omit regulation 40")

    expansion = roots["expansion"]
    require(expansion, "article-2-1", "case of a claim", "any award")
    require(expansion, "article-2-2-a", "1st February 2019", "resides outside Northern Ireland")
    require(expansion, "article-2-2-b", "postcode district", "has not been included")
    require(expansion, "article-2-3", "first day of the period")
    require(expansion, "article-2-11", "No claim", "a frontier worker")
    final = roots["final-order"]
    check(footnotes(final, provision(final, "article-2"))
          == ["S.R. 2017 No. 190 (c. 11)", "S.R 2019 No. 7 (c. 2)"], "orders identified in 2022")
    remainder = require(final, "article-3", "30th March 2022", "listed in Schedule 1")
    # Check the apparent limit on claims is the earlier Schedule's title. An extra
    # operative condition before or after that parenthesis would call for review.
    heading = one(first.iterfind(f"{L}Secondary/{L}Schedules/{L}Schedule[@id='schedule-1']/"
                                 f"{L}TitleBlock/{L}Title"), "No. 8 Schedule 1 heading")
    check(remainder == "3 30th March 2022 (“the appointed day”) is the appointed day for the coming "
          "into operation of the provisions of the Welfare Reform (Northern Ireland) Order 2015 "
          f"listed in Schedule 1 ({words(heading).lower()}) to the No. 8 Order, "
          "in so far as they are not already in operation.", "residual appointment")
    require(final, "article-4-4", "In Article 2", "omit paragraph (11)")
    check([e.get("id") for e in final.iter(L + "P1")] ==
          [f"article-{i}" for i in range(1, 6)] + ["schedule-paragraph-1", "schedule-paragraph-2"],
          "review additional 2022 provisions")
    annotations(roots["uc-power"])
    paye_notes(roots["paye"])


if __name__ == "__main__":
    verify(load())
    print(f"Verified {len(SOURCES)} timing sources, seven Article 6 links and two PAYE notes. "
          "See the note for legal interpretation.")
