"""Offline integration and corruption checks for the reading edition."""
import sys
import tempfile
import unittest
from collections import Counter
from copy import deepcopy
from itertools import pairwise
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZIP_STORED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import downloads
import ebook
import filing
import library


def text(node):
    return "".join(node.itertext()).strip()


def hrefs(root):
    return [link.get("href") for link in root.findall(".//{*}a")]


def build(directory, chapters):
    """Exercise the publication path without touching the released downloads."""
    registry = {source["url"]: source for source in library.read(ROOT / "data/sources.json")}
    with patch.object(downloads, "DOWNLOAD", directory), patch("socket.socket.connect", side_effect=AssertionError):
        downloads.documents(
            chapters, *library.catalogue(), registry, library.priorities(),
            library.read(ROOT / "data/crosswalks.json"), library.read(ROOT / "data/guide.json"),
        )
    return directory / "report.epub"


class ReadingEdition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.directory = Path(scratch.name)
        cls.chapters = library.articles()
        cls.proposals, cls.drafts, cls.areas, cls.reviews = library.catalogue()
        cls.target = build(cls.directory, cls.chapters)
        cls.original = cls.target.read_bytes()
        with ZipFile(cls.target) as archive:
            cls.book = ET.fromstring(archive.read("EPUB/package.opf"))
            cls.pages = {
                Path(name).stem: ET.fromstring(archive.read(name))
                for name in archive.namelist() if name.endswith(".xhtml")
            }

    def test_repeatable_container_and_metadata(self):
        with tempfile.TemporaryDirectory() as other:
            self.assertEqual(build(Path(other), self.chapters).read_bytes(), self.original)
        with ZipFile(self.target) as archive:
            first = archive.infolist()[0]
            self.assertEqual((first.filename, first.compress_type, first.extra), ("mimetype", ZIP_STORED, b""))
            self.assertEqual(archive.read(first), b"application/epub+zip")
            self.assertIsNone(archive.testzip())
            self.assertEqual(len({item.date_time for item in archive.infolist()}), 1)
            self.assertEqual(set(archive.namelist()), {
                "mimetype", "META-INF/container.xml", "EPUB/book.css", "EPUB/package.opf",
                *(f"EPUB/{key}.xhtml" for key in self.pages),
            })
        metadata = self.book.find("{*}metadata")
        self.assertEqual(metadata.findtext("{*}language"), "en-GB")
        self.assertIn(library.EDITION, metadata.findtext("{*}title"))
        self.assertIn("AI-assisted", text(self.pages["title"]))
        self.assertIn(library.BASELINE, text(self.pages["title"]))
        rights = metadata.findtext("{*}rights")
        self.assertIn("Open Government Licence", rights)
        self.assertIn("Open Parliament Licence", rights)
        self.assertIn("Scottish Parliament Copyright Licence", rights)
        self.assertIn("IC-429026-B0V0", rights)
        self.assertIn(rights, text(self.pages["publication-notes"]))
        self.assertEqual(self.book.get("unique-identifier"), metadata.find("{*}identifier").get("id"))

    def test_order_contents_and_landmarks(self):
        expected = ["title", *self.chapters, "reassessment", "programme",
                    *(library.area_id(a["name"]) for a in self.areas),
                    *(r["id"] for r in self.proposals + self.drafts),
                    *("review-" + r["id"] for r in self.reviews), "publication-notes", "contents"]
        manifest = {item.get("id"): item.get("href") for item in self.book.find("{*}manifest")}
        spine = [manifest[item.get("idref")] for item in self.book.find("{*}spine")]
        self.assertEqual(spine, [key + ".xhtml" for key in expected])
        toc, landmarks = self.pages["contents"].findall(".//{*}nav")
        self.assertEqual(toc.get("{" + ebook.EPUB + "}type"), "toc")
        self.assertEqual(hrefs(toc), spine[:-1])
        self.assertIn(spine[1], hrefs(landmarks))
        self.assertIn("contents.xhtml", hrefs(landmarks))
        self.assertEqual(hrefs(self.pages["title"])[0], spine[1])
        self.assertIn("TX-01.xhtml", hrefs(self.pages["summary"]))
        self.assertIn("REP-01.xhtml#the-decision-at-stake", hrefs(self.pages["repeal"]))

    def test_every_study_preserves_citations_and_site_notes(self):
        for key, chapter in self.chapters.items():
            with self.subTest(key=key):
                page = self.pages[key]
                source = ET.fromstring("<div>" + ebook.MD.render(chapter["body"]) + "</div>")
                external = lambda tree: Counter(h for h in hrefs(tree) if h.startswith(("https://", "http://")))
                self.assertEqual(external(page), external(source))
                notes = page.findall(".//{*}aside[@role='doc-footnote']")
                self.assertEqual(len({note.get("aria-label") for note in notes}), len(notes))
                for note in notes:
                    self.assertIn(text(note.find(".//{*}code")), hrefs(source))
                    back, = hrefs(note)
                    ref = page.find(f".//{{*}}a[@id='{back[1:]}']")
                    self.assertEqual(ref.get("href"), "#" + note.get("id"))
                self.assertFalse(any(".html" in h for h in hrefs(page) if not h.startswith("http")))
        self.assertTrue(self.pages["welsh"].findall(".//*[@lang='cy']"))

    def test_decisions_reviews_and_actions_are_connected(self):
        index = Counter(hrefs(self.pages["reassessment"]))
        programme = Counter(hrefs(self.pages["programme"]))
        notes = library.reassessments()
        for proposal in self.proposals:
            key = proposal["id"]
            with self.subTest(key=key):
                page = self.pages[key]
                title = text(page.find(".//{*}h2[@id='reassessment']"))
                self.assertIn(library.DECISIONS[notes[key]["action"]][0], title)
                self.assertIn(library.BASELINE, text(page.find(".//{*}h2[@id='original']")))
                self.assertEqual(index[key + ".xhtml#reassessment"], 1)
                self.assertEqual(programme[key + ".xhtml#reassessment"], 1)
                self.assertIn("programme.xhtml#task-" + key, hrefs(page))
                self.assertIn("review-" + key + ".xhtml", hrefs(page))
        for review in self.reviews:
            page = self.pages["review-" + review["id"]]
            self.assertIn(review["id"] + ".xhtml#original", hrefs(page))
            self.assertEqual([text(h) for h in page.findall(".//{*}h2")],
                             ["Objection", "Evidence checked", "Response to the objection", "Sources"])
            self.assertTrue(set(review["sources"]) <= set(hrefs(page)))

    def test_every_clause_and_selected_law_is_preserved(self):
        baselines = library.draft_baselines()
        for draft in self.drafts:
            key = draft["id"]
            with self.subTest(key=key):
                page = self.pages[key]
                clauses = page.findall(".//{*}div[@class='clauses']/{*}p")
                self.assertEqual([p.text for p in clauses], [line for line in draft["text"].splitlines() if line.strip()])
                self.assertIn(draft["dossier"] + ".xhtml", hrefs(page))
                self.assertIn(key + ".xhtml", hrefs(self.pages[draft["dossier"]]))
                self.assertIn("review-" + key + ".xhtml", hrefs(page))
                self.assertIn("#correspondence-table", hrefs(page))
                self.assertEqual(text(page).count(baselines[key]["later"]), 1)
                for ref in baselines[key]["later_sources"]:
                    self.assertIn(ref["url"], hrefs(page))
                for extract in baselines[key]["extracts"]:
                    self.assertIn(extract["url"], hrefs(page))
                    self.assertIn(extract["xml_url"], hrefs(page))
                    for row in extract["rows"]:
                        self.assertIn(row["text"].strip(), text(page))

    def test_chapter_structure_and_table_headers(self):
        for key, page in self.pages.items():
            with self.subTest(key=key):
                self.assertEqual(page.get("lang"), "en-GB")
                self.assertEqual(len(page.findall(".//{*}main")), 1)
                headings = [int(e.tag[-1]) for e in page.iter() if e.tag.endswith(("}h1", "}h2", "}h3"))]
                self.assertEqual(headings[0], 1)
                self.assertEqual(headings.count(1), 1)
                self.assertTrue(all(b <= a + 1 for a, b in pairwise(headings)))
                for table in page.findall(".//{*}table"):
                    self.assertTrue(text(table.find("{*}caption")))
                    headers = table.findall("{*}thead/{*}tr/{*}th")
                    self.assertIn(len(headers), (2, 3, 4))
                    self.assertTrue(all(h.get("scope") == "col" for h in headers))
                    for row in table.findall("{*}tbody/{*}tr"):
                        self.assertTrue(row[0].tag.endswith("}th"))
                        self.assertIn(row[0].get("scope"), ("row", "rowgroup"))

    def test_reflow_preserves_every_study_table_value_and_its_heading(self):
        for key, chapter in self.chapters.items():
            source = ET.fromstring("<div>" + ebook.MD.render(chapter["body"]) + "</div>")
            original = source.findall(".//table")
            rendered = deepcopy(self.pages[key].findall(".//{*}table"))
            with self.subTest(key=key):
                for before, after in zip(original, rendered, strict=True):
                    # Check the book's companion labels separately from the
                    # underlying figure or citation they follow.
                    for marker in after.findall(".//{*}a/{*}span[@class='marker']"):
                        self.assertEqual(marker.text, " [site]")
                        marker.text = ""
                    fields = [text(h) for h in before.find("thead/tr")]
                    records = [[text(c) for c in row] for row in before.find("tbody")]
                    if len(fields) <= 4:
                        self.assertEqual([text(h) for h in after.find("{*}thead/{*}tr")], fields)
                        self.assertEqual([[text(c) for c in row] for row in after.find("{*}tbody")], records)
                    else:
                        for record, rows in zip(records, after.findall("{*}tbody"), strict=True):
                            self.assertEqual(text(rows[0]), fields[0] + " · " + record[0])
                            self.assertEqual([text(row[1]) for row in rows[1:]], record[1:])
                            for field, row in zip(fields[1:], rows[1:], strict=True):
                                self.assertTrue(text(row[0]).startswith(field))

    def test_reflow_associates_each_value_with_its_own_record_and_field(self):
        checked = 0
        for key, page in self.pages.items():
            for table in page.findall(".//{*}table"):
                headings = {el.get("id"): el for el in table.findall(".//{*}th[@id]")}
                cols = table.find("{*}thead/{*}tr")
                for body in table.findall("{*}tbody"):
                    group = body[0][0]
                    if group.get("scope") != "rowgroup":
                        continue
                    with self.subTest(page=key, record=text(group)):
                        for field, value in body[1:]:
                            self.assertEqual([headings[h] for h in field.get("headers").split()], [group, cols[0]])
                            self.assertEqual([headings[h] for h in value.get("headers").split()],
                                             [group, field, cols[1]])
                            checked += 1
        self.assertGreater(checked, 0)

    def test_film_exercise_is_playable_on_paper(self):
        page = self.pages["conversion"]
        rows = [[text(c) for c in row] for row in page.findall(".//{*}tbody/{*}tr")]
        for rule in filing.conversion()["rules"]:
            self.assertIn([f'Check {rule["id"]} · {rule["first"]}', rule["later"],
                           f'{rule["last"]} Apr', rule["passes"]], rows)
        self.assertIn(["B", "3 Feb", "30 Apr", "16 Jun"], rows)
        self.assertIn(["F", "30 Apr", "6 May", "16 Jun"], rows)
        self.assertIn("YNYY", text(page))
        self.assertIn("Start with A.", text(page))

    def test_new_study_joins_the_spine_and_keeps_its_fragment(self):
        body = "## First step\n\n[Step](extra.html#first-step) and [a file](downloads/data.csv)."
        extra = {"title": "A new study", "text": "# A new study\n\n" + body, "body": body, "group": "New work"}
        with (
            tempfile.TemporaryDirectory() as other,
            ZipFile(build(Path(other), dict(self.chapters, extra=extra))) as archive,
        ):
            chapter = ET.fromstring(archive.read("EPUB/extra.xhtml"))
            toc = ET.fromstring(archive.read("EPUB/contents.xhtml"))
            self.assertIn("extra.xhtml", hrefs(toc))
            self.assertIn("extra.xhtml#first-step", hrefs(chapter))
            self.assertIn("downloads/data.csv", text(chapter))

    def test_locator_for_figure_in_otherwise_complete_chapter(self):
        page = self.pages["followup"]
        locators = [text(n) for n in page.findall(".//{*}aside[@role='doc-footnote']/{*}p/{*}code")]
        self.assertIn("followup.html#possible-returns", locators)
        self.assertNotIn("followup.xhtml#possible-returns", hrefs(page))

    def test_failure_cannot_replace_a_working_book(self):
        bad = dict(self.chapters["summary"])
        bad["body"] += "\n\n[Missing target](summary.html#does-not-exist)"
        bad["text"] = "# " + bad["title"] + "\n\n" + bad["body"]
        with self.assertRaisesRegex(ValueError, "Broken EPUB link"):
            build(self.directory, dict(self.chapters, summary=bad))
        self.assertEqual(self.target.read_bytes(), self.original)

    def test_reader_rejects_damaged_order_and_duplicate_anchors(self):
        for name, old, replacement in (
            ("contents", b'href="summary.xhtml"', b'href="method.xhtml"'),
            ("summary", b'<main ', b'<main id="duplicate" '),
        ):
            with self.subTest(name=name):
                target = self.directory / "damaged.epub"
                with ZipFile(self.target) as source, ZipFile(target, "w") as damaged:
                    for info in source.infolist():
                        data = source.read(info)
                        if info.filename == "EPUB/" + name + ".xhtml":
                            data = data.replace(old, replacement, 1)
                            if name == "summary":
                                data = data.replace(b"<h1>", b'<h1 id="duplicate">')
                        damaged.writestr(info, data)
                with self.assertRaisesRegex(ValueError, "Contents differ|duplicate anchor"):
                    ebook.validate(target)


if __name__ == "__main__":
    unittest.main()
