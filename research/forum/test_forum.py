"""Positive and damaged-input cases for the public forum comparison. No network."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import verify
import replay


class Forum(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixed = verify.read()

    def setUp(self):
        self.record = deepcopy(self.fixed)
        self.docs = self.record["sources"]["documents"]
        self.pages = self.record["sources"]["html"]
        self.findings = self.record["findings"]
        self.result = self.findings["comparison"]

    def test_frame(self):
        counts = self.findings["screen"]
        self.assertEqual((counts["pages"], counts["distinct"]), (158, 146))
        self.assertEqual(counts["series"]["2026"]["gaps"], [9])
        self.assertEqual(counts["england_wales"], dict(citations=48, occurrences=134))
        self.assertEqual(len(counts["repeated"]), 10)
        self.assertEqual([k for k, v in counts["repeated"].items() if v["bodies"] > 1],
                         ["[2025] UKPC 3"])
        self.assertEqual(counts["probes"]["willers"]["citations"],
                         ["[2024] UKPC 1", "[2024] UKPC 16", "[2025] UKPC 34"])

    def test_citation_forms(self):
        errors = self.result["checks"]
        self.assertEqual(errors["mentions Willers"]["extra"], ["broad", "malice"])
        self.assertEqual(errors["cites [2016] UKSC 44"], dict(extra=[], missed=[]))
        self.assertEqual(errors["cites [2016] UKSC 44 or [2018] AC 843"]["extra"], ["broad"])
        self.assertEqual(self.result["witnesses"], {
            "direction_despite_dismissal": ["sian"],
            "request_without_direction": ["broad"],
            "request_with_direction": ["second"],
            "direction_despite_uncertain_precedent": ["second"]})

    def test_minimum_by_enumeration(self):
        cases = [self.docs[k] for k in self.result["board_readings"]]
        key = lambda d: (d["date"], d["origin"], tuple(d["panel"]), d["parties_sha256"])
        groups = sorted(set(key(d) for d in cases))
        self.assertEqual(len(groups), 7)
        losses = [sum(d["direction"] != labels[groups.index(key(d))] for d in cases)
                  for labels in product((True, False), repeat=len(groups))]
        self.assertEqual(min(losses), self.result["least_errors_on_those_fields"])
        self.assertEqual(min(losses), 1)

    def test_time(self):
        self.assertEqual(verify.dated(self.docs, "2024-11-26")["records"], [])
        self.assertEqual(verify.dated(self.docs, "2025-01-01")["records"], ["picken"])
        self.assertEqual(verify.dated(self.docs, "2025-02-07")["records"], ["picken", "aabar", "cross"])
        self.assertFalse(verify.dated(self.docs, "2025-07-23")["shareholder_direction"])
        self.assertTrue(verify.dated(self.docs, "2025-07-24")["shareholder_direction"])
        self.assertNotIn("return", verify.dated(self.docs, "2026-04-15")["records"])
        self.assertIn("return", verify.dated(self.docs, "2026-04-16")["records"])

    def test_moved_permission_decision(self):
        self.docs["aabar"]["date"] = "2025-07-24"
        with self.assertRaisesRegex(ValueError, "permission records"):
            verify.verify(self.record)

    def test_other_judge(self):
        self.docs["first"]["panel"][1] = "Lord Hodge"
        with self.assertRaisesRegex(ValueError, "two covers"):
            verify.verify(self.record)

    def test_backdated_lecture(self):
        self.docs["lecture"]["date"] = "2016-07-20"
        with self.assertRaisesRegex(ValueError, "publication date"):
            verify.verify(self.record)

    def test_missing_control(self):
        del self.docs["broad"]
        with self.assertRaisesRegex(ValueError, "controls"):
            verify.verify(self.record)

    def test_forged_legal_label_with_rebuilt_findings(self):
        self.docs["first"]["direction"] = True
        self.record["findings"] = verify.calculate(self.record["sources"])
        with self.assertRaisesRegex(ValueError, "sources or readings"):
            verify.verify(self.record)

    def test_wrong_page(self):
        self.docs["sian"]["pins"][-1]["page"] += 1
        with self.assertRaisesRegex(ValueError, "PDF locator"):
            verify.verify(self.record)

    def test_wrong_paragraph(self):
        page = "15. A party asked.\n16. The court decided."
        self.assertNotIn("decided", replay.pin_text(page, "15"))
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            replay.pin_text(page + "\n15. Nested quotation.", "15")
        with self.assertRaisesRegex(ValueError, "Missing"):
            replay.pin_text(page, "17")
        self.assertEqual(replay.pin_text("4.8 One.\n4.9 Two.", "4.8"), "One.")

    def test_suffix_missing(self):
        self.pages.remove(next(p for p in self.pages if p["url"].endswith("-a")))
        with self.assertRaisesRegex(ValueError, "sources or readings"):
            verify.verify(self.record)

    def test_conflicting_repeat(self):
        next(p for p in self.pages if p["citation"] == "[2025] UKPC 3")["traces"]["willers"] = 1
        with self.assertRaisesRegex(ValueError, "Inconsistent repeated judgment"):
            verify.verify(self.record)

    def test_repeated_url(self):
        self.pages.append(deepcopy(self.pages[0]))
        with self.assertRaisesRegex(ValueError, "Repeated URL"):
            verify.verify(self.record)

    def test_wrong_note(self):
        self.docs["second"]["note1"]["traces"]["jardine strategic"] -= 1
        with self.assertRaisesRegex(ValueError, "Unexplained PDF"):
            verify.verify(self.record)

    def test_changed_results(self):
        self.result["express"].append("suisse")
        with self.assertRaisesRegex(ValueError, "Findings changed"):
            verify.verify(self.record)

    def test_article_only(self):
        raw = b"""<p>Willers</p><article>
             <p id="case-id">JCPC/2025/0001</p>
             <p id="judgment-date">14 March 2025</p>
             <p id="neutral-citation-number">[2025] UKPC 13</p>
             <h3 id="judgment-details">Judgment details</h3>
             <p>England &amp; Wales</p><p>[2016] UKSC <b>44</b>.</p>
             <p>[2016] UKSC 440. Willersley.</p><script>Willers</script></article>"""
        self.assertEqual(verify.hits(replay.projection(raw)),
                         {"england & wales": 1, "2016 uksc 44": 1})
        with self.assertRaisesRegex(ValueError, "markup"):
            replay.projection(raw.replace(b"judgment-details", b"summary"))

    def test_published_links(self):
        links = {v["url"]: v for v in [self.record["sources"]["index"], *self.docs.values()]}
        manual = "https://caselaw.nationalarchives.gov.uk/ewca/civ/2022/1312"
        essay = (verify.HERE / "essay.md").read_text(encoding="utf-8")
        self.assertIn(manual, essay)
        self.assertNotIn(manual, links)
        for link in re.findall(r"\]\((https://[^()\s]+)\)", essay):
            url, _, page = link.partition("#page=")
            if url != manual:
                self.assertIn(url, links)
                if page:
                    self.assertIn(int(page), {p["page"] for p in links[url]["pins"]})

    def test_source_replay_rejects_changed_bytes(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)
            (dest / "sitemap.xml").write_text("<urlset/>", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "bytes changed"):
                replay.replay(self.record["sources"], dest, strict=True)
            with self.assertRaisesRegex(ValueError, "sitemap"):
                replay.replay(self.record["sources"], dest)
            with patch.object(replay, "download", side_effect=AssertionError("Unexpected network")):
                with self.assertRaisesRegex(ValueError, "empty directory"):
                    replay.replay(self.record["sources"], dest, fetch=True)

    def test_which_cover_fields_change(self):
        sample = ("Privy Council Appeal No 0009 of 2024 JUDGMENT X v Y (Bermuda) "
                  "From Court A before Lord X Lady Y JUDGMENT GIVEN ON "
                  "24 July 2025 Heard on 5 March 2025")
        other = sample.replace("0009", "0077").replace("Y (Bermuda)", "Y No 2 (Bermuda)")
        key = lambda s: replay.cover(s)["parties_sha256"]
        self.assertEqual(key(sample), key(other))
        self.assertNotEqual(key(sample), key(other.replace("X v Y", "Y v X")))
        with self.assertRaisesRegex(ValueError, "sequel"):
            replay.cover(other.replace("No 2 ", ""))

    def test_bad_index(self):
        prefix = verify.PREFIX
        def sitemap(slugs):
            child = "".join(f"<url><loc>{prefix}{slug}</loc></url>" for slug in slugs)
            return f"<urlset>{child}</urlset>".encode()
        slug = "jcpc-2025-0065-a"
        self.assertEqual(replay.listing(sitemap([slug])), [prefix + slug])
        for names in ([], [slug, slug], [slug + "-new"]):
            with self.assertRaisesRegex(ValueError, "sitemap"):
                replay.listing(sitemap(names))


if __name__ == "__main__":
    unittest.main()
