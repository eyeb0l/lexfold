"""Boundary cases and mutations of the P1 reconstruction. No network or file writes."""

from copy import deepcopy
from hashlib import sha256
import json
import unittest
from xml.etree import ElementTree as ET

import verify as v

KEY = "ukpga/2000/1"
SITE = "http://www.legislation.gov.uk/"
DAY = "2025-01-01"


def document(body):
    return ET.fromstring(
        f'<Legislation xmlns="{v.LEG[1:-1]}" xmlns:x="http://www.w3.org/1999/xhtml" '
        f'IdURI="{SITE}id/{KEY}" DocumentURI="{SITE}{KEY}/{DAY}">{body}</Legislation>'
    )


def p1(mark="1", text="Alpha", attrs="", suffix="1", location=""):
    base = f"{KEY}/section/{suffix}"
    return (f'<P1 id="section-{suffix}" IdURI="{SITE}id/{base}" '
            f'DocumentURI="{SITE}{base}{location}/{DAY}" {attrs}>'
            f'<Pnumber>{mark}</Pnumber><P1para><Text>{text}</Text></P1para></P1>')


def scan(body):
    return list(v.inspect(document(body), KEY))


class Timing(unittest.TestCase):
    def test_boundary_relations_are_independent_of_shape(self):
        for start, end, expected in [
            (DAY, None, ("start_only", False, False)),
            (None, DAY, ("end_only", True, False)),
            ("2024-12-31", "2025-01-02", ("increasing", False, False)),
            (DAY, DAY, ("equal", True, False)),
            ("2025-01-02", "2025-01-02", ("equal", False, True)),
            ("2025-01-02", "2024-12-31", ("inverted", True, True)),
        ]:
            with self.subTest(start=start, end=end):
                attrs = {k: x for k, x in ((v.START, start), (v.END, end)) if x}
                result = v.timing([{"up": 0, "element": "P1", **attrs}])
                self.assertEqual((result["shape"], result["ended"], result["future"]), expected)

    def test_missing_empty_and_invalid_are_distinct(self):
        self.assertIsNone(scan(p1())[0]["date_up"])
        row = scan('<Part RestrictEndDate="2020-01-01">' + p1(attrs='RestrictStartDate=""') + "</Part>")[0]
        self.assertTrue(row["empty_date_attribute"])
        self.assertEqual((row["date_up"], row["start"], row["end"], row["ended"]), (0, "", None, False))
        for value in ("2025-02-29", "20250101", "2025-1-1", " "):
            with self.subTest(value=value), self.assertRaises(ValueError):
                scan(f'<Part RestrictEndDate="{value}">' + p1(attrs='RestrictStartDate="2000-01-01"') + "</Part>")

    def test_ancestry_comparisons_do_not_overwrite_the_pair(self):
        row = scan('<Part RestrictEndDate="2015-05-26" Status="Repealed" RestrictExtent="E+W">'
                   '<P1group RestrictStartDate="2017-01-01" Match="false">'
                   + p1(attrs='Status="Prospective" RestrictExtent="W"') + "</P1group></Part>")[0]
        self.assertEqual((row["date_up"], row["status_up"], row["extent"], row["match"]), (1, 0, "W", "false"))
        self.assertTrue(row["conflicting_status"] and row["outer_end_by_day"])
        self.assertEqual((row["status"], row["shape"], row["end"]), ("Prospective", "start_only", None))
        self.assertEqual((row["split_shape"], row["intersection_shape"]), ("inverted", "inverted"))
        self.assertFalse(row["ended"])

    def test_end_only_does_not_borrow_a_start_and_vice_versa(self):
        a, b = scan('<Part RestrictStartDate="2026-01-01">' + p1(attrs='RestrictEndDate="2020-01-01"')
                    + p1(suffix="2", attrs='RestrictStartDate="2010-01-01"') + "</Part>")
        self.assertEqual((a["start"], a["end"], b["start"], b["end"]), (None, "2020-01-01", "2010-01-01", None))
        self.assertTrue(a["outer_future_start"] and b["outer_future_start"])
        self.assertFalse(a["future"] or b["future"])


class TextAndScope(unittest.TestCase):
    def test_tails_nested_text_and_quotes(self):
        raw = p1(text='The <Addition>board</Addition><InlineAmendment>may</InlineAmendment>'
                      ' must <Text>act</Text><CommentaryRef Ref="c">label</CommentaryRef>'
                      '<BlockExtract><Text>quote</Text></BlockExtract> now.')
        node = document(raw)[0]
        self.assertEqual(v.body(node), "The board must act now.")
        self.assertEqual(v.text_record(node)["runs"], 5)
        self.assertEqual(v.text_record(node)["body_sha256"], sha256(b"The board must act now.").hexdigest())

    def test_printed_mark_and_quoted_words_do_not_supply_body_letters(self):
        for text, expected in [("", "blank"), (". . …", "dots"), ("123", "other"),
                               ("<InlineAmendment>must</InlineAmendment>", "blank"),
                               ("<BlockAmendment><Text>letters</Text></BlockAmendment>", "blank")]:
            with self.subTest(text=text):
                row = scan(p1(mark="<Addition>32B</Addition>", text=text))[0]
                self.assertEqual((row["Pnumber"], row["unfiltered"], row["body"]), ("32B", "letters", expected))
                self.assertFalse(row["modal"])

    def test_repeal_is_a_distinct_sensitivity(self):
        a, b = scan(p1(text="<Repeal>must act</Repeal>")
                    + p1(text="<Repeal>before</Repeal> after", suffix="2"))
        self.assertEqual((a["body"], a["without_repeal"], b["without_repeal"]), ("letters", "blank", "letters"))
        self.assertIsNone(a["status"])
        self.assertFalse(a["ended"])

    def test_equal_totals_can_select_disjoint_addresses(self):
        rows = scan('<P1group RestrictEndDate="1999-01-01">' + p1()
                    + '</P1group>' + p1(suffix="2", text="<Repeal>must act</Repeal>"))
        counts = v.screens(rows)
        self.assertEqual(counts["nearest_end"]["hits"], counts["Repeal_element"]["hits"])
        self.assertEqual(counts["Repeal_element"]["ended"], 0)
        self.assertEqual(counts["P1_end"]["hits"], 0)
        self.assertEqual(counts["nearest_end"]["body"], {"letters": 1})

    def test_scope_and_identity_are_physical(self):
        rows = scan('<Primary><P1group RestrictEndDate="1999-01-01">'
                    + p1(text='<x:td>' + p1("6", "table") + '</x:td><BlockAmendment>'
                         + p1("7", "quote") + '</BlockAmendment>', location="/england+wales")
                    + '</P1group></Primary><Versions><Version id="v1">'
                    + p1("1", "other", 'RestrictExtent="S"', location="/scotland") + "</Version></Versions>")
        self.assertEqual([r["scope"] for r in rows], ["sample", "foreign_wrapper", "BlockAmendment", "Versions"])
        self.assertEqual([r["p1"] for r in rows], [1, 2, 3, 4])
        self.assertEqual([r["Pnumber"] for r in rows], ["1", "6", "7", "1"])
        self.assertEqual(v.repetitions(rows, "IdURI")["groups_by_size"], {"4": 1})
        self.assertEqual(v.repetitions(rows, "DocumentURI")["groups_by_size"], {"2": 1})
        self.assertEqual((rows[0]["body"], rows[0]["ended"], rows[-1]["ended"]), ("blank", True, False))

    def test_wrong_date_and_duplicate_number_fail(self):
        for body in [p1().replace(DAY, "2026-01-01"), p1().replace("</Pnumber>", "</Pnumber><Pnumber/>")]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                scan(body)
        root = document(p1())
        root.set("DocumentURI", root.get("DocumentURI").replace(DAY, "2025-01-02"))
        with self.assertRaises(ValueError):
            list(v.inspect(root, KEY))


class Drift(unittest.TestCase):
    def setUp(self):
        self.rows = scan('<Part RestrictExtent="S" Status="Prospective" RestrictStartDate="2024-04-02">'
                         + p1() + p1(suffix="2") + "</Part>")
        self.record = {
            "id": KEY, "source": f"https://www.legislation.gov.uk/{KEY}/{DAY}/data.xml", "sha256": "digest",
            "provisions": [{"uri": f"{KEY}/section/{n}", "extent": "S", "versionStart": "2024-04-02",
                            "versionEnd": None, "editorialStatus": "Prospective", "invertedSourceInterval": False}
                           for n in (1, 2)],
        }

    def test_compared_fields_and_order_are_enforced(self):
        v.compare(self.rows, self.record, "digest")
        for field, replacement in [("uri", KEY), ("extent", "W"), ("versionStart", "2024-04-01"),
                                   ("versionEnd", ""), ("editorialStatus", ""), ("invertedSourceInterval", 0)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                changed = deepcopy(self.record)
                changed["provisions"][0][field] = replacement
                v.compare(self.rows, changed, "digest")
        for rows in (self.rows[::-1], self.rows[:1], self.rows + self.rows):
            with self.assertRaises(ValueError):
                v.compare(rows, self.record, "digest")

    def test_changed_source_or_digest_fails(self):
        for field in ("source", "sha256"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                v.compare(self.rows, {**self.record, field: "other"}, "digest")

    def test_published_controls_preserve_distinct_versions(self):
        cases = json.loads((v.HERE / "results.json").read_bytes())["cases"]
        for section, expected in [("section-36", "dots"), ("section-78X", "letters")]:
            main, other = [r for r in cases if r["instrument"] == "ukpga/1990/43" and r["id"] == section]
            self.assertEqual((main["extent"], main["shape"], main["body"]), ("E+W", "inverted", expected))
            self.assertEqual((other["extent"], other["shape"], other["body"]), ("S", "start_only", "letters"))
            self.assertEqual(main["IdURI"], other["IdURI"])
            self.assertNotEqual(main["DocumentURI"], other["DocumentURI"])
            ref, = [a["AltVersionRefs"] for a in main["path"] if "AltVersionRefs" in a]
            target, = [a["id"] for a in other["path"] if a["element"] == "Version"]
            self.assertEqual(ref, target)


if __name__ == "__main__":
    unittest.main()
