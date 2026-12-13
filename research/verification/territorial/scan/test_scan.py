"""Boundary and adversarial cases for literal targets, complete linkage and placement."""

from copy import deepcopy
import gzip
import json
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import verify as v
from verify import readings as r

KEY = "ukpga/2001/1"
ADD = '<Addition CommentaryRef="f">new</Addition>'
OMIT = '<CommentaryRef Ref="f"/>...'
LEAD = "<Text>In this section—</Text>"
LIST = f'<UnorderedList Class="Definition"><ListItem><Para><Text>{ADD}</Text></Para></ListItem></UnorderedList>'
PREFIX = "Words in s. 7(2) inserted (1.2.2010) by"
CITE = f'<Citation id="act" URI="{v.ID}ukpga/2010/10">Act 2010</Citation>'
PIN = (f'<CitationSubRef CitationRef="act" Operative="true" URI="{v.ID}ukpga/2010/10/section/7/1">'
       's. 7(1)</CitationSubRef>')


def note(prefix=PREFIX, citation=CITE + ", " + PIN):
    return f'<Commentary Type="F" id="f"><Para><Text>{prefix} {citation}</Text></Para></Commentary>'


def numbered(section, contents, mark=None):
    loc = section if mark is None else section + "/" + mark
    tag = "P1" if mark is None else "P2"
    return (f'<{tag} id="section-{loc.replace("/", "-")}" IdURI="{v.ID}{KEY}/section/{loc}" '
            f'DocumentURI="{v.SITE}{KEY}/section/{loc}/{v.DAY}"><Pnumber>{mark or section}</Pnumber>'
            f'<{tag}para>{contents}</{tag}para></{tag}>')


def sub(mark="2", contents=f"<Text>{ADD}</Text>", section="7"):
    return numbered(section, contents, mark)


def tree(content=None, annotation=None, extra="", other=""):
    section = numbered("7", sub() if content is None else content)
    return ET.fromstring(f'<Legislation xmlns="{v.L[1:-1]}"><Primary><Body>{section}{other}</Body></Primary>'
                         f'{extra}<Commentaries>{annotation or note()}</Commentaries></Legislation>')


def row(*args, **kwargs):
    one, = v.scan(tree(*args, **kwargs), KEY)
    return one


class Literal(unittest.TestCase):
    def test_initial_words_only_never_the_amending_pinpoint(self):
        match = row()
        self.assertEqual((match["subsection"], match["result"], match["direction"]),
                         ("2", "inside", "ukpga/2010/10/section/7/1"))
        for prefix in ("", "See", "S. 7(2) inserted by", "“" + PREFIX + "”", "In a note " + PREFIX):
            case = row(annotation=note(prefix, CITE.replace("Act 2010", PREFIX) + PIN))
            self.assertEqual(case["excluded"], "wording")
            self.assertNotIn("challenge", case)

    def test_nested_repeated_and_compound_targets_are_excluded(self):
        for loc in ("7(2)(a)", "7(2), (3)", "7(2) and (3)", "7(2)-(5)", "7(2)(3)", "7(A)", "7(2a)"):
            case = row(annotation=note(PREFIX.replace("7(2)", loc)))
            self.assertEqual(case["excluded"], "wording", loc)
            self.assertNotIn("challenge", case)
        for n in (note().replace("</Text>", "</Text><Text>and s. 7(3)</Text>"),
                  note().replace("</Para>", "</Para><Para/>"), note().replace("<Para>", "and<Para>"),
                  note().replace("7(2)", "<Emphasis>7(2)</Emphasis>")):
            self.assertEqual(row(annotation=n)["excluded"], "wording")

    def test_single_linked_direction(self):
        for tail in (CITE, CITE + PIN + PIN, CITE + PIN + " and s. 8(3)", CITE + PIN + CITE,
                     CITE + PIN.replace('Operative="true"', ''), CITE + PIN.replace('="act"', '="second"'),
                     CITE + PIN.replace("2010/10/", "2010/101/"), CITE + PIN.replace("s. 7(1)", "<Text/>")):
            result = row(annotation=note(citation=tail))
            self.assertEqual(result["excluded"], "citation", tail)
            self.assertNotIn("result", result)
        permitted = CITE + ", " + PIN.replace('Operative="true"', '') + " and " + PIN
        self.assertEqual(row(annotation=note(citation=permitted))["result"], "inside")

    def test_challenge_is_separate_and_cannot_restore_original_eligibility(self):
        for annotation, reason in ((note(PREFIX.replace("(1.2.2010)", "(E.)")), "wording"),
                                   (note(citation=CITE + PIN + " and " + CITE), "citation")):
            case = row(annotation=annotation)
            self.assertEqual(case["excluded"], reason)
            self.assertEqual(case["challenge"]["result"], "inside")
            self.assertNotIn("direction", case["challenge"])
            self.assertEqual(v.summary([case])["compared"], 0)
        self.assertNotIn("challenge", row())
        self.assertNotIn("challenge", row(sub(contents="<Text>absent</Text>")))

    def test_operation_and_alphanumeric_marks(self):
        part = sub("A2", "<Text>" + OMIT * 2 + "</Text>")
        n = note("Word in s. 7(A2) omitted by virtue of")
        self.assertEqual(row(part, n)["sites"], [["7", "A2", "inside", 2]])
        self.assertEqual(row(part.replace("Ref Ref=", "Ref CommentaryRef="), n)["excluded"], "marker")
        self.assertEqual(row(part.replace("A2", "2"))["excluded"], "marker")
        change = note(PREFIX.replace("inserted", "substituted"))
        self.assertEqual(row(sub().replace("Addition", "Substitution"), change)["result"], "inside")
        self.assertEqual(row(sub(), change)["excluded"], "marker")
        self.assertEqual(list(v.scan(tree(annotation=note().replace('Type="F"', 'Type="C"')), KEY)), [])


class Location(unittest.TestCase):
    def test_each_note_once_even_across_several_fragments(self):
        case = row(sub(contents=f"<Text>{ADD}{ADD}</Text><P3><P3para><Text>{ADD}</Text></P3para></P3>"))
        self.assertEqual((case["result"], case["sites"]), ("inside", [["7", "2", "inside", 3]]))
        self.assertEqual(v.summary([case])["marks"], {"inside": 3})
        self.assertEqual(row(sub("1") + sub())["result"], "mixed")
        self.assertEqual(row(sub(contents=f"<Text>{ADD} terms—</Text>") + LIST)["result"], "mixed")

    def test_separate_sections_and_subsections(self):
        two = sub(contents="<Text>Unmarked.</Text>")
        self.assertEqual(row(sub("1") + two)["result"], "subsection_disagrees")
        self.assertEqual(row(two, other=numbered("8", sub(section="8")))["result"], "section_disagrees")
        self.assertEqual(row(sub("1"))["excluded"], "subsection")
        self.assertEqual(row(annotation=note(PREFIX.replace("7(2)", "12(2)")))["excluded"], "section")

    def test_embedded_or_alternative_mark_drops_entire_note(self):
        for tag in ("BlockAmendment", "InlineAmendment", "BlockExtract"):
            case = row(sub() + f"<{tag}><Text>{ADD}</Text></{tag}>")
            self.assertEqual(case["excluded"], "non_body", tag)
        for branch in ("Versions", "Schedules", "Secondary"):
            self.assertEqual(row(extra=f"<{branch}>{ADD}</{branch}>")["excluded"], "non_body")
        self.assertEqual(row(sub() + OMIT)["excluded"], "marker")
        self.assertEqual(row(sub().replace('="f"', '="f g"'))["excluded"], "marker")
        self.assertEqual(row(extra='<Text id="f"/>')["excluded"], "note_id")
        self.assertEqual(row(sub(contents="<Text>old</Text>"))["excluded"], "unlinked")

    def test_variant_on_either_site_or_its_ancestors(self):
        for anchor, attr in (("Body", 'AltVersionRefs="w"'), ("P1", 'Concurrent="true"'),
                             ("P2", 'RestrictExtent="S"'), ("Addition", 'Extent="E+W"')):
            root = tree()
            key, value = attr.split("=")
            root.find(".//" + v.L + anchor).set(key, value.strip('"'))
            self.assertEqual(next(v.scan(root, KEY))["excluded"], "variant")
        root = tree()
        root.find(".//" + v.L + "Body").set("RestrictExtent", "E+W")
        self.assertEqual(next(v.scan(root, KEY))["result"], "inside")

    def test_repeated_and_inconsistent_identifiers(self):
        for attr in ("id", "IdURI", "DocumentURI"):
            root = tree()
            elem = root.find(".//" + v.L + "P2")
            duplicate = ET.SubElement(root, v.L + "Version", {attr: elem.get(attr)})
            self.assertEqual(next(v.scan(root, KEY))["excluded"], "address")
            root.remove(duplicate)
            elem.set(attr, elem.get(attr) + "-other")
            self.assertEqual(next(v.scan(root, KEY))["excluded"], "address")
        self.assertEqual(row(sub() + sub())["excluded"], "subsection")
        self.assertEqual(row(other=numbered("7", sub()))["excluded"], "section")
        self.assertEqual(row(sub().replace(">2</Pnumber>", ">3</Pnumber>"))["excluded"], "subsection")

    def test_immediate_definition_outside_or_inside(self):
        self.assertEqual(row(sub(contents=LEAD) + LIST)["result"], "outside")
        self.assertEqual(row(sub(contents=LEAD + LIST))["result"], "inside")
        first = sub("1", LEAD) + LIST + sub("2", LEAD)
        case = row(first)
        self.assertEqual((case["result"], case["sites"]), ("subsection_disagrees", [["7", "1", "outside", 1]]))
        self.assertEqual(row(sub(contents=LEAD.replace("section", "sect<FootnoteRef/>ion")) + LIST)["result"],
                         "outside")

    def test_no_attachment_across_shared_tails_or_different_parents(self):
        for gap in ("and", "<Text/>", "<Title>Interpretation</Title>", "<CommentaryRef/>"):
            self.assertEqual(row(sub(contents=LEAD) + gap + LIST)["excluded"], "unresolved", gap)
        for lead in ("<Text>Prose.</Text>", "<Text>—</Text>", LEAD + "<P3/>",
                     "<Text>In this section—<FootnoteRef/>but</Text>", LEAD + "<Text>and—</Text>"):
            self.assertEqual(row(sub(contents=lead) + LIST)["excluded"], "unresolved", lead)
        foreign = LIST.replace("UnorderedList", "x:UnorderedList").replace("Class=", 'xmlns:x="urn:other" Class=')
        for tail in (LIST.replace("Definition", "definition"), LIST.replace("Unordered", "Ordered"), foreign,
                     "<Para>" + LIST + "</Para>"):
            self.assertEqual(row(sub(contents=LEAD) + tail)["excluded"], "unresolved")
        self.assertEqual(row(sub(contents=LEAD) + "<Text>" + ADD + "</Text>")["excluded"], "unresolved")


class Sources(unittest.TestCase):
    def test_wrong_locator_or_wrong_root_date(self):
        path = r.PATHS["vans"]
        raw = r.saved("vans.xml", path + "/data.xml")
        with self.assertRaisesRegex(ValueError, "Wrong XML"):
            r.document(raw, path.replace("/3/", "/4/"))
        root = r.document(raw, path)
        root.set("DocumentURI", root.get("DocumentURI").replace("enacted", "2025-01-01"))
        with self.assertRaisesRegex(ValueError, "Wrong XML"):
            r.document(ET.tostring(root), path)

    def test_wrong_request_status_or_corrupt_response(self):
        path = r.PATHS["vans"] + "/data.xml"
        record = json.loads((r.EVIDENCE / "manifest.json").read_bytes())["vans.xml"]
        for changed, reason in (({"http": 404}, "Receipt"), ({"effective": "https://other/"}, "Receipt"),
                                ({"sha256": "0" * 64}, "Digest")):
            with patch.object(r.json, "loads", return_value={"vans.xml": {**record, **changed}}):
                with self.assertRaisesRegex(ValueError, reason):
                    r.saved("vans.xml", path)

    def test_additional_words_and_changed_note_are_detected(self):
        docs = {k: r.document(r.saved(k + ".xml", p + "/data.xml"), p) for k, p in r.PATHS.items()}
        archive = ET.fromstring(gzip.decompress((v.DATA / "raw/ukpga-2003-1.xml.gz").read_bytes()))
        docs.update(archive=archive, repeat=archive)
        ref = r.at(archive, "section-116-2").find(".//" + v.L + "Addition").get("CommentaryRef")
        observed = r.vans(docs, ref)["latest"]
        self.assertEqual(observed["observed_3"].replace(" or van", ""), observed["directed_3"])
        for text, reason in (("or bicycle", "Unexpected difference"), ("or van", "Wrong attribution")):
            revised = deepcopy(docs["revised"])
            other = r.at(revised, "section-116-3").find(".//" + v.L + "Addition")
            other.text = text
            other.set("CommentaryRef", "unrelated")
            with self.assertRaisesRegex(ValueError, reason):
                r.vans({**docs, "revised": revised}, ref)


if __name__ == "__main__":
    unittest.main()
