"""Exercise wrong joins, plausible totals and dates, including faults in both exports."""
from copy import deepcopy
import unittest

from extract import HERE, read
import verify as study


class Reuse(unittest.TestCase):
    def setUp(self):
        self.facts = read(HERE/"fields.json")
        self.manifest = read(HERE/"receipts.json")
        self.earlier = read(HERE.parent/"notices.json")
        self.rows = self.facts["records"]

    def analyse(self):
        return study.analyse(self.facts, self.manifest, self.earlier)

    def reject(self, text):
        with self.assertRaisesRegex(ValueError, text):
            self.analyse()

    def test_equal_counts_conceal_two_different_partitions(self):
        east = self.analyse()["east_suffolk"]
        correct = [r["ids"] for r in east["instructions"][1:]]
        by_time = list(east["by_minute"].values())
        self.assertEqual(correct, [["005234-2025", "005238-2025"], ["005237-2025"]])
        self.assertEqual(by_time, [["005234-2025"], ["005237-2025", "005238-2025"]])
        self.assertEqual(east["seconds_apart"], 26)

    def test_link_to_wrong_original_in_same_process(self):
        self.rows["005237-2025"]["xml"]["target"] = "2024/S 000-007526"
        self.reject("Original notice")

    def test_every_publication_in_the_process_counts(self):
        del self.rows["005234-2025"]
        self.reject("Selected notices")

    def test_correction_payload_and_underlying_block_must_both_match(self):
        self.rows["005234-2025"]["xml"]["change_xml_sha256"] = "4"*64
        self.reject("Identical CHANGES")

    def test_invalid_amount_cannot_be_cleaned_up(self):
        row = self.rows["005237-2025"]
        row["ocds"]["change"]["oldValue"]["text"] = row["xml"]["change"]["old"]["text"] = "777245.37"
        self.reject("Earlier values")
        self.earlier["005237-2025"]["old"] = "777245.37"
        self.reject("invalid decimal")

    def test_estimate_is_not_total(self):
        self.rows[study.AWARD]["xml"]["awards"][0]["estimate_gbp"] = "777245.37"
        self.reject("Award versus estimate")

    def test_sorting_by_release_time_rewrites_history(self):
        self.assertGreater(self.rows[study.TENDER]["ocds"]["released"], self.rows[study.AWARD]["ocds"]["released"])
        self.rows[study.TENDER]["ocds"]["released"] = "2024-03-08T12:10:21Z"
        self.reject("Tender release timestamp")

    def test_tender_update_can_amend_an_award(self):
        row = self.rows["005238-2025"]
        self.assertEqual(row["ocds"]["tags"], ["tenderUpdate"])
        self.assertEqual(row["xml"]["target"], "2025/S 000-005205")
        row["ocds"]["change"] = deepcopy(self.rows["005237-2025"]["ocds"]["change"])
        self.reject("Amendment text")

    def test_clock_uses_local_noon(self):
        self.rows["006136-2025"]["ocds"]["change"]["newValue"]["date"] = "2024-04-26T12:00:00Z"
        self.reject("Amendment text")

    def test_other_lot_with_same_title_is_ambiguous(self):
        objects = self.rows[study.BOOTCAMP]["xml"]["objects"]
        objects[1]["title"] = objects[0]["title"]
        self.reject("Work description by title")

    def test_filling_an_absent_lot_link_is_detected(self):
        self.rows[study.BOOTCAMP]["ocds"]["contracts"][0]["lots"] = ["42"]
        self.reject("No award-to-lot link")

    def test_cannot_roll_two_lines_up_to_a_total(self):
        self.earlier["080117-2025"]["variation_gbp"] = 88000
        self.reject("Stated variation")

    def test_deadline_cannot_supply_missing_expiry(self):
        self.rows[study.DPS]["xml"]["dated_end"] = "2027-09-03"
        self.reject("duration and a different deadline")

    def test_two_cutoffs_in_one_replay(self):
        self.manifest["notices"][study.AWARD]["url"] = study.API + study.AWARD
        self.reject("Release identity")


if __name__ == "__main__":
    unittest.main()
