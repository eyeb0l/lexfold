"""Controls for provenance, the two directions, the OCR record and the example bindings."""
from copy import deepcopy
import unittest

import verify_contribution as v
import witnesses as w


class Sources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observed = w.load(w.HERE / "observations.json", v.OBSERVATIONS)
        cls.sources = w.load(w.HERE / "sources.json", v.SOURCES)
        cls.manifest, cls.docs = w.packet(w.HERE / "statutes")
        book = w.load(w.HERE.parent / "finder/results.json", v.FINDER)
        cls.pages = next(b for b in book["records"] if b["citation"] == w.CITE)
        cls.case = next(c for c in w.cohort() if c["html"]["citation"] == w.CITE)
        records = w.load(w.HERE.parent / "follow/results.json", v.READINGS)["rows"]
        cls.rows = {k: r for k, r in records.items() if k.startswith("25.21.264.")}
        cls.examples = w.load(w.HERE / "model/results.json", v.MODEL)["examples"]

    def paper(self, obs, sources=None):
        return v.page_controls(self.manifest, self.sources if sources is None else sources, self.docs, obs)

    def opinion(self, obs, rows=None, pages=None):
        return v.cross_references(rows if rows is not None else self.rows, obs, self.sources,
                                  self.case, self.pages if pages is None else pages)

    def test_archive_has_actual_page_bytes(self):
        self.assertEqual(set(self.docs), {"1.pdf", "2.pdf", "3.pdf", "4.html", "5.html", "6.pdf", "7.pdf"})
        for name, data in self.docs.items():
            if name.endswith(".pdf"):
                self.assertTrue(data.startswith(b"%PDF-"))
        self.assertIn("makesoragreestomake", w.subsection(self.docs["4.html"], "section-10-4"))
        self.assertNotIn("inbonafidesettlement", w.subsection(self.docs["5.html"], "section-1-1"))

    def test_swapping_receipts_fails(self):
        sources = deepcopy(self.sources)
        sources["commission"]["receipt"] = "1.pdf"
        with self.assertRaises(ValueError):
            self.paper(self.observed, sources)

    def test_similar_passages_in_different_jurisdictions(self):
        data = self.paper(self.observed)
        p, q = data["pages"]["replacement"], data["pages"]["northern"]
        self.assertEqual(p["sha256"], q["sha256"])
        self.assertEqual((p["page"], q["page"]), (9, 8))
        self.assertEqual(data["shared_suffix"], 318)
        obs = deepcopy(self.observed)
        x = obs["scans"]["passages"]
        x["replacement"], x["northern"] = x["northern"], x["replacement"]
        with self.assertRaisesRegex(ValueError, "jurisdiction"):
            self.paper(obs)

    def test_ocr_keeps_all_failures(self):
        self.assertEqual(self.paper(self.observed)["matches"], 9)
        for key, scales in [("northern", [5]), ("replacement", [3, 4])]:
            for s in scales:
                obs = deepcopy(self.observed)
                r = obs["scans"]["passages"][key]["readings"][str(s)]
                self.assertTrue(r["changes"])
                r["changes"] = []
                with self.assertRaisesRegex(ValueError, "Missing difference"):
                    self.paper(obs)

    def test_dropping_resolution(self):
        obs = deepcopy(self.observed)
        obs["scans"]["passages"]["replacement"]["readings"].pop("3")
        with self.assertRaises(ValueError):
            self.paper(obs)

    def test_embedded_text_is_a_separate_measure(self):
        results = self.paper(self.observed)["pages"]
        self.assertEqual([results[k]["embedded"] for k in w.CUTS],
                         ["absent", "differs", "matches", "differs"])
        obs = deepcopy(self.observed)
        obs["text_layer"]["current"]["letter_match"] = True
        with self.assertRaises(ValueError):
            self.paper(obs)

    def test_normalisation_retains_digits_and_letters(self):
        self.assertEqual(w.stream("‘para‐\ngraph (４)’"), "paragraph4")
        self.assertNotEqual(w.stream("para. 228"), w.stream("para. 249"))
        self.assertEqual(w.compare("abc", "abf")["changes"], [[2, 3, "f"]])

    def test_two_identical_directions(self):
        data = self.opinion(self.observed["court"])
        self.assertEqual(data["alternatives"], {"228": 1, "249": 1})
        self.assertEqual([x["full_match"] for x in data["directions"]], [228, 249])

    def test_blanket_replacement(self):
        rows = deepcopy(self.rows)
        for r in rows.values():
            r.update(code="p 249 <", targets=[249], address="249")
        with self.assertRaises(ValueError):
            self.opinion(self.observed["court"], rows)

    def test_altered_reading(self):
        rows = deepcopy(self.rows)
        rows["25.21.264.2"]["challenge"][1] = [228]
        with self.assertRaises(ValueError):
            self.opinion(self.observed["court"], rows)

    def test_another_full_match_breaks_uniqueness(self):
        obs = deepcopy(self.observed["court"])
        obs["html"]["1963"]["228"] = 200
        with self.assertRaises(ValueError):
            self.opinion(obs)

    def test_alternate_pdf_change(self):
        for kind in ("references", "page77"):
            obs = deepcopy(self.observed["court"])
            obs["pages"]["other"][kind] = 1
            with self.assertRaises(ValueError):
                self.opinion(obs)

    def test_limb_on_following_page(self):
        pages = deepcopy(self.pages)
        pages["paragraphs"]["249"]["page"] += 1
        with self.assertRaises(ValueError):
            self.opinion(self.observed["court"], pages=pages)

    def test_date_wrong_but_minimum_unchanged(self):
        ex = deepcopy(self.examples)
        row = next(r for r in ex if r["id"] == "admitted")
        row["payment_only"] = 6
        with self.assertRaises(ValueError):
            v.demonstration(ex)

    def test_false_is_not_day_zero(self):
        ex = deepcopy(self.examples)
        ex[0]["events"][0]["day"] = False
        with self.assertRaises(ValueError):
            v.demonstration(ex)

    def test_public_report(self):
        self.assertEqual(v.report(), w.load(w.HERE / "results.json"))


if __name__ == "__main__":
    unittest.main()
