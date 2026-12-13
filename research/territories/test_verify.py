"""Offline controls for the territorial proof inventory."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import verify


class ClaimInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = (verify.HERE / "Routes.lean").read_text()
        cls.lock = (verify.HERE / "Claims.lean").read_text()

    def test_public_results(self):
        self.assertCountEqual(
            verify.claim_inventory(self.proof, self.lock),
            ["correspondence", "only", "missing", "conflict", "stillConflict", "duplicate"],
        )

    def test_both_files_truncated_after_conflict(self):
        proof, _ = self.proof.split("/-- Finding another version", 1)
        lock, _ = self.lock.split("example (q : Country) (vs more", 1)
        with TemporaryDirectory() as folder, patch.object(verify, "HERE", Path(folder)):
            (verify.HERE / "Routes.lean").write_text(proof + "end Lexfold\n")
            (verify.HERE / "Claims.lean").write_text(lock)
            with self.assertRaisesRegex(ValueError, "Routes.lean public claim inventory"):
                verify.lean_check(None, {})

    def test_coordinated_rename(self):
        with self.assertRaisesRegex(ValueError, "Routes.lean public claim inventory"):
            verify.claim_inventory(
                self.proof.replace("duplicate", "renamed"),
                self.lock.replace("duplicate", "renamed"),
            )

    def test_repeated_assignment_cannot_replace_a_missing_one(self):
        lock = self.lock.replace(":= duplicate ", ":= stillConflict ")
        with self.assertRaisesRegex(ValueError, "Claims.lean public claim inventory"):
            verify.claim_inventory(self.proof, lock)

    def test_weaker_statement_even_if_the_assignment_changes_too(self):
        premise = "(hb : q ∈ b.countries)"
        weaker = premise + " (_same : a = b)"
        proof = self.proof.replace(premise, weaker)
        lock = self.lock.replace(premise, weaker).replace("vs ha hb", "vs ha hb _same")
        with self.assertRaisesRegex(ValueError, "Routes.lean statement changed for duplicate"):
            verify.claim_inventory(proof, lock)
        with self.assertRaisesRegex(ValueError, "Claims.lean statement changed for duplicate"):
            verify.claim_inventory(self.proof, lock)


if __name__ == "__main__":
    unittest.main()
