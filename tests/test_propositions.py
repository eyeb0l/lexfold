"""Exercise the proof guide, the two reading packs and the archive safeguards."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from downloads import GROUPS, write_archive
from field_sheets import documents, print_kit
from proofs import studies
from propositions import TOPICS, combine, descriptions, distinct, proof_kit, publication
from standalone import inventory


class Guide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index, cls.copies = publication()
        cls.inventory = inventory()
        cls.readings = descriptions()

    def test_each_study_can_be_found_and_checked(self):
        self.assertEqual(len(self.index), 32)
        self.assertEqual({s["folder"] for s in self.index}, set(self.inventory))
        self.assertEqual(sum(1 for s in self.index if s["checkers"]), 29)
        self.assertEqual(sum(len(s["claims"]) for s in self.index if s["checkers"]), 327)
        links = [s["anchor"] for s in self.index]
        names = []
        for study in self.index:
            copy = self.copies[study["file"]]
            self.assertEqual(study["sha256"], sha256(copy).hexdigest())
            self.assertEqual(study["bytes"], len(copy))
            lines = copy.decode().splitlines()
            for claim in study["claims"]:
                self.assertTrue(claim["statement"].endswith("."))
                self.assertIn(claim["formal"].split(" ")[1],lines[claim["line"]-1])
                self.assertTrue(claim["formal"].startswith("theorem "))
                names.append(claim["name"])
                links.append(claim["anchor"])
        self.assertEqual(len(names),352)
        self.assertEqual(len(names),len(set(names)))
        self.assertEqual(len(links),len(set(links)))

    def test_each_file_once_in_downloads(self):
        files = [file for rows in GROUPS.values() for file,_,_ in rows]
        self.assertEqual(len(files),len(set(files)))
        self.assertTrue(self.copies.keys() <= set(files))

    def test_identical_readings_for_drafts(self):
        rows = {c["name"]:c for s in self.index for c in s["claims"]}
        for study in studies():
            for claim in study["claims"]:
                self.assertEqual(rows[claim["name"]], claim)

    def test_stale_or_duplicate_records_are_not_guessed(self):
        for corrupt in ("stale","removed","new","empty","whole"):
            rows = deepcopy(self.readings)
            company = rows["annual/company/timing"]
            item = next(iter(company))
            if corrupt == "stale":
                company["Stray"] = company.pop(item)
            elif corrupt == "removed":
                company.pop(item)
            elif corrupt == "new":
                company["Stray"] = "Another result."
            elif corrupt == "whole":
                rows.pop("authority")
            else:
                company[item] = " "
            with self.subTest(corrupt=corrupt),self.assertRaises(ValueError):
                combine(self.inventory, rows, TOPICS)
        with self.assertRaises(ValueError):
            json.loads('{"a":{"b":"1","b":"2"}}',object_pairs_hook=distinct)
        topics = deepcopy(TOPICS)
        topics.pop(next(iter(topics)))
        with self.assertRaisesRegex(ValueError,"Missing entries"):
            combine(self.inventory, self.readings, topics)

    def test_kits_can_be_checked_without_a_server(self):
        study = proof_kit()
        self.assertEqual(json.loads(study["proof-index.json"]),self.index)
        self.assertEqual(study.keys() - {"proof-index.json", "README.md"},set(self.copies))
        guide = study["README.md"].decode()
        for entry in self.index:
            self.assertIn(entry["sha256"],guide)
            self.assertEqual(self.copies[entry["file"]],study[entry["file"]])
            for claim in entry["claims"]:
                self.assertIn(claim["statement"],guide)
                self.assertIn(claim["formal"],guide)
        pack = print_kit()
        self.assertIn(b"staff/protocol.html", pack.pop("START-HERE.txt"))
        self.assertEqual({k:v.decode() for k,v in pack.items()},documents())


class ReadingPacks(unittest.TestCase):
    def test_repeated_archives_match(self):
        with tempfile.TemporaryDirectory() as folder:
            for kit in (print_kit(), proof_kit()):
                target = Path(folder) / "out.zip"
                write_archive(target,kit.items())
                first = target.read_bytes()
                write_archive(target,kit.items())
                self.assertEqual(target.read_bytes(),first)
                with ZipFile(target) as archive:
                    self.assertEqual(archive.namelist(),list(kit))
                    self.assertEqual({n:archive.read(n) for n in archive.namelist()},kit)

    def test_reject_bad_paths_and_keep_last_complete_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "out.zip"
            write_archive(target,[("prior", b"complete")])
            first = target.read_bytes()
            for name in ("../f","/f","x/../f","x/./f","x//y","C:/a","a\\b","original"):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    write_archive(target, [("original", b"data"),(name, b"replacement")])
                self.assertEqual(target.read_bytes(),first)
            with patch.object(ZipFile,"read",return_value=b"bad"), self.assertRaisesRegex(ValueError,"differs"):
                write_archive(target, [("path", b"replacement")])
            self.assertEqual(target.read_bytes(),first)
            self.assertEqual(list(target.parent.iterdir()),[target])


if __name__ == "__main__":
    unittest.main()
