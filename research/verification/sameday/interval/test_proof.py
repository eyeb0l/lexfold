"""The proof inventory, grid summaries and interchange must fail closed."""
from unittest import TestCase
from unittest.mock import patch

import verify
from independent import calendar_check


class TestReplay(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.requests, cls.answers = calendar_check.grid()

    def counts(self, requests=None, answers=None):
        return verify.summarise(requests or self.requests, answers or self.answers)

    def test_fixed_grid(self):
        summary = self.counts()
        self.assertEqual(summary["requests_sha256"],"d05654bf1a4ba9e590d480232600f6bd47bebcfd0fe9e61f1147f212ffefda6d")
        self.assertEqual(summary["answers_sha256"],"776592e0bdd8d1be5f5e21169be29f220b0ea54a36004c601040bf2f71693f2f")
        self.assertEqual(summary["date_tests"], dict(before=626,crossing=342,after_or_on=661))
        self.assertEqual(summary["calendars"], dict(both_equal=1326,release_only=3861,neither_equal=3003))

    def test_published_cases(self):
        cases = verify.illustrations(self.requests, self.answers)
        self.assertEqual([(x["earlier"],x["later"]) for x in cases["dates"]],
                         [(True,False),(False,False),(False,True)])
        self.assertEqual([(x["capped"],x["deferred"]) for x in cases["releases"]],
                         [([5,8],[5,8]),([7,8],[7,10]),([8,8],[9,12])])

    def test_truncated(self):
        self.assertRaisesRegex(ValueError, "Grid size", self.counts, self.requests.split("\n",1)[1])

    def test_duplicate(self):
        lines = self.requests.splitlines(keepends=True)
        lines[0] = lines[1]
        self.assertRaisesRegex(ValueError,"Repeated request",self.counts,"".join(lines))

    def test_change_date(self):
        changed = self.answers.replace("1,0,0,1,1,1\n","1,1,0,0,1,1\n",1)
        self.assertRaisesRegex(ValueError,"Date flags",self.counts,None,changed)

    def test_miss_one_possible_exit(self):
        changed = self.answers.replace("1,0,0,1,1,1\n","1,0,0,1,0,1\n",1)
        self.assertRaisesRegex(ValueError,"Uncertainty flags",self.counts,None,changed)

    def test_omit_expiry_delay(self):
        rows = self.answers.splitlines()
        for i, (request, row) in enumerate(zip(self.requests.splitlines(), rows, strict=True)):
            bits = list(map(int,row.split(",")))
            if request.startswith("C,") and bits[1]:
                bits[-1] -= bits[1]
                rows[i] = ",".join(map(str,bits))
                break
        self.assertRaisesRegex(ValueError,"Expiry",self.counts,None,"\n".join(rows)+"\n")

    def test_invalid_in_both_readers(self):
        for row in verify.INVALID:
            with self.subTest(row=row):
                self.assertRaises(ValueError,calendar_check.replay,row)

    def test_lock_removed(self):
        original = verify.code
        with patch.object(verify, "code", lambda module: original(module).replace(" := neither"," := never_both")):
            self.assertRaisesRegex(ValueError,"statement inventory",verify.inventory)

    def test_extra_import(self):
        original = verify.code
        with patch.object(verify, "code", lambda module: original(module) + "\nimport Lean\n"):
            self.assertRaisesRegex(ValueError,"Import",verify.inventory)

    def test_assumed_result(self):
        original = verify.code
        with patch.object(verify, "code", lambda module: original(module).replace("  omega","  sorry",1)):
            self.assertRaisesRegex(ValueError,"proof shortcut",verify.inventory)
