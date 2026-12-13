"""Offline regressions for unit identity, private replay and the challenge design."""
import csv
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import directions as d
import verify_follow as vf
import places
import other


class Protocol(unittest.TestCase):
    def test_order(self):
        keys = ["25.1.9.1", "24.11.2.1", "24.2.3.r1", "24.2.3.10", "24.2.3.2", "24.2.2.r3"]
        self.assertEqual(sorted(keys, key=d.order), keys[::-1])

    def test_limits(self):
        self.assertEqual([d.batch(f"{y}.{n}.2.1") for y, n in (
            (24, 11), (24, 12), (25, 39), (25, 40), (26, 24), (26, 25)
        )], ["24a", "24b", "25c", "25d", "26c", "26d"])

    def test_each_disjoint_remainder_starts_at_ten(self):
        rows = {f"24.1.{i}.1": {} for i in reversed(range(1, 26))}
        labels = ["open", "miss", "near", "found", "other"] + 10 * ["found", "other"]
        answers = {k: [label, [], ""] for k, label in zip(sorted(rows, key=d.order), labels)}
        rows["24.1.4.1"]["previous"] = "other"
        rows["24.1.5.1"]["previous"] = "found"
        rows["24.1.2.1"]["previous"] = "found"
        picks = d.select(rows, answers)
        self.assertEqual(list(picks), [f"24.1.{n}.1" for n in (1, 2, 3, 4, 5, 24, 25)])
        self.assertEqual(list(picks.values()), 3*["flag"] + 2*["disagreement"] + 2*["tenth"])
        self.assertCountEqual(sum(d.mix(picks).values(), []), picks)
        self.assertEqual(d.mix(picks), d.mix(dict(reversed(list(picks.items())))))

    def test_open_bounds(self):
        labels = dict(enumerate([[c] for c in ("near", "miss", "open", "found", "other", "near")]))
        data = {f"24.1.{i + 1}.1": item for i, item in labels.items()}
        result = vf.totals(data, data)
        self.assertEqual((result["internal_or_open"], result["strict"], result["accepting_near"]),
                         (5, [1, 2], [3, 4]))

    def test_opaque_labels_in_order(self):
        self.assertEqual(d.address("P 4(x)(x) + 6(x) <", ["A", "iii", "3"], False), "4(A)(iii) and 6(3)")
        self.assertEqual(d.address("> (p 9(x))", ["x"], True), "9(x)")
        for bad in ([], ["a", "b"], ["-"], [""]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                d.address("p 9(x) <", bad, False)

    def test_alternatives(self):
        why = "Another division in the same paragraph."
        for bad in ([True], [0], [2.0], ["3"], [4], [1, 1], "1", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                d.answer(["miss", bad, why], 3)
        for label in ("found", "open", "other", "supported"):
            with self.assertRaises(ValueError):
                d.answer([label, [1], why], 3)
        self.assertEqual(d.answer(["miss", [], why], 3)[0], "miss")
        with self.assertRaises(ValueError):
            d.answer(["miss", [1], " "], 3)

    def test_duplicate_json_key(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp, "24a.json")
            p.write_text('{"24.1.9.1":[],"24.1.9.1":[]}')
            with self.assertRaisesRegex(ValueError, "Repeated JSON"):
                d.load(p)


class ChangeOfText(unittest.TestCase):
    def test_every_other_and_only_those(self):
        data = other.report()
        self.assertEqual(data["counts"]["primary"], {"found":19, "near":2, "miss":2, "open":1})
        self.assertEqual(data["counts"]["supplementary"], {"split":1})
        self.assertEqual((len(data["rows"]), data["sources"]), (25, 30))

    def test_article_and_paragraph(self):
        self.assertEqual(other.divisions("Article 9(1), (2) and (3)"), [1,2,3])
        self.assertEqual(other.divisions("[206]–[212]"), [206,212])
        self.assertEqual(other.divisions("§ 84"), [84])

    def test_fabricated_destination_or_source(self):
        cross = other.report()["rows"]["25.17.20.1"]
        for change in (dict(to="[76]"), dict(status="split"), dict(sources=[]), dict(owner=" ")):
            with self.assertRaises(ValueError):
                other.inspect(cross | change, {"targets":[72]})

    def test_missing_or_shifted_sheet(self):
        rows = d.load(d.HERE / "results.json")["rows"]
        groups = d.load(other.FOLDER / "groups.json")
        answers = {g:d.load(other.FOLDER / (g + ".json")) for g in groups}
        for swap in (False, True):
            edited = deepcopy(answers)
            ids = deepcopy(groups)
            k = ids["three"].pop(0)
            v = edited["three"].pop(k)
            if swap:
                edited["two"][k] = v
                ids["two"].append(k)
            with self.assertRaises(ValueError):
                other.join(rows, ids, edited)


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases, cls.rows = d.inventory()

    def test_coverage(self):
        self.assertEqual(sum(not d.order(k)[3] for k in self.rows), 1364)
        self.assertEqual(sum(d.order(k)[3] for k in self.rows), 14)
        self.assertEqual(sum("previous" in r for r in self.rows.values()), 116)
        self.assertEqual(sum(r["address"].count("(") for r in self.rows.values()), 46)
        self.assertEqual(sum("(" in r["address"] for r in self.rows.values()), 45)
        self.assertEqual(sum(1 for k in self.rows if ".r" in k and k.replace(".r", ".") in self.rows), 4)

    def test_ranges_and_subpoints_survive(self):
        self.assertEqual(self.rows["24.24.18.1"]["address"], "53 to 58")
        self.assertEqual(self.rows["25.44.56.1"]["address"], "24(i) and 27(i)")
        self.assertEqual(self.rows["24.32.89.1"]["address"], "9(v)")
        self.assertEqual(self.rows["24.32.92.1"]["address"], "9(iii)")

    def test_edition_variants(self):
        self.assertEqual([k for k, d in self.rows.items() if "pdf" in d],
                         ["26.13.25.r1", "26.13.90.1", "26.13.108.1", "26.13.120.1"])
        for r in self.rows.values():
            if "pdf" in r:
                self.assertEqual((r["targets"], r["pdf"]), ([116], [117]))

    def test_no_deduplication(self):
        pairs = vf.repeats(self.rows)
        self.assertEqual(len(pairs), 12)
        self.assertIn(["25.21.264.1", "25.21.264.2"], pairs)
        self.assertEqual(self.rows["25.21.264.1"], self.rows["25.21.264.2"])

    def test_returned_sheet_wrong_citation_year_or_ordinal(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp, "24a.json")
            for wrong in ("24.1.50.1", "24.2.51.1", "24.1.51.r1", "25.1.51.1", "24.1.51.2", None):
                p.write_text(json.dumps({wrong: []} if wrong else {}))
                with self.assertRaisesRegex(ValueError, "Different case"):
                    d.return_sheets(p.parent, self.cases, {"24a": ["24.1.51.1"]}, "")

    def test_valid_but_changed_alternative(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp, "24a.json")
            p.write_text(json.dumps({"24.1.51.1": ["near", [53], "Some elements are missing."]}))
            with self.assertRaisesRegex(ValueError, "Changed"):
                d.return_sheets(p.parent, self.cases, {"24a": ["24.1.51.1"]}, vf.FIRST)

    def test_changed_source_and_destination_in_private_replay(self):
        fragment = {"24.1.51.1": self.rows["24.1.51.1"]}
        data = {"case": "24.1", "source": 51, "numbers": [40], "phrase": "para 40 above"}
        with TemporaryDirectory() as tmp:
            p = Path(tmp, "24a.json")
            p.write_text(json.dumps({"24.1.51.1": data}))
            d.worksheets(p.parent, fragment, {})
            for delta in ({"source": 52}, {"numbers": [41]}, {"case": "25.1"},
                          {"phrase": "para 41 above"}, {"phrase": "para 40 below"}):
                p.write_text(json.dumps({"24.1.51.1": data | delta}))
                with self.assertRaises(ValueError):
                    d.worksheets(p.parent, fragment, {})

    def test_mechanical_check_keeps_lists_as_one_phrase(self):
        rows = d.load(d.HERE / "results.json")["rows"]
        sample = {k: v for k, v in rows.items() if not d.order(k)[3]}
        screen = vf.comparison.screen(self.cases, sample)
        self.assertEqual(screen["numbers"], 1766)
        self.assertEqual(screen["flagged"], {"other": 6, "near": 1, "found": 1})
        self.assertEqual(screen["passed"]["miss"], 21)
        self.assertEqual(screen["alarms"]["26.13.79.1"], ["same", "as_stated"])
        self.assertEqual(screen["alarms"]["26.27.192.2"], ["opposite", "opposite"])

    def test_identical_addresses_across_uses(self):
        rows = d.load(d.HERE / "results.json", places.READINGS)["rows"]
        first = vf.comparison.by_destination(rows)
        self.assertEqual((first["distinct"], first["repeated"], len(first["mixed"])), (1151, 151, 12))
        self.assertEqual(first["least_disagreements"], 12)
        urs = ["25.21.264.1", "25.21.264.2"]
        self.assertEqual(first["direct_conflicts"], [urs, ["25.49.80.1", "25.49.82.1"]])
        second = vf.comparison.by_destination(rows, True)
        self.assertEqual((second["least_disagreements"], len(second["direct_conflicts"])), (10, 4))
        for later in (False, True):
            at_source = vf.comparison.by_destination(rows, later, True)
            self.assertEqual((at_source["distinct"], at_source["mixed"]), (1327, [urs]))

    def test_distinct_subdivisions_direction_and_ties(self):
        rows = {f"24.1.{i}.1": dict(reading=[answer], address=addr, direction=sense)
                for i, (answer, addr, sense) in enumerate([
                    ("found", "3(i)", "above"), ("found", "3(ii)", "above"),
                    ("near", "3(i)", "below"), ("miss", "3(i)", "above"),
                    ("near", "3(i)", "above"), ("miss", "3(i)", "above"),
                    ("found", "3(i)", "above"), ("other", "3(i)", "above"),
                ], 1)}
        summary = vf.comparison.by_destination(rows)
        self.assertEqual((summary["phrases"], summary["distinct"], summary["least_disagreements"]), (7, 3, 3))

    def test_selection_includes_extra_challenge_and_subdivisions(self):
        rows = d.load(d.HERE / "results.json")["rows"]
        pins = d.load(d.HERE / "places.json", places.PLACES)
        later = places.scope(self.cases, rows, pins)
        self.assertEqual((len(pins), sum(map(len, pins.values())), len(later)), (24, 25, 8))
        self.assertIn("26.19.51.1", pins)
        self.assertIn("25.49.82.1", later)
        for change in ("removed", "wrong", "late"):
            copy = deepcopy(pins)
            if change == "removed":
                del copy["26.13.25.r1"]
            if change == "wrong":
                copy["26.13.90.1"].pop()
            if change == "late":
                copy["25.17.18.1"][0]["page"] = 15
            with self.assertRaises(ValueError):
                places.scope(self.cases, rows, copy)

    def test_words_have_to_appear_in_both_extractions(self):
        p = dict(start=1, length=4, sha256=sha256(b"test").hexdigest())
        places.check(p, "2 Test.", "A te–st", "A TEST")
        for args in (("Test", "test", "test"), ("2 Test test", "test", "test"),
                     ("2 Test", "test", ""), ("2 Test", "text", "test")):
            with self.assertRaises(ValueError):
                places.check(p, *args)

    def test_contest_is_separate_from_both_readings(self):
        rows = d.load(d.HERE / "results.json")["rows"]
        notes = d.load(d.HERE / "contest.json")
        original = deepcopy(rows)
        self.assertEqual(vf.comparison.conflicts(self.cases, rows, notes),
                         {"near": 5, "found": 4, "miss": 2})
        self.assertEqual(rows, original)
        notes.pop("24.26.6.1")
        with self.assertRaisesRegex(ValueError, "assessment"):
            vf.comparison.conflicts(self.cases, rows, notes)

    def test_editorial_pin_outside_case_or_already_supplied(self):
        rows = d.load(d.HERE / "results.json")["rows"]
        notes = d.load(d.HERE / "contest.json")
        for n in (72, 70, True, 10000):
            notes["24.6.72.1"]["pins"] = [n]
            with self.assertRaisesRegex(ValueError, "paragraph"):
                vf.comparison.conflicts(self.cases, rows, notes)

    def test_rebuilt_outputs(self):
        cases, data = vf.report()
        outputs = vf.outputs(cases, data)
        self.assertEqual(outputs, {k: (d.HERE / k).read_bytes() for k in outputs})
        rows = list(csv.DictReader(StringIO(outputs["register.tsv"].decode()), delimiter="\t"))
        self.assertEqual([r["key"] for r in rows], list(self.rows))
        self.assertEqual(sum(bool(r["challenge"]) for r in rows),
                         sum(len(jobs) for jobs in d.mix({k: 1 for k, row in data["rows"].items()
                                                         if "selection" in row}).values()))
        for key in ("targets", "pages", "address"):
            changed = deepcopy(data)
            changed["rows"]["25.21.264.1"][key] = "280" if key == "address" else [280]
            self.assertNotEqual(outputs["results.json"], vf.outputs(cases, changed)["results.json"])


if __name__ == "__main__":
    unittest.main()
