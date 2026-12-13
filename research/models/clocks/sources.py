"""Check the operative words, the editions and the inputs to both clocks."""

import gzip
import json
import re
from datetime import date, timedelta
from hashlib import sha256
from html import unescape
from xml.etree import ElementTree as ET

from capture import GAZETTE, HISTORY, PAGES, PUBLISHERS, SLICES
from proofs import HERE, require

RESEARCH = HERE.parents[1]
EVIDENCE = HERE / "evidence"
PAIRED = RESEARCH / "changes/evidence"
HOST = "https://www.legislation.gov.uk/"
DATES = ("2025-01-01", "2026-12-01")
FIRST, LAST = map(date.fromisoformat, DATES)
DAY = timedelta(days=1)
SPECIAL = date(2026, 6, 15)
DRAFTS = {
    "CJ-D1": ("work", "82bb309fc2b20215d5b43440ad3317d04081a2a616cd20d4cb15b9e11ec054b5"),
    "DR-INF-01": (
        "information",
        "2bebefefaa4759287575d8f393e02cc0c23c03781cdaa17bb841a6af155f717f",
    ),
}
CPR = "uksi/1998/3132/rule/"
EIR = "uksi/2004/3391/regulation/"
RULE = CPR + "6.26"
PARALLELS = {
    CPR + "6.2": {
        "rule-6.2-a": ["in the part of the United Kingdom where service is to take place"],
        "rule-6.2-b": ["except Saturday, Sunday, a bank holiday, Good Friday or Christmas Day"],
    },
    CPR + "6.14": {"rule-6.14": ["second business day after completion", "rule 7.5(1)"]},
    CPR + "6.15": {"rule-6.15-4-b": ["the date on which the claim form is deemed served"]},
    CPR + "6.20": {
        "rule-6.20-1-d": [
            "fax or other means of electronic communication",
            "in accordance with Practice Direction 6A",
        ]
    },
    RULE: {"rule-6.26": ["other than a claim form within the United Kingdom, served"]},
    CPR + "6.27": {"rule-6.27": ["Rule 6.15 applies to any document in the proceedings"]},
    CPR + "7.5": {
        "rule-7.5-1": [
            "claim form is served within the jurisdiction",
            "complete the step required by the following table",
        ]
    },
    EIR + "2": {
        "regulation-2-1": [
            "“the Act” means the Freedom of Information Act 2000",
            "“working day” has the same meaning as in section 10(6) of the Act",
        ],
        "regulation-2-3": ["Except as provided by regulation 12(10) a Scottish public authority"],
    },
    EIR + "11": {
        "regulation-11-2": [
            "in writing to the public authority",
            "40 working days after the date on which the applicant believes",
        ],
        "regulation-11-3": [
            "on receipt of the representations and free of charge",
            "any supporting evidence",
            "decide if it has complied",
        ],
        "regulation-11-4": [
            "as soon as possible and no later than 40 working days after the date of receipt"
        ],
        "regulation-11-5-c": ["period within which that action is to be taken"],
    },
    "ukpga/2000/36/section/10": {
        "section-10-6": [
            "“working day” means any day other than a Saturday, a Sunday, Christmas Day, Good Friday or a day which is a bank holiday under the Banking and Financial Dealings Act 1971 in any part of the United Kingdom."
        ],
    },
    "ssi/2004/520/regulation/16": {
        "regulation-16-2": ["the applicant receives any decision", "the date by which"],
        "regulation-16-4": ["20 working days after the date of receipt"],
    },
}


def digest(b):
    return sha256(b).hexdigest()


def plain(n):
    return " ".join("".join(n.itertext()).split())


def unique(iterable, label):
    items = list(iterable)
    require(len(items) == 1, f"Expected one {label}, got {len(items)}")
    return items[0]


def anchor(root, name):
    return unique(root.iterfind(".//*[@id='" + name + "']"), name)


def passages(text, needles, label):
    for needle in needles:
        require(needle in text, f"{label} missing {needle!r}")


def check_drafts():
    texts = {}
    for key, (field, expected) in DRAFTS.items():
        data = json.loads((RESEARCH / field / "data.json").read_bytes())
        texts[key] = unique((item["text"] for item in data["drafts"] if item["id"] == key), key)
        require(digest(texts[key].encode()) == expected, "Reassess amended draft " + key)
    passages(
        texts["CJ-D1"],
        [
            "from “on the day shown” to the end of the table",
            "second calendar day after posting",
            "before 4.30 p.m.",
            "the day on which the fax was transmitted",
        ],
        "CJ-D1",
    )
    require(
        texts["DR-INF-01"].count("40 working days after the date on which") == 2,
        "Recheck both review deadlines",
    )
    passages(
        texts["DR-INF-01"],
        ["applicant believes", "as soon as possible", "authority receives the representations"],
        "DR-INF-01",
    )


def statutes():
    docs, identities = {}, {}
    for directory, keys in [
        (EVIDENCE, HISTORY),
        (PAIRED, [part + "/" + d for part in PARALLELS for d in DATES]),
    ]:
        manifest = json.loads((directory / "manifest.json").read_bytes())
        if directory == EVIDENCE:
            require(set(keys) == set(manifest), "Historical inventory changed")
        for key in keys:
            row = manifest[key]
            path = key.replace("/", "-") + ".xml.gz"
            uri = HOST + key + "/data.xml"
            require(
                row["url"] == row.get("resolved", uri) == uri
                and row["file"] == path
                and row["http"] == 200
                and "failure" not in row,
                f"Wrong XML source for {key}",
            )
            raw = gzip.decompress((directory / path).read_bytes())
            require(digest(raw) == row["sha256"], f"Changed XML response for {key}")
            docs[key] = ET.fromstring(raw)
            loc = key.split("/")
            expected = "http://www.legislation.gov.uk/" + "/".join(loc[:3] + loc[-1:])
            require(docs[key].get("DocumentURI") == expected, f"Wrong instrument or date for {key}")
            identities[key] = row["sha256"]
    for key, pins in PARALLELS.items():
        for d in DATES:
            for ref, snippets in pins.items():
                passages(plain(anchor(docs[key + "/" + d], ref)), snippets, f"{key}/{d}#{ref}")
    return docs, identities


def publications():
    audit = json.loads((EVIDENCE / "publications.json").read_bytes())
    require(set(audit) == set(PUBLISHERS), "Changed publication inventory")
    parts = {}
    for key, url in PUBLISHERS.items():
        row = audit[key]
        require(row["url"] == url and row["file"] == key + ".gz", f"Wrong publication for {key}")
        raw = gzip.decompress((EVIDENCE / row["file"]).read_bytes())
        require(
            digest(raw) == row["fragment_sha256"] and len(raw) == row["fragment_bytes"],
            f"Unexpected source extract for {key}",
        )
        if key in SLICES:
            require(raw.startswith(SLICES[key][0]) and row["length"] == len(raw), key)
        elif key in PAGES:
            require((row["page"], row["offset"], row["length"]) == PAGES[key], key)
        else:
            require(row["sha256"] == digest(raw) and row["bytes"] == len(raw), key)
        parts[key] = raw
    return parts


def html_text(raw):
    return " ".join(unescape(re.sub("<[^>]+>", " ", raw.decode("utf-8"))).split())


def rule_parts(node):
    """Keep the introductory and closing text separate from the table itself."""
    lead, tail = [plain(n) for n in node.findall("{*}P1para/{*}Text")]
    rows = [[plain(c) for c in tr] for tr in node.findall(".//{*}tr")]
    require(len(rows) == 7 and all(len(r) == 2 for r in rows), "Expected six rows and header")
    return lead, [[re.sub(r"\s+", "", cell) for cell in row] for row in rows], tail


def service_history(docs, parts):
    origin = docs["uksi/2008/2178/made"]
    passages(
        plain(anchor(origin, "rule-5")), ["For Part 6 substitute Part 6", "Schedule 1"], "2008"
    )
    start = unique(
        (
            n
            for n in anchor(origin, "schedule-1").findall(".//{*}P1")
            if plain(n.find("{*}Pnumber")) == "6.26"
        ),
        "as-made 6.26",
    )
    lead, table, tail = rule_parts(start)
    pd = plain(anchor(docs["uksi/2009/3390/made"], "article-5-b"))
    passages(
        pd,
        [
            "parenthesis below rules 6.5(3) and 6.26",
            "for “Practice Direction A supplementing this Part” substitute “Practice Direction 6A”",
        ],
        "2009 rule 5(b)(ii)",
    )
    revised = tail.replace("Practice Direction A supplementing this Part", "Practice Direction 6A")
    require(revised != tail, "2009 substitution has no target")
    prior = rule_parts(anchor(docs[RULE + "/2011-04-05"], "rule-6.26"))
    require((lead, table, revised) == prior, "Cannot reconstruct the pre-insertion rule")
    amendment = docs["uksi/2011/88/made"]
    passages(plain(anchor(amendment, "article-1")), ["come into force on 6th April 2011"], "2011")
    words = plain(anchor(amendment, "article-4-p"))
    pair = unique(
        re.findall("in rule 6.26, after “([^”]+)” insert “([^”]+)”", words), "2011 direction"
    )
    target, insert = pair
    require(lead.count(target) == 1 and target == "claim form, served", "Ambiguous 2011 insertion")
    reconstructed = lead.replace(target, target + " " + insert)
    misplaced = lead.replace("claim form,", "claim form " + insert + ",")
    require(
        misplaced != reconstructed
        and misplaced.split("on the day shown")[1] == reconstructed.split("on the day shown")[1],
        "Check the location of the discrepancy",
    )
    for d in ("2011-04-06", *DATES):
        current = rule_parts(anchor(docs[RULE + "/" + d], "rule-6.26"))
        require(current == (misplaced, table, revised), "Reassess the received text on " + d)
    court = html_text(parts["part6.html"])
    require(
        reconstructed.rstrip("—") in court and misplaced.rstrip("—") not in court,
        "Court-rule publication disagrees with the insertion",
    )
    # Compare every cell, preserving punctuation but ignoring layout and inline markup.
    row_text = re.sub(r"\s+", "", court)
    for method, rule in table[1:]:
        require(method + rule in row_text, "Table alignment changed for " + method)
    practice = html_text(parts["practice.html"])
    passages(
        practice,
        [
            "previously have indicated in writing",
            "willing to accept service",
            "the fax number, e-mail address",
            "10.1 Rule 6.26",
        ],
        "PD 6A",
    )
    return {
        "table_sha256": digest(json.dumps(table, ensure_ascii=False).encode()),
        "before": "2011-04-05",
        "first_discrepancy": "2011-04-06",
        "instruction": "claim form, served within the United Kingdom",
        "consolidation": "claim form within the United Kingdom, served",
    }


# These two PDF page streams contain literal text in TJ arrays. The check is
# deliberately limited to ASCII passages in those streams, not arbitrary PDFs.
def notice(raw):
    arrays = b"".join(re.findall(rb"\[(.*?)\] TJ", raw))
    text = b"".join(re.findall(rb"\(((?:[^()\\]|\\.)*)\)", arrays)).decode("cp1252")
    return " ".join(text.replace(r"\(", "(").replace(r"\)", ")").split())


def cases(parts):
    evidence = {
        "bromley": (
            "IC-429026-B0V0 5",
            "34. The complainant requested an internal review on ",
            " and the council provided its review on ",
            "review was completed within 40 working days",
            "did not reconsider the request under the correct information access regime",
        ),
        "yorkshire": (
            "IC-398998-F5B2 4",
            "19. In this case the complainant asked the council to carry out a review on ",
            ". The council issued its review response on ",
            "failed to respond to the internal review request",
            "breached regulation 11(4)",
        ),
    }
    history = {}
    for key, (ref, first, second, finding, reason) in evidence.items():
        text = notice(parts[key + ".stream"])
        passages(text, [ref, finding, reason], key)
        pattern = r"(\d{1,2} [A-Z][a-z]+ \d{4})"
        dates = unique(
            re.findall(re.escape(first) + pattern + re.escape(second) + pattern, text),
            "review dates in " + key,
        )
        history[key] = tuple(parse_date(s) for s in dates)
    return history


def parse_date(s):
    day, month, year = s.split()
    months = "January February March April May June July August September October November December"
    return date(int(year), months.split().index(month) + 1, int(day))


def holiday_record(docs, parts):
    act = docs["ukpga/1971/80/section/1/2025-01-01"]
    schedule = docs["ukpga/1971/80/schedule/1/2025-01-01"]
    for earlier, part, element in [
        (act, "section", "section-1"),
        (schedule, "schedule", "schedule-1"),
    ]:
        later = docs[f"ukpga/1971/80/{part}/1/2026-12-01"]
        require(
            plain(anchor(earlier, element)) == plain(anchor(later, element)),
            "Reassess later Banking and Financial Dealings Act " + part,
        )
    passages(plain(anchor(act, "section-1-1")), ["days specified in Schedule 1"], "1971 s 1(1)")
    passages(
        plain(anchor(act, "section-1-3")), ["by proclamation appoint a special day"], "1971 s 1(3)"
    )
    for num, phrases in enumerate(
        (
            (
                "England and Wales",
                "Easter Monday",
                "last Monday in May",
                "last Monday in August",
                "26th December",
            ),
            (
                "Scotland",
                "New Year’s Day",
                "2nd January",
                "Good Friday",
                "first Monday in May",
                "first Monday in August",
                "30th November",
                "the first Monday following that day",
                "Christmas Day",
            ),
            (
                "Northern Ireland",
                "17th March",
                "Easter Monday",
                "last Monday in May",
                "last Monday in August",
                "26th December",
            ),
        ),
        1,
    ):
        passages(
            plain(anchor(schedule, f"schedule-1-paragraph-{num}")), phrases, f"Sch 1 para {num}"
        )
    proclamations = {
        "4617989": ("twenty-sixth day of May in the year 2025", "in Scotland"),
        "4631590": (
            "first day of January 2025",
            "fifth day of May in the year 2025",
            "England, Wales and Northern Ireland",
            "fourteenth day of July in the year 2025",
            "bank holiday in Northern Ireland",
        ),
        "4889639": (
            "twenty-sixth day of December in the year 2025",
            "twenty-fifth day of May in the year 2026",
            "in Scotland",
        ),
        "4918073": (
            "first day of January",
            "fourth day of May",
            "England, Wales and Northern Ireland",
            "thirteenth day of July in the year 2026",
            "bank holiday in Northern Ireland",
        ),
        "5040417": ("fifteenth day of June in the year 2026", "bank holiday in Scotland"),
    }
    require(set(proclamations) == set(GAZETTE), "Missing proclamation")
    for number, phrases in proclamations.items():
        root = ET.fromstring(parts[number + ".xhtml"])
        require(root.get("IdURI") == "https://www.thegazette.co.uk/id/notice/" + number, number)
        operative = unique(
            (plain(e) for e in root.iterfind(".//{*}p") if "do hereby appoint" in plain(e)),
            "operative paragraph " + number,
        )
        passages(
            operative, ["1(3) of the Banking and Financial Dealings Act 1971", *phrases], number
        )
    passages(
        html_text(parts["guidance.html"]),
        ["St. Patrick’s Day counts as a non-working day", "will end at midnight"],
        "ICO guidance",
    )
    return reconcile(json.loads(parts["calendar.json"]))


def monday(year, month, first):
    # May and August both end on the 31st throughout the study.
    seed = date(year, month, 1 if first else 31)
    return seed + DAY * ((-seed.weekday()) % 7 if first else -seed.weekday())


def reconcile(api):
    """Reconstruct the non-weekend exclusions just for the two study years.
    Good Friday and Easter Monday are supplied feast dates. Exclude the two
    expressly named days even where they are common-law holidays.
    """
    labels = ("england-and-wales", "scotland", "northern-ireland")
    require(set(api) == set(labels), "Wrong government calendar divisions")
    actual = {}
    for label in labels:
        require(api[label]["division"] == label, "Mismatched calendar name")
        events = [date.fromisoformat(e["date"]) for e in api[label]["events"]]
        require(len(events) == len(set(events)), "Repeated holiday in " + label)
        actual[label] = {d for d in events if FIRST <= d <= LAST}
    expected = {label: set() for label in labels}
    for year, friday, july in [(2025, 18, 14), (2026, 3, 13)]:
        gf = date(year, 4, friday)
        common = {
            date(year, 1, 1),
            gf,
            monday(year, 5, True),
            monday(year, 5, False),
        }
        if year == 2025:
            common.update({date(year, 12, 25), date(year, 12, 26)})
        south = common | {gf + 3 * DAY, monday(year, 8, False)}
        andrews = date(year, 11, 30)
        if andrews.weekday() >= 5:
            andrews += DAY * (7 - andrews.weekday())
        expected["england-and-wales"].update(south)
        expected["northern-ireland"].update(south | {date(year, 3, 17), date(year, 7, july)})
        expected["scotland"].update(common | {date(year, 1, 2), monday(year, 8, True), andrews})
    expected["scotland"].add(SPECIAL)
    for key in labels:
        require(actual[key] == {d for d in expected[key] if d <= LAST}, "Reconcile " + key)
    return actual


def check():
    check_drafts()
    docs, identities = statutes()
    parts = publications()
    report = {
        "legislation": identities,
        "rule": service_history(docs, parts),
        "publications": len(parts),
    }
    return report, holiday_record(docs, parts), cases(parts), html_text(parts["practice.html"])
