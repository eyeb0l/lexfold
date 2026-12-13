"""Graph boundaries and failure cases for the two independent replays."""
from collections import Counter
from functools import cache
from itertools import product
import json
import unittest

from crosscheck import HERE, digest, distances, factorise, inputs, projection, replay, support


class Graphs(unittest.TestCase):
    def test_empty_and_isolated(self):
        self.assertEqual(distances([], set()), {})
        self.assertEqual(distances([0, 1], {(0, 0)}), {(0, 0): 0, (1, 1): 0})

    def test_two_lost_arrows_on_a_cycle(self):
        vertices = [0, 1, 2, 3]
        original = {(0, 1), (1, 2), (2, 1), (1, 3)}
        removed = {(0, 1), (2, 1)}
        predicted, via = factorise(vertices, distances(vertices, original - removed), removed)
        self.assertEqual(predicted, distances(vertices, original))
        self.assertEqual(predicted[0, 3], 2)
        self.assertEqual(via[0, 3], [0])
        self.assertNotIn((1, 1), via)

    def test_equal_alternatives_and_no_replacement(self):
        vertices = [0, 1, 2, 3]
        retained = {(0, 1), (0, 2)}
        removed = {(1, 3), (2, 3)}
        predicted, via = factorise(vertices, distances(vertices, retained), removed)
        self.assertEqual(predicted, distances(vertices, retained | removed))
        self.assertEqual(via[0, 3], [1, 2])
        self.assertNotIn((3, 0), predicted)

    def test_two_targets_need_two_units(self):
        vertices = list(range(5))
        retained = {(i, i + 1) for i in range(4)}
        removed = {(0, 2), (2, 4)}
        before, after = distances(vertices, retained | removed), distances(vertices, retained)
        self.assertTrue(all(after[e] == 2 for e in removed))
        self.assertEqual((before[0, 4], after[0, 4]), (2, 4))
        with self.assertRaisesRegex(ValueError, "common target"):
            factorise(vertices, after, removed)

    def test_all_three_vertex_deletions(self):
        """No simple path on three vertices needs more than two arrows."""
        vertices = [0, 1, 2]
        pairs = list(product(vertices, repeat=2))

        @cache
        def direct(edges):
            truth = {}
            for x, y in pairs:
                if x == y:
                    truth[x, y] = 0
                elif (x, y) in edges:
                    truth[x, y] = 1
                elif any((x, z) in edges and (z, y) in edges for z in vertices):
                    truth[x, y] = 2
            self.assertEqual(distances(vertices, edges), truth)
            return truth

        total = common = 0
        for flags in product(range(3), repeat=9):
            total += 1
            retained = frozenset(p for p, flag in zip(pairs, flags) if flag == 1)
            removed = frozenset(p for p, flag in zip(pairs, flags) if flag == 2)
            before, after = direct(retained | removed), direct(retained)
            targets = {y for x, y in removed}
            same = before.keys() == after.keys()
            if len(targets) <= 1:
                common += 1
                self.assertEqual(factorise(vertices, after, removed)[0], before)
                for b in (0, 1):
                    local = all(e in after and after[e] <= b + 1 for e in removed)
                    global_bound = same and all(d <= after[e] <= d + b for e, d in before.items())
                    self.assertEqual(local, global_bound)
            if removed <= after.keys():
                cost = sum(max(0, max(after[a, t] - 1 for a, t in removed if t == y)) for y in targets)
                self.assertTrue(same and all(d <= after[e] <= d + cost for e, d in before.items()))
        self.assertEqual((total, common, direct.cache_info().currsize), (19683, 4160, 512))


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.analysis, cls.passages, cls.reading = inputs()
        cls.data = projection(cls.analysis, cls.passages, cls.reading)
        cls.source = (HERE / "Detours.lean").read_text(encoding="utf-8")
        cls.reported = cls.reading["graph"]["html"]

    def test_tag_survives_absent_title_and_other_mentions_count(self):
        edges = [dict(source=x, target=4, methods={"Citation": ["p"]} if x in (0, 1) else {})
                 for x in range(4)]
        mentions = [dict(n=i, source=x, target=4, match=m) for i, (x, m) in enumerate(
            [(1, "absent"), (2, "absent"), (2, "body"), (3, "absent"), (3, "absent")], 1)]
        old, new, absent = support(dict(edges=edges, mentions=mentions))
        self.assertEqual(old, {(0, 4), (1, 4), (2, 4), (3, 4)})
        self.assertEqual(old - new, {(3, 4)})
        self.assertEqual(absent[3, 4], [4, 5])

    def test_projection_ignores_unrelated_fields(self):
        records = list(self.reading["records"])
        records[0] = dict(records[0], other="additional observations")
        altered = dict(self.reading, records=records, additional=True)
        self.assertEqual(projection(self.analysis, self.passages, altered), self.data)
        records[0] = dict(records[0], match="body")
        self.assertNotEqual(digest(projection(self.analysis, self.passages, altered)), digest(self.data))

    def test_bad_numbering_and_missing_readings(self):
        records = self.reading["records"]
        for number in (True, 0, 2):
            bad = dict(self.reading, records=[dict(records[0], n=number), *records[1:]])
            with self.assertRaisesRegex(ValueError, "Out of order"):
                projection(self.analysis, self.passages, bad)
        with self.assertRaises(ValueError):
            projection(self.analysis, self.passages, dict(self.reading, records=records[:-1]))

    def test_wrong_origin(self):
        hits = self.passages["passages"]
        bad = dict(self.passages, passages=[dict(hits[0], origin="elsewhere"), *hits[1:]])
        with self.assertRaisesRegex(ValueError, "Title locations"):
            projection(self.analysis, bad, self.reading)

    def test_wrong_table_and_graph_totals(self):
        bad = self.source.replace("22, 25],  -- 0", "22, 24],  -- 0")
        with self.assertRaisesRegex(ValueError, "adjacency"):
            replay(self.data, self.reported, bad)
        with self.assertRaisesRegex(ValueError, "disagrees"):
            replay(self.data, dict(self.reported, longer=24), self.source)

    def test_sample(self):
        result, trace = replay(self.data, self.reported, self.source)
        self.assertEqual(result, json.loads((HERE / "results.json").read_bytes())["experiment"])
        self.assertEqual(len(trace.splitlines()), 61 * 61)
        self.assertEqual([r["longer"] for r in result["routes"]], [11, 14])
        lengths = Counter((r["before"], r["after"]) for r in result["changes"])
        self.assertEqual(lengths, {(1, 2): 2, (2, 3): 10, (3, 4): 9, (4, 5): 2, (5, 6): 2})


if __name__ == "__main__":
    unittest.main()
