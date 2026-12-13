"""Replay the two amendments against archived SI 2024/320. No network access."""
from __future__ import annotations

import argparse
from collections import OrderedDict
from copy import deepcopy
from datetime import date
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parent / "evidence"
SOURCES = {"made": "2024/320/made", "before": "2024/320/2025-03-19",
           "first": "2025/383/made", "amended": "2024/320/2025-04-15",
           "second": "2026/249/made", "december": "2024/320/2026-12-01"}
VERSIONS = ("before", "amended", "december")
PRODUCTION = "Complete for every individual production"
CLAIM = "Details of claim(s)"
CAPTION = "Table 1 – Required information relating to all creative claims under Parts 14A to 15E of the Corporation Tax Act 2009."
ORIGINAL = ("for expenditure credits, Film Tax Relief, High-End Television Tax Relief, "
            "Children’s Television Tax Relief and Video Games Tax Relief.")
REVISED = "for films, television programmes and video games:"
MISQUOTE = ORIGINAL[4:].replace("Children’s Television Tax Relief", "Children’s Television Relief")
CERTIFICATES = {"h.i": "British Film Institute certificate reference number,",
                "h.ii": "British Film Institute certificate(s),"}
REASON = "reason why the production name does not match the name on the certificate, where applicable."


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load():
    manifest = json.loads((EVIDENCE / "manifest.json").read_text(encoding="utf-8"))
    roots, pdfs = {}, {}
    for name, path in SOURCES.items():
        for extension in (("xml", "pdf") if path.endswith("/made") else ("xml",)):
            key = name + "." + extension
            record = manifest[key]
            year, number, _ = path.split("/")
            uri = "www.legislation.gov.uk/uksi/" + path
            resource = (uri + "/data.xml" if extension == "xml" else
                        f"www.legislation.gov.uk/uksi/{year}/{number}/pdfs/uksi_{year}{int(number):04}_en.pdf")
            require(record["http"] == 200 and record["file"] == key + ".gz" and
                    record["url"] == "https://" + resource, key + " provenance")
            raw = gzip.decompress((EVIDENCE / record["file"]).read_bytes())
            require(sha256(raw).hexdigest() == record["sha256"], key + " checksum")
            if extension == "pdf":
                pdfs[name] = raw
                continue
            root = ET.fromstring(raw)
            require(root.get("DocumentURI") == "http://" + uri, key + " version")
            for el in root.iter():
                el.tag = el.tag.rsplit("}", 1)[-1]
            roots[name] = root
    return roots, pdfs


def one(el, path):
    matches = el.findall(path)
    require(len(matches) == 1, f"{path} in {el.tag} matched {len(matches)} times")
    return matches[0]


def norm(value):
    return re.sub(r" +([,;:])", r"\1", " ".join(value.split()))


def text(el):
    value = "".join(el.itertext())
    # A deletion is marked by dots and CommentaryRef, sometimes at opposite ends of Text.
    if el.find(".//CommentaryRef") is not None:
        value = re.sub(r"\.\s*\.\s*\.", "", value)
    return norm(value)


def series(pairs):
    result = OrderedDict()
    for key, value in pairs:
        require(key and key not in result, f"Empty or duplicate label {key!r}")
        result[key] = value
    return result


def fields(ordered, prefix=""):
    labels = {"alpha": "abcdefghijklmnopqrstuvwxyz", "roman": "i ii iii iv v vi vii".split()}
    for pos, item in enumerate(ordered):
        require(item.tag == "ListItem", "Unexpected list entry")
        label = item.get("NumberOverride")
        if label is None:
            label = labels[ordered.get("Type")][pos]
        key = prefix + label.strip("()")
        value = text(one(item, "Para/Text"))
        if value:
            yield key, value
        else:
            require(item.find(".//CommentaryRef") is not None, "Unmarked empty item")
        for sub in item.findall("Para/OrderedList") + item.findall("OrderedList"):
            yield from fields(sub, key + ".")


def table_rows(table):
    require([text(th) for th in one(table, "table/thead/tr")] == ["Topic", "Specified information"],
            "Table headings")
    return one(table, "table/tbody").findall("tr")


def table_one(root):
    first, second = root.findall(".//Schedule/ScheduleBody//Tabular")
    require(text(one(first, "Title")) == CAPTION and text(one(second, "Title")).startswith("Table 2 "),
            "Schedule captions")
    result = []
    for tr in table_rows(first):
        heading, cell = tr
        topic = text(heading)
        if not topic:
            require(not text(cell) and all(part.find("CommentaryRef") is not None for part in tr),
                    "Unmarked omitted topic")
            continue
        entries = series(fields(one(cell, "OrderedList")))
        require("".join(text(cell).split()) == "".join("".join(entries.values()).split()),
                f"Unaccounted text under {topic}")
        result.append((topic, entries))
    return series(result)


def clauses(nodes, prefix=""):
    """Read numbered CLML provisions and the numbered material in BlockAmendment."""
    for node in nodes:
        label = prefix + text(one(node, "Pnumber"))
        para = one(node, node.tag + "para")
        if para.find("Text") is not None:
            yield label, text(one(para, "Text"))
        yield from clauses([child for child in para if re.fullmatch(r"P[1-5]", child.tag)], label + ".")


def form(root):
    regs = [p for p in root.iter("P1") if p.get("id") in ("regulation-1", "regulation-1A", "regulation-2")]
    schedule = root.findall(".//Schedule/ScheduleBody/P1")
    return series(clauses(regs)), series(clauses(schedule)), table_one(root)


def instruction(root, number):
    return one(root, f".//*[@id='regulation-{number}']")


def wording(root, number):
    node = instruction(root, number)
    return text(one(node, node.tag + "para/Text"))


def block(root, number, prefix=""):
    return series(clauses(one(instruction(root, number), ".//BlockAmendment"), prefix))


def after(items, key, additions):
    keys = list(items)
    point = keys.index(key) + 1
    require(not (items.keys() & additions.keys()), f"Overlapping insertion at {key}")
    items.update(additions)
    for tail in keys[point:]:
        items.move_to_end(tail)


def change(items, key, old, new):
    require(items[key].count(old) == 1, f"{key} requires exactly one {old!r}")
    items[key] = norm(items[key].replace(old, new))


def quoted(root, number, frame):
    command = wording(root, number)
    require(re.sub("“[^”]+”", "“…”", command) == frame, f"Unexpected instruction at {number}")
    return re.findall("“([^”]+)”", command)


def expect(root, number, value):
    require(wording(root, number) == value, f"Unexpected instruction at {number}")


def apply_first(base, first):
    """Apply SI 2025/383. Record the five places requiring non-literal alignment."""
    regs, schedule, table = deepcopy(base)
    issues = []
    expect(first, "3", "After regulation 1 (citation and commencement) insert—")
    after(regs, "1", block(first, "3"))
    expect(first, "4-a", "omit the “and” at the end of sub-paragraph (a);")
    change(regs, "2.4.a", "; and", ";")
    expect(first, "4-b", "after sub-paragraph (a) insert—")
    after(regs, "2.4.a", block(first, "4-b", "2.4."))
    old, new = quoted(first, "4-c", "in sub-paragraph (b), for “…” substitute “…”;")
    require((old, new) == ("section 117CA", "section 1179CA"), "Step 1 reference")
    change(regs, "2.4.b", old, new)
    suffix, stop, join = quoted(first, "4-d", "in sub-paragraph (b), after “…”, for “…” substitute “…”;")
    expect(first, "4-e", "after sub-paragraph (b) insert “; and")
    require(stop == "." and join == "; and", "Definition connector")
    change(regs, "2.4.b", suffix + stop, suffix + join)
    issues.append(dict(provision="4(d) and (e)", original=suffix + stop,
                       both_instructions=suffix + join + join, revised=suffix + join))
    after(regs, "2.4.b", block(first, "4-e", "2.4."))
    expect(first, "5", "In the Schedule (additional information to be provided in relation to creative "
           "industry claims), for paragraph 2 substitute—")
    schedule["2"] = block(first, "5")["2"]

    expect(first, "6-2", f"In the entry relating to the topic headed “{CLAIM}”, in the column headed "
           "“Specified information”, omit paragraph “(b)”.")
    del table[CLAIM]["b"]
    row = table[PRODUCTION]
    expect(first, "6-3", f"In the entry relating to the topic headed “{PRODUCTION}”, in the column "
           "headed “Specified information”—")
    expect(first, "6-3-a", f"after paragraph “(b) {row['b']}” insert—")
    after(row, "b", block(first, "6-3-a"))
    target, word = quoted(first, "6-3-b", "after “…” insert “…”;")
    require(target.startswith("(d) "), "Computation label")
    change(row, "d", target[4:], target[4:] + " " + word)
    expect(first, "6-3-c", "in paragraph (e)(i) omit “paid”;")
    change(row, "e.i", "paid", "")
    expect(first, "6-3-d", "in paragraph (f)—")
    change(row, "f", *quoted(first, "6-3-d-i", "for “…” substitute “…”;"))
    change(row, "f.i", *quoted(first, "6-3-d-ii", "in sub-paragraph (i) for “…” substitute “…”;"))
    expect(first, "6-3-e", "in paragraph (g)—")
    expect(first, "6-3-e-i", "omit the “and” at the end of paragraph (g)(ii), and")
    change(row, "g.ii", ", and", ",")
    expect(first, "6-3-e-ii", "after paragraph (g)(iii) insert “, and")
    end = row["g.iii"]
    change(row, "g.iii", ".", ", and")
    issues.append(dict(provision="6(3)(e)(ii)", original=end, literal_append=end + ", and",
                       revised=row["g.iii"]))
    after(row, "g.iii", block(first, "6-3-e-ii", "g."))

    expect(first, "6-3-f", "in paragraph (h)—")
    old, new = quoted(first, "6-3-f-i", "for “…” substitute “…”;")
    require(old == MISQUOTE and row["h"] == ORIGINAL and old not in row["h"], "Expected unmatched Tax")
    require(old.replace("Children’s Television Relief", "Children’s Television Tax Relief") == row["h"][4:],
            "More than the one missing word")
    issues.append(dict(provision="6(3)(f)(i)", original=row["h"][4:], quoted=old,
                       literal_matches=row["h"].count(old), revised="for " + new))
    row["h"] = "for " + new
    expect(first, "6-3-f-ii", "omit the “and” at the end of sub-paragraph (ii);")
    change(row, "h.ii", ", and", ",")
    expect(first, "6-3-f-iii", "omit sub-paragraph (iii);")
    del row["h.iii"]
    expect(first, "6-3-g", "after paragraph (h) insert the following new paragraphs—")
    after(row, "h.ii", block(first, "6-3-g"))

    expect(first, "6-4", f"After the entry relating to the topic headed “{PRODUCTION}” insert—")
    rows = table_rows(one(instruction(first, "6-4"), ".//Tabular"))
    topic = text(rows[0][0])
    require(not any(text(tr[0]) for tr in rows[1:]), "Additional visual effects topic")
    entries = series(text(tr[1]).removeprefix("(").split(") ", 1) for tr in rows)
    after(table, PRODUCTION, {topic: entries})
    expect(first, "6-5", "Omit the entries relating to the following topics—")
    for letter, command in (("a", "“…”, and"), ("b", "“…”.")):
        title, = quoted(first, "6-5-" + letter, command)
        source = title.replace(" - ", " – ")
        require(title not in table and source in table, "Expected hyphen in place of the en dash")
        issues.append(dict(provision=f"6(5)({letter})", original=source, quoted=title,
                           literal_matches=0, revised=None))
        del table[source]
    return (regs, schedule, table), issues


def apply_second(base, second):
    regs, schedule, table = deepcopy(base)
    expect(second, "3-2", "For sub-paragraph (5), substitute—")
    del schedule["1.5"]
    after(schedule, "1.4", block(second, "3-2", "1."))
    expect(second, "4-2", f"In the entry relating to the topic headed “{CLAIM}”, in the column "
           "headed “Specified information” after paragraph “(a)” insert—")
    after(table[CLAIM], "a", block(second, "4-2"))
    expect(second, "4-3", f"In the entry relating to the topic “{PRODUCTION}”, in the column "
           "headed “Specified information”—")
    row = table[PRODUCTION]
    stop, insertion = quoted(second, "4-3-a", "in paragraphs (e), (f), and (g), at the end of the "
                            "opening text and before “…”, insert “…”.")
    require(stop == ":", "Highest value scope")
    for key in "efg":
        change(row, key, stop, insertion + stop)
    change(row, "j", *quoted(second, "4-3-b", "in paragraph (j), for “…” substitute “…”."))
    obsolete, = quoted(second, "4-4", "Omit the entry relating to the topic “…”.")
    del table[obsolete]
    return regs, schedule, table


def chronology(roots):
    dates = {}
    for name, force, first_claim in (("made", "1st April 2024", None),
                                      ("first", "15th April 2025", "15th April 2025"),
                                      ("second", "1st April 2026", "6th April 2026")):
        root = roots[name]
        require(wording(root, "1-1" if first_claim else "1").endswith("come into force on " + force + "."),
                name + " commencement")
        made_date = one(root, ".//Made").get("Date")
        start = one(root, ".//ComingIntoForce/DateTime").get("Date")
        require(start == april(force), name + " commencement metadata")
        dates[name] = {"made": made_date, "commencement": start}
        if first_claim:
            expect(root, "1-2", "These Regulations have effect in relation to claims made under Parts "
                   "14A to 15E of the Corporation Tax Act 2009 on or after " + first_claim + ".")
            dates[name]["claims_made_from"] = april(first_claim)
    for name, instrument, next_one in zip(VERSIONS, ("made", "first", "second"), ("first", "second", None)):
        root = roots[name]
        require(root.get("RestrictStartDate") == dates[instrument]["commencement"] and
                root.get("RestrictEndDate") == (dates[next_one]["commencement"] if next_one else None),
                "Revision limits in " + name)
    return dates


def april(words):
    day, month, year = words.split()
    require(month == "April", "Unexpected month")
    return date(int(year), 4, int(day[:-2])).isoformat()


def first_claim_form(day, dates):
    """Compare the two effect clauses for first claims within the study period."""
    when = date.fromisoformat(day)
    require(date(2025, 3, 20) <= when <= date(2026, 12, 1), "Outside comparison")
    for name, version in (("second", "december"), ("first", "amended")):
        if when >= date.fromisoformat(dates[name]["claims_made_from"]):
            return version
    return "before"


def certificate(table, old):
    row = table[PRODUCTION]
    part = {key: value for key, value in row.items() if key == "h" or key.startswith("h.")}
    expected = {"h": ORIGINAL if old else REVISED, **CERTIFICATES}
    if old:
        expected["h.ii"] += " and"
        expected["h.iii"] = REASON
    require(list(part.items()) == list(expected.items()), "Certificate heading, placement or wording")
    return part


def changes(left, right):
    """The new text at each altered or inserted label. A null denotes omission."""
    return {key: right.get(key) for key in dict.fromkeys([*left, *right])
            if left.get(key) != right.get(key)}


def compare(predicted, archived, name):
    for area, found, expected in zip(("regulations", "Schedule paragraphs", "Table 1"), predicted, archived):
        require(found == expected, f"{name} {area} differs at {list(changes(found, expected))} or in order")


def analyse(roots):
    dates = chronology(roots)
    made, before, amended, december = [form(roots[name]) for name in ("made", *VERSIONS)]
    compare(made, before, "As made to March 2025")
    predicted, issues = apply_first(before, roots["first"])
    compare(predicted, amended, "SI 2025/383")
    compare(apply_second(amended, roots["second"]), december, "SI 2026/249")

    profiles = {}
    for name, snapshot, location in zip(("made", *VERSIONS), (made, before, amended, december),
                                        ("P1[@id='schedule-paragraph-2']/P1para/", "", "P/", "P/")):
        tables = roots[name].findall(".//Schedule/ScheduleBody/" + location + "Tabular")
        require(len(tables) == 2 and text(one(tables[0], "Title")) == CAPTION, name + " placement")
        profiles[name] = dict(table_path="ScheduleBody/" + location + "Tabular[1]",
                              topic_sizes={k: len(v) for k, v in snapshot[2].items()},
                              production_h=certificate(snapshot[2], name in ("made", "before")))
    days = ("2025-03-20", "2025-04-14", "2025-04-15", "2026-03-31", "2026-04-01", "2026-04-05",
            "2026-04-06", "2026-12-01")
    deltas = {}
    for name, previous, revised in (("first", before, amended), ("second", amended, december)):
        left, right = previous[2], revised[2]
        deltas[name] = dict(
            regulations=changes(previous[0], revised[0]),
            schedule=changes(previous[1], revised[1]),
            table={topic: (changes(left.get(topic, {}), right[topic]) if topic in right else None)
                   for topic in changes(left, right)})
    return dict(sources={key: f"uksi/{value}" for key, value in SOURCES.items()}, dates=dates,
                first_claim_examples={d: first_claim_form(d, dates) for d in days},
                schedule_title=text(one(roots["made"], ".//Schedule/TitleBlock/Title")),
                caption=CAPTION, regulation_2_1=before[0]["2.1"], snapshots=profiles,
                non_literal_alignments_in_2025=issues,
                original_table=before[2], changes_from_previous_version=deltas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="deliberately refresh findings.json")
    parser.add_argument("--print-check", action="store_true", help="also use pypdf and pypdfium2")
    args = parser.parse_args()
    roots, pdfs = load()
    report = analyse(roots)
    content = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.print_check:
        from printed import verify_print
        verify_print(pdfs)
    path = HERE / "findings.json"
    if args.record:
        path.write_text(content, encoding="utf-8")
    require(path.read_bytes() == content.encode("utf-8"), "Stale or altered findings.json")
    print("Verified three Table 1 versions, two amendment replays, five recorded alignments and eight claim dates.")


if __name__ == "__main__":
    main()
