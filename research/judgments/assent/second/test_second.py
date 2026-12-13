"""Adverse controls for the comparison. Mutate copies in memory only."""
from copy import deepcopy
from unittest.mock import Mock
import unittest

from verify import CITATION, HERE, build, compare, read


class SecondReading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = (
            read(HERE / "questions.json"),
            read(HERE / "../issues/positions.json"),
            read(HERE / "reading.json"),
            read(HERE / "../headings/register.json")[CITATION]["bylines"],
        )

    def setUp(self):
        self.form, self.first, self.second, self.bylines = deepcopy(self.sources)
        self.rows = {r["id"]: r["readings"] for r in self.second["issues"]}

    def compare(self):
        return compare(self.form, self.first, self.second, self.bylines)

    def test_recorded_comparison(self):
        result = build()
        self.assertEqual(result, read(HERE / "results.json"))
        self.assertEqual((result["questions"], result["comparisons"], result["agreements"]),
                         (13, 52, 48))
        self.assertEqual([r["writer"] for r in result["disagreements"]], ["Lady Rose"] * 4)
        self.assertEqual([r["id"] for r in result["disagreements"]],
                         ["remedial-effect", "causal-role", "but-for", "allowance"])

    def test_join_by_identity(self):
        expected = self.compare()
        self.second["issues"].reverse()
        for row in self.second["issues"]:
            row["readings"] = dict(reversed(row["readings"].items()))
        self.assertEqual(self.compare(), expected)

    def test_wrong_case(self):
        for item in (self.first, self.second, self.form):
            with self.subTest(case=item["citation"]):
                item["citation"] = "[2025] UKSC 11"
                with self.assertRaisesRegex(ValueError, "expected .* UKSC 10"):
                    self.compare()
                item["citation"] = CITATION

    def test_duplicate_json_writer(self):
        file = Mock()
        file.read_bytes.return_value = b'{"readings":{"Lady Rose":{},"Lady Rose":{}}}'
        with self.assertRaisesRegex(ValueError, "Duplicate field"):
            read(file)

    def test_same_rewording_in_both_passes(self):
        for data in (self.first, self.second):
            row = data["issues"][0]
            row["statement"] = row["statement"].replace("dismissed", "allowed")
        with self.assertRaisesRegex(ValueError, "different questions"):
            self.compare()

    def test_duplicate_issue_replacing_another(self):
        self.second["issues"][0] = self.second["issues"][1]
        with self.assertRaisesRegex(ValueError, "duplicate issue"):
            self.compare()

    def test_joiner_substituted_for_writer(self):
        row = self.rows["order"]
        row["Lord Reed"] = row.pop("Lord Briggs")
        with self.assertRaisesRegex(ValueError, "four writers"):
            self.compare()

    def test_missing_silent_reading(self):
        del self.rows["murad"]["Lady Rose"]
        with self.assertRaisesRegex(ValueError, "four writers"):
            self.compare()

    def test_shifted_speaker_boundary(self):
        self.bylines[1]["last"] += 1
        self.bylines[2]["first"] += 1
        with self.assertRaisesRegex(ValueError, "byline"):
            self.compare()

    def test_invalid_paragraphs_in_either_reading(self):
        for label, data in (("first", self.first), ("second", self.second)):
            cell = data["issues"][0]["readings"]["Lord Briggs"]
            original = cell["pins"]
            for pins in ([True], [1.0], [77], [0], [76, 76], [76, 75], [], None):
                with self.subTest(label=label, pins=pins):
                    cell["pins"] = pins
                    with self.assertRaisesRegex(ValueError, "paragraph"):
                        self.compare()
            cell["pins"] = original

    def test_silence_conventions(self):
        # The first reading cites [304] for the absence of a position on the rate.
        self.compare()
        self.rows["rate"]["Lady Rose"]["pins"] = [304]
        with self.assertRaisesRegex(ValueError, "empty pins"):
            self.compare()

    def test_invalid_answer_or_missing_reason(self):
        cell = self.rows["duty"]["Lady Rose"]
        for field, value in (("answer", "open"), ("reason", "  ")):
            with self.subTest(field=field):
                previous = cell[field]
                cell[field] = value
                with self.assertRaisesRegex(ValueError, "invalid answer or reason"):
                    self.compare()
                cell[field] = previous

    def test_same_four_differences_but_one_for_another_writer(self):
        # Both first answers are qualified. The swap preserves every issue total.
        row = self.rows["but-for"]
        rose, burrows = row["Lady Rose"], row["Lord Burrows"]
        rose["answer"], burrows["answer"] = burrows["answer"], rose["answer"]
        with self.assertRaisesRegex(ValueError, "Unexpected disagreements"):
            self.compare()

    def test_same_writer_and_four_issues_but_different_answers(self):
        # Both first answers are qualified. This preserves even the transition counts.
        a, b = self.rows["but-for"], self.rows["causal-role"]
        a["Lady Rose"], b["Lady Rose"] = b["Lady Rose"], a["Lady Rose"]
        with self.assertRaisesRegex(ValueError, "Unexpected disagreements"):
            self.compare()


if __name__ == "__main__":
    unittest.main()
