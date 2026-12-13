"""Offline checks of selected editorial links against named statutory provisions."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REPEAT = HERE.parent / "evidence"
CONTROLS = HERE.parent / "controls"
EXTRA = HERE / "evidence"
EARLIER = ROOT / "research/reassessment/institutions/evidence"
RESULT = HERE / "findings.json"
HOST = "https://www.legislation.gov.uk/"
ID = HOST.replace("https:", "http:") + "id/"
M = "{http://www.legislation.gov.uk/namespaces/metadata}"
L = "{http://www.legislation.gov.uk/namespaces/legislation}"
DC = "{http://purl.org/dc/elements/1.1/}"
CJA = "ukpga/2003/44"
EPA = "ukpga/1990/43"
CODE = "ukpga/2020/17"
ACT = "ukpga/2026/2"
SI = "uksi/2026/1249"
SSI = "ssi/2003/134"
PRINT = HOST + SI + "/pdfs/uksi_20261249_en.pdf"
DATE = "2025-01-01"
SOURCES = {
    "s35": (CONTROLS, ACT + "/section/35/enacted"),
    "heading": (CONTROLS, ACT + "/section/26/enacted"),
    "order": (CONTROLS, SI + "/made"),
    "ssi": (CONTROLS, SSI + "/made"),
    "ep": (CONTROLS, EPA + "/section/44ZA/" + DATE),
    "threshold": (EXTRA, "uksi/2025/1187/made"),
    "s260": (EXTRA, CJA + "/section/260/2026-12-01"),
    "s48": (EXTRA, ACT + "/section/48/enacted"),
    "s34": (EXTRA, "asp/2003/1/section/34/enacted"),
    "s62": (EXTRA, "asp/2003/1/section/62/enacted"),
    "sch1p4": (EXTRA, ACT + "/schedule/1/paragraph/4/enacted"),
    "s49": (EARLIER, ACT + "/section/49/enacted"),
    "s1": (EARLIER, ACT + "/section/1/enacted"),
    "s277A": (EARLIER, CODE + "/section/277A/2026-12-01"),
}


def check(condition, label):
    if not condition:
        raise ValueError(label)


def one(items, label):
    items = list(items)
    check(len(items) == 1, f"{label} found {len(items)} times")
    return items[0]


def byid(root, name):
    return one(root.iterfind(f".//*[@id='{name}']"), name)


def words(node):
    return " ".join("".join(node.itertext()).split())


def contains(root, name, *phrases):
    body = words(byid(root, name))
    for phrase in phrases:
        check(phrase in body, f"{name} missing {phrase}")


def manifest(folder):
    return json.loads((folder / "manifest.json").read_bytes())


def load(folder, name, key):
    filename = name + ".xml.gz"
    row = manifest(folder)[name + ".xml" if folder != EARLIER else key]
    if folder == EARLIER:
        filename = key.replace("/", "-") + ".xml.gz"
    url = HOST + key + "/data.xml"
    check(row["http"] == 200 and row["url"] == url and row["file"] == filename, key)
    body = gzip.decompress((folder / filename).read_bytes())
    check(sha256(body).hexdigest() == row["sha256"], "digest " + key)
    return document(body, key)


def document(body, key):
    root = ET.fromstring(body)
    identifier = one(root.iterfind(M + "Metadata/" + DC + "identifier"), key)
    check(identifier.text == "http://www.legislation.gov.uk/" + key, "edition " + key)
    return root


def pair(key):
    item = one((row for row in json.loads((ROOT / "data/analysis.json").read_bytes())["summary"]
                if row["id"] == key), key)
    name = key.replace("/", "-")
    dated = key + "/" + DATE
    old = gzip.decompress((ROOT / "data/raw" / (name + ".xml.gz")).read_bytes())
    check(item["source"] == HOST + dated + "/data.xml" and sha256(old).hexdigest() == item["sha256"],
          "baseline " + key)
    receipt = manifest(REPEAT)[name + ".xml"]
    check(receipt["effective"] == item["source"] and receipt["observed"].startswith("2026-12-13T"),
          "repeat " + key)
    return document(old, dated), load(REPEAT, name, dated)


# An independent reading of s 35. The last column is a phrase to check at
# the enacted location, not text supplied by the publisher's effects list.
INSTRUCTIONS = [
    ("section-260-1", "1-a", "minimum pre-removal custodial period"),
    ("section-260-2", "1-b", "omit subsection (2)"),
    ("section-260-6", "1-c", "omit subsection (6)"),
    ("section-260-9", "1-d", "in subsection (9) omit from"),
    ("section-257-2-a", "2-a-i", "at the end of paragraph (a) insert “and”"),
    ("section-257-2-b", "2-a-ii", "omit paragraph (b) and the “and”"),
    ("section-263-2A", "2-b", "omit subsection (2A)"),
    ("section-330-5-a", "2-c", "in section 330(5)(a)"),
    ("schedule-20B-paragraph-37-1-b", "2-d-i", "in paragraph (b) omit"),
    ("schedule-20B-paragraph-37-1", "2-d-ii", "in the words after paragraph (b) omit"),
]


def records(tree):
    return [e for e in tree.iter(M + "UnappliedEffect") if e.get("AffectingURI") == ID + ACT]


def force(effect, repeat):
    dates = one(effect.findall(M + "InForceDates"), "dates")
    check(len(dates) == 1 + repeat and all(d.tag == M + "InForce" for d in dates), "entry count")
    check(dates[0].attrib == {"Applied": "false", "Prospective": "true", "Qualification": ""},
          "prospective marker")
    if repeat:
        later = dates[1]
        check(later.get("Date") == "2027-02-12" and later.get("Qualification") == "wholly in force"
              and later.get("CommencingURI") == ID + SI, "appointed date or qualification")
        ref = one(later.iterfind(M + "CommencingProvisions/" + M + "Section"), "commencement")
        check(ref.get("URI") == ID + SI + "/regulation/2" and ref.get("Ref") == "regulation-2",
              "commencing provision")


def audit35(tree, enacted, repeat):
    effects = [e for e in records(tree) if e.get("AffectingProvisions", "").startswith("s. 35(")]
    check(len(effects) == len({e.get("EffectId") for e in effects}) == 10, "ten distinct effects")
    results = []
    for target, suffix, phrase in INSTRUCTIONS:
        effect = one((e for e in effects if e.find(M + "AffectedProvisions")[-1].get("Ref") == target), target)
        check(effect.find(M + "AffectedProvisions")[-1].get("URI") == byid(tree, target).get("IdURI"), target)
        force(effect, repeat)
        source = one(effect.iterfind(M + "AffectingProvisions/" + M + "Section"), "amending provision")
        stated = source.get("Ref")
        check(source.get("URI") == byid(enacted, stated).get("IdURI")
              and words(source) == effect.get("AffectingProvisions"), "source link " + target)
        actual = "section-35-" + suffix
        contains(enacted, actual, phrase)
        results.append({"effect": effect.get("EffectId"), "target": effect.get("AffectedProvisions"),
                        "type": effect.get("Type"), "linked": stated, "enacted": actual})
    return results


def appointment(si):
    body = one(si.findall(L + "Secondary/" + L + "Body"), "regulations")
    check([e.get("id") for e in body.iter(L + "P1")] == ["regulation-1", "regulation-2"],
          "operative provisions")
    check("section 49(1) of the Sentencing Act 2026" in words(one(si.iter(L + "EnactingText"), "power")),
          "power")
    check(words(one(si.iter(L + "MadeDate"), "made")).endswith("25th November 2026"), "made date")
    expected = ("Section 35 of the Sentencing Act 2026 (early removal of prisoners liable to removal "
                "from the United Kingdom) comes into force on 12th February 2027.")
    check(words(one(byid(body, "regulation-2").iter(L + "Text"), "regulation 2")) == expected,
          "terms of appointment")
    # The linked print copy was read separately. Its hash binds the citation
    # to that copy, not to any later PDF at the same address.
    row = manifest(CONTROLS)["start.pdf"]
    pdf = gzip.decompress((CONTROLS / "start.pdf.gz").read_bytes())
    check(row["url"] == PRINT and row["file"] == "start.pdf.gz" and row["http"] == 200
          and pdf.startswith(b"%PDF-") and sha256(pdf).hexdigest() == row["sha256"], "printed SI")


def chronology(cja, d):
    for tree in (*cja, d["s260"]):
        contains(tree, "section-260-1", "may remove", "after the prisoner has served the minimum")
        contains(tree, "section-260-2", "longer of")
        contains(tree, "section-260-4-a", "only for the purpose of enabling")
        contains(tree, "section-260-8", "36 and 37 of Schedule 20B")
    for tree in cja:
        contains(tree, "section-260-2-a", "one half of the requisite custodial period")
        contains(tree, "section-260-2-b", "requisite custodial period less 545 days")
        contains(tree, "section-257-2-b", "removed from prison under section 260")
    contains(d["threshold"], "article-1-2", "23rd September 2025")
    contains(d["threshold"], "article-1-3", "England and Wales only")
    contains(d["threshold"], "article-2-a", "for “one half” substitute “30%”")
    contains(d["threshold"], "article-2-b", "for “545 days” substitute “4 years”")
    contains(d["s260"], "section-260-2-a", "30% of the requisite custodial period")
    contains(d["s260"], "section-260-2-b", "requisite custodial period less 4 years")
    contains(d["s35"], "section-35-1", "In section 260 of the Criminal Justice Act 2003")
    contains(d["s35"], "section-35-2-a", "in section 257(2) of the Criminal Justice Act 2003")
    contains(d["s35"], "section-35-2-d", "Schedule 20B", "paragraph 37(1)")
    contains(d["s35"], "section-35-2-e", "Nationality and Borders Act 2022")
    contains(d["s48"], "section-48-1", "same extent within the United Kingdom")
    contains(d["s49"], "section-49-1", "Secretary of State may by regulations appoint")
    contains(d["s49"], "section-49-2", "different purposes or areas")
    contains(d["s49"], "section-49-3-c", "otherwise necessary for enabling the exercise")
    contains(d["s49"], "section-49-5", "transitional or saving provision")
    appointment(d["order"])
    for tree in cja:
        check(tree.findtext(M + "Metadata/" + DC + "modified") == "2026-11-06", "dc:modified")
    before, after = [audit35(tree, d["s35"], i) for i, tree in enumerate(cja)]
    check(before == after, "amending links or target records differ")
    wrong = [r for r in after if r["linked"] != r["enacted"]]
    check(len(wrong) == 1 and wrong[0]["target"] == "s. 257(2)(b)"
          and wrong[0]["linked"] == "section-35-2-a-i", "unexpected pinpoint differences")
    return {"dc_modified_both": "2026-11-06", "added_per_record": 1, "date": "2027-02-12",
            "qualification": "wholly in force", "made": "2026-11-25", "print": PRINT,
            "formula": {"basis": "longer of two periods under s. 260(2), England and Wales",
                        "2025-01-01": ["half the requisite custodial period", "that period less 545 days"],
                        "2026-12-01": ["30% of the requisite custodial period", "that period less four years"],
                        "change": "SI 2025/1187, arts 1–2, from 23 September 2025"},
            "records": after}


def note(tree, repeat):
    item = byid(tree, "c18879831")
    links = list(item.iter(L + "CitationSubRef"))
    order = [x for x in links if x.get("URI", "").startswith(ID + SSI + "/")]
    check([x.get("URI") for x in order] == [ID + SSI + "/article/2/1", ID + SSI + "/schedule"],
          "both order references")
    flagged = [x.get("SectionRef") for x in order if x.get("Operative") == "true"]
    check(flagged == (["schedule"] if repeat else ["article-2-1"]), "operative flag")
    check([x.get("URI") for x in links if x.get("Operative") == "true" and x not in order]
          == [ID + "asp/2003/1/section/34/1"], "inserting provision")
    group = [x for x in links if x.get("Type") == "group"]
    check(len(group) == int(repeat), "range link")
    if repeat:
        check((group[0].get("URI"), group[0].get("UpTo")) ==
              tuple(ID + EPA + "/section/44Z" + k for k in "AD"), "range endpoints")
    return words(item), flagged[0]


def schedule(ssi):
    contains(ssi, "article-2-1", "column 1", "1st April 2003", "column 3", "only for that purpose")
    rows = [[words(cell) for cell in row] for row in byid(ssi, "schedule").iter("{http://www.w3.org/1999/xhtml}tr")]
    waste = one((r for r in rows if r[0] == "Section 34"), "waste row")
    check(waste == ["Section 34", "Waste management", ""], "section 34 purpose")
    other = one((r for r in rows if r[0] == "Section 8(2)(a)(v)"), "restricted example")
    check(other[2].startswith("Only for the purpose of repealing"), "column 3 positive control")
    return waste


def scotland(d):
    a, b = pair(EPA)
    old, first = note(a, False)
    new, second = note(b, True)
    check(old.replace("preceding ", "") == new != old and "(1.4.2003)" in new, "note text")
    check(note(d["ep"], True) == (new, second), "excerpt")
    block = "part-II-crossheading-integrated-waste-management-plans-scotland"
    check(words(byid(a, block)) == words(byid(b, block)), "Scottish block")
    contains(d["ep"], "section-44ZA-4", "by such date", "as the Scottish Ministers may direct")
    contains(d["s62"], "section-62-2", "Scottish Ministers may by order", "different purposes")
    insertion = byid(d["s34"], "section-34-1")
    check([words(n) for n in insertion.iterfind(".//" + L + "P1/" + L + "Pnumber")]
          == ["44ZA", "44ZB", "44ZC", "44ZD"], "inserted sections")
    check(words(one(insertion.iterfind(".//" + L + "Pblock/" + L + "Title"), "inserted heading"))
          == words(byid(a, block).find(L + "Title")), "cross-heading")
    return {"commentary": "c18879831", "order_flag": [first, second], "schedule_row": schedule(d["ssi"]),
            "appointed": "2003-04-01"}


def heading(trees, number, original, present):
    label = "s. " + number + " heading"
    pair_refs = []
    for tree, expected in zip(trees, (original, "section-" + number)):
        e = one((r for r in records(tree) if r.get("AffectedProvisions") == label), label)
        section = one(e.iterfind(M + "AffectedProvisions/" + M + "Section"), label)
        check(words(e.find(M + "AffectedProvisions")) == label and section.get("Ref") == expected, label)
        base = ID + (CJA if number == "246" else CODE) + "/section/" + number
        expected_uri = byid(tree, original).get("IdURI") if expected == original else base
        check(section.get("URI") == expected_uri, "heading URI")
        check(len(tree.findall(f".//{L}P1[@id='section-{number}']")) == int(present), "dated target")
        pair_refs.append((e.get("EffectId"), section.get("Ref")))
    check(pair_refs[0][0] == pair_refs[1][0], "different heading records")
    return {"effect": pair_refs[0][0], "label": label, "refs": [r[1] for r in pair_refs],
            "section_in_both_2025_texts": present}


def headings(cja, d):
    code = pair(CODE)
    contains(d["heading"], "section-26-2-a", "in the heading, after release insert “certain”")
    contains(d["heading"], "section-26-7", "immediately before", "on licence subject to a curfew condition")
    contains(d["s1"], "section-1-3", "After section 277 insert", "277A")
    contains(d["s49"], "section-49-4", "Schedules 1 and 2", "two months")
    contains(d["sch1p4"], "schedule-1-paragraph-4", "Schedule 22", "54A", "in the heading", "“adults”")
    contains(code[1], "section-417-3", "section 61", "paragraphs 54 to 64", "subject to subsection (4)")
    contains(d["s277A"], "section-277A-1-a", "aged 21 or over when convicted")
    title = one(d["s277A"].iterfind(".//" + L + "P1group/" + L + "Title"), "December heading")
    check(words(title).endswith("person aged 21 or over"), "December heading")
    return [heading(cja, "246", "part-12-chapter-6-crossheading-release-on-licence", True),
            heading(code, "277A", "part-10-chapter-4-crossheading-suspended-sentence-of-imprisonment", False)]


def build():
    d = {name: load(folder, name, key) for name, (folder, key) in SOURCES.items()}
    cja = pair(CJA)
    return {"requested": DATE, "repeat_observed": "2026-12-13",
            "appointment": chronology(cja, d), "scotland": scotland(d), "headings": headings(cja, d),
            "sources": {name: HOST + key for name, (_, key) in SOURCES.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the recorded findings")
    options = parser.parse_args()
    findings = build()
    if options.write:
        RESULT.write_text(json.dumps(findings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    check(findings == json.loads(RESULT.read_bytes()), "findings.json differs")
    print("Verified 10 commencement entries, 1 unchanged mismatch, 1 Scottish note and 2 heading links.")
