"""Changes in copies must alter the comparison or fail its structural checks."""
from copy import deepcopy
from unittest import TestCase

from compare import OUTPUT, PARA, compare, serial, sources, unique


class Comparison(TestCase):
    def setUp(self):
        self.schedule, self.index, self.parts = deepcopy(sources())

    def reading(self):
        return compare(self.schedule, self.index, self.parts)

    def test_source(self):
        rows = self.reading()
        self.assertEqual(serial(rows), OUTPUT.read_bytes())
        self.assertEqual([r["relief"] for r in rows if r["paragraph_21_1_b"] != r["index_and_omission"]],
                         ["video games tax relief"])
        self.assertTrue(all(not r["first"]["uses_to_date"] and r["subsequent"]["uses_to_date"]
                            for r in rows))

    def test_corrected_part_is_visible(self):
        row = unique(self.schedule, PARA + "21-1-b-iii").find(".//{*}Text")
        row.text = row.text.replace("Part 15 ", "Part 15B ")
        self.assertEqual(self.reading()[-1]["paragraph_21_1_b"], "15B")
        self.assertNotEqual(serial(self.reading()), OUTPUT.read_bytes())

    def test_different_repeal_list(self):
        scope = unique(self.schedule, PARA + "12-4")
        entry, = [e for e in scope.iter() if e.text == "video games tax relief (in Part 15B)"]
        entry.text = "video games tax relief (in Part 15)"
        with self.assertRaisesRegex(ValueError, "omission"):
            self.reading()

    def test_same_number_of_calculation_references(self):
        quote = unique(self.schedule, PARA + "21-3").find(".//{*}Term")
        quote.tail = quote.tail.replace("1217CG", "1216CG")
        with self.assertRaisesRegex(ValueError, "Different sets"):
            self.reading()

    def test_same_words_but_new_formula(self):
        unique(self.parts["15B"], "section-1217CG-1").find(".//{*}mi").text = "P"
        self.assertEqual(self.reading()[-1]["first"]["formula"], "P")
        self.assertNotEqual(serial(self.reading()), OUTPUT.read_bytes())
