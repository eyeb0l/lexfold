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
import field_revision
from editions import check_text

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


class ThirdEdition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        packets = field_revision.kits()
        cls.prepared = packets[field_revision.STUDY_PACK]
        cls.review = packets[field_revision.REVIEW_PACK]
        cls.pages = {name: Sheet(data.decode()) for name, data in cls.prepared.items() if name.endswith(".html")}

    def test_independent_brief(self):
        self.assertEqual(set(self.review), {"brief.md", "return.csv"})
        self.assertFalse(set(self.prepared) & set(self.review))
        brief = self.review["brief.md"].decode()
        files = [row["id"] for row in json.loads(read("v3/cases.json"))["cases"]]
        self.assertEqual(re.findall(r"^## ([AB][1-8])$", brief, re.M), files)
        self.assertEqual(self.review["return.csv"].decode().splitlines()[1:], [k+","*8 for k in files])
        self.assertEqual(len(re.findall("https://www.legislation.gov.uk/", brief)), 4)
        self.assertNotIn("ECFI", brief)
        for file in files:
            doc = self.pages[f"reader/{file[0].lower()}/{file.lower()}.html"]
            text = words(brief.split("## "+file+"\n")[1].split("## ")[0])
            self.assertIn(text, doc.text)

    def test_figures_survive_printing_in_order(self):
        name = "reader/a/a1.html"
        master = self.prepared[name].decode()
        text = self.pages[name].text
        self.assertIn("£4,000", text)
        self.assertIn("£3,000", text)
        check_text(name, master, [text.replace(" ", "\n")])
        swapped = text.replace("£4,000", "£X").replace("£3,000", "£4,000").replace("£X", "£3,000")
        for altered in (text.replace("£4,000", ""), text.replace("£3,000", "£3,001"),
                        swapped, text + "£3,000"):
            with self.assertRaisesRegex(ValueError, "Printed text differs"):
                check_text(name, master, [altered])

    def test_folios_and_section_starts(self):
        html = '<main><h1>First</h1><ol><li>Test</li></ol><h2 class="start">Second</h2></main>'
        pages = ["1/2 TX-01 · Version 3 · Practice First 1. Test", "2/2 TX-01 · Version 3 · Practice Second"]
        check_text("staff/practice.html", html, pages)
        for bad in (pages[::-1], [pages[0].replace("1/2", "2/2"), pages[1]],
                    [pages[0] + "Second", pages[1].replace("Second", "")]):
            with self.assertRaisesRegex(ValueError, "Printed text differs"):
                check_text("staff/practice.html", html, bad)
        check_text("staff/agreement.html", "<main>Terms<h2>Choices</h2></main>", ["Terms", "Choices"])

    def test_isolated_and_repeatable(self):
        self.assertEqual(len(self.pages), 30)
        self.assertEqual(self.prepared, field_revision.kits()[field_revision.STUDY_PACK])
        for name, page in self.pages.items():
            with self.subTest(name=name):
                self.assertEqual(page.attributes("html"), [{"lang": "en-GB"}])
                self.assertFalse(any(tag in {"a", "link", "img", "iframe", "nav", "script", "form", "object"}
                                     or "src" in attrs or "href" in attrs for tag, attrs in page.tags))
                self.assertIn(b"default-src 'none'", self.prepared[name])
                self.assertNotIn(b"Version 2", self.prepared[name])
                self.assertNotIn("____", page.text)
                self.assertNotIn("http", page.text.lower())
                if name.startswith("reader/"):
                    self.assertNotIn("slot", page.text.lower())

    def test_no_routing_or_answers(self):
        readers = {k: v for k, v in self.pages.items() if k.startswith("reader/")}
        self.assertEqual(len(readers), 20)
        for name, page in readers.items():
            if name != "reader/card.html":
                self.assertNotIn("card", page.text.lower())
            if re.search(r"/[ab][1-8]\.html$", name):
                self.assertEqual(set(re.findall(r"\b[AB][1-8]\b", page.text)), {PurePosixPath(name).stem.upper()})
                self.assertIn("TX-01 · v3", page.text)
                self.assertEqual(len(page.attributes("input")), 3)
                self.assertEqual(page.textboxes(), ["Packet code", "Decision", "Working and sources",
                                                    "Further working", "Checks needed"])
                self.assertNotRegex(page.text.lower(), r"\b(hold|key|sheet|unseen|block|guide|claimant|staff)\b")

    def test_staff_records(self):
        for role, cols, rows in (("organiser", 5, 4), ("facilitator", 5, 8), ("assessor", 7, 8)):
            record = self.pages[f"staff/records/{role}.html"]
            self.assertEqual(len(record.attributes("td")), rows * cols)
            self.assertEqual(len(record.textboxes()), len(set(record.textboxes())))
        self.assertEqual(len(self.pages["staff/agreement.html"].textboxes()), 8)

    def test_frozen_documents(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            seal = json.loads(read("v3/seal.json"))
            seal["sha256"] = {"intro.md": seal["sha256"]["intro.md"]}
            seal["results"] = {}
            (path/"seal.json").write_text(json.dumps(seal))
            (path/"intro.md").write_text(read("v3/intro.md").replace("2024–25", "2025–26"))
            with patch.object(field_revision, "SOURCE", path):
                with self.assertRaisesRegex(ValueError, "Changed TX-01 v3 material intro"):
                    field_revision.checked()


if __name__ == "__main__":
    unittest.main()
