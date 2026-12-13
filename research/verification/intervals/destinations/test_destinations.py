"""Controls for following editorial links rather than inferring their destinations."""
from collections import Counter
from copy import deepcopy
import json
import unittest

import verify_destinations as v


def read(path):
    return json.loads(path.read_bytes())


class Destinations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = v.replay()
        cls.manifest = read(v.EVIDENCE / "manifest.json")
        cls.responses, cls.docs = v.captures(v.EVIDENCE, cls.manifest)

    def test_primary_counts_with_a_fresh_split_by_address(self):
        self.assertEqual(json.dumps(self.data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                         (v.HERE / "results.json").read_text())
        rows = self.data["rows"]
        self.assertEqual(len({r["host"] for r in rows}), 35)
        self.assertEqual(len({r["host"].split("#")[0] for r in rows}), 17)
        self.assertEqual(len({r["requested"] for r in rows}), 10)
        self.assertEqual(sum(r["printed"] == r["encoded"] for r in rows), 7)
        self.assertEqual(Counter(r["mode"] for r in rows), {"whole": 2, "fragment": 32, "missing": 1})
        self.assertEqual(sum(r["final"] == r["requested"] for r in rows), 0)
        self.assertEqual({r["printed"] for r in rows if r["result"] == "lead"}, {"s. 24(14)"})
        self.assertEqual({r["printed"] for r in rows if r["result"] == "missing"}, {"Sch. 8 para. 17(1)"})

    def test_matching_markers_are_local_to_their_instrument(self):
        notes = [r for r in self.data["rows"] if r["printed"] == "Sch. 7 para. 17"]
        self.assertEqual([r["subject"] for r in notes], ["S. 209(6)"])
        # One link ends at a paragraph rather than a fragment. It is still the wrong one.
        self.assertIn("178 insert", notes[0]["reached"][0])
        self.assertIn("209", notes[0]["enacted"]["instruction"][0])
        self.assertEqual(notes[0]["mode"], "whole")
        self.assertEqual(notes[0]["result"], "other")

    def test_two_different_deletions_from_the_same_paragraph(self):
        pair = [r for r in self.data["rows"] if r["subject"] == "Sch. 4A para. 1(1)"]
        self.assertEqual([r["result"] for r in pair], ["same", "other"])
        self.assertEqual(pair[0]["final"], pair[1]["final"])
        self.assertNotEqual(pair[0]["enacted"]["instruction"], pair[1]["enacted"]["instruction"])

    def test_introductory_words_and_actual_substitution(self):
        note, = [r for r in self.data["rows"] if r["subject"] == "s. 142(3)"]
        opening, change = note["enacted"]["instruction"]
        self.assertIn("subsections (13) and (14)", opening)
        self.assertIn("for “32%” substitute “37%”", change)
        self.assertEqual(v.normalise(note["reached"][0]), opening)

    def test_enclosing_destination_with_missing_or_repeated_fragment(self):
        row = deepcopy(self.manifest["25.html"])
        doc = deepcopy(self.docs[row["url"]])
        marker = "schedule-2-paragraph-19-b"
        item = doc.find(".//*[@id='" + marker + "']")
        item.set("id", marker + "-absent")
        self.assertEqual(v.landing(row, doc, marker), ("absent", []))
        item.set("id", marker)
        doc.append(deepcopy(item))
        with self.assertRaisesRegex(ValueError, "Ambiguous fragment"):
            v.landing(row, doc, marker)

    def test_neighbouring_fragment_cannot_stand_in_for_selected_one(self):
        row = deepcopy(self.manifest["25.html"])
        row["effective"] = row["effective"][:-1] + "c"
        with self.assertRaisesRegex(ValueError, "Fragment moved"):
            v.landing(row, self.docs[row["url"]], "schedule-2-paragraph-19-b")

    def test_preserving_success_count_cannot_hide_an_exchange(self):
        row = deepcopy(self.manifest["25.html"])
        row["chain"][1]["url"] = self.manifest["26.html"]["chain"][1]["url"]
        with self.assertRaisesRegex(ValueError, "First redirect"):
            v.chain(row)

    def test_final_http_result_must_be_recorded(self):
        original = self.manifest["30.html"]
        self.assertEqual(original["http"], 404)
        bad = deepcopy(original)
        bad["http"] = 200
        with self.assertRaisesRegex(ValueError, "Inconsistent final"):
            v.chain(bad)

    def test_missing_identity_despite_a_matching_digest(self):
        rec = deepcopy(self.manifest["4.html"])
        rec["effective"] = rec["effective"].replace("/114/", "/142/")
        with self.assertRaisesRegex(ValueError, "Page identity"):
            v.parse_page(v.EVIDENCE / rec["file"], rec)

    def test_three_checks_on_the_four_tax_notes(self):
        controls = self.data["controls"]
        for key in ("affected", "instruction"):
            self.assertEqual("".join(c[key]["suffix"] for c in controls), "acbd")
        self.assertEqual([r["affected"]["http"] for r in controls], [200, 200, 200, 404])
        self.assertEqual([r["instruction"]["http"] for r in controls], [200] * 4)
        self.assertIn("benefit of the van", controls[1]["affected"]["wording"][0])
        self.assertIn("fuel provided for the car", controls[2]["affected"]["wording"][0])

    def test_moving_both_links_preserves_the_two_columns_but_changes_the_claim(self):
        first, second = self.data["controls"][1:3]
        page = deepcopy(self.docs[self.manifest["4.html"]["url"]])
        def links(row):
            return v.matching(page.find(".//*[@id='commentary-" + row["note"] + "']"), "LegCitation")
        for a, b in zip(links(first), links(second), strict=True):
            u = a.get("href")
            a.set("href", b.get("href"))
            b.set("href", u)
        self.assertEqual({a.get("href")[-1] for a in (links(first)[0], links(second)[0])}, {"b", "c"})
        with self.assertRaisesRegex(ValueError, "supplied address moved"):
            v.observation(page, first["note"], first["label"], first["instruction"]["link"])

    def test_standalone_section_wrong_act_and_changed_edition(self):
        self.assertEqual(v.location("s. 24(14)"), "section-24-14")
        for unknown in ["Sch. 7 paras. 11–18", "s. 24(14)(i)", "Sch. 1 para. 12(a)-(b)"]:
            with self.assertRaisesRegex(ValueError, "Cannot parse"):
                v.location(unknown)
        with self.assertRaisesRegex(ValueError, "as enacted"):
            v.enacted(v.HOST + "/id/ukpga/2003/1/section/24/14", "s. 24(14)", self.docs)

    def test_digest_is_checked_before_identifier_extraction(self):
        with self.assertRaisesRegex(ValueError, "Source changed"):
            v.sealed(v.EVIDENCE / "15.html.gz", self.manifest["16.html"]["sha256"])


if __name__ == "__main__":
    unittest.main()
