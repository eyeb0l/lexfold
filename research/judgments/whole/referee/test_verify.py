"""Mutation tests against copies only. No downloads or private files required."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

if __package__:
    from . import verify
else:
    import verify


class RegisterTests(unittest.TestCase):
    def setUp(self):
        self.rows = verify.read_results()
        self.report = (verify.HERE / "README.md").read_text(encoding="utf-8")

    def test_current_register(self):
        verify.verify(self.rows)
        verify.check_report(self.rows, self.report)
        self.assertEqual(Counter(r["selection"] for r in self.rows),
                         {"different": 5, "both open": 5, "disjoint yes": 2})
        self.assertEqual(Counter(r["answer"] for r in self.rows),
                         {"yes": 7, "open": 4, "none": 1})

    def test_missing_pair(self):
        with self.assertRaisesRegex(ValueError, "selected citations"):
            verify.verify(self.rows[:-1])

    def test_duplicate_replacing_another_pair(self):
        self.rows[1] = self.rows[0]
        with self.assertRaisesRegex(ValueError, "selected citations"):
            verify.verify(self.rows)

    def test_disjoint_means_no_shared_pin(self):
        web = {"answer": "yes", "pin": [31, 45]}
        paper = {"answer": "yes", "pin": [22, 45]}
        self.assertIsNone(verify.selection(web, paper))
        paper["pin"] = [22]
        self.assertEqual(verify.selection(web, paper), "disjoint yes")
        web["answer"] = paper["answer"] = "none"
        self.assertIsNone(verify.selection(web, paper))

    def test_mislabelled_selection(self):
        self.rows[0]["selection"] = "both open"
        with self.assertRaisesRegex(ValueError, "wrong group"):
            verify.verify(self.rows)

    def test_edited_original(self):
        for arm, key, change in (("web", "reason", "Changed"), ("paper", "page", 8),
                                 ("web", "pin", [80]), ("paper", "answer", "yes")):
            with self.subTest(arm=arm, key=key):
                rows = verify.read_results()
                rows[0][arm][key] = change
                with self.assertRaisesRegex(ValueError, f"changed {arm} record"):
                    verify.verify(rows)

    def test_blank_explanation(self):
        self.rows[0]["doubt"] = " "
        with self.assertRaisesRegex(ValueError, "missing doubt"):
            verify.verify(self.rows)

    def test_foreign_html(self):
        self.rows[0]["html"] = self.rows[1]["html"]
        with self.assertRaisesRegex(ValueError, "source link"):
            verify.verify(self.rows)

    def test_replaced_supplement(self):
        self.rows[2]["additional"] = self.rows[3]["additional"]
        with self.assertRaisesRegex(ValueError, "source link"):
            verify.verify(self.rows)

    def test_gatwick_page_start_misses_subparagraph(self):
        link = next(link for link in self.rows[-1]["links"] if 61 in link["pin"])
        link["url"] = link["url"].replace("#page=19", "#page=18")
        with self.assertRaisesRegex(ValueError, "PDF links"):
            verify.verify(self.rows)

    def test_moved_pin_and_relabelled_link(self):
        self.rows[0]["pin"][0] = 52
        self.rows[0]["links"][0]["pin"][0] = 52
        with self.assertRaisesRegex(ValueError, "pinpoints"):
            verify.verify(self.rows)

    def test_report_link_to_another_page(self):
        report = self.report.replace("Tesco ¶80", "Tesco ¶81")
        with self.assertRaisesRegex(ValueError, "report pinpoint"):
            verify.check_report(self.rows, report)

    def test_report_classification_drift(self):
        self.rows[0]["answer"] = "none"
        with self.assertRaisesRegex(ValueError, "report classification"):
            verify.check_report(self.rows, self.report)

    def test_duplicate_json_key(self):
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            verify.unique_keys([("citation", "1"), ("citation", "2")])

    def test_archive_digest_and_number(self):
        with TemporaryDirectory(prefix="lexfold-referee.", dir="/tmp") as directory:
            court = Path(directory)
            sources = {}
            for arm, folder in verify.ARMS.items():
                (court / folder).mkdir()
                raw = b"<p>42. A passage.</p>" if arm == "web" else b"%PDF-fixture"
                (court / folder / "case").write_bytes(raw)
                sources[arm] = {"file": "case", "sha256": sha256(raw).hexdigest()}
            verify.check_archives(court, sources, [42], "fixture")
            with self.assertRaisesRegex(ValueError, "absent HTML paragraphs"):
                verify.check_archives(court, sources, [43], "fixture")
            (court / "editions" / "case").write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "Digest mismatch"):
                verify.check_archives(court, sources, [42], "fixture")


if __name__ == "__main__":
    unittest.main()
