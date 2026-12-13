"""Checks on case selection, separate verdicts, page coordinates and the shipped register."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import originals
import verify


class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases, cls.previous, cls.observations = verify.frame()
        cls.files = verify.sources()
        cls.data = verify.project(cls.cases, cls.previous, cls.observations, cls.files)
        cls.notes = {r["id"]: r for r in cls.data["records"]}
        cls.pairs = {c["web"]["citation"]: (c, old, obs)
                     for c, old, obs in zip(cls.cases, cls.previous, cls.observations, strict=True)}

    def test_exact_published_register(self):
        self.assertEqual(verify.render(self.data), (verify.HERE / "results.json").read_bytes())
        self.assertEqual(len(self.notes), 132)
        self.assertEqual(len({r["citation"] for r in self.notes.values()}), 130)

    def test_all_six_readings_counted_once(self):
        for year, total, matches in (("2024", 43, 41), ("2025", 49, 47), ("2026", 38, 37),
                                     ("comparison", 81, 78), ("all", 130, 125)):
            with self.subTest(year=year):
                data = self.data["summary"][year]
                cells = data["initial"]
                self.assertEqual(sum(sum(row.values()) for row in cells.values()), total)
                self.assertEqual(data["judgments"], total)
                self.assertEqual(data["matched"], matches)
                self.assertEqual(sum(cells[g][g] for g in cells), matches)
                self.assertEqual(data["assessments"], total + 2 * int(year in ("2025", "all")))
        matrix = self.data["summary"]["all"]["initial"]
        self.assertEqual([[matrix[x][y] for y in verify.ANSWERS] for x in verify.ANSWERS],
                         [[57, 0, 2], [0, 5, 1], [2, 0, 63]])

    def test_objections_keep_the_two_examples_separate(self):
        summary = self.data["summary"]["all"]["objections"]
        self.assertEqual(summary["examples"], {"holds": 109, "open": 5})
        self.assertEqual([summary[k] for k in ("both", "one", "neither")], [54, 1, 2])
        self.assertEqual(summary["by_point"]["same"]["both"], 49)
        self.assertEqual(summary["by_point"]["distinct"]["one"], 1)
        self.assertEqual(summary["by_point"]["part"]["both"], 1)
        self.assertEqual(summary["matrix"]["open"]["holds"], 1)
        self.assertEqual(summary["matrix"]["holds"]["open"], 0)
        third = self.notes["objections-2025-48"]
        self.assertEqual((third["web"], third["paper"]), ("open", "holds"))
        self.assertEqual(self.notes["referee-2025-48"]["answer"], "yes")

    def test_challenges_do_not_change_original_labels(self):
        note = self.notes["challenge-2025-5"]
        self.assertEqual(note["initial"], {"web": "none", "paper": "none"})
        self.assertEqual(note["answer"], "yes")
        self.assertEqual(next(p["by"] for p in note["pins"] if p["number"] == 29), "neither")
        self.assertEqual(self.data["summary"]["all"]["challenge"], {"yes": 1, "open": 7, "none": 55})
        self.assertEqual(self.data["summary"]["2025"]["challenge"], {"yes": 1, "open": 5, "none": 20})

    def test_referee_has_three_distinct_routes_to_review(self):
        data = self.data["summary"]["all"]["referee"]
        self.assertEqual(data["all"], {"yes": 7, "open": 4, "none": 1})
        self.assertEqual(data["both open"], {"yes": 1, "open": 3, "none": 1})
        self.assertEqual(data["different"], {"yes": 4, "open": 1, "none": 0})
        self.assertEqual(data["disjoint yes"], {"yes": 2, "open": 0, "none": 0})
        for note in self.notes.values():
            if note["group"] == "referee":
                self.assertNotIn("focus", note)
                self.assertEqual(note["initial"], {k: note[k]["answer"] for k in verify.ARMS})

    def test_body_and_continuation_are_both_recoverable(self):
        intended = [(r["id"], p) for r in self.notes.values() for p in r["pins"]
                    if "intended_page" in p]
        (name, pin), = intended
        self.assertEqual(name, "referee-2026-14")
        self.assertEqual([pin[k] for k in ("number", "page", "intended_page")], [61, 18, 19])
        self.assertEqual(pin["printed"] + 1, pin["intended_printed"])

    def test_locations_count_distinct_pairs_and_mentions(self):
        stats = self.data["summary"]["all"]["locations"]
        self.assertEqual([stats[k] for k in ("mentions", "distinct", "new", "judgments_with_new",
                                             "focuses", "new_focus")], [1028, 1004, 191, 78, 120, 9])
        self.assertEqual(stats["new_differences"], {"same": 189, "list": 1, "wording": 1})
        observed = {}
        for row in self.notes.values():
            c, ref, obs = self.pairs[row["citation"]]
            self.assertEqual((row["html"], row["pdf"]), (ref["html"], ref["pdf"]))
            self.assertEqual(row["fragment"], ref["pins"][0]["fragment"])
            self.assertEqual(row["pin"], [p["number"] for p in row["pins"]])
            for pin in row["pins"]:
                n = pin["number"]
                self.assertEqual((pin["block"], pin["page"]), tuple(obs["passages"][n - 1][:2]))
                by = [a for a in verify.ARMS if n in c[a]["pin"]]
                self.assertEqual(pin["by"], "both" if len(by) == 2 else by[0] if by else "neither")
                self.assertEqual(observed.setdefault((row["citation"], n), pin), pin)
        self.assertEqual(sum(1 for p in observed.values() if p["difference"] != "same"), 10)

    def test_one_new_location_is_shared_between_two_reviews(self):
        stats = self.data["summary"]["all"]["locations"]
        self.assertEqual(stats["new_by_group"], {"challenge": 133, "objections": 41, "referee": 18})
        additions = [(r["citation"], p["number"]) for r in self.notes.values()
                     for p in r["pins"] if p["by"] == "neither"]
        self.assertEqual([pos for i, pos in enumerate(additions) if pos in additions[:i]],
                         [("[2025] UKSC 33", 224)])
        old = {(row["citation"], p["number"]) for row in self.previous for p in row["pins"]}
        studied = {(r["citation"], n) for r in self.files["agreements/results.json"] for n in r["pin"]}
        self.assertEqual(len(old.union(additions)), 1276)
        self.assertEqual(studied.difference(old, additions), {("[2025] UKSC 33", 197)})

    def test_membership_order_and_coverage(self):
        for choice in ("duplicate", "drop", "exchange", "move"):
            with self.subTest(choice=choice):
                files = deepcopy(self.files)
                block = files["challenge/primary/answers.json"]
                if choice == "duplicate":
                    block[0] = block[1]
                if choice == "drop":
                    block.pop()
                if choice == "exchange":
                    block.reverse()
                if choice == "move":
                    block[0] = files["objections/primary/answers.json"][0]
                with self.assertRaisesRegex(ValueError, "membership"):
                    verify.select(self.cases, self.previous, files)

    def test_require_integer_and_ordered_markers(self):
        row = self.files["challenge/primary/answers.json"][0]
        case, _, obs = self.pairs[row["citation"]]
        for pin, focus in [([1, 1], 1), ([0], 0), ([2, 1], 1), ([10000], 10000),
                           ([True], 1), ([1], True), ([1.0], 1), ([1], 1.0), ([2], 1), ([], 1)]:
            with self.subTest(pin=pin, focus=focus), self.assertRaises(ValueError):
                verify.check_record("challenge", dict(row, pin=pin, focus=focus),
                                    case, len(obs["passages"]))

    def test_reject_unrecognised_fields_and_labels(self):
        row = self.files["objections/comparison/answers.json"][0]
        case, _, obs = self.pairs[row["citation"]]
        for override in ({"reason": " "}, {"verdict": "yes"}, {"support": "two\nlines"},
                         {"paper": True}, {"web": "yes"}, {"paper": "none"}):
            with self.subTest(change=override), self.assertRaises(ValueError):
                verify.check_record("objections", dict(row, **override), case, len(obs["passages"]))

    def test_both_focal_paragraphs_required_for_objections(self):
        row = self.files["objections/comparison/answers.json"][0]
        case, _, obs = self.pairs[row["citation"]]
        for side in verify.ARMS:
            pins = [n for n in row["pin"] if n != case[side]["focus"]]
            with self.assertRaisesRegex(ValueError, "objection"):
                verify.check_record("objections", dict(row, pin=pins, focus=pins[0]),
                                    case, len(obs["passages"]))

    def test_reject_displaced_page_in_referee_link(self):
        row = deepcopy(self.files["referee/results.json"][0])
        _, old, obs = self.pairs[row["citation"]]
        row["links"][0]["url"] += "0"
        with self.assertRaisesRegex(ValueError, "continuation"):
            verify.pinpoints(row, old, obs)

    def test_reject_prior_coordinate_drift(self):
        row = self.files["objections/comparison/answers.json"][0]
        case, old, obs = self.pairs[row["citation"]]
        shifted = deepcopy(obs)
        shifted["passages"][case["web"]["focus"] - 1][0] += 1
        with self.assertRaisesRegex(ValueError, "location moved"):
            verify.pinpoints(row, old, shifted)

    def test_input_hash_covers_review_reasons_and_methods(self):
        manifest = verify.load(verify.HERE / "inputs.json")
        for category in ("challenge", "objections"):
            for group in ("primary", "comparison"):
                for part in ("method.md", "answers.json"):
                    self.assertIn(f"{category}/{group}/{part}", manifest)
        with TemporaryDirectory() as tmp:
            changed = Path(tmp)
            (changed / "inputs.json").write_text(json.dumps(manifest))
            with patch.object(verify, "HERE", changed), self.assertRaises(ValueError):
                verify.sources()

    def test_printed_numbers_are_read_from_pages(self):
        sheets = ["Cover", "Contents", "Page 1\r\nText", "Text\rPage 2"]
        self.assertEqual(originals.folios("ordinary", sheets, (3, 4)), {3: 1, 4: 2})
        self.assertEqual(originals.folios("[2024] UKSC 26", ["", "", "  3 \nText"], (3,)), {3: 3})
        for sheet in ("", "Page 4\nPage 5\nText", "3 \nText", "see Page 4 and Page 5"):
            with self.subTest(sheet=sheet), self.assertRaisesRegex(ValueError, "printed number"):
                originals.folios("ordinary", [sheet], (1,))


if __name__ == "__main__":
    unittest.main()
