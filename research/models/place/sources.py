"""Pin the documentary inputs and reapply the names at the three amendment sites."""

import gzip
import json
import re
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

import external
from experiments import require

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[1]
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
DC = "{http://purl.org/dc/elements/1.1/}"
HOST = "https://www.legislation.gov.uk/"
BASE = "2025-01-01"
LATER = "2026-12-01"
DRAFT_HASHES = {
    "HOU-D1": "452db5695fa95b431a4d16b0afe4d8f9cdb5aa032991880810947ff1f422b0d1",
    "PLN-D1": "cf8b1539650965d63e3d0975ea14062eb6bec7cc131401bc58efce4bb39e6ae4",
}


def one(items, message):
    items = list(items)
    require(len(items) == 1, message)
    return items[0]


def tidy(node):
    return " ".join(" ".join(node.itertext()).split()).replace("“ ", "“").replace(" ”", "”")


def passage(root, identifier, *fragments):
    item = one((n for n in root.iter() if n.get("id") == identifier), identifier)
    require(not item.get("Status") and item.get("Match") != "false",
            f"Check the status of {identifier}")
    text = tidy(item)
    for fragment in fragments:
        require(fragment in text, f"Review {identifier} for {fragment}")
    return text


def drafts():
    rows = json.loads((RESEARCH / "housing/data.json").read_text(encoding="utf-8"))["drafts"]
    result = {}
    for draft, digest in DRAFT_HASHES.items():
        content = one((r["text"] for r in rows if r["id"] == draft), draft)
        require(sha256(content.encode("utf-8")).hexdigest() == digest,
                f"{draft} changed. Recheck the correspondence before updating the digest.")
        result[draft] = content
    return result


class Edition:
    def __init__(self):
        self.manifests = {}
        self.pins = {}

    def load(self, study, key):
        folder = RESEARCH / study / "evidence"
        manifest = folder / "manifest.json"
        if study not in self.manifests:
            self.manifests[study] = json.loads(manifest.read_text(encoding="utf-8"))
        records = self.manifests[study]
        if study == "housing":
            receipt = one((r for r in records["sources"] if r["url"] == HOST + key), key)
            name, expected = receipt["snapshot"], receipt["sha256_xml"]
        else:
            receipt = records[key]
            require(receipt["http"] == 200 and receipt["url"] == HOST + key + "/data.xml",
                    f"Unexpected capture {key}")
            name, expected = receipt["file"], receipt["sha256"]
        require(name == key.replace("/", "-") + ".xml.gz", f"Wrong snapshot {key}")
        raw = gzip.decompress((folder / name).read_bytes())
        require(sha256(raw).hexdigest() == expected, f"XML digest failed at {key}")
        root = ET.fromstring(raw)
        require(root.tag == LEG + "Legislation" and
                root.findtext(".//" + DC + "identifier", "").replace("http://", "https://") == HOST + key,
                f"Unexpected document identity {key}")
        self.pins[f"{study}/evidence/{name}"] = expected
        return root


def fees_check(edition, draft):
    versions = {}
    for date in (BASE, LATER):
        version = edition.load("models/place", f"ukpga/2019/4/{date}")
        versions[date] = version
        for ref in ("schedule/2/paragraph/6", "schedule/2/paragraph/7", "section/28"):
            # Check the independent extraction from the entire dated Act
            # against the separate provision capture(s).
            fragment = ref.replace("/", "-")
            for directory in (("housing", "changes") if date == BASE else ("changes",)):
                part = edition.load(directory, f"ukpga/2019/4/{ref}/{date}")
                require(passage(version, fragment) == passage(part, fragment),
                        f"Full Act and fragment disagree for {ref}, {date}")
    for n in range(1, 8):
        fragment = f"schedule-2-paragraph-{n}"
        require(passage(versions[BASE], fragment) == passage(versions[LATER], fragment),
                f"Review later text of {fragment}")

    tfa = versions[BASE]
    commencement = edition.load("models/place", "uksi/2019/857/regulation/3/made")
    passage(commencement, "regulation-3", "1st June 2019")
    passage(commencement, "regulation-3-x", "section 30")
    passage(commencement, "regulation-3-z", "schedule 1")
    passage(commencement, "regulation-3-aa", "schedule 2")
    passage(tfa, "section-30-11", "paid after the coming into force")
    passage(tfa, "section-28", "a licence to occupy housing", "an agreement granting a tenancy")
    passage(tfa, "schedule-1-paragraph-2-2", "as security for")
    passage(tfa, "schedule-1-paragraph-2-3", "five weeks' rent", "six weeks' rent")
    passage(tfa, "schedule-1-paragraph-3-2", "on behalf of a tenant", "before the grant")
    passage(tfa, "schedule-1-paragraph-3-3", "exceeds one week's rent")
    passage(tfa, "schedule-2-paragraph-1", "housing in England")
    passage(tfa, "schedule-2-paragraph-2-1", "fifteenth day of the period beginning with the day",
            "landlord or letting agent receives")
    passage(tfa, "schedule-2-paragraph-2-2", "in writing", "a different day")
    passage(tfa, "schedule-2-paragraph-3-c", "before the deadline for agreement")
    passage(tfa, "schedule-2-paragraph-4", "period of 7 days beginning with")
    passage(tfa, "schedule-2-paragraph-4-c", "paragraph 3(c)", "the deadline for agreement")
    passage(tfa, "schedule-2-paragraph-5", "notice in writing")
    passage(tfa, "schedule-2-paragraph-6", "if or to the extent", "consent of the person by whom")
    passage(tfa, "schedule-2-paragraph-6-a", "first payment of rent")
    passage(tfa, "schedule-2-paragraph-6-b", "payment of the tenancy deposit")
    shared = ("applied in accordance with paragraph 6(b)", "received by the landlord on the date",
              "of the tenancy agreement")
    passage(tfa, "schedule-2-paragraph-7", *shared, "all or part", "purposes of section 213")
    require(all(x in draft for x in (*shared, "the amount so applied", "purposes of this section",
                                      "on or after their commencement", "earlier agreements",
                                      "housing in England", "see subsection (6A)")),
            "HOU-D1 linkage or saving changed")
    scope = edition.load("housing", f"ukpga/2004/34/section/212/{BASE}")
    passage(scope, "section-212-8", "shorthold tenancy of a dwelling-house in England",
            "any money intended to be held", "as security")
    passage(scope, "section-212-9", "acting on his or their behalf")
    original = edition.load("housing", f"ukpga/2004/34/section/213/{BASE}")
    later = edition.load("changes", f"ukpga/2004/34/section/213/{LATER}")
    passage(original, "section-213-1", "as from the time", "authorised scheme")
    passage(original, "section-213-5", "tenant and any relevant person")
    passage(original, "section-213-10", "arrangements made with the tenant")
    for node in (original, later):
        for identifier in ("section-213-3", "section-213-6-b"):
            passage(node, identifier, "30 days beginning with the date")
    # Retained repeal markup in the later capture contains both strings.
    # Check additions and repeals separately, without treating the flattened
    # text as an operative statement about every tenancy.
    amendments = [tidy(n) for n in later.iter(LEG + "Addition")]
    replaced = [tidy(n) for n in later.iter(LEG + "Repeal") if n.get("RetainText") == "true"]
    require(amendments.count("an assured") == replaced.count("a shorthold") == 4,
            "Unexpected later amendment to section 213")
    return {"whole_act_fragment_matches": 9, "matching_schedule_2_paragraphs": list(range(1, 8)),
            "later_section_213_tenancy_substitutions": 4}


def planning_check(edition, draft):
    enacted = edition.load("models/place", "ukpga/1990/9/section/8/enacted")
    section = edition.load("housing", f"ukpga/1990/9/section/8/{BASE}")
    later = edition.load("changes", f"ukpga/1990/9/section/8/{LATER}")
    names = edition.load("housing", f"ukpga/1990/9/section/91/{BASE}")
    order = edition.load("housing", "uksi/2001/24/made")
    welsh = edition.load("housing", f"asc/2023/3/section/97/{BASE}")
    require(len({passage(v, "section-8-2") for v in (enacted, section, later)}) == 1,
            "Check s 8(2) across enactment and the two observations")
    passage(enacted, "section-8-4", "in relation to England", "in relation to Wales")
    passage(section, "section-8-1", "written consent")
    passage(section, "section-8-2", "after such notice", "terms of the consent")
    passage(section, "section-8-2-c-i", "at least one month following the grant",
            "before the commencement", "members or officers", "reasonable access")
    passage(section, "section-8-2-c-ii", "Secretary", "authority to act", "stated in writing",
            "completed their recording", "do not wish to record")
    passage(section, "section-8-4", "Royal Commission on the Historical Monuments of England")
    passage(section, "section-8-5", "by order", "the Royal Commission")
    passage(section, "section-8-6", "works executed or to be executed")
    passage(order, "article-1-2", "England only")
    passage(order, "article-1-3", "executed or to be executed on or after 19th February 2001")
    english = passage(order, "article-2", "Section 8(2)", "each of the references")
    old, alias = re.findall("“([^”]+)”", english)
    original_name, new = re.findall("“([^”]+)”", draft.splitlines()[1])
    require(original_name == old == "the Royal Commission" and new == "the recording body",
            "Unexpected substitution target")
    definition = passage(names, "section-91-1")
    legal = one(re.findall(f"“{alias}” means ([^;]+);", definition), "Commission definition")
    rewritten = one(re.findall(f"‘{new}’ means ([^.]+)", draft), "Definition in cl 1(2)")
    require(legal == rewritten == "the Historic Buildings and Monuments Commission for England",
            "Different legal persons")
    sites = {}
    for suffix in ("b", "c-i", "c-ii"):
        node = "section-8-2-" + suffix
        text = passage(section, node)
        require(text.count(old) == 1, f"Ambiguous target at {node}")
        source = text.replace(old, alias).replace(alias, legal)
        proposed = text.replace(old, new).replace(new, rewritten)
        require(source == proposed, f"Mismatch after resolving both routes at {node}")
        sites[node] = sha256(source.encode("utf-8")).hexdigest()
    require(passage(section, "section-8-2").count(old) == len(sites),
            "A reference was missed")
    require(all(term in draft for term in ("wherever occurring", "In subsection (5)",
                                            "is revoked, subject to section 3",
                                            "works in England beginning on or after",
                                            "has the same effect", "under another enactment")),
            "Check the substitution, saving and other amendments")
    passage(welsh, "section-97-5", "condition", "Royal Commission on the Ancient",
            "after the giving of that notice", "at least 1 month")
    passage(welsh, "section-97-6", "treated as having been granted subject to that condition")
    return {"resolved_person": legal, "resolved_site_sha256": sites,
            "matching_printed_s8_2": ["enacted", BASE, LATER]}


def check():
    texts = drafts()
    corpus = Edition()
    fees = fees_check(corpus, texts["HOU-D1"])
    account = planning_check(corpus, texts["PLN-D1"])
    return {"draft_sha256": DRAFT_HASHES, "xml_sha256": dict(sorted(corpus.pins.items())),
            "deposit": fees, "recording": account, "external": external.check()}
