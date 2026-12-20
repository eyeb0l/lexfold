"""Only synthetic returns. No private file is an input to the publication."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import earlier_reader as organiser
import earlier_return as reader


class SecondReading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = organiser.kit()

    def setUp(self):
        self.blank = json.loads(self.pack["blank.json"])
        self.rows = {r["id"]: r for r in self.blank}
        self.ids = ["oak-4", "ash-2", "ash-4", "oak-8"]
        for key in self.ids:
            self.rows[key].update(finding="unseen", exposure="none known", reason="No volume available")
        self.rows["oak-4"].update(authority="Synthetic court and report", date="2003-07-16",
            judge="Judge", pin="page 17", answer="Synthetic", order="Appeal allowed",
            source="Library volume", finding="unclear", reason="Two possible grounds",
            challenge="Compare both orders", exposure="during", exposure_detail="Search preview")

    def submit(self):
        return reader.check(json.dumps(self.blank).encode(), self.ids, self.pack)

    def test_questions_and_links_have_no_attached_answers(self):
        self.assertEqual(tuple(self.pack), reader.MATERIAL)
        self.assertEqual(len(reader.IDS), 47)
        self.assertEqual(json.loads(self.pack["blank.json"]), reader.blank())
        original, review = organiser.studies()
        questions = self.pack["questions.md"].decode()
        sources = self.pack["sources.md"].decode()
        self.assertEqual(questions.count("\n## "), 47)
        self.assertEqual(sources.count("<https://"), 40)
        for row in original:
            q = row["prompt"]
            self.assertIn(f"## {q['id']} · {q['title']}\n\n{q['question']}\n", questions)
            self.assertNotIn(row["earlier"]["reason"], sources + questions)
        # A change to prior classifications, pinpoints or later readings may
        # never become an answer key hidden in an ostensibly fresh packet.
        for row in original:
            row["earlier"].update(finding="private", answer="private", pin="private")
            row["later"] = {"account": "private"}
            row["pdf"] = row["case"] = row["key"] = "private"
        for row in review["records"]:
            if "review" in row:
                row["review"].update(finding="private", answer="private", use="private")
        with patch.object(organiser, "studies", return_value=(original, review)):
            self.assertEqual(organiser.kit(), self.pack)

    def test_different_kinds_of_non_observation_stay_distinct(self):
        checked, receipt = self.submit()
        self.assertEqual({r["id"] for r in checked}, set(self.ids))
        rows = organiser.compare(json.dumps(self.blank).encode(), self.ids, receipt)
        by_id = {row[0]: row for row in rows}
        self.assertEqual(by_id["oak-4"][1:5], ("applied", "aside", "unclear", "during"))
        self.assertEqual(by_id["ash-2"][2], "unassigned")
        self.assertEqual(by_id["ash-4"][2], "unseen")
        self.assertEqual(by_id["oak-8"][2], "unseen")
        self.assertNotIn("Synthetic", str(rows))

    def test_no_inference_from_an_order_or_incomplete_record(self):
        for key, field, invalid in (("ash-4", "order", "Lost"), ("ash-4", "pin", "21"),
                                    ("ash-4", "answer", "Yes"), ("ash-4", "exposure", None),
                                    ("ash-4", "reason", " "), ("oak-4", "judge", None),
                                    ("oak-4", "source", None), ("oak-4", "date", "2026-02-29"),
                                    ("oak-4", "finding", "obiter"), ("oak-4", "challenge", 42),
                                    ("oak-4", "exposure_detail", None),
                                    ("ash-2", "exposure_detail", "Preview"), ("elm-5", "lead", "Unassigned")):
            with self.subTest(key=key, field=field), patch.dict(self.rows[key], {field: invalid}):
                with self.assertRaises(ValueError):
                    self.submit()

    def test_receipt_binds_assignment_pack_and_exact_response(self):
        _, receipt = self.submit()
        data = json.dumps(self.blank).encode()
        self.assertEqual(reader.check(data, list(reversed(self.ids)), self.pack)[1], receipt)
        with self.assertRaises(ValueError):
            organiser.compare(data + b"\n", self.ids, receipt)
        revised = {**self.pack, "questions.md": self.pack["questions.md"] + b"changed"}
        self.assertNotEqual(reader.check(data, self.ids, revised)[1], receipt)
        for batch in [self.ids[:-1], self.ids + ["ash-9"], self.ids + ["oak-4"], [], ["elm-99"]]:
            with self.subTest(batch=batch), self.assertRaises(ValueError):
                reader.check(data, batch, self.pack)

    def test_missing_extra_and_duplicate_fields(self):
        data = json.dumps(self.blank).encode()
        altered = deepcopy(self.blank)
        del altered[0]["pin"]
        for raw in (json.dumps(altered).encode(), b"[]", data.replace(b'"pin":', b'"pin":null,"pin":', 1),
                    data.replace(b'"pin":', b'"later":null,"pin":', 1),
                    data.replace(b'"ash-2"', b'"ash-1"', 1)):
            with self.assertRaises(ValueError):
                reader.check(raw, self.ids, self.pack)

    def test_run_from_the_issued_files_without_the_checkout(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name, data in self.pack.items():
                (directory / name).write_bytes(data)
            raw = json.dumps(self.blank).encode()
            (directory / "reading.json").write_bytes(raw)
            result = subprocess.run([sys.executable, "-BS", "check.py", "reading.json", *self.ids],
                                    cwd=tmp, check=True, text=True, capture_output=True)
            self.assertNotIn("Synthetic", result.stdout)
            self.assertEqual(result.stdout.splitlines()[-1], self.submit()[1])
            run = subprocess.run([sys.executable, "-BS", str(ROOT / "tools/earlier_reader.py"),
                                  "reading.json", self.submit()[1], *self.ids],
                                 cwd=tmp, check=True, text=True, capture_output=True)
            self.assertEqual(len(run.stdout.splitlines()), 1 + len(self.ids))
            self.assertIn("oak-4\tapplied\taside\tunclear\tduring\taside", run.stdout)


if __name__ == "__main__":
    unittest.main()
