"""Offline TX-01 checks. No allocation, response or private directory is read."""
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import re
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import field_sheets

BASE = ROOT / "research/fieldwork"


def read(name):
    return (BASE / name).read_text(encoding="utf-8").strip()


def words(text):
    return " ".join(text.split())


def original(text):
    """Independent, deliberately narrow projection of the printed Markdown."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"^\|[ |:-]+\|$|^~~~.*|^`{3}.*", "", text, flags=re.M)
    text = re.sub(r"^(?:[#>]+|-|\d+\.) ", "", text, flags=re.M)
    return words(re.sub(r"_{3,}|[*|`]", "", text))


class Sheet(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.parts = []
        self.in_main = False
        self.feed(html)
        self.close()
        self.text = words("".join(self.parts))

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag == "main":
            self.in_main = True
        if tag not in ("strong", "em", "code", "span"):
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag == "main":
            self.in_main = False
        if tag not in ("strong", "em", "code", "span"):
            self.parts.append(" ")

    def handle_data(self, text):
        if self.in_main:
            self.parts.append(text)

    def attributes(self, tag):
        return [a for t, a in self.tags if t == tag]

    def textboxes(self):
        return [a["aria-label"] for t, a in self.tags if a.get("role") == "textbox"]


class Masters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = field_sheets.documents()
        cls.pages = {key: Sheet(value) for key, value in cls.files.items()}

    def test_unallocated_repeatable_inventory(self):
        names = {"reader/sources.html", "reader/card.html"}
        names.update(f"reader/{f}/{s}.html" for f in "ab"
                     for s in ["intro", *(f + n for n in "123456")])
        names.update(f"staff/{s}.html" for s in ["protocol", "operations", "assessor", "practice"])
        names.update(f"staff/records/{s}.html" for s in
                     ["organiser", "facilitator", "assessor", "adjudicator", "monitor"])
        self.assertEqual(names, set(self.files))
        self.assertEqual(list(self.files.items()), list(field_sheets.documents().items()))
        for name in names:
            self.assertFalse(PurePosixPath(name).is_absolute())
            self.assertNotIn("..", PurePosixPath(name).parts)
            self.assertIsInstance(self.files[name].encode("utf-8"), bytes)

    def test_standalone_offline_masters(self):
        for name, page in self.pages.items():
            with self.subTest(name=name):
                self.assertEqual(page.attributes("html"), [{"lang": "en-GB"}])
                for tag in ("h1", "main", "title"):
                    self.assertEqual(len(page.attributes(tag)), 1)
                self.assertFalse(any(t in {"a", "link", "img", "iframe", "nav", "script", "form", "object"}
                                     or "src" in attrs or "href" in attrs for t, attrs in page.tags))
                self.assertNotRegex(self.files[name], r"https?:|url\(|@import|<\!--")
                self.assertIn("default-src 'none'", self.files[name])
                self.assertIn("@media print", self.files[name])
                self.assertIn('name="viewport"', self.files[name])
                self.assertNotIn("____", page.text)

    def test_each_prompt_matches_the_frozen_master_in_reading_order(self):
        for form in "ab":
            intro, *questions = read(f"form-{form}.md").split("\n## ")
            heading = self.pages[f"reader/{form}/intro.html"]
            self.assertEqual(heading.text, original(intro) + " Packet code")
            self.assertEqual(heading.textboxes(), ["Packet code"])
            self.assertEqual(len(questions), 6)
            for i, question in enumerate(questions, 1):
                ref = f"{form}{i}"
                page = self.pages[f"reader/{form}/{ref}.html"]
                self.assertEqual(page.text.replace(" Packet code ", " "), original(question))
                self.assertEqual(page.textboxes(), ["Packet code", "Decision", "Working and sources",
                                                    "Further working", "Checks needed"])
                self.assertEqual([attrs["class"] for tag, attrs in page.tags
                                  if attrs.get("class") in {"line", "mark"}], ["line"] * 4 + ["mark"])
                self.assertEqual(len(page.attributes("legend")), 1)
                self.assertEqual(len(page.attributes("label")), 3)
                self.assertEqual(page.attributes("input"), [{"type": "checkbox", "autocomplete": "off"}] * 3)

    def test_no_reader_receives_another_prompt_or_a_staff_or_arm_cue(self):
        for name, html in self.files.items():
            if not name.startswith("reader/"):
                continue
            with self.subTest(name=name):
                self.assertNotRegex(html.lower(), r"\b(?:slot|row|allocation|assessor|withheld|group|key|"
                                                  r"premature|monitor|protocol|practice|organiser|staff)\b")
                if name != "reader/card.html":
                    self.assertNotIn("card", html.lower())
                if re.search("/[ab][1-6].html$", name):
                    self.assertEqual(set(re.findall(r"\b[AB][1-6]\b", html)), {PurePosixPath(name).stem.upper()})
                    self.assertNotIn("Confidence, if you wish", html.split('<div class="mark">')[0])
        for ref in ("card", "sources"):
            self.assertEqual(self.pages[f"reader/{ref}.html"].text, original(read(ref + ".md")))

    def test_all_six_protocol_orders_can_be_issued_one_file_at_a_time(self):
        schedule = re.findall(r"^\| \d \| ([1-6 ]+) \|$", read("README.md"), re.M)
        self.assertEqual(tuple(x.replace(" ", "") for x in schedule),
                         ("126354", "231465", "342516", "453621", "564132", "615243"))
        for form in "ab":
            for order in schedule:
                refs = [form + i for i in order.split()]
                prompts = [self.pages[f"reader/{form}/{ref}.html"].text.split()[0] for ref in refs]
                self.assertEqual(prompts, [ref.upper() for ref in refs])

    def test_staff_guides_retain_full_protocol_and_answer_text(self):
        for name in ("protocol", "assessor", "operations", "practice"):
            source = "README.md" if name == "protocol" else name + ".md"
            page = self.pages[f"staff/{name}.html"]
            self.assertEqual(original(read(source)), page.text)
            self.assertFalse(page.textboxes())
            self.assertTrue(all(c["scope"] == "col" for c in page.attributes("th")))
            self.assertEqual(len(page.attributes("table")),
                             len([a for _, a in page.tags if a.get("role") == "region"
                                  and a.get("aria-label") and a.get("tabindex") == "0"]))

    def test_independent_staff_records(self):
        preface, *records = read("records.md").split("\n## ")
        for role, expected_rows, source in zip(["organiser", "facilitator", "assessor", "adjudicator", "monitor"],
                                                [4, 6, 6, 0, 0], records, strict=True):
            page = self.pages[f"staff/records/{role}.html"]
            self.assertEqual(page.text, original(preface + "\n## " + source))
            self.assertEqual(len(page.attributes("h2")), 1)
            self.assertEqual(len(page.attributes("td")), 5 * expected_rows)
            self.assertEqual(len(page.textboxes()), 5 * expected_rows + len(re.findall(r"_{3,}", source)))
            self.assertEqual(len(set(page.textboxes())), len(page.textboxes()))

    def test_changed_masters_cannot_silently_issue_the_same_version(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            for name in ("sources.md", "card.md", "form-a.md", "assurance.json"):
                (path / name).write_bytes((BASE / name).read_bytes())
            # Even if a receipt is regenerated, a duplicated ID cannot displace a file.
            bad = read("form-a.md").replace("## A2", "## A1").encode()
            (path / "form-a.md").write_bytes(bad)
            with patch.object(field_sheets, "MASTERS", path):
                with self.assertRaisesRegex(ValueError, "Changed TX-01 master form-a"):
                    field_sheets.documents()
                register = json.loads(read("assurance.json"))
                register["sha256"]["form-a.md"] = sha256(bad).hexdigest()
                (path / "assurance.json").write_text(json.dumps(register))
                with self.assertRaisesRegex(ValueError, "Wrong prompt for a2"):
                    field_sheets.documents()


if __name__ == "__main__":
    unittest.main()
