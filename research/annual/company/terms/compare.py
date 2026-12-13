"""Reconstruct the certification amendments from the preceding Part and section 27."""
from __future__ import annotations

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from observed import BASE, act, check, digest, manifest, pdf_compare, serial, source, text, words

L = "{http://www.legislation.gov.uk/namespaces/legislation}"
A = "{http://docs.oasis-open.org/legaldocml/ns/akn/3.0}"
CTA = "ukpga/2009/4"
ACT = "ukpga/2025/8/enacted"
EDITS = {"1179DJ": 3, "1179FC": 8}
DATES = {"prior":"2025-03-19", "assent":"2025-03-20", "later":"2026-12-01"}
NOUNS = ("development company", "production company", "development activities", "production activities")
RULE = re.compile(r"\b(?:production|development)\s+(?:compan(?:y|ies)|activit(?:y|ies))\b", re.I)
OUTPUT = HERE / "results.json"


def one(values, label):
    seq = list(values)
    check(len(seq) == 1, "Expected one " + label)
    return seq[0]


def num(element):
    return text(element.find(L + "Pnumber"))


def visible(element):
    """In the two comparison sections there is no table or list outside Text/Pnumber."""
    return words(" ".join("(" + text(x) + ")" if x.tag == L+"Pnumber" else text(x)
                          for x in element.iter() if x.tag in (L+"Text", L+"Pnumber")))


def projection(root):
    """Do not count the paragraph introducing the insertion as one of its sections."""
    primary = root.find(L + "Primary")
    part = one((t for t in primary.iter(L+"Part") if text(t.find(L+"Number")) == "Part 14A"), "Part 14A")
    chapters = list(part.findall(L+"Chapter"))
    check([text(c.find(L+"Number")) for c in chapters] == [f"Chapter {i}" for i in range(1,6)], "Chapter order")
    index, detail, counts = {}, {}, {}
    for i, chapter in enumerate(chapters, 1):
        tally = Counter()
        total = 0
        for s in chapter.iter(L+"P1"):
            key = num(s)
            check(key.startswith("1179") and key not in index, "Unexpected or repeated section")
            index[key] = s
            # Search each text run separately. Do not join across a label or heading.
            cells = [text(t) for t in s.iter(L+"Text")]
            hits = [hit.lower() for cell in cells for hit in RULE.findall(cell)]
            check(all(h in NOUNS for h in hits), "Review an additional singular or plural form")
            tally.update(hits)
            detail[key] = dict(chapter=i, runs=len(cells), digest=digest(serial(cells)), terms=dict(Counter(hits)))
            total += 1
        counts[str(i)] = dict(sections=total, terms={k:tally[k] for k in NOUNS})
    check(list(part.iter(L+"P1")) == list(index.values()), "Unassigned section")
    check([t for s in index.values() for t in s.iter(L+"Text")] == list(part.iter(L+"Text")),
          "Overlapping or unassigned text")
    # A second scan includes headings, tables and any unrecognised containers.
    # Separate every inline node with a space here only. Both tokenisations must agree.
    headings = Counter(h.lower() for t in part.iter(L+"Title") for h in RULE.findall(text(t)))
    whole = Counter(h.lower() for h in RULE.findall(words(" ".join(part.itertext()))))
    body = sum((Counter(s["terms"]) for s in detail.values()), Counter())
    check(whole == headings + body, "Review an uncounted or split expression")
    return index, dict(chapters=counts, sections=detail, total=len(detail), headings=dict(headings))


def received(section):
    nodes = list(section.iter(L + "P2"))
    check([num(s) for s in nodes] == list("12345678"), "Unexpected certification structure")
    outside = []
    def visit(node):
        if node.tag in (L+"Text", L+"Pnumber"):
            return
        outside.append(node.text or "")
        for child in node:
            visit(child)
            outside.append(child.tail or "")
    visit(section)
    check(not words(" ".join(outside)), "Certification words outside numbered passages")
    check(section.findall(L+"P1para/"+L+"P2") == nodes and
          [x for n in nodes for x in n.iter(L+"Text")] == list(section.iter(L+"Text")),
          "Certification words outside subsections")
    return {num(s):visible(s) for s in nodes}


def amendment(n, provision):
    check(num(provision) == str(n), "Section 27 instructions out of sequence")
    return visible(provision).removeprefix(f"({n}) ")


def instructions(root):
    section = one((s for s in root.iter(L+"P1") if s.get("id") == "section-27"), "section 27")
    clauses = section.findall(L + "P1para/" + L + "P2")
    check(len(clauses) == 15, "Check the section structure")
    return {n:amendment(n,s) for n,s in enumerate(clauses,1)}


def replace_once(value, old, new):
    check(value.count(old) == 1, "Missing or ambiguous amendment point")
    return value.replace(old, new)


def ending(value, prefix):
    check(value.startswith(prefix), "Check the scope of an instruction")
    return value[len(prefix):]


def quoted(value, prefix):
    body = ending(value, prefix + "“")
    check(body.endswith("”") and "”" not in body[:-1], "Check closing quote")
    return body[:-1]


def apply(before, clauses, key):
    """Execute the four specific instructions. Compare resulting clauses separately."""
    start = EDITS[key]
    label = "films and television programmes" if key=="1179DJ" else "video games"
    check(clauses[start-1] == f"Section {key} of CTA 2009 (British certification condition: {label}) "
          f"is amended as set out in subsections ({start}) to ({start+3}).", "Wrong target or bounds")
    after = dict(before)
    fix = quoted(clauses[start], "In subsection (2), omit paragraphs (a) and (b) "
                 "(including the dash before paragraph (a)) and insert ")
    before_a, rest = before["2"].split("— (a) ")
    check(rest.count("(b) ") == 1 and before_a.endswith(" if"), "Subsection (2) labels")
    after["2"] = before_a + " " + fix
    pair = ending(clauses[start+1], "In subsection (3), omit paragraphs (a) and (b) and insert— ")
    beginning, rest = before["3"].split("— (a) ")
    check(rest.count("(b) ") == 1 and pair.startswith("(a) ") and pair.count("(b) ") == 1,
          "Subsection (3) labels")
    after["3"] = beginning + "— " + pair
    change = clauses[start+2]
    check(change.endswith("”."), "Subsection (6) punctuation")
    head = quoted(change[:-1], "In subsection (6), for the words from the beginning to “that period” substitute ")
    prior = ending(before["6"], "(6) ")
    check(prior.count("that period,") == 1 and prior.startswith("If,"), "Subsection (6) ending")
    after["6"] = "(6) " + head + prior[prior.index("that period,")+len("that period"):]
    two = ending(clauses[start+3], "For subsections (7) and (8) substitute— ")
    seventh, eighth = two.split(" (8) ")
    check(seventh.startswith("(7) "), "Subsection (7) label")
    after.update({"7":seventh, "8":"(8) " + eighth})
    return after


def paragraph(section, label):
    return visible(one((n for n in section.iter(L+"P2") if num(n)==label),
                       "subsection "+label))


def general_rule(prior, instruction):
    """Section 27(1) moves the existing words to paragraph (a) and adds (b)."""
    prefix = ("In section 1179AA(7) of CTA 2009 (qualifying companies)— "
              "(a) after “for” insert “—”; (b) the words from “a production” to the end "
              "become paragraph (a); (c) at the end, insert ")
    addition = ending(instruction,prefix)
    check(addition.startswith("; (b) ") and prior.endswith("period."), "Check splice in (7)")
    return replace_once(prior[:-1], "for a production","for— (a) a production")+" "+addition


def low_budget(prior, instruction):
    """Preserve the sequence ‘on that day the return is submitted’ as printed."""
    check(instruction.endswith("”."), "Quotation in (12)")
    substitute = quoted(instruction[:-1],
                        "In section 1179DJA(9) of CTA 2009 (certification as a low-budget film), "
                        "for the words “a low-budget certificate” to the end substitute ")
    loc = "a low-budget certificate"
    check(prior.count(loc)==1 and prior.endswith("period."), "Check the previous test")
    return prior[:prior.index(loc)]+substitute+"."


def omit_clause(clauses):
    """Check all surviving subsections as well as the missing provision."""
    check(clauses[13] == "In section 15 of the F(No.2)A 2024 (certification as a low-budget film: "
          "transitional), omit subsection (8).", "Omission instruction")
    original = act("index/support","s15.xml","ukpga/2024/12/section/15/enacted/data.xml")
    def parts(r):
        s = one((t for t in r.iter(L+"P1") if t.get("id")=="section-15"),"section 15")
        return [visible(x) for x in s.findall(L+"P1para/"+L+"P2")]
    first = parts(original)
    check(len(first)==9 and first[7].startswith("(8) "), "Review earlier section 15")
    remaining = first[:7]+first[8:]
    for date,n in zip(DATES.values(),("8","9","7"),strict=True):
        r = act("conversion/evidence",n+".xml","ukpga/2024/12/section/15/"+date+"/data.xml")
        dated = parts(r)
        if n=="8":
            check(dated == first, "Section 15 changed before assent")
        else:
            check(len(dated)==9 and re.fullmatch(r"\(8\)(?: \.)+",dated[7])
                  and dated[:7]+dated[8:]==remaining, "Review omission on "+date)
    return dict(removed=first[7], other_sha256=digest(serial(remaining)))


def reconstruct(indexes, clauses):
    before, day, later = (indexes[v] for v in DATES)
    comparisons = {}
    for key in EDITS:
        prior = received(before[key])
        check(prior == received(indexes["insert"][key]), "Earlier condition changed")
        proposed = apply(prior, clauses, key)
        check(proposed == received(day[key]) == received(later[key]),
              "Unexpected certification rule "+key)
        changed = [k for k in prior if prior[k]!=proposed[k]]
        check(changed == ["2","3","6","7","8"], "Unexpected changes in "+key)
        comparisons[key]=dict(earlier=prior, received=proposed, changed=changed)
    for key,sub,n,transform in (("1179AA","7",1,general_rule),("1179DJA","9",12,low_budget)):
        prior = paragraph(before[key],sub)
        proposed = transform(prior, clauses[n])
        check(proposed == paragraph(day[key],sub) == paragraph(later[key],sub),
              "Unexpected change in "+key)
        comparisons[key] = dict(earlier=prior, received=proposed)
    return comparisons


def links_in_bill(bill):
    """Read attributes, without treating an Akoma Ntoso reference as a live hyperlink."""
    targets={}
    for k in (3,4,5,6,8,9,10,11,12,14):
        targets[str(k)] = [dict(label=text(x),href=x.get("href"),status=x.get("class"))
                           for x in bill[k+1].iter(A+"ref")]
    for k,count in zip((3,4,5,6),(3,3,1,1),strict=True):
        group = targets[str(k)]
        check(group == targets[str(k+5)] and len(group)==count and
              all(x["status"]=="valid" and x["href"].startswith(
                  "https://www.legislation.gov.uk/ukpga/2009/4#sec_1179FC__subsec_") for x in group),
              "Pair of reference groups changed")
    check(dict(label="(9)", href="#sec_1179DJA__subsec_1", status="ignore") in targets["12"],
          "DJA attribute")
    check(dict(label="this section", href="#sec_80", status="valid") in targets["14"],
          "Temporal attribute")
    return targets


def full_clause(clauses):
    return " ".join(f"({n}) {clauses[n]}" for n in range(1,16))


def bill_reading(clauses):
    source_record, = manifest("parliament").values()
    rec = source_record["extracts"]["sec_27"]
    raw = gzip.decompress((BASE/"parliament"/rec["file"]).read_bytes())
    check(digest(raw)==rec["sha256"],"Bill extract changed")
    bill = ET.fromstring(raw)
    check(bill.get("eId")=="sec_27" and text(bill[0])=="27" and len(bill)==17,"Review Bill scope")
    aligned = {}
    for n,element in enumerate(list(bill)[2:],1):
        literal = text(element)
        projected = literal
        if n==1:
            projected = replace_once(literal, "insert “; (b)", "insert ; (b)")
        if n==13:
            projected = replace_once(literal,"F (No. 2) A", "F(No.2)A")
        expected = f"({n}) "+clauses[n]
        check(projected==expected, f"Changed wording of clause 27({n})")
        aligned[str(n)] = dict(literal_match=literal==expected, text_sha256=digest(literal.encode()))
    return dict(uri=source_record["url"], extract=rec["sha256"], full=source_record["sha256"],
                subsections=aligned, refs=links_in_bill(bill))


def tokens(s):
    return re.findall(r"[A-Za-z0-9]+|[(),.;:—%\-’]", s)


def print_clause(a,b,c):
    def strip_footer(v,num):
        head = "Finance Act 2025 (c. 8)"
        foot = " Part 1—Income tax, capital gains tax and corporate taxes"
        for pattern in (f"{num} {head}", f"{head} {num}"):
            tail = pattern+foot
            if v.endswith(tail):
                return v[:-len(tail)]
        raise ValueError("Unexpected print furniture, page "+str(num))
    title = "27 Certification of films etc: minor amendments "
    first = strip_footer(a[a.index(title)+len(title):],19)
    second = strip_footer(b,20)
    third = c[:c.index("28 Films etc: unpaid amounts")]
    unit = words(" ".join((first, second, third)))
    return dict(count=len(tokens(unit)), token_sha256=digest(serial(tokens(unit))))


def slip(page):
    check("CORRECTION" in page and "978-0-10-570276-4" in page, "Correction identity")
    date, = re.findall(r"(?:December 2025|November 2026)",page)
    return dict(date=date, locators=sorted(set(re.findall(r"(?:Section|Schedule) \d+",page))),
                contents="Contents Page" in page)


def printed(clauses, pdf):
    data = {}
    for k,name,loc,pages,project in (
            ("act","../blocks/limits/evidence","ukpga_20250008_en.pdf",[27,28,29],print_clause),
            ("first","index/slips","first.pdf",[1],slip),
            ("second","index/slips","second.pdf",[1],slip)):
        raw = source(name,loc)
        if pdf:
            data[k] = pdf_compare(raw,pages,project)
        else:
            data[k] = json.loads(OUTPUT.read_bytes())["printed"][k]
            check(data[k]["sha256"] == digest(raw) and data[k]["pages"] == pages, "Changed PDF "+k)
    t = tokens(full_clause(clauses))
    check(data["act"]["projected"] == dict(count=len(t), token_sha256=digest(serial(t))),
          "Print and XML word or punctuation difference")
    check(data["first"]["projected"] == dict(date="December 2025", locators=["Schedule 8","Section 38"],
                                             contents=False) and
          data["second"]["projected"] == dict(date="November 2026", locators=["Section 82"],
                                              contents=True), "Read both slips again")
    return data


def common_labels():
    from guidance import load
    pages = load()
    uses = {}
    for code, fragment in (
            ("crec010200", "A production company is the company that actually makes the film, "
                           "TV programme or video game."),
            ("crec033000", "A film, TV programme or video game is abandoned if the production company "
                           "ceases all production activities in relation to it before it is completed "
                           "and does not intend to recommence production activities at a later date.")):
        check(pages[code].count(fragment)==1, "Read the guidance again "+code)
        uses[code] = dict(page=digest(pages[code].encode()), sentence=digest(fragment.encode()))
    audit = json.loads((BASE/"identifiers/results.json").read_bytes())
    focus = {"development activities":"1179FR", "development company (in Part 14A)":"1179FI",
             "production activities (in Part 14A)":"1179EA(1)",
             "production company (in Part 14A)":"1179DP"}
    for row in audit["index"]["rows"]:
        if row["entry"] in focus:
            check(row["wording"]=="section "+focus.pop(row["entry"]), "Check the tax index")
    check(not focus, "Incomplete index")
    return dict(manual=uses, statute=audit["article_links"])


# A descriptive comparison. Chosen after inspecting the two chapters.
PAIRS = (("DK","FD",2), ("DL","FE",7), ("DM","FF",4), ("DY","FQ",5))
TRANSLATE = {**{"1179"+a:"1179"+b for a,b,_ in PAIRS}, "1179EB":"1179FS",
             "film or television programme":"video game","film or programme":"video game",
             "television programme":"video game","programme":"video game",
             "production company":"development company","production activities":"development activities"}
PATTERN = re.compile(r"\b(?:"+"|".join(map(re.escape,TRANSLATE))+r")\b")


def neighbours(index):
    pairs = []
    for a,b,n in PAIRS:
        left,right = ("1179"+s for s in (a,b))
        for key in (left,right):
            check([num(v) for v in index[key].iter(L+"P2")] == list(map(str,range(1,n+1))),
                  "Changed number of neighbours")
        for i in range(1,n+1):
            x,y = (paragraph(index[k],str(i)) for k in (left,right))
            predicted = PATTERN.sub(lambda m:TRANSLATE[m.group()], x)
            if (b,i) == ("FE",1):
                check(y == replace_once(predicted, "in relation to the video game.",
                                        "in relation to the programme."), "Read the programme reference again")
            else:
                check(predicted == y, "Different wording in "+right+f"({i})")
            pairs.append(dict(source=left, target=right, number=i, same=x==y, matches=predicted==y,
                              substitutions=dict(Counter(PATTERN.findall(x))), original=digest(x.encode()),
                              comparison=digest(predicted.encode()), received=digest(y.encode())))
    return pairs


def application_prints(folder, index, pdf):
    # Match the two opening subsections against three dated prints. This compares
    # the titles and full sentences, including the last noun and full stop.
    def project(tv,game):
        before,after = (paragraph(index["1179"+k],"1") for k in ("DL","FE"))
        first = "1179DL Television programmes: applications for certification "
        second = "1179FE Applications for certification "
        tv = tv.replace("certification (1) 10 The","certification (1) The")
        check(tv.count(first+before)==1 and game.count(second+after)==1,
              "Recheck the two opening sentences in the print")
        return dict(television=digest(before.encode()), game=digest(after.encode()))

    readings = {} if folder else json.loads(OUTPUT.read_bytes())["applications"]["prints"]
    receipts = json.loads((BASE/"switch/history.json").read_bytes())["receipts"]
    for label,pages in (("draft.pdf",[22,32]), ("print.pdf",[94,105]), ("act",[94,105])):
        if label == "act":
            raw = source("procedure/delivery","8.pdf")
            expected = digest(raw)
        else:
            raw = (folder/label).read_bytes() if folder else None
            expected = receipts[label]["sha256"]
        if raw is not None and pdf:
            check(digest(raw)==expected,"Original application print")
            readings[label] = pdf_compare(raw,pages,project)
        item = readings[label]
        check(item["sha256"]==expected and item["pages"]==pages and item["projected"]==dict(
            television=digest(paragraph(index["1179DL"],"1").encode()),
            game=digest(paragraph(index["1179FE"],"1").encode())), "Check print against original insertion")

    if folder:
        import io
        from zipfile import ZipFile
        data = (folder/"notes.odt").read_bytes()
        check(digest(data)==receipts["notes.odt"]["sha256"], "Changed draft note")
        with ZipFile(io.BytesIO(data)) as file:
            tree = ET.fromstring(file.read("content.xml"))
        note = one((text(x) for x in tree.iter() if x.tag.endswith("}p") and "1179FE" in text(x)), "draft note")
        check("certificate (interim or final)" in note and "for a video game" in note,"Check note")
        record = dict(sha256=digest(data), passage=digest(note.encode()))
    else:
        record = json.loads(OUTPUT.read_bytes())["applications"]["note"]
        check(record["sha256"]==receipts["notes.odt"]["sha256"], "Check note against receipt")
    return dict(mapping=TRANSLATE, prints=readings, note=record)


def results(pdf=False, originals=None):
    clauses = instructions(act("../evidence",ACT))
    indexes, counts, changes = {}, {}, {}
    urls = {"insert":"ukpga/2024/3/schedule/2/paragraph/1/enacted/data.xml",
            **{k:CTA+"/part/14A/"+date+"/data.xml" for k,date in DATES.items()}}
    previous = {}
    for name,url in urls.items():
        idx, report = projection(act("evidence",name+".xml",url))
        this = report["sections"]
        if previous:
            changes[name] = dict(added=sorted(this.keys()-previous.keys()),
                                 removed=sorted(previous.keys()-this.keys()),
                                 changed_text=sorted(k for k in previous.keys()&this.keys()
                                                     if this[k]["digest"]!=previous[k]["digest"]))
        indexes[name] = idx
        counts[name] = report
        previous = this
    comparison = reconstruct(indexes,clauses)
    applications = application_prints(originals,indexes["insert"],pdf)
    applications["neighbours"] = neighbours(indexes["insert"])
    for k in DATES:
        check(applications["neighbours"]==neighbours(indexes[k]),"Pair changed on "+k)
    for name, report in counts.items():
        new = name in {"assent", "later"}
        games = report["chapters"]["5"]["terms"]
        check([games[x] for x in NOUNS] == ([17,6,3,1] if new else [20,0,4,0]),
              "Unexpected language in chapter 5")
        found = [num for num,v in report["sections"].items() if v["chapter"]==5 and
                 set(v["terms"]) & {"production company","production activities"}]
        check(found == (["1179FC"] if new else []), "Other company expression in Chapter 5")
    check([v["total"] for v in counts.values()]==[74,75,76,76],"Part coverage")
    # Section 27(14) and (15) qualify the application independently of the receiving text.
    dates = {str(n):clauses[n] for n in (14,15)}
    check("claims made on or after" in dates["14"] and "beginning on or before 30 October 2024" in
          dates["15"] and all(k+"(8)" in dates["15"] for k in EDITS), "Qualification of new rule")
    return dict(urls=urls, chapters=counts, changes=changes, comparisons=comparison,
                application=dates, applications=applications, omission=omit_clause(clauses), terminology=common_labels(),
                printed=printed(clauses,pdf), bill=bill_reading(clauses),
                source_hashes={n:manifest("evidence")[n+".xml"]["sha256"] for n in urls})


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    p.add_argument("--pdf",action="store_true")
    p.add_argument("--originals", type=Path, help="also read the draft, its note and the Lords Bill from this directory")
    args = p.parse_args()
    check(not args.record or args.originals, "Repeat the original print checks when recording")
    data = serial(results(args.pdf or args.originals is not None, args.originals))
    if args.record:
        OUTPUT.write_bytes(data)
    check(data == OUTPUT.read_bytes(), "Comparison changed")
    print("Four editions, 301 section occurrences, 15 instructions and qualifications, two correction slips")
