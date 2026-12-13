"""Compare the five review cases with the archived texts and selected source directions."""

from datetime import datetime, timezone
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from repeated.census import DAY, LEG as L, SITE, body, check, words

EVIDENCE = Path(__file__).resolve().parent / "evidence"
PUBLIC = SITE.replace("http:", "https:")
ID = SITE + "id/"
ITEPA, PLANNING, TAX = CASES = ("ukpga/2003/1", "ukpga/1990/8", "ukpga/2007/3")
SEC = ITEPA + "/section/116/"
SCHEDULE = "ukpga/2004/12/schedule/14"
SLIP = "ukpga/2004/12/pdfs/ukpgacs_20040012_en.pdf"
PATHS = {
    "schedule": SCHEDULE + "/enacted", "vans": SCHEDULE + "/paragraph/3/enacted",
    "enacted": SEC + "enacted", "revised": SEC + "2004-07-22", "latest": SEC + "2026-12-13",
    "2009": "ukpga/2009/10/section/54/enacted",
    "certificate": "ukpga/1991/34/schedule/7/paragraph/43/enacted",
    "measure": "ukcm/2006/1/schedule/5/paragraph/26/enacted",
    "tax": "ukpga/2016/24/section/6/enacted",
}


def saved(name, path, folder=EVIDENCE):
    record = json.loads((folder / "manifest.json").read_bytes())[name]
    url = PUBLIC + path
    observed = datetime.fromisoformat(record["observed"])
    check(record["http"] == 200 and record["url"] == record.get("effective", url) == url
          and record["file"] == name + ".gz" and "failure" not in record
          and observed.utcoffset() is not None
          and observed.astimezone(timezone.utc).date().isoformat() == "2026-12-13", "Receipt for " + name)
    raw = gzip.decompress((folder / record["file"]).read_bytes())
    check(sha256(raw).hexdigest() == record["sha256"] and len(raw) == record.get("bytes", len(raw)),
          "Digest or size of " + name)
    return raw


def document(raw, path):
    root = ET.fromstring(raw)
    act = "/".join(path.split("/")[:3])
    dc = "{http://purl.org/dc/elements/1.1/}identifier"
    check(root.tag == L + "Legislation" and root.get("IdURI") == ID + act
          and root.get("DocumentURI") == SITE + act + "/" + path.split("/")[-1]
          and [e.text for e in root.iter(dc)] == [SITE + path], "Wrong XML for " + path)
    return root


def at(root, ident):
    entries = root.findall(".//*[@id='" + ident + "']")
    check(len(entries) == 1, "Expected one " + ident)
    return entries[0]


def changes(root, ref):
    return [e for e in root.iter() if e.get("CommentaryRef") == ref]


def points_to(root, ref, path):
    note = at(root, ref)
    cites = {n.get("id") for n in note.iter(L + "Citation") if n.get("URI") == ID + path.split("/schedule/")[0]}
    return any(n.get("URI") == ID + path and n.get("Operative") == "true" and n.get("CitationRef") in cites
               for n in note.iter(L + "CitationSubRef"))


def vans(docs, ref):
    rule = ('In section 116(2) (when car is first made available and last day on which car is available), '
            'after “car”, in each place, insert “or van”.')
    schedule = docs["schedule"]
    whole = "".join(schedule.find(L + "Primary").itertext())
    check("Income Tax (Earnings and Pensions) Act 2003" in body(at(schedule, "schedule-14-paragraph-1"))
          and all(body(at(docs[k], "schedule-14-paragraph-3")) == rule for k in ("schedule", "vans"))
          and re.findall(r"\b(?:116|138)\b", whole) == ["116"]
          and "including the heading" in body(at(schedule, "schedule-14-paragraph-4")),
          "Finance Act 2004 directions")
    check("Chapter 6 of Part 3 of ITEPA 2003" in body(at(docs["2009"], "section-54-1"))
          and body(at(docs["2009"], "section-54-2")) ==
          "In section 116(3) (meaning of when car is available), after “to section” insert “124A or”.",
          "Finance Act 2009 direction")

    def parts(name):
        return at(docs[name], "section-116").findall(L + "P1para/" + L + "P2")

    one, two, three = map(body, parts("enacted"))
    replacement, count = re.subn(r"\bcar\b", "car or van", two)
    check("a car or van" in one and count == 4 and three ==
          "This section does not apply to section 138 (automatic car for a disabled employee).", "Enacted text")
    result = {}
    for name in ("revised", "archive", "repeat", "latest"):
        expected = three if name == "revised" else three.replace("to section", "to section 124A or")
        actual = expected.replace("automatic car", "automatic car or van")
        subs = parts(name)
        check(list(map(body, subs)) == [one, replacement, actual], "Unexpected difference in " + name)
        marked = [changes(s, ref) for s in subs]
        check([[words(c) for c in group] for group in marked] == [[], ["or van"] * 4, ["or van"]]
              and len({c.get("ChangeId") for group in marked for c in group if c.tag == L + "Addition"}) == 5
              and words(at(docs[name], ref)).startswith("Words in s. 116(2) inserted (22.7.2004)")
              and points_to(docs[name], ref, SCHEDULE + "/paragraph/3"),
              "Wrong attribution in " + name)
        result[name] = {"directed_3": expected, "observed_3": actual}
    for sec in ("124A", "138"):
        node = at(docs["archive"], "section-" + sec)
        heading, = (p.find(L + "Title") for p in docs["archive"].iter(L + "P1group") if node in p)
        check(words(heading).lower().endswith("automatic car for a disabled employee"), "Heading " + sec)
    return result


def planning(root, docs, refs):
    directions = docs["certificate"]
    cert, notice = "a certificate under section 191 or 192", "or a breach of condition notice under section 187A"
    check(body(at(directions, "schedule-7-paragraph-43")).startswith("In section 286—")
          and body(at(directions, "schedule-7-paragraph-43-a")).startswith("in subsection (1)")
          and f'in paragraph (c) for “an established use certificate under section 192” there is substituted “{cert}”'
          in body(at(directions, "schedule-7-paragraph-43-a"))
          and body(at(directions, "schedule-7-paragraph-43-b")) ==
          f'in subsection (2), after “183” there is inserted “{notice}”.', "Paragraph 43 directions")
    c = at(root, "section-286-1-c")
    addition, = changes(c, refs["286"])
    near = c.find(".//" + L + "CommentaryRef")
    two = at(root, "section-286-2")
    check(words(addition) == cert and words(at(root, near.get("Ref"))).startswith("Words in s. 286(1)(c) substituted")
          and points_to(root, near.get("Ref"), "ukpga/1991/34/schedule/7/paragraph/43/a")
          and points_to(root, refs["286"], "ukpga/1991/34/schedule/7/paragraph/43/b")
          and "183 " + notice in body(two)
          and [e.get("CommentaryRef") for e in two.iter(L + "Addition") if words(e) == notice] == [None],
          "Certificate or notice link")

    measure = docs["measure"]
    b, d = (body(at(measure, "schedule-5-paragraph-26-" + letter)) for letter in "bd")
    check(body(at(measure, "schedule-5-paragraph-26")).startswith("In section 318—")
          and b.startswith("in subsection (2) ") and b.endswith('in paragraphs (a) and (b) for the words '
          '“the fee simple”, in each place, there shall be substituted the word “it”;')
          and d.startswith('in subsections (3), (4) and (5) for the word “them”') and 'word “it”' in d,
          "Paragraph 26 directions")
    for p in "ab":
        check([words(e) for e in changes(at(root, "section-318-2-" + p), refs["318"])] == ["it"],
              "Substitution in paragraph " + p)
    other, = (n.get("CommentaryRef") for n in at(root, "section-318-5").iter(L + "Substitution")
              if words(n) == "it")
    check(other != refs["318"] and "318(3)(4)(5)" in words(at(root, other))
          and points_to(root, refs["318"], "ukcm/2006/1/schedule/5/paragraph/26/b")
          and points_to(root, other, "ukcm/2006/1/schedule/5/paragraph/26/d"), "Paragraph 26 links")
    return {"286": {"linked_in_1c": cert, "without_link_in_2": notice}, "318": {"note_in_5": other}}


def tax(root, source, ref):
    both, single = "the default basic rate, the savings basic rate,", "or default basic rate"
    check(body(at(source, "section-6-15")).startswith("In section 55B ")
          and body(at(source, "section-6-15-b")) == f'in subsection (3), after “is the basic rate” insert “{single}”.'
          and body(at(source, "section-6-16")).startswith("In section 55C(1)(c) ")
          and body(at(source, "section-6-16")).endswith(f'after “other than the basic rate,” insert “{both}”.'),
          "Finance Act 2016 directions")
    check([words(n) for n in changes(at(root, "section-55C-1-c"), ref)] == [both]
          and "is the basic rate " + single in body(at(root, "section-55B-3")), "Two rate additions")
    note = at(root, ref)
    cite, pin = note[0][0][:2]
    check(words(note).startswith("Words in s. 55B(3) inserted") and words(cite) == "Finance Act 2016 (c. 24)"
          and cite.get("URI") == ID + "ukpga/2016/24" and pin.get("CitationRef") != cite.get("id")
          and words(pin) == "s. 6(16)(24)" and pin.get("URI") == ID + "ukpga/2015/11/section/6/16/24",
          "Printed and linked Finance Act references")
    return {"cited": cite.get("URI"), "pinpoint": pin.get("URI"), "linked_in_55C": both}


def compare(texts, mixed, flags):
    docs = {k: document(saved(k + ".xml", path + "/data.xml"), path) for k, path in PATHS.items()}
    docs["archive"] = texts[ITEPA]
    path = ITEPA + "/" + DAY
    raw = saved("ukpga-2003-1.xml", path + "/data.xml", EVIDENCE.parents[2] / "sameday/evidence")
    docs["repeat"] = document(raw, path)
    check(saved("slip.pdf", SLIP).startswith(b"%PDF-"), "Finance Act 2004 slip")
    check(len(mixed) == 2 and len(flags) == 3, "Review all mixed and challenge cases")
    refs = {r["section"]: r["note"] for r in mixed + flags}
    shape = changes(at(texts[ITEPA], "section-688"), refs["688"])
    check(len(shape) == 10 and len({n.get("ChangeId") for n in shape}) == 1
          and words(shape[0]) == "this section—", "Section 688 substitution")
    return {"116": vans(docs, refs["116"]), **planning(texts[PLANNING], docs, refs),
            "55B": tax(texts[TAX], docs["tax"], refs["55B"]), "688": {"common_change_id": shape[0].get("ChangeId")}}


def pdf():
    from pypdf import PdfReader
    page, = PdfReader(BytesIO(saved("slip.pdf", SLIP))).pages
    text = " ".join(page.extract_text().split())
    check("CORRECTION Schedule 42 Schedule 42, Part 3" in text and "Finance Act 2001" in text
          and "Schedule 14" not in text, "Review the correction slip")
    print("One Finance Act 2004 correction slip page, Schedule 42 Part 3")
