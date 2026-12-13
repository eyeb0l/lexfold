"""Run with Python 3.11+ and the standard library. No network access needed."""

import gzip
import hashlib
import json
import unittest
from pathlib import Path
from xml.etree import ElementTree

if __package__:
    from .eligibility import counts
else:
    from eligibility import counts


class CountTests(unittest.TestCase):
    def test_boundaries(self):
        cases = {
            # (flats, qualifying, members) -> (premises, membership, enough)
            (0, 0, 0): (False, True, False),
            (1, 1, 1): (False, True, False),
            (2, 1, 1): (False, True, False),
            (2, 2, 1): (True, False, False),
            (2, 2, 2): (True, True, True),
            (3, 2, 2): (True, True, True),
            (4, 2, 2): (False, True, True),
            (5, 2, 2): (False, True, False),
            (5, 3, 3): (False, True, True),
            (5, 4, 2): (True, False, False),
            (5, 4, 3): (True, True, True),
            (6, 4, 2): (True, False, False),
            (6, 4, 3): (True, True, True),
        }
        for inputs, (premises, membership, enough) in cases.items():
            with self.subTest(inputs=inputs):
                result = counts(*inputs)
                self.assertEqual(
                    result, dict(premises=premises, membership=membership, enough=enough)
                )
                self.assertTrue(all(type(value) is bool for value in result.values()))

    def test_all_counts_through_64_flats(self):
        differences = set()
        for f in range(65):
            half = (f + 1) // 2
            two_thirds = f - f // 3
            for q in range(f + 1):
                for m in range(q + 1):
                    result = counts(f, q, m)
                    expected = {
                        "premises": q >= max(2, two_thirds),
                        "membership": m >= (q if q == 2 else half),
                        "enough": m >= max(2, half),
                    }
                    self.assertEqual(result, expected, (f, q, m))
                    if result["membership"] != result["enough"]:
                        self.assertFalse(result["premises"])
                        self.assertTrue(result["membership"])
                        differences.add((f, q, m))
        self.assertEqual(
            differences,
            {(0, 0, 0), (1, 1, 1), (2, 1, 1)} | {(f, 2, 2) for f in range(5, 65)},
        )

    def test_large_odd_building(self):
        k = 10**400
        f, q, m = 6 * k + 1, 4 * k + 1, 3 * k + 1
        self.assertTrue(all(counts(f, q, m).values()))
        self.assertFalse(counts(f, q - 1, m)["premises"])
        self.assertFalse(counts(f, q, m - 1)["membership"])
        self.assertFalse(counts(f, q, m - 1)["enough"])

    def test_outside_domain(self):
        for inputs in [(-1, 0, 0), (3, -1, 0), (3, 1, -1), (1, 2, 0), (3, 1, 2)]:
            with self.assertRaises(ValueError):
                counts(*inputs)
        for inputs in [(2.0, 2, 2), (2, "2", 2), (2, 2, True)]:
            with self.assertRaises(TypeError):
                counts(*inputs)


class EvidenceTests(unittest.TestCase):
    def test_dated_counts_text(self):
        evidence = Path(__file__).resolve().parents[1] / "evidence"
        manifest = json.loads((evidence / "manifest.json").read_text(encoding="utf-8"))
        sections = ("72", "79", "81")
        texts = {}
        for date in ("2020-03-23", "2022-01-21", "2025-01-01", "2026-12-01"):
            key = f"ukpga/2002/15/part/2/chapter/1/{date}"
            record = manifest[key]
            raw = gzip.decompress((evidence / record["file"]).read_bytes())
            self.assertEqual(hashlib.sha256(raw).hexdigest(), record["sha256"], date)
            root = ElementTree.fromstring(raw)
            self.assertEqual(
                root.findtext(".//{*}identifier"), f"http://www.legislation.gov.uk/{key}"
            )
            for section in sections:
                node = root.find(f".//*[@id='section-{section}']")
                self.assertIsNotNone(node, (date, section))
                content = tuple(node.itertext())
                self.assertEqual(content, texts.setdefault(section, content), (date, section))


if __name__ == "__main__":
    unittest.main()
