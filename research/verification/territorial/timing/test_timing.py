"""Counterexamples constructed in memory, leaving the source captures intact."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

spec = importlib.util.spec_from_file_location("territorial_timing", Path(__file__).with_name("verify.py"))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class TimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = v.load()

    def setUp(self):
        self.roots = deepcopy(self.sources)

    def change(self, source, location, old, new):
        node = v.provision(self.roots[source], location)
        for child in node.iter():
            for attr in ("text", "tail"):
                value = getattr(child, attr)
                if value and old in value:
                    setattr(child, attr, value.replace(old, new, 1))
                    return
        self.fail(f"Missing fixture phrase {old!r} at {source} {location}")

    def rejected(self, message):
        with self.assertRaisesRegex(ValueError, message):
            v.verify(self.roots)

    def test_original(self):
        v.verify(self.roots)

    def test_redirect_with_identical_text(self):
        manifest = json.loads((v.EVIDENCE / "manifest.json").read_bytes())
        manifest["trigger.xml"]["effective"] = manifest["trigger-revised.xml"]["url"]
        with patch.object(v.json, "loads", return_value=manifest):
            with self.assertRaisesRegex(ValueError, "receipt trigger"):
                v.load()

    def test_same_day_with_different_extent(self):
        self.change("gb-start", "regulation-1-4", "18,", "16, 18,")
        self.rejected("extent exceptions")

    def test_both_trigger_copies_weakened(self):
        for name in ("trigger", "trigger-revised"):
            self.change(name, "regulation-1", "all purposes", "some purposes")
        self.rejected("all-purpose trigger")

    def test_same_labels_different_rule(self):
        ref = next(v.provision(self.roots["rule-start"], "regulation-1-1").iter(v.L + "FootnoteRef"))
        ref.set("Ref", "f00008")
        self.rejected("rule cross-reference")

    def test_same_rollout_date_different_period_threshold(self):
        self.change("trigger-order", "article-4-4-a", "begins on or after", "begins after")
        self.rejected("claim and period thresholds")

    def test_claim_date_cannot_replace_period_start(self):
        self.change("trigger-order", "article-4-5", "first day of the period", "date")
        self.rejected("article-4-5")

    def test_different_article_in_same_schedule(self):
        self.change("trigger-order", "schedule-1-paragraph-1", "Article 6", "Article 7")
        self.rejected("schedule-1-paragraph-1")

    def test_no_interim_extension(self):
        self.change("transitional", "regulation-3-3", "may be extended", "may not be extended")
        self.rejected("interim period")

    def test_frontier_worker_interaction(self):
        self.change("final-order", "article-4-4", "omit paragraph (11)", "omit paragraph (10)")
        self.rejected("article-4-4")

    def test_same_date_wrong_schedule(self):
        self.change("final-order", "article-3", "Schedule 1", "Schedule 2")
        self.rejected("article-3")

    def test_qualified_2022_appointment(self):
        for old, new in [
            ("not already in operation.", "not already in operation, for claims only."),
            ("day for the coming", "day for certain claims only for the coming"),
            ("certain claims and awards", "certain claims only"),
        ]:
            with self.subTest(qualification=new):
                self.roots["final-order"] = deepcopy(self.sources["final-order"])
                self.change("final-order", "article-3", old, new)
                self.rejected("residual appointment")

    def test_explanatory_note_cannot_supply_operative_text(self):
        root = self.roots["final-order"]
        notes = root.find(".//" + v.L + "ExplanatoryNotes")
        notes.append(deepcopy(v.provision(root, "article-3")))
        self.change("final-order", "article-3", "30th March 2022", "30th March 2025")
        self.assertIn("30th March 2022", v.words(notes))
        self.rejected("article-3")

    def test_new_saving_would_require_review(self):
        body = self.roots["final-order"].find(".//" + v.L + "Body")
        ET.SubElement(body, v.L + "P1", id="article-6")
        self.rejected("additional 2022")

    def test_metadata_checked_separately(self):
        root = self.roots["uc-power"]
        note = next(c for c in root.iter(v.L + "Commentary") if "27.9.2017" in v.words(c))
        link = next(c for c in note.iter(v.L + "CitationSubRef") if c.get("Operative") == "true")
        link.set("URI", link.get("URI").replace("schedule/1", "schedule/2"))
        self.rejected("article 6 commencement links")

    def test_same_date_other_instrument_in_paye(self):
        root = self.roots["paye"]
        note = next(c for c in root.iter(v.L + "Commentary") if "27.9.2017" in v.words(c))
        link = next(c for c in note.iter(v.L + "CitationSubRef") if c.get("Operative") == "true")
        link.set("URI", link.get("URI").replace("2016/236", "2016/216"))
        self.rejected("PAYE amendment references")

    def test_paye_annotation_on_wrong_effect(self):
        root = self.roots["paye"]
        addition = next(root.iter(v.L + "Addition"))
        addition.set("CommentaryRef", next(root.iter(v.L + "Substitution")).get("CommentaryRef"))
        self.rejected("PAYE note date or effect")


if __name__ == "__main__":
    unittest.main()
