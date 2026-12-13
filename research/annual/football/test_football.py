"""Mutate retained readings in memory, leaving the archive untouched."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("football_replay", HERE / "verify.py")
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


class TraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.metadata, cls.catalogue, _ = audit.sources()
        cls.blocks = json.loads((HERE / "transcription.json").read_bytes())["blocks"]

    def passage(self, stage):
        root = audit.edition(stage, self.data[stage])
        return root, audit.Passage(root, stage)

    def test_recorded_article(self):
        result = audit.replay()
        self.assertEqual(result, json.loads((HERE / "results.json").read_bytes()))
        self.assertEqual([51] * 4, [len(x["fragments"]) for x in result["editions"]])
        self.assertEqual(len({*result["bill_guids"].values()}), len(result["bill_guids"]))

    def test_follow_both_changed_numbers(self):
        expected = [
            ["sched_2__para_16__subpara_5", "this paragraph", "sched_2__para_29"],
            ["sched_2__para_17__subpara_5", "this paragraph", "sched_2__para_31"],
            ["schedule-2-paragraph-17-5", "this paragraph", "schedule-2-paragraph-31"],
        ]
        observed = [stage["fragments"][1] for stage in audit.replay()["editions"]]
        self.assertEqual(observed, [expected[0], *expected])
        self.assertEqual(audit.move("2/160/5", 82), "2/160/5")
        self.assertEqual(audit.move("9/16", 82), "9/16")

    def test_schedule_matrix_and_home_ground(self):
        rows = audit.replay()["editions"][-1]["fragments"]
        self.assertEqual([r[2] for r in rows[20:26]], [
            "section-45-2", "section-45-2-b", "section-45",
            "section-46-2", "section-46-2-b", "section-45",
        ])
        matrix = {}
        for source, label, target in rows[27:]:
            matrix.setdefault(source[-1], []).append(target.split("-")[1])
        self.assertEqual({k: "".join(v) for k, v in matrix.items()},
                         dict(a="77", b="99777", c="7777", d="9777", e="7777", f="777", g="77"))
        for start in (0, 10):
            self.assertTrue(all(row[2].startswith("schedule-2-paragraph-31") for row in rows[start:start+7]))
            self.assertTrue(all(row[2].startswith("section-82") for row in rows[start+7:start+10]))

    def test_bill_href_valid_but_points_elsewhere(self):
        _, book = self.passage(82)
        ref = next(book.find("2/16/5").iter(book.link))
        # Change both components coherently to the Board paragraph.
        ref.set("href", "#sched_2__para_17")
        ref.set(audit.UK + "targetGuid", audit.BOARD)
        with self.assertRaisesRegex(ValueError, "Bill target"):
            book.inspect(self.blocks)

    def test_bill_target_guid_and_class(self):
        for stage in (41, 59, 82):
            with self.subTest(stage=stage):
                _, book = self.passage(stage)
                ref = next(book.find("2/16/5").iter(book.link))
                tag = book.parents[ref] if book.html else ref
                attr = "data-uk-targetguid" if book.html else audit.UK + "targetGuid"
                tag.set(attr, audit.BOARD)
                with self.assertRaisesRegex(ValueError, "target GUID"):
                    book.inspect(self.blocks)
                tag.set(attr, audit.PANEL)
                tag.set("class", "unresolved")
                with self.assertRaisesRegex(ValueError, "class at"):
                    book.inspect(self.blocks)

    def test_source_identity_drift_despite_identical_links(self):
        root, book = self.passage(82)
        book.find("2/16/5").set("GUID", "_9ee390fd-682a-4c76-98b7-ac33a2f66d8c")
        changed = {**self.data, 82: ET.tostring(root)}
        with self.assertRaisesRegex(ValueError, "changed between prints"):
            audit.compare(self.blocks, changed, self.metadata, self.catalogue)

    def test_existing_alternative_is_not_the_observation(self):
        _, book = self.passage("Act")
        link = list(book.find("9/7/2/b").iter(book.link))[2]
        alternative = book.find("9/2/2/c")
        link.set("Ref", alternative.get("id"))
        for key in ("IdURI", "DocumentURI"):
            link.set(key, alternative.get(key))
        with self.assertRaisesRegex(ValueError, "Act target"):
            book.inspect(self.blocks)

    def test_act_uri_conflicts_even_when_ref_matches(self):
        for attr in ("DocumentURI", "IdURI"):
            with self.subTest(attr=attr):
                _, book = self.passage("Act")
                last = list(book.find("s46/3").iter(book.link))[-1]
                last.set(attr, book.find("s46").get(attr))
                with self.assertRaisesRegex(ValueError, attr):
                    book.inspect(self.blocks)

    def test_wrong_physical_parent_with_same_identifiers(self):
        root, book = self.passage("Act")
        child = book.find("7/2/2/c")
        book.parents[child].remove(child)
        book.find("9/2/2").append(child)
        with self.assertRaisesRegex(ValueError, "wrong enclosing"):
            audit.Passage(root, "Act").inspect(self.blocks)

    def test_duplicate_and_missing_destination(self):
        for duplicate in (True, False):
            with self.subTest(duplicate=duplicate):
                root, book = self.passage(41)
                destination = book.find("7/2/2/g")
                if duplicate:
                    book.parents[destination].append(deepcopy(destination))
                else:
                    book.parents[destination].remove(destination)
                with self.assertRaisesRegex(ValueError, "missing or duplicate address"):
                    audit.Passage(root, 41).inspect(self.blocks)

    def test_duplicate_guid_at_different_address(self):
        root, book = self.passage(41)
        book.find("s46").set("GUID", audit.PANEL)
        with self.assertRaisesRegex(ValueError, "duplicate GUID"):
            audit.Passage(root, 41).inspect(self.blocks)

    def test_unchanged_id_incorrect_printed_number(self):
        _, book = self.passage(82)
        book.find("2/29")[0].text = "29"
        with self.assertRaisesRegex(ValueError, "printed number"):
            book.inspect(self.blocks)

    def test_lost_repetition(self):
        _, book = self.passage("Act")
        start = next(book.find("2/16/7").iter(book.link))
        book.parents[start].remove(start)
        with self.assertRaisesRegex(ValueError, "fragment count"):
            book.inspect(self.blocks)

    def test_new_alternative_letter(self):
        root, book = self.passage("Act")
        extra = deepcopy(book.find("9/2/2/d"))
        extra.set("id", "schedule-9-paragraph-2-2-g")
        extra[0].text = "g"
        book.find("9/2/2").append(extra)
        with self.assertRaisesRegex(ValueError, "unexpected Schedule 9"):
            audit.Passage(root, "Act").inspect(self.blocks)

    def test_missing_governing_words(self):
        _, book = self.passage(41)
        next(book.find("9/7/2").iter(book.link)).text = "Schedule 9"
        with self.assertRaisesRegex(ValueError, "context at 9/7/2"):
            book.inspect(self.blocks)

    def test_source_position_and_label(self):
        for index, new in ((0, "2/16/6"), (1, "that paragraph")):
            with self.subTest(index=index):
                _, book = self.passage(59)
                altered = deepcopy(self.blocks)
                altered["2/16"][1][index] = new
                with self.assertRaisesRegex(ValueError, "source or label"):
                    book.inspect(altered)

    def test_switch_catalogue_and_xml_dates(self):
        root, _ = self.passage(82)
        catalogue = deepcopy(self.catalogue["publications"])
        entry = next(p for p in catalogue if p["id"] == 59797)
        entry["displayDate"] = "2025-03-18T00:00:00"
        with self.assertRaisesRegex(ValueError, "display date"):
            audit.timeline(82, root, catalogue, self.metadata[82])
        date = next(x for x in root.iter(audit.AKN + "FRBRdate") if x.get("name") == "published")
        date.set("date", "2025-03-17T15:39:41Z")
        with self.assertRaisesRegex(ValueError, "XML publication date"):
            audit.timeline(82, root, self.catalogue["publications"], self.metadata[82])

    def test_extract_digest(self):
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            audit.read(audit.STORE / "5901041.xml.gz", "0" * 64)


if __name__ == "__main__":
    unittest.main()
