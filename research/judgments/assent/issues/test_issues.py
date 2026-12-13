"""Adverse controls for the issue-level reading. Never fetch or edit the court files."""
from copy import deepcopy
from itertools import product
import re
import unittest

from ledger import ANSWERS, WRITERS, bylines, completions, decision, orders, readings, summarise
from page_map import CITATION, HERE, mapping, metadata, read
from verify import inventory


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metadata = metadata()
        cls.original = read(HERE / "positions.json")

    def setUp(self):
        self.entry = deepcopy(self.metadata[0])
        self.data = deepcopy(self.original)
        self.rows = {r["id"]: r["readings"] for r in self.data["issues"]}

    def test_authors_and_joinders_disjoint(self):
        groups = bylines(self.entry)
        self.assertEqual(len(groups), 7)
        self.assertEqual(list(groups.values()).count("Lord Briggs"), 4)
        self.entry["bylines"][0]["agree"][-1] = "Lord Leggatt"
        with self.assertRaisesRegex(ValueError, "Repeated judge"):
            bylines(self.entry)

    def test_lost_join_and_lost_seat(self):
        name = self.entry["bylines"][0]["agree"].pop()
        self.entry["panel"].remove(name)
        with self.assertRaisesRegex(ValueError, "panel"):
            bylines(self.entry)

    def test_partial_agreement_requires_new_rule(self):
        self.entry["bylines"][0]["qualified"] = ["Lord Reed"]
        with self.assertRaisesRegex(ValueError, "form of agreement"):
            bylines(self.entry)

    def test_duplicate_field_cannot_displace_vote(self):
        class Duplicate:
            name = "duplicate"

            def read_text(self, encoding):
                return '{"answer":"yes","answer":"no"}'

        with self.assertRaisesRegex(ValueError, "Duplicate"):
            read(Duplicate())

    def test_missing_opinion_cannot_become_silence(self):
        del self.rows["murad"]["Lady Rose"]
        with self.assertRaisesRegex(ValueError, "author missing"):
            readings(self.entry, self.data)

    def test_borrowed_citation_and_empty_positive(self):
        for wrong in ([48], [303, 303], [], [True]):
            with self.subTest(cites=wrong):
                self.rows["departure"]["Lady Rose"]["pins"] = wrong
                with self.assertRaises(ValueError):
                    readings(self.entry, self.data)

    def test_boolean_is_not_first_paragraph(self):
        self.rows["departure"]["Lord Briggs"]["pins"] = [True]
        with self.assertRaisesRegex(ValueError, "misplaced paragraph"):
            readings(self.entry, self.data)

    def test_conflicting_order_reading(self):
        records = read(HERE.parent / "green.json")
        chosen = [r for r in records if r["citation"] == CITATION]
        chosen[-1]["result"] = "allow"
        with self.assertRaisesRegex(ValueError, "Order cross-check"):
            orders(self.data, chosen)

    def test_different_speakers_same_totals(self):
        _, before, _ = summarise(self.entry, self.data)
        inventory(before)
        row = self.rows["causal-role"]
        row["Lord Leggatt"]["answer"], row["Lady Rose"]["answer"] = "qualified", "yes"
        _, after, _ = summarise(self.entry, self.data)
        with self.assertRaisesRegex(ValueError, "Different Lean inputs"):
            inventory(after)

    def test_lost_condition(self):
        self.rows["duty"]["Lord Briggs"]["answer"] = "no"
        _, panel, _ = readings(self.entry, self.data)
        self.assertEqual(decision(panel["duty"]), "remedy")
        self.assertEqual(panel["duty"].count("no"), 6)
        with self.assertRaisesRegex(ValueError, "unique majority"):
            summarise(self.entry, self.data)

    def test_infer_application_by_writer(self):
        register, _, _ = summarise(self.entry, self.data)
        assumptions = register["profit_share"]
        self.assertEqual([a["support"] for a in assumptions], [2, 3, 6, 7])
        for row in assumptions:
            self.assertEqual(row["support"] >= 4, "Lord Briggs" in row["infer_from"])

    def test_published_table_and_pdf_links(self):
        writers, panel, _ = readings(self.entry, self.data)
        note = (HERE / "README.md").read_text(encoding="utf-8")
        table = [line.strip("|").split("|") for line in note.splitlines() if line.startswith("|")][2:]
        self.assertEqual(len(table), len(writers))
        for key, row in zip(writers, table):
            labels = ["Open" if a == "reserved" else a.title() for a in writers[key]]
            self.assertEqual([s.strip() for s in row[1:]], labels + [str(panel[key].count("yes"))])
        pages = mapping(read(HERE / "lengths.json"), *self.metadata)
        links = dict(re.findall(r"^\[([\w-]+)\]: (.+)$", note, re.M))
        pdf = self.metadata[3]["document"]["url"]
        for label, key in re.findall(r"\[([^\[\]]+)\]\[([\w-]+)\]", note):
            if not links[key].startswith(pdf):
                continue
            first = re.search(r"\d+", label)
            expected = (pages["paragraphs"][first.group()] if first
                        else pages["bylines"]["Lord Briggs"])
            self.assertEqual(links[key], pdf + "#page=" + str(expected), label)

    def test_qualification_cannot_count_as_rejection(self):
        direct, panel, _ = readings(self.entry, self.data)
        self.assertEqual(direct["but-for"], ("no", "yes", "qualified", "qualified"))
        self.assertEqual(panel["but-for"].count("no"), 4)
        self.assertEqual(panel["murad"].count("no"), 0)
        self.assertEqual(panel["murad"].count("silent"), 6)
        with self.assertRaisesRegex(ValueError, "Incomplete duty"):
            decision(panel["but-for"])

    def test_distinguish_quote_and_subdivisions(self):
        anchors = mapping(read(HERE / "lengths.json"), *self.metadata)
        self.assertEqual(anchors["paragraphs"]["42"], 20)
        self.assertEqual(anchors["paragraphs"]["312"], 105)
        self.assertEqual(anchors["subdivisions"]["238(v)"], 83)
        self.assertEqual(anchors["subdivisions"]["238(vi)"], 84)
        self.assertEqual(anchors["subdivisions"]["238(ix)"], 84)
        self.assertEqual(anchors["bylines"], dict(zip(WRITERS, (3, 32, 84, 102))))

    def test_equal_total_different_boundaries(self):
        for field in ("block_lengths", "page_lengths"):
            with self.subTest(field=field):
                record = read(HERE / "lengths.json")
                record[field][32] -= 1
                record[field][33] += 1
                with self.assertRaisesRegex(ValueError, "page boundaries"):
                    mapping(record, *self.metadata)


class Counting(unittest.TestCase):
    def test_any_of_the_three_joins(self):
        worlds, stats = completions(("yes", "no", "no", "reserved"))
        self.assertEqual(len(worlds), 27)
        self.assertEqual([tuple(dist.values()) for dist in stats.values()],
                         [(1, 7, 19), (1, 1, 7), (1, 0, 2), (1, 0, 0)])
        self.assertEqual(sum(r == "enforcement" for r in worlds.values()), 1)

    def test_general_bounds_on_small_panels(self):
        for n in range(5):
            for known in product(ANSWERS, repeat=n):
                for missing in range(5 - n):
                    actual = [sum(a == "yes" for a in known + rest) > (n + missing) // 2
                              for rest in product(ANSWERS, repeat=missing)]
                    self.assertEqual(all(actual), 2 * known.count("yes") > n + missing)
                    self.assertEqual(any(actual), 2 * (known.count("yes") + missing) > n + missing)


if __name__ == "__main__":
    unittest.main()
