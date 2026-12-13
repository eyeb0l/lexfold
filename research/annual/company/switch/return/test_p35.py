"""Protect the distinction between return syntax and a computation."""
from copy import deepcopy
import json
import unittest

import p35


class Comparisons(unittest.TestCase):
    def setUp(self):
        self.definitions=json.loads(p35.OUT.read_bytes())
        self.rows=p35.rules()

    def test_all_examples(self):
        p35.verify(self.definitions,self.rows)
        self.assertEqual(p35.recheck(),8)

    def test_column_is_not_the_cap(self):
        self.assertTrue(p35.pair(100000,55000,67000,22780))
        self.assertTrue(p35.pair(100000,99000,89000,30260))

    def test_unequal_comparisons(self):
        self.assertTrue(p35.pair(100,100,100,99))
        self.assertFalse(p35.pair(100,200,100,0))
        self.assertFalse(p35.pair(100,100,100,100))
        self.assertFalse(p35.pair(100,0,0,0))

    def test_precision_and_limits(self):
        for point in [(101,100,100,0),(200,1,100,0),(100,0,101,0),(100,0,100,-1),
                      (10**13,100,100,34),(100,0,100,True)]:
            with self.subTest(point=point):
                self.assertFalse(p35.pair(*point))

    def test_weaker_rule_rejected(self):
        self.rows[1]["test"]=self.rows[1]["test"].replace("<","<=")
        with self.assertRaisesRegex(ValueError,"assertions"):
            p35.verify(self.definitions,self.rows)

    def test_amount_dependencies(self):
        for key,name in [("CTwholePoundStructure","maxInclusive"),
                         ("CT_IRnonNegativeWholeUnitsMonetaryType","pattern")]:
            changed=deepcopy(self.definitions)
            del changed["types"][key][name]
            with self.assertRaisesRegex(ValueError,"constraints"):
                p35.verify(changed,self.rows)

    def test_type_cycle(self):
        key=p35.TYPES[0]
        self.definitions["types"][key]["base"]=key
        with self.assertRaisesRegex(ValueError,"cycle"):
            p35.verify(self.definitions,self.rows)
