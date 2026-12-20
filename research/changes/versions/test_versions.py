"""Try to make a later page pass for an operative rule or move a legal boundary."""
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
import unittest

import check as law
import deposits
from examples import ACTUAL, CORE, SWITCH, event_limit, scope, trigger


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = law.load(law.CAPTURES / "manifest.json")
        cls.roots = {key: law.resource(law.CAPTURES, key, receipt)
                     for key, receipt in cls.manifest.items()}
        controls = law.load(law.BASE / "controls/manifest.json")
        cls.roots.update({key: law.resource(law.BASE / "controls", key, controls[key])
                          for key in law.CONTROLS})

    def replace(self, key, anchor, old, new):
        roots = self.roots.copy()
        roots[key] = deepcopy(self.roots[key])
        node = law.find(roots[key], anchor)
        items = [(e, k) for e in node.iter() for k in ("text", "tail") if old in (getattr(e, k) or "")]
        self.assertEqual(len(items), 1, (key, anchor, old))
        elt, field = items[0]
        setattr(elt, field, getattr(elt, field).replace(old, new, 1))
        return roots

    def test_only_the_four_exclusions_and_their_observations(self):
        result = law.evaluate()
        self.assertEqual(result, law.load(law.HERE / "results.json"))
        records = list(result["records"].values())
        self.assertEqual([r["status"] for r in records], ["unresolved"] * 4)
        self.assertEqual(len({r["follow_up"]["link"] for r in records}), 4)
        self.assertEqual(sum(i["same_bytes"] for r in records for i in r["receipts"]), 7)
        self.assertTrue(all(i["same_canonical_xml"] for r in records for i in r["receipts"]))

    def test_date_swap_and_wrong_bytes(self):
        key = law.PA + "2/" + law.JAN
        record = self.manifest[key]
        for bad in (self.manifest[law.PA + "2/" + law.DEC], dict(record, sha256="b" * 64),
                    dict(record, bytes=record["bytes"] + 1)):
            with self.assertRaises(ValueError):
                law.resource(law.CAPTURES, key, bad)

    def test_false_match_flag_and_boundary_matter(self):
        locator = law.PA + "2"
        for attr, wrong in (("Match", "true"), ("RestrictStartDate", law.JAN),
                            ("RestrictStartDate", "2025-02-25")):
            key = locator + "/" + law.JAN
            roots = self.roots.copy()
            roots[key] = deepcopy(roots[key])
            group, = roots[key].iter(law.LEG + "P1group")
            group.set(attr, wrong)
            with self.assertRaises(ValueError):
                law.comparison(roots, self.manifest)

    def test_dots_are_not_text(self):
        locator = law.PCR + "84"
        root = deepcopy(self.roots[locator + "/" + law.DEC])
        group, = root.iter(law.LEG + "P1group")
        self.assertEqual(law.observation(root, locator, law.DEC)["state"], "revocation marker")
        group.find(".//" + law.LEG + "Text").text = "report"
        with self.assertRaisesRegex(ValueError, "revocation marker"):
            law.observation(root, locator, law.DEC)

    def test_new_qualification_and_non_textual_modification(self):
        for key, anchor, old, new in (
                (law.PA + "2/" + law.START, "section-2-5-a", "115A", "115B"),
                ("uksi/2026/833/made", "regulation-7-1", "while BCo is wholly owned", "while BCo is owned"),
                ("uksi/2026/3/made", "regulation-2-16-b", "making regulations", "all purposes")):
            altered = self.replace(key, anchor, old, new)
            with self.assertRaises(ValueError):
                law.check_procurement(altered)

    def test_report_exceptions_do_not_extend_to_reopened_competition(self):
        altered = self.replace(law.PCR+"84/"+law.LAST, "regulation-84-2", "(8)(a)", "(8)(c)")
        with self.assertRaises(ValueError):
            law.check_saving(altered)

    def test_each_start_and_stop_band_is_checked(self):
        for kind in ("4", "5"):
            for stage in ("b", "c"):
                for band, word in (("i", "7.59am"), ("ii", "4.30pm"), ("iii", "4.31pm")):
                    altered = self.replace(law.TRAFFIC, f"regulation-9-{kind}-{stage}-{band}", word, "5pm")
                    with self.assertRaises(ValueError):
                        law.check_traffic(altered)


class Deposits(unittest.TestCase):
    def test_consecutive_texts_and_two_later_versions(self):
        roots = deposits.evidence()
        result = deposits.evaluate(roots)
        self.assertEqual(result, law.load(deposits.HERE/"deposits/results.json"))
        self.assertEqual(result["periods"]["initial"]["last"], "2025-01-28")
        self.assertEqual(result["periods"]["information"]["last"], "2025-02-04")
        before, after = (deposits.ARTICLE+"/"+x for x in (deposits.BEFORE, deposits.AFTER))
        for target, source in ((before, after), (after, before), (deposits.ARTICLE+"/"+law.JAN, before)):
            with self.assertRaises(ValueError):
                deposits.evaluate({**roots, target: roots[source]})

    def test_scheme_and_information_duties_are_distinct(self):
        roots = deposits.evidence()
        a = law.find(roots[deposits.AMEND], "section-5-a")
        b = law.find(roots[deposits.AMEND], "section-5-b")
        a.set("id", "section-5-b")
        b.set("id", "section-5-a")
        with self.assertRaisesRegex(ValueError, "paragraph"):
            deposits.evaluate(roots)

    def test_day_one_and_month_end(self):
        self.assertEqual(deposits.day(date(2024, 2, 2), 28), "2024-02-29")
        self.assertEqual(deposits.day(date(2024, 2, 2), 35), "2024-03-07")
        self.assertEqual(deposits.day(date(2025, 1, 31), 28), "2025-02-27")
        for received, days in ((date(2023, 3, 20), 28), (date(2023, 4, 1), 28), (date(2025, 1, 1), 14)):
            with self.assertRaises(ValueError):
                deposits.day(received, days)


class Files(unittest.TestCase):
    def test_submission_and_publication_same_dates_different_results(self):
        before = date(2025, 2, 23)
        self.assertEqual(SWITCH, date(2025, 2, 24))
        for sent, published, expected in ((before, before, [True, True]), (before, SWITCH, [True, False]),
                                          (SWITCH, SWITCH, [False, False])):
            self.assertEqual([trigger(x, sent, published)["trigger_met"] for x in
                              ("required contract notice", "voluntary transparency notice")], expected)
        for route, sent, out in (("award notice", before, SWITCH), ("required contract notice", SWITCH, before),
                                 ("voluntary transparency notice", None, SWITCH)):
            with self.assertRaises(ValueError):
                trigger(route, sent, out)

    def test_first_day_and_later_amendments(self):
        first = date(2027, 2, 11)
        before, after = first - timedelta(days=1), first + timedelta(days=1)
        self.assertEqual(CORE, first)
        self.assertEqual(scope(before), "outside on its own date")
        self.assertEqual(scope(first), "on the named day, not after it")
        self.assertEqual(scope(first, amends=before), scope(first))
        self.assertEqual(scope(after), "later measure")
        self.assertEqual(scope(after, amends=before), "later measure and amended provisions only of earlier measure")
        self.assertEqual(scope(after, amends=first), "later measure, earlier measure not made before the named day")
        self.assertEqual(scope(after + timedelta(days=1), amends=after), "both later measures")
        with self.assertRaises(ValueError):
            scope(first, amends=after)

    def test_every_whole_minute_on_an_ordinary_day(self):
        midnight = datetime(2028, 10, 2)
        self.assertEqual(ACTUAL, midnight.date())
        by = datetime(2028, 10, 2, 10)
        # A 2-hour shift from 08:00 through 16:30 inclusive, then a jump to tomorrow.
        expected = [by] * 480 + [by + timedelta(minutes=m) for m in range(511)] + [by+timedelta(days=1)] * 449
        self.assertEqual([event_limit(midnight+timedelta(minutes=m)) for m in range(1440)], expected)
        self.assertEqual(event_limit(datetime(2028, 10, 6, 16, 31)), datetime(2028, 10, 7, 10))
        self.assertEqual(event_limit(datetime(2028, 12, 31, 23, 59)), datetime(2029, 1, 1, 10))

    def test_reject_false_precision_and_earlier_phase(self):
        for value in (ACTUAL, datetime(2028, 10, 1, 23, 59), datetime(2028, 10, 2, 16, 30, 1),
                      datetime(2028, 10, 2, 16, 30, 0, 1), datetime(2028, 10, 2, 12, tzinfo=timezone.utc)):
            with self.assertRaises(ValueError):
                event_limit(value)


if __name__ == "__main__":
    unittest.main()
