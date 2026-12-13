"""Check dated legislative text, commencement, document receipts and court cross-references."""

from datetime import date, timedelta
from hashlib import sha256
import gzip
import re
from xml.etree import ElementTree as ET

from documents import (
    DOCUMENTS,
    EVIDENCE,
    HERE,
    HTML,
    OBSERVATIONS,
    PAGES,
    digest,
    normal,
    read,
    require,
    validate_receipts,
)
from statutes import LOCATORS

DC = "{http://purl.org/dc/elements/1.1/}"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
META = "{http://www.legislation.gov.uk/namespaces/metadata}"
HOST = "www.legislation.gov.uk/"
SCOPE = "2026-12-01"
CITE = "[2026] UKSC 16"
JUDGMENTS = HERE.parent / "judgments"


def select(matches, field):
    rows = list(matches)
    require(len(rows) == 1, f"Expected one {field}, found {len(rows)}")
    return rows[0]


def load_xml(manifest):
    require(
        set(manifest) == set(LOCATORS), "Check for a missing provision or wrong version"
    )
    sources = {}
    for locator, rec in manifest.items():
        require(
            rec["url"] == "https://" + HOST + locator + "/data.xml"
            and rec["http"] == 200
            and rec["observed"].startswith("2026-12-13T")
            and rec["file"] == locator.replace("/", "-") + ".xml.gz",
            f"Locator mismatch at {locator}",
        )
        raw = gzip.decompress((EVIDENCE / rec["file"]).read_bytes())
        require(
            sha256(raw).hexdigest() == rec["sha256"], f"Digest mismatch at {locator}"
        )
        root = ET.fromstring(raw)
        require(
            root.tag == LEG + "Legislation"
            and root.findtext(".//" + DC + "identifier") == "http://" + HOST + locator,
            f"Returned version is wrong at {locator}",
        )
        path = locator.removesuffix("/" + SCOPE)
        sources[path] = root
    return sources


def provision(root, ref):
    return select(root.iterfind(f".//*[@id='{ref}']"), ref)


def printed(node):
    return normal(" ".join(node.itertext()))


def wording(root):
    subsection = provision(root, "section-306-1")
    clauses = [
        normal("".join(row.itertext())) for row in subsection.iter(LEG + "ListItem")
    ]
    clause = select(
        (s for s in clauses if s.startswith("“deprivation of liberty” means ")),
        "section 306(1) definition",
    )
    require(
        "Article 5(1)" in clause and "a public authority or not" in clause,
        "Check the Convention definition and public authority qualification",
    )
    return clause


def commencement_rows(node):
    return [
        printed(row)
        for row in node.iter()
        if row.tag.endswith("}tr")
        and printed(row).startswith(("Section 288", "Section 289"))
    ]


def statutory_claims(sources):
    ni = "nia/2016/18/section/"
    act = "ukpga/1998/47/"
    cra = "ukpga/2005/4/section/41"
    order = "nisr/2019/163"
    old = sources[ni + "306/enacted"]
    new = sources[ni + "306"]
    text = wording(old)
    require(text == wording(new), "The two versions of the definition differ")
    dates = {
        root.find(".//" + META + "EnactmentDate").attrib["Date"] for root in (old, new)
    }
    require(dates == {"2016-05-09"}, "Royal Assent date changed")
    day = date.fromisoformat(dates.pop()) + timedelta(days=1)
    checks = [
        (ni + "307", "section-307-1", ("304 to 306", "day after Royal Assent")),
        (ni + "288", "section-288-4", ("revise a code",)),
        (ni + "288", "section-288-6", ("must consult",)),
        (ni + "288", "section-288-7", ("lay before the Assembly", "must withdraw")),
        (ni + "288", "section-288-8", ("must publish",)),
        (ni + "289", "section-289-1", ("16 or over", "have regard")),
        (ni + "289", "section-289-3", ("must be taken into account",)),
        (
            order,
            "article-2-4",
            ("Part 4", "deprivation of liberty", "2nd December 2019"),
        ),
        (order, "article-3", ("do not apply", "Part 2 or Part 3", "1986")),
        (
            act + "section/24",
            "section-24-1",
            ("any act", "incompatible", "Convention rights"),
        ),
        (
            act + "schedule/10/paragraph/1",
            "schedule-10-paragraph-1-b",
            ("proposed exercise", "section 24"),
        ),
        (
            act + "schedule/10/paragraph/34",
            "schedule-10-paragraph-34",
            ("refer to the Supreme Court", "not the subject of proceedings"),
        ),
        (
            cra,
            "section-41-3",
            ("not binding on that Court", "binding in all legal proceedings"),
        ),
        (cra, "section-41-4-b", ("Schedule 10", "Northern Ireland Act 1998")),
        ("ukpga/2005/9/section/64", "section-64-5", ("same meaning", "Article 5(1)")),
    ]
    texts = {}
    for path, target, phrases in checks:
        body = printed(provision(sources[path], target))
        require(all(phrase in body for phrase in phrases), f"Recheck {path} {target}")
        texts[path + "#" + target] = digest(body)
    entries = commencement_rows(provision(sources[order], "schedule-part-4"))
    substitution = provision(sources["nisr/2019/190/made"], "article-2-3")
    replacement = select(
        (
            n
            for n in substitution.iter(LEG + "Part")
            if printed(n).startswith("PART 4 ")
        ),
        "substituted Part 4",
    )
    require(
        entries == commencement_rows(replacement)
        and entries
        == [
            "Section 288(1)(a) to (c), (e) and (i), (2) to (8) Code of Practice",
            "Section 289(1), (2)(a), (b), (3) and (4) Code of Practice",
        ],
        "Check the limited commencement of both code provisions",
    )
    return {
        "definition": {
            "commenced": day.isoformat(),
            "characters": len(text),
            "enacted_and_revised_sha256": digest(text),
        },
        "code_commencement": {
            "date": "2019-12-02",
            "rows": entries,
            "qualification": "Article 2(4) and article 3",
        },
        "provisions_sha256": texts,
    }


def documents(receipts, observations):
    validate_receipts(receipts)
    require(set(observations["html"]) == set(HTML), "Missing HTML observations")
    require(
        {
            key: tuple(int(n) for n in v)
            for key, v in observations["pdf_pages_sha256"].items()
        }
        == PAGES,
        "Missing PDF page check",
    )
    for group in ("html", "pdf_pages_sha256"):
        for pages in observations[group].values():
            require(
                all(re.fullmatch("[a-f0-9]{64}", h) for h in pages.values()),
                "Bad digest",
            )
    used, annex = observations["codes"]
    require(
        (used["location"], annex["location"]) == ("2.13", "2.16")
        and (used["questions_at_2_6"], annex["questions_at_2_6"]) == (2, 3)
        and used["text_sha256"] != annex["text_sha256"]
        and used["casefolded_sha256"] == annex["casefolded_sha256"]
        and len(set(used["items_casefolded_sha256"])) == 4
        and used["items_casefolded_sha256"] == annex["items_casefolded_sha256"],
        "Check whether the list, case or questions changed",
    )
    # Compare the independent PDF pass with the cross-court HTML and PDF screens.
    common = select(
        (
            r
            for r in read(JUDGMENTS / "readings.json")["pages"]
            if r["citation"] == CITE
        ),
        CITE,
    )
    pdf = read(JUDGMENTS / "papers.json")["documents"][CITE]
    require(
        receipts["reference"]["sha256"] == pdf["document"]["sha256"]
        and receipts["reference"]["url"] == pdf["document"]["url"],
        "The cross-court and close readings must use the same edition",
    )
    hits = observations["matches"]
    require(
        [h["paragraph"] for h in hits] == [53, 74, 187, 205, 207]
        and [(h["word"], h["page"]) for h in hits]
        == [
            (h["expression"], h["page"])
            for h in pdf["reading"]["matches"]
            if h["family"] == "overrule"
        ]
        and [h["word"] for h in hits]
        == [h["expression"] for h in common["matches"] if h["family"] == "overrule"],
        "Check paragraph, word, page and both cross-court screens",
    )
    return {
        "documents": receipts,
        "pages": sum(map(len, PAGES.values())),
        "html_extracts": sum(map(len, observations["html"].values())),
        "code_measurements": observations["codes"],
        "matches": hits,
    }


def evidence():
    manifest = read(EVIDENCE / "manifest.json")
    return {
        "statutes": statutory_claims(load_xml(manifest)),
        "xml": manifest,
        **documents(read(DOCUMENTS), read(OBSERVATIONS)),
    }
