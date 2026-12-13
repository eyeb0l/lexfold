"""Exercise the source, reading order and chronology checks without changing any files."""
from copy import deepcopy
import gzip
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import unittest
from unittest.mock import patch

spec = spec_from_file_location("verify_baselines", Path(__file__).with_name("verify.py"))
v = module_from_spec(spec)
spec.loader.exec_module(v)
x = v.x
RULE = "uksi/1998/3132/rule/6.26/"
TAX = "ukpga/1970/9/section/59A/"


class Sources(unittest.TestCase):
    def test_rebuild(self):
        report = v.build()
        v.verify(report)
        self.assertEqual(report, v.read(v.RESULTS))
        for case in report.values():
            for e in case["extracts"]:
                self.assertEqual(e["sha256"], x.fingerprint(e["rows"]))
                self.assertTrue(e["url"].startswith(x.HOST))
                self.assertTrue(e["xml_url"].endswith("/data.xml"))

    def test_wrong_hash_location_and_edition(self):
        key = RULE + x.BASE
        folder, record = x.receipt(key)
        raw = gzip.decompress((x.RESEARCH / folder / record["file"]).read_bytes())
        for bad in (dict(sha256="0"*64), dict(url=x.HOST + RULE + x.LATER + "/data.xml"), dict(http=502)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                x.checked_body(key, record | bad, raw)
        # Rehashing another edition does not make it the requested one.
        fake = raw.replace(x.BASE.encode(), x.LATER.encode())
        with self.assertRaisesRegex(ValueError, "Wrong edition"):
            x.checked_body(key, record | dict(sha256=x.digest(fake)), fake)

    def test_failed_request_is_not_an_edition(self):
        with self.assertRaisesRegex(ValueError, "Unavailable"):
            x.source("ukpga/2017/32/section/61/" + x.BASE)
        with self.assertRaisesRegex(ValueError, "Outside baseline"):
            x.extract(dict(source=RULE + x.LATER, anchors=["rule-6.26"]))

    def test_order_duplicate_and_overlap(self):
        root = x.source(TAX + x.BASE)
        for suffixes in (("9", "1"), ("1", "1"), ("1", "1-b"), ("missing",)):
            with self.subTest(suffixes=suffixes), self.assertRaises(ValueError):
                x.rows_for(root, ["section-59A-" + s for s in suffixes])

    def test_ancestor_and_descendant_dates(self):
        for anchor, attr, value in (("section-59A", "RestrictEndDate", x.BASE),
                                    ("section-59A-1-a", "RestrictStartDate", "2025-01-02"),
                                    ("section-59A-1-b", "Status", "Prospective"),
                                    ("section-59A-1-c", "Match", "false")):
            root = deepcopy(x.source(TAX + x.BASE))
            x.locate(root, anchor).set(attr, value)
            with self.subTest(anchor=anchor), self.assertRaisesRegex(ValueError, "applicability"):
                x.rows_for(root, ["section-59A-1"])

    def test_partial_preamble_needs_the_selected_limbs(self):
        root = x.source("uksi/2011/88/made")
        with self.assertRaisesRegex(ValueError, "Missing limbs"):
            x.rows_for(root, ["article-1", "article-4"], "made")


class Readings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = v.build()

    def test_table_fallback_and_labels(self):
        root = deepcopy(x.source(RULE + x.BASE))
        table = x.locate(root, "rule-6.26").find(".//" + x.H+"tbody")
        self.assertEqual(len(table), 6)
        del table[3][1][1]
        with self.assertRaisesRegex(ValueError, "Missing branch"):
            x.rows_for(root, ["rule-6.26"])
        report = deepcopy(self.report)
        rule = v.rows(report, "CJ-D1", 0)
        rule[6]["label"], rule[7]["label"] = rule[7]["label"], rule[6]["label"]
        with self.assertRaisesRegex(ValueError, "2011 wording and table"):
            v.service(report)

    def test_incomplete_definition(self):
        root = deepcopy(x.source("uksi/2004/3391/regulation/2/" + x.BASE))
        reg = x.locate(root, "regulation-2-1")
        item = x.one((n for n in reg.iter(x.L+"ListItem") if v.content(n).startswith("“working day”")), "term")
        item.append(x.ET.Element(x.L+"Para"))
        with self.assertRaisesRegex(ValueError, "further limbs"):
            x.rows_for(root, ["regulation-2-1"])

    def test_representations(self):
        rows = v.rows(self.report, "DR-INF-01", 0)
        self.assertEqual([r["number"] for r in rows],
                         ["11", "(1)", "(2)", "(3)", "(a)", "(b)", "(4)", "(5)", "(a)", "(b)", "(c)"])
        self.assertIn("in relation to the applicant’s request", rows[1]["text"])
        self.assertIn("40 working days after the date on which the applicant believes", rows[2]["text"])
        self.assertIn("as soon as possible and no later than 40 working days after the date of receipt", rows[6]["text"])
        self.assertIn("period within which", rows[10]["text"])

    def test_consumer_waiting_period(self):
        rows = v.rows(self.report, "DR-CON-01", 0)
        self.assertEqual([r["number"] for r in rows[9:]], ["(6)", "(7)", "(a)", "(b)", "(8)", "(a)", "(b)"])
        self.assertIn("7 days after", rows[11]["text"])
        self.assertIn("if later", rows[12]["text"])
        self.assertIn("begins with the day", rows[14]["text"])
        self.assertIn("ends with the day on which the consumer receives goods", rows[15]["text"])
        self.assertIn("made goods available", v.rows(self.report, "DR-CON-01", 2)[6]["text"])

    def test_context_and_unnumbered_conclusions(self):
        rows = v.rows(self.report, "HOU-D1", 1)
        self.assertEqual([r["number"] for r in rows[9:14]], ["", "(6)", "(a)", "(b)", "(7)"])
        self.assertEqual(rows[9]["text"], "as may be prescribed.")
        self.assertIn("arising under", rows[17]["text"])
        self.assertEqual([r["text"].split("”")[0] for r in rows[20:]], ["“prescribed", "“property", "“relevant person"])
        self.assertEqual(v.rows(self.report, "HOU-D1", 3)[1]["number"], "2(1)")
        self.assertEqual([r["number"] for r in v.rows(self.report, "HOU-D1", 0)], ["6", "(a)", "(b)", "7"])
        report = deepcopy(self.report)
        v.rows(report, "TX-D1", 3)[8]["text"] = ""
        with self.assertRaisesRegex(ValueError, "adjustment"):
            v.tax(report)

    def test_preserved_repeal_needs_its_actual_partner(self):
        root = deepcopy(x.source("ukpga/2004/34/section/213/" + x.LATER))
        old = list(x.locate(root, "section-213").iter(x.L+"Repeal"))
        old[0].set("SubstitutionRef", old[1].get("SubstitutionRef"))
        with self.assertRaisesRegex(ValueError, "paired substitution"):
            v.housing_change(root)

    def test_planning_terms_and_omissions(self):
        rows = v.rows(self.report, "PLN-D1", 0)
        self.assertEqual([i for i in range(4, 11) if "Royal Commission" in rows[i]["text"]], [6, 8, 9])
        self.assertIn("at least one month following the grant", rows[8]["text"])
        self.assertEqual([i for i, r in enumerate(rows) if r["text"] == "…"], [17, 21])
        self.assertIn("England only", v.rows(self.report, "PLN-D1", 1)[2]["text"])
        self.assertIn("Historic Buildings and Monuments Commission", v.rows(self.report, "PLN-D1", 2)[1]["text"])

    def test_original_conviction_and_date_instruction(self):
        rows = v.rows(self.report, "DR-SENT-01", 0)
        self.assertEqual([r["number"] for r in rows], ["2", "(1)", "(2)", "(a)", "(b)", "(3)"])
        self.assertIn("before 1 December 2020", rows[1]["text"])
        self.assertIn("as just convicted", rows[5]["text"])
        instruction = v.rows(self.report, "DR-SENT-01", 1)[-1]
        self.assertEqual(instruction["number"], "4(1)")
        self.assertIn("substitute “1 December 2020”", instruction["text"])


class Appointment(unittest.TestCase):
    def rejected(self, key, change, message):
        source = x.source
        copy = deepcopy(source(key))
        change(copy)
        with patch.object(x, "source", lambda k: copy if k == key else source(k)):
            with self.assertRaisesRegex(ValueError, message):
                v.appointment.check(x)

    def test_schedule_and_child_status_are_distinct(self):
        key = v.appointment.SCHEDULE + x.LATER
        self.rejected(key, lambda r: x.locate(r, "schedule-14").set("Status", "Prospective"), "repeal on the parent")
        self.rejected(key, lambda r: x.locate(r, "schedule-14-paragraph-23").set("Match", "true"), "child label")

    def test_target_effect_status(self):
        def apply(root):
            n = next(n for n in root.iter(v.appointment.M+"UnappliedEffect")
                     if n.get("AffectingProvisions") == "Sch. 14 para. 23(2)")
            next(n.iter(v.appointment.M+"InForce")).set("Applied", "true")
        self.rejected(TAX + x.LATER, apply, "target and flag")

    def test_deferral_and_later_appointment(self):
        def replace(anchor, before, after):
            def change(root):
                node = next(x.locate(root, anchor).iter(x.L+"Text"))
                self.assertIn(before, node.text)
                node.text = node.text.replace(before, after)
            return change
        self.rejected("ukpga/2026/11/section/258/enacted", replace("section-258-8", "(5)", "(7)"), "deferral")
        self.rejected("uksi/2026/356/made", replace("regulation-2", "61(2)", "61(1)"), "revocations")


if __name__ == "__main__":
    unittest.main()
