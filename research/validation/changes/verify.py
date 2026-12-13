"""Challenge the two apparent cross-reference errors without importing the comparison.

The new observations are controls. No record here changes the sampling frame.
Only the fetch helper imports the original collector. All reading is local.
"""

from __future__ import annotations

import gzip
import json
import re
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

from fetch import KEYS

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / "changes"
DAY = "2026-12-01"
HOST = "https://www.legislation.gov.uk/"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
DC = "{http://purl.org/dc/elements/1.1/}"
PARTS = (
    # Each row specifies the 2023 requirement, authorisation, subdivision,
    # and the 2024 limb. The consent terms themselves come from the statutes.
    (11, 13, 3, 2, "i"),
    (88, 89, 4, 3, "ii"),
    (161, 162, 6, 4, "iii"),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_controls():
    docs = {}
    digests = {}
    repeated = []
    for directory in [STUDY / "evidence", STUDY / "controls", HERE / "evidence"]:
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        if directory == HERE / "evidence":
            require(set(manifest) == set(KEYS), "Additional control set differs")
        files = {r["file"] for r in manifest.values()}
        require(len(files) == len(manifest), "Duplicate file in manifest")
        require(
            files == {f.name for f in directory.glob("*.xml.gz")},
            "Unlisted or missing capture",
        )
        for key, receipt in manifest.items():
            url = HOST + key
            require(receipt["file"] == key.replace("/", "-") + ".xml.gz", key)
            require(receipt["http"] == 200 and "failure" not in receipt, key)
            require(receipt["url"] == url + "/data.xml", key)
            require(receipt.get("resolved", receipt["url"]) == receipt["url"], key)
            require(
                datetime.fromisoformat(receipt["observed"]).utcoffset() is not None, key
            )
            raw = gzip.decompress((directory / receipt["file"]).read_bytes())
            digest = sha256(raw).hexdigest()
            require(digest == receipt["sha256"], key)
            root = ET.fromstring(raw)
            require(root.tag == LEG + "Legislation", key)
            identifier = root.findtext(".//" + DC + "identifier", "").replace(
                "http://", "https://", 1
            )
            require(identifier == url, key)
            language = root.findtext(".//" + DC + "language", "en")
            require(language == ("cy" if key.endswith("/welsh") else "en"), key)
            if key in docs:
                repeated.append(key)
                require(digest == digests[key], "Independent repeat differs for " + key)
            docs[key], digests[key] = root, digest
    require(repeated == ["asc/2023/3/section/89/" + DAY], "Check repeat observation")
    return docs


def one(matches, label):
    items = list(matches)
    require(len(items) == 1, f"{label}: expected 1 record, found {len(items)}")
    return items[0]


def node(doc, identifier):
    return one((el for el in doc.iter() if el.get("id") == identifier), identifier)


def prose(el):
    return " ".join(
        " ".join("".join(n.itertext()) for n in el.iter(LEG + "Text")).split()
    )


def at(doc, identifier, *required_words):
    value = prose(node(doc, identifier))
    for words in required_words:
        require(words in value, f"{identifier}: {words!r} missing")
    return value


def named_consent(doc, section, cy):
    # Pull the definition from the closing words of the authorising section.
    # "This Part" and "this Act" must not be interchanged.
    passage = at(doc, f"section-{section}-3")
    pattern = (
        r"yn y (Rhan|Ddeddf) hon fel (cydsyniad [^.]*)\.$"
        if cy
        else r"in this (Part|Act) as ([^.]+ consent)\.$"
    )
    match = re.search(pattern, passage)
    require(match is not None, passage)
    require((match[1] in ("Part", "Rhan")) == (section == 13), passage)
    # In these three expressions, cydsyniad appears as gydsyniad after drwy.
    return match[2].replace("cydsyniad ", "gydsyniad ", 1) if cy else match[2]


def diagnose(docs, cy):
    suffix = "/welsh" if cy else ""

    def section(year, number):
        return docs[f"asc/{year}/3/section/{number}/{DAY}" + suffix]

    terms = {n: named_consent(section(2023, n), n, cy) for n in (13, 89, 162)}
    require(len(set(terms.values())) == 3, "Non-distinct consent labels")

    def identify(text):
        return one((n for n, term in terms.items() if term in text), text)

    rule = section(2024, 20)
    enacted = docs["asc/2024/3/section/20/enacted" + suffix]
    term_conflicts, route_conflicts = [], []
    for requirement, authorisation, clause, part, limb in PARTS:
        at(
            section(2023, authorisation),
            f"section-{authorisation}-1",
            ("adran " if cy else "section ") + str(requirement),
        )
        insertion = at(section(2023, requirement), f"section-{requirement}-{clause}")
        routed = one(re.findall(r"20\(1\)\(c\)\((i{1,3})\)", insertion), insertion)
        anchor = "section-20-1-c-" + routed
        destination = at(rule, anchor)
        require(at(enacted, anchor) == destination, "Target changed since enactment")
        if (
            routed != limb
            or not destination.startswith(
                ("Rhan " if cy else "Part ") + str(part) + " "
            )
            or identify(destination) != authorisation
        ):
            route_conflicts.append(requirement)
        if identify(insertion) != identify(destination):
            term_conflicts.append(requirement)
    # The first limb also covers class authorisations under section 12.
    at(
        section(2023, 12),
        "section-12-1",
        *(("adran 11", "dosbarth") if cy else ("section 11", "class")),
    )
    at(rule, "section-20-1-c-i", "dosbarthau" if cy else "class authorisations")
    at(section(2023, 88), "section-88-1", "adran 89" if cy else "section 89")
    at(section(2023, 88), "section-88-3-a", "adran 11" if cy else "section 11")
    return term_conflicts, route_conflicts


def challenge_welsh(docs):
    require(diagnose(docs, False) == ([], []), "English pair")
    require(diagnose(docs, True) == ([88], []), "Welsh pair")
    key = f"asc/2023/3/section/88/{DAY}/welsh"
    base = ET.tostring(docs[key], encoding="unicode")
    for before, after, expected in (
        ("gydsyniad heneb gofrestredig", "gydsyniad adeilad rhestredig", ([], [])),
        ("20(1)(c)(ii)", "20(1)(c)(i)", ([], [88])),
    ):
        # Modify only the one printed subsection in an isolated copy.
        trial = ET.fromstring(base)
        gloss = node(trial, "section-88-4")
        el = one((n for n in gloss.iter() if n.text and before in n.text), before)
        el.text = el.text.replace(before, after, 1)
        require(diagnose({**docs, key: trial}, True) == expected, after)
    order = docs["wsi/2025/698/article/3/made"]
    at(order, "article-3", "15 December 2025")
    for anchor, item in (
        ("a", "Parts 2 and 3"),
        ("j", "section 145"),
        ("l", "Schedule 3"),
    ):
        at(order, "article-3-" + anchor, item)
    root = "asc/2024/3/section/"
    at(docs[root + "147/enacted"], "section-147-1-c", "this Part, except section 145")
    at(
        docs[root + "146/" + DAY],
        "section-146-1",
        "Sections 19 and 20 have no effect",
        "(2) and (3)",
    )
    for suffix in ("", "/welsh"):

        def view(n):
            return docs[f"{root}{n}/{DAY}{suffix}"]

        at(
            view(61),
            "section-61-3",
            *(
                ("cael ei roi", "datblygiad cysylltiedig")
                if suffix
                else ("granted", "associated development")
            ),
        )
        at(view(144), "section-144-1-a", "atodol" if suffix else "supplementary")
        at(
            view(144),
            "section-144-2",
            "unrhyw ddeddfiad" if suffix else "any enactment",
        )
        at(view(141), "section-141-4-l", "144", "Senedd Cymru")
        at(view(141), "section-141-3", "drafft" if suffix else "draft", "Senedd Cymru")


def challenge_appeal(docs):
    def read(section, sub, *phrases):
        doc = docs[f"ukpga/2023/32/section/{section}/{DAY}"]
        return at(doc, f"section-{section}-{sub}", *phrases)

    read("33C", "2", "the designated body", "any person affected")
    read(
        "33D",
        "1",
        "the applicant may appeal to the Proscribed Organisations Appeal Commission",
    )
    read("33D", "3", "must make an order")
    for sub in ("4", "5"):
        read("33D", sub, "lay before Parliament", "draft regulations", "section 96(6A)")
    read("33E", "2", "only with the permission")
    read("33E", "3", "until the final determination or disposal")
    read(96, "5", "subsection (6)", "draft", "each House of Parliament")
    read(96, "6-za", "regulations under section 33A")
    read(96, "6A", "only regulations under section 33A", "urgency")
    read(96, "6B", "40 days", "each House of Parliament")
    read(96, "9", "no account is to be taken")
    for sub in ("1", "2"):
        read("33F", sub + "-a", "an appeal under section 33D has been allowed")
        read("33F", sub + "-b", "order of the Commission", "96(6A)", "96(6B)")
        read("33F", sub + "-d", "on or after the date of the refusal")
    read("33F", "3", "may appeal against the conviction")
    read("33F", "4-a", "England and Wales or Northern Ireland", "Court of Appeal")
    read("33F", "4-b", "Scotland", "High Court of Justiciary")
    read(
        "33F",
        "5",
        "appeal under subsection (3)",
        "must allow the appeal and quash the conviction",
    )
    read("33F", "6-b", "28 days beginning with the relevant date")
    read("33F", "7-b", "two weeks beginning with the relevant date")
    read(
        "33F",
        "6-c",
        "section 1 of the Criminal Appeal Act 1968",
        "section 1 of the Criminal Appeal (Northern Ireland) Act 1980",
    )
    read("33F", "7-c", "section 106 of the Criminal Procedure (Scotland) Act 1995")
    read("33E", "1", "question of law", "Court of Session")
    read("33F", "8-a", "come into force")
    read("33F", "8-b", "approved by the second House")
    amended = docs[f"ukpga/1988/33/section/133/{DAY}"]
    at(amended, "section-133-1ZA", "in a case where subsection (6H) applies")
    at(amended, "section-133-6H", "not required to refer the application back")
    # Compare both geographic versions, without assigning general territorial
    # significance to the spelling of the XML identifiers.
    variants = [n for n in amended.iter(LEG + "P1") if n.get("id") == "section-133"]
    require(len(variants) == 2, "Two territorial branches expected")
    for branch in variants:
        heading = prose(node(branch, "section-133-5"))
        require("conviction having been quashed" in heading, "Reversal wording changed")
        target = one(
            (
                n
                for n in branch.iter(LEG + "P3")
                if n.get("id", "").endswith("-h")
                and prose(n).startswith("on an appeal under")
            ),
            "paragraph (h)",
        )
        require("section 33D or Schedule 9" in prose(target), "Destination changed")
    authority = docs["ukpga/2026/24/enacted"]
    # Two independent procedural pairings, in the same Schedule as the
    # contested reference. The third pairing is editorial, not in paragraph 7.
    at(
        authority,
        "schedule-paragraph-6",
        "Schedule 3 to the Terrorism Act 2000",
        "Proscribed Organisations Appeal Commission",
    )
    at(
        authority,
        "schedule-paragraph-7-a",
        "under section 5 or under section 33D of the National Security Act 2023",
    )
    at(
        authority,
        "schedule-paragraph-7-f",
        "section 6",
        "under section 33E of the National Security Act 2023",
    )
    at(authority, "schedule-paragraph-4", "section 133(5)(h)", "section 33D or")
    at(
        docs["ukpga/2000/11/section/7/" + DAY],
        "section-7-8",
        "section 133(5)",
        "on an appeal under section 7",
    )
    at(authority, "section-6-2", "same extent as the provision")
    at(authority, "section-7-1", "day on which it is passed")
    at(authority, "section-4-2", "consequential on any provision")
    at(authority, "section-4-6", "draft", "each House of Parliament")


def negative_controls(docs):
    """Check that four plausible misreadings fail the relevant evidence test."""
    for key, anchor, original, replacement, checker, diagnostic in [
        (
            f"ukpga/2023/32/section/33F/{DAY}",
            "section-33F-5",
            "must allow",
            "may allow",
            challenge_appeal,
            "section-33F-5",
        ),
        (
            f"ukpga/2023/32/section/96/{DAY}",
            "section-96-5",
            "each House of Parliament",
            "one House of Parliament",
            challenge_appeal,
            "section-96-5",
        ),
        (
            f"asc/2023/3/section/13/{DAY}/welsh",
            "section-13-3",
            "yn y Rhan hon",
            "yn y Ddeddf hon",
            challenge_welsh,
            "yn y Ddeddf hon",
        ),
        (
            f"asc/2024/3/section/20/{DAY}/welsh",
            "section-20-1-c-ii",
            "Rhan 3",
            "Rhan 2",
            challenge_welsh,
            "Target changed since enactment",
        ),
    ]:
        trial = ET.fromstring(ET.tostring(docs[key]))
        source = node(trial, anchor)
        el = one((n for n in source.iter() if n.text and original in n.text), original)
        el.text = el.text.replace(original, replacement, 1)
        try:
            checker({**docs, key: trial})
        except ValueError as error:
            require(diagnostic in str(error), f"Unexpected failure for {key}: {error}")
        else:
            raise ValueError("Expected rejection of " + key)


if __name__ == "__main__":
    docs = read_controls()
    challenge_welsh(docs)
    challenge_appeal(docs)
    negative_controls(docs)
    print(
        f"{len(docs)} distinct CLML locators checked. Six consent routes, two alternative edits and textual checks on both appeals passed. Four further errors rejected."
    )
