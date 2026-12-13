"""Exercise the source interpretation, collisions and proof controls without running Lean."""
from collections import Counter
from hashlib import sha256
from itertools import permutations, product
import json
from math import factorial, prod
import unittest

from arrows import ACT, HOST, LETTERS, captures, compare, extract, page_row, passing, reference
from verify import CONTROLS, HERE, alternatives, change, claims, distinct, statements


class Sources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host, cls.act = captures()
        cls.rows = extract(cls.host, cls.act)

    def mutate(self, old, new, *, instruction=False):
        before = self.act if instruction else self.host
        # A missing target must fail the test even inside assertRaises(ValueError).
        self.assertEqual(before.decode().count(old), 1)
        self.assertNotEqual(old, new)
        edited = change(before.decode(), old, new).encode()
        return extract(self.host, edited) if instruction else extract(edited, self.act)

    def test_positions_are_printed_letters(self):
        self.assertEqual([row["heading_id"] for row in self.rows],
                         ["section-114-2-a", "section-114-2-b", "section-114-2-c", "section-114-d"])
        self.assertEqual([page_row(row) for row in self.rows], [
            "page|a|F2|aa|aa|a|an amount in respect of|a",
            "page|b|F3|bb|cc|b|an amount in respect of|c",
            "page|c|F6|cc|bb|c|an amount in respect of|b",
            "page|d|F8|dd|dd|d|an amount in respect of|d",
        ])
        changed = self.mutate('id="section-114-d"', 'id="section-114-2-d"')
        self.assertEqual(changed[-1]["heading_id"], "section-114-2-d")
        self.assertEqual(page_row(changed[-1]), page_row(self.rows[-1]))
        with self.assertRaisesRegex(ValueError, "printed host position"):
            self.mutate('id="section-114-2-b">(b)', 'id="section-114-2-b">(c)')

    def test_every_written_link_and_supplied_address(self):
        for row, position, path in zip(self.rows, LETTERS, "acbd", strict=True):
            with self.subTest(position=position):
                self.assertEqual(row["host"]["label"], f"s. 114(2)({position})")
                self.assertEqual(row["instruction"]["label"], f"Sch. 2 para. 19({position})")
                self.assertEqual(row["host"]["href"], f"/id{HOST}/2/{path}")
                self.assertEqual(row["instruction"]["href"], f"/id{ACT}/{path}")
                self.assertEqual(row["named_host"], position)
                self.assertEqual(row["linked_host"], path)
                self.assertEqual(row["amendment_id"], f"schedule-2-paragraph-19-{position}")

    def test_forward_and_return_links(self):
        row = self.rows[1]
        for before, after in [
            ('href="#' + row["note_id"] + '"', 'href="#' + self.rows[2]["note_id"] + '"'),
            ('href="#' + row["reference_id"] + '"', 'href="#' + self.rows[2]["reference_id"] + '"'),
            ('id="' + row["note_id"] + '"', 'id="' + self.rows[2]["note_id"] + '"'),
            ('id="' + row["reference_id"] + '">F3', 'id="' + row["reference_id"] + '">F4'),
            ('>F3</a><span class="LegSubstitution">', '>F3</a>other<span class="LegSubstitution">'),
        ]:
            with self.subTest(before=before), self.assertRaises(ValueError):
                self.mutate(before, after)

    def test_changed_source_edition_or_opening(self):
        xml = '<link rel="alternate" type="application/xml" href="'
        for old, new, instruction in [
            (xml + HOST + "/2025-01-01/data.xml", xml + HOST + "/2026-01-01/data.xml", False),
            (xml + ACT + "/enacted/data.xml", xml + ACT + "/data.xml", True),
            ("in subsection (2)—", "in subsection (3)—", True),
            ("in paragraph (b), for", "in paragraph (c), for", True),
            ("in paragraph (c), for “the cash equivalent of”", "in paragraph (c), for “other text”", True),
            ("in paragraph (d), for “the cash equivalent of” substitute “an amount in respect of”",
             "in paragraph (d), for “the cash equivalent of” substitute “other words”", True),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.mutate(old, new, instruction=instruction)

    def test_addresses_cannot_supply_the_printed_words(self):
        for old, new in [
            ('>s. 114(2)(b)</a>', '>s. 114(2)(c)</a>'),
            ('>Sch. 2 para. 19(b)</strong>', '>Sch. 2 para. 19(c)</strong>'),
            ('title="Go to s. 114(2)(b)"', 'title="Go to s. 114(2)(c)"'),
            (f'href="/id{ACT}/b"', f'href="/id{ACT}/b?extra"'),
            (f'href="/id{HOST}/2/c"', f'href="/id{HOST}/1/c"'),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.mutate(old, new)

    def test_changing_one_destination_breaks_agreement(self):
        changed = self.mutate(f'href="/id{ACT}/c"', f'href="/id{ACT}/b"')
        self.assertEqual(changed[1]["paths"], "cb")
        self.assertEqual(changed[1]["written"], "bb")
        self.assertEqual(changed[1]["linked_host"], "b")
        self.assertEqual([r for r in changed if r["paths"][0] != r["linked_host"]], changed[1:2])

    def test_reversing_both_exchanges_preserves_the_unlabelled_pairs(self):
        data = self.host.decode()
        for stem in (f"/id{HOST}/2/", f"/id{ACT}/"):
            before = f'href="{stem}'
            for old, new in (("b", "temporary"), ("c", "b"), ("temporary", "c")):
                data = change(data, before + old + '"', before + new + '"')
        aligned = extract(data.encode(), self.act)
        self.assertEqual(sorted(r["paths"] for r in aligned), sorted(r["paths"] for r in self.rows))
        self.assertTrue(all(r["paths"] == r["written"] for r in aligned))
        self.assertEqual([x["marker"] for x, y in zip(self.rows, aligned, strict=True) if x != y],
                         ["F3", "F6"])


class Comparisons(unittest.TestCase):
    def test_separate_checks_and_duplicate(self):
        self.assertEqual(compare("abcd", "acbd"), (True, True, False, False, "1001"))
        self.assertEqual(compare("acbd", "acbd"), (True, True, True, True, "1001"))
        self.assertEqual(compare("bbcd", "bbcd"), (False, False, True, False, "0111"))
        self.assertEqual(compare("abcd", "abcd"), (True, True, True, True, "1111"))
        for invalid in ("abc", "abcde", "abcx"):
            with self.subTest(column=invalid), self.assertRaises(ValueError):
                compare(invalid, "abcd")

    def test_every_property_partition_and_every_check_set(self):
        # Four possible property values allow all equality patterns, including four distinct rows.
        perms = ["".join(p) for p in permutations(LETTERS)]
        for values, mask in product(product(range(4), repeat=4), product((False, True), repeat=4)):
            marks = dict(zip(LETTERS, values, strict=True))
            checked = {x for x, k in zip(LETTERS, mask, strict=True) if k}
            rows, answers = passing(perms, marks, checked)
            counts = Counter(marks[x] for x in LETTERS if x not in checked)
            self.assertEqual(len(rows), prod(factorial(n) for n in counts.values()))
            self.assertEqual(rows == [LETTERS], all(n <= 1 for n in counts.values()))
            for x, possible in zip(LETTERS, answers, strict=True):
                rivals = {y for y in LETTERS if marks[y] == marks[x] and y not in checked}
                self.assertEqual(possible, {x} if x in checked else rivals)
                self.assertEqual({marks[y] for y in possible}, {marks[x]})

    def test_outer_checks_allow_exactly_two_middle_answers(self):
        perms = ["".join(p) for p in permutations(LETTERS)]
        marks = dict.fromkeys(LETTERS, "an amount in respect of")
        rows, answers = passing(perms, marks, {"a", "d"})
        self.assertEqual(rows, ["abcd", "acbd"])
        self.assertEqual(answers, [{"a"}, {"b", "c"}, {"b", "c"}, {"d"}])
        for middle in ("b", "c"):
            self.assertEqual(passing(perms, marks, {"a", "d", middle})[0], ["abcd"])


class Record(unittest.TestCase):
    def test_inputs_counts_and_receipt(self):
        examples, grid, trace = reference()
        self.assertEqual(grid["comparisons"], 4**8 + factorial(4) * 2**8)
        self.assertEqual(grid["separate_inventories"], factorial(4)**2)
        self.assertEqual(grid["row_agreement"], 4**4)
        self.assertEqual(grid["paired_inventory"], factorial(4))
        self.assertEqual(grid["aligned_among_complete"], {"0": 9, "1": 8, "2": 6, "3": 0, "4": 1})
        self.assertEqual(grid["masks_by_surviving_tables"], {"1": 128, "2": 96, "4": 6, "6": 24, "24": 2})
        keys = [line.split("|") for line in trace.splitlines()[4:]]
        inputs = [tuple(parts[:3] if parts[0] == "paths" else parts[:4]) for parts in keys]
        self.assertEqual(len(inputs), len(set(inputs)))
        self.assertEqual(len(inputs), grid["comparisons"])
        saved = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["examples"], examples)
        self.assertEqual(saved["grid"], grid)
        self.assertEqual(saved["proof"]["trace_sha256"], sha256(trace.encode()).hexdigest())

    def test_statement_inventory_and_alternatives(self):
        names = [claim["name"].split(".")[-1] for claim in claims()]
        self.assertEqual(len(names), 12)
        self.assertEqual(names, list(statements()))
        self.assertEqual(set(CONTROLS), {"premise", "paths", "instruction", "duplicate", "property"})
        restricted, copied, witnesses = alternatives()
        self.assertIn("(_same : read (b, b) = read (c, c))", restricted)
        self.assertIn("let paths := note.written", copied)
        self.assertEqual(witnesses.count("example : ¬"), 3)
        self.assertIn("weak f m k t", witnesses)
        self.assertNotIn("Function.Injective f → ", witnesses)
        last = witnesses.split("example : ¬ (")[-1]
        self.assertIn("¬k x → ¬k y → x = y", last)
        self.assertNotIn("m x = m y", last)

    def test_ambiguous_and_inert_controls(self):
        for text, old, new in (("a", "b", "c"), ("aa", "a", "b"), ("a", "a", "a")):
            with self.subTest(text=text), self.assertRaises(ValueError):
                change(text, old, new)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            distinct([("x", 1), ("x", 2)])


if __name__ == "__main__":
    unittest.main()
