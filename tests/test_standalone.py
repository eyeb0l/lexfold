"""Offline checks for the Lean reading copies. The separate CLI runs Lean."""

import gzip
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import proofs
import standalone


class ReadingCopies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = standalone.inventory()

    def test_complete_repeatable_inventory(self):
        with (ROOT / "tests/research.toml").open("rb") as f:
            self.assertEqual([r["profile"] for r in self.records.values()], tomllib.load(f)["lean"])
        self.assertEqual(len({r["download"] for r in self.records.values()}), 32)
        self.assertEqual(sum(len(r["claims"]) for r in self.records.values()), 352)
        self.assertEqual(standalone.inventory(), self.records)
        with patch.dict(standalone.MODULES, {"unreviewed": ("New",)}):
            with self.assertRaisesRegex(ValueError, "registered Lean"):
                standalone.inventory()

    def test_only_imports_and_separators_change(self):
        for folder, record in self.records.items():
            with self.subTest(folder=folder):
                parts = []
                for source in record["sources"]:
                    data = (ROOT / "research" / source).read_bytes()
                    if source.endswith(".gz"):
                        data = gzip.decompress(data)
                    if parts:
                        data, removed = re.subn(rb"^import \w+\n", b"", data, flags=re.M)
                        self.assertEqual(removed, 1)
                    parts.append(data)
                text = record["text"]
                self.assertEqual(text.encode(), b"\n".join(parts))
                self.assertIn(re.findall(r"^import (.+)$", text, re.M), ([], ["Init"]))
                lines = text.splitlines()
                for claim in record["claims"]:
                    start = claim["line"] - 1
                    self.assertTrue(lines[start].startswith("theorem " + claim["name"].split(".")[-1] + " "))
                    prefix = " ".join(" ".join(lines[start:start+30]).split())
                    self.assertTrue(prefix.startswith(claim["formal"] + " :="), claim)

    def test_existing_downloads_and_headers(self):
        for key, (folder, _, target, _) in proofs.BUNDLES.items():
            record = self.records[folder]
            self.assertEqual(record["download"], target + ".lean")
            self.assertEqual(record["text"], proofs.programme(key))
            existing = proofs.declarations(record["text"])
            self.assertEqual(record["claims"], [
                {k: row[k] for k in ("name", "formal", "line")} for row in existing.values()
            ])
        timeline = self.records["judgments/chronology"]
        self.assertEqual(timeline["text"], proofs.single_file(
            "judgments/chronology", "Timeline", "Decisions", "Observed"))
        self.assertEqual(timeline["claims"][-1]["name"], "Lexfold.Timeline.lead_time")
        self.assertEqual(len(timeline["claims"]), 10)

    def test_certificate_keeps_rows_and_internal_proofs(self):
        record = self.records["annual/certificate"]
        claims = record["claims"]
        self.assertEqual([c["name"] for c in claims], [
            "Lexfold.Certificate.Forest.nested_iff", "Lexfold.Certificate.Forest.adjacent_iff",
            "Lexfold.Annual.annual",
        ])
        self.assertIn("theorem h788 :", record["text"])
        self.assertIn("links := 19542", claims[-1]["formal"])
        self.assertTrue(claims[-1]["formal"].endswith("valid := true }"))
        self.assertTrue(record["text"].endswith(
            (ROOT / "research/annual/certificate/Claim.lean").read_text(encoding="utf-8")))

    def test_cross_study_sources_and_let_bindings(self):
        for name, dependency in (("Filing", "Timing"), ("Inputs", "Switch"),
                                 ("Carry", "Switch"), ("Review", "Rules")):
            record, = (r for r in self.records.values() if r["download"] == name + ".lean")
            self.assertTrue(record["sources"][0].endswith("/" + dependency + ".lean"))
            self.assertTrue(all(c["name"].startswith("Lexfold." + name + ".") for c in record["claims"]))
        filing = self.records["annual/company/procedure/model"]
        claim = filing["claims"][-1]["formal"]
        self.assertIn("let game :=", claim)
        self.assertTrue(claim.endswith("= ⟨false, true, true⟩"))

    def test_registered_checkers(self):
        kernel = {"annual/certificate", "authority", "territories"}
        export = ["leanchecker", "leanchecker-paranoid", "lean4lean", "nanoda_bin", "con-leche", "con-ron"]
        for folder, record in self.records.items():
            self.assertEqual(record["checkers"], [] if folder in kernel else export, folder)
        self.assertEqual(len(self.records["authority"]["claims"]), 16)
        self.assertEqual(len(self.records["territories"]["claims"]), 6)

    def test_published_bytes_and_compiler_path_are_checked_before_replay(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for record in self.records.values():
                (folder / record["download"]).write_bytes(record["text"].encode())
            binary = folder / "lean"
            binary.touch()  # No surrounding release. Never invoke a proxy.
            with self.assertRaisesRegex(ValueError, "leanexport"):
                standalone.check(folder, binary)
            (folder / "Dates.lean").write_text("-- changed\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Dates.lean differs"):
                standalone.check(folder, binary)

    def test_fail_closed_on_unexpected_inputs(self):
        for text in ("namespace A\nend B", "namespace A", "theorem broken : True\ntheorem next : True := by trivial"):
            with self.assertRaises(ValueError):
                standalone.declarations(text)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "territories"
            folder.mkdir()
            original = ROOT / "research/territories"
            (folder / "Claims.lean").write_bytes((original / "Claims.lean").read_bytes())
            source = (original / "Routes.lean").read_text(encoding="utf-8")
            with patch.object(standalone, "RESEARCH", folder.parent):
                for changed in ("import Other\n" + source, source + "axiom assumed : False\n",
                                source.replace("theorem duplicate ", "theorem renamed ")):
                    (folder / "Routes.lean").write_text(changed, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        standalone.programme("territories", "territories/verify.py")


if __name__ == "__main__":
    unittest.main()
