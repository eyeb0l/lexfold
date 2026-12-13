"""Exercise the offline launcher against small, disposable studies."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from textwrap import dedent
import unittest


class RunnerTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.cli = self.root / "tests/research.py"
        self.cli.parent.mkdir()
        shutil.copyfile(Path(__file__).with_name("research.py"), self.cli)

    def write(self, path, text):
        target = self.root / "research" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(dedent(text), encoding="utf-8")

    def invoke(self, register, *args, code=0):
        self.cli.with_suffix(".toml").write_text(dedent(register), encoding="utf-8")
        # A caller with optimisation enabled must not lose the studies' assertions.
        result = subprocess.run(
            [sys.executable, "-B", "-S", str(self.cli), "--json", *args],
            cwd=self.root.parent, env={**os.environ, "PYTHONOPTIMIZE": "2"},
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            return result.stderr
        return json.loads(result.stdout)

    def test_publication_references_are_available_in_the_disposable_copy(self):
        credits = self.root / "docs/CREDITS.md"
        credits.parent.mkdir()
        credits.write_text("publication credits")
        self.write("study/verify.py", """
            from pathlib import Path
            path = Path(__file__).resolve().parents[2] / "docs/CREDITS.md"
            assert path.read_text() == "publication credits"
            path.write_text("scratch")
        """)
        result = self.invoke('checks = ["study/verify.py"]')
        self.assertEqual(result["totals"]["passed"], 1)
        self.assertEqual(credits.read_text(), "publication credits")

    def test_independent_test_modules_and_repeated_overlapping_filters(self):
        for name in ("first", "second"):
            self.write(f"{name}/verify.py", f"VALUE = {name!r}")
            self.write(f"{name}/test_switch.py", f"""
                import unittest, sys, verify
                class Tests(unittest.TestCase):
                    def test_isolated(self):
                        self.assertEqual(verify.VALUE, {name!r})
                        self.assertTrue(sys.flags.no_site and sys.dont_write_bytecode and __debug__)
            """)
        register = """
            unittest = ["first/test_switch.py", "second/test_switch.py"]
            library = ["first/verify.py", "second/verify.py"]
        """
        report = self.invoke(register, "first", "research/first/test_switch.py", "second")
        self.assertEqual(report["tests_run"], 2)
        self.assertEqual(report["totals"]["passed"], 2)
        self.assertFalse(list(self.root.rglob("*.pyc")))
        self.assertIn("No registered commands", self.invoke(register, "missing", code=2))

    def test_unregistered_code_is_never_run_and_missing_sources_are_flagged(self):
        self.write("a/check.py", "raise RuntimeError('unregistered')")
        self.write("a/new.py", "if __name__ == '__main__': raise RuntimeError('unregistered')")
        self.write("a/Proof.lean", "example : True := by trivial")
        self.write("a/fetch.py", "if __name__ == '__main__': raise RuntimeError('excluded')")
        report = self.invoke('checks = ["a/absent.py"]\nacquisition = ["a/fetch.py"]', "--list", code=1)
        self.assertEqual(report["totals"]["listed"], 1)
        self.assertIn("a/fetch.py", report["excluded"])
        for path in ("a/check.py", "a/new.py", "a/absent.py", "proof replay for a"):
            self.assertIn(path, "\n".join(report["errors"]))

    def test_unreviewed_options_cannot_be_enabled(self):
        for option in ("--record", "--write", "--fetch", "--compare-live"):
            message = self.invoke(f'checks = ["a/verify.py {option}"]', code=2)
            self.assertIn("Unreviewed arguments", message)
        self.assertIn("list of commands", self.invoke("checks = [42]", code=2))

    def test_failure_continues_and_does_not_update_the_checkout(self):
        self.write("a/fail.py", """
            from pathlib import Path
            Path(__file__).with_name("new.txt").write_text("disposable")
            assert False, "visible failure"
        """)
        self.write("b/check.py", "print('independent')")
        report = self.invoke('checks = ["a/fail.py", "b/check.py"]', code=1)
        first, second = report["commands"]
        self.assertIn("visible failure", first["output"])
        self.assertEqual(second["status"], "passed")
        self.assertFalse((self.root / "research/a/new.txt").exists())

    def test_missing_or_stale_generated_output_fails_and_is_restored(self):
        self.write("territories/results.json", "original")
        self.write("territories/verify.py", """
            from pathlib import Path
            assert Path(__file__).with_name("results.json").read_text() == "original"
        """)
        register = 'checks = ["territories/analyse.py", "territories/verify.py"]'
        changed = "from pathlib import Path\nPath(__file__).with_name('results.json').write_text('old')"
        for body in ("pass", changed):
            self.write("territories/analyse.py", body)
            first, second = self.invoke(register, code=1)["commands"]
            self.assertIn("byte for byte", first["error"])
            self.assertEqual(second["status"], "passed")
            self.assertEqual((self.root / "research/territories/results.json").read_text(), "original")

    def test_empty_suite_and_unexpected_skips_are_failures(self):
        self.write("a/test_empty.py", "")
        self.write("a/test_skip.py", """
            import unittest
            class Tests(unittest.TestCase):
                def test_ok(self): pass
                @unittest.skip("disabled")
                def test_skip(self): pass
        """)
        self.write("a/test_setup.py", """
            import unittest
            class Tests(unittest.TestCase):
                @classmethod
                def setUpClass(cls): raise unittest.SkipTest("no fixture")
                def test_unreached(self): pass
        """)
        report = self.invoke('unittest = ["a/test_empty.py", "a/test_skip.py", "a/test_setup.py"]', code=1)
        self.assertEqual(report["totals"]["failed"], 3)
        self.assertEqual((report["tests_run"], report["tests_skipped"]), (1, 2))

    def test_known_pdf_skip_is_counted_and_requested_pdf_must_run(self):
        self.write("immigration/test_immigration.py", """
            import unittest
            class Tests(unittest.TestCase):
                def test_core(self): pass
                @unittest.skip("no PDF engine")
                def test_complete_replay(self): pass
        """)
        register = 'unittest = ["immigration/test_immigration.py"]'
        core = self.invoke(register)
        self.assertEqual((core["tests_run"], core["tests_skipped"]), (1, 1))
        requested = self.invoke(register, "--pdf", "--extras-only", code=1)
        self.assertIn("Unexpected skipped test", requested["commands"][0]["error"])

    def test_application_does_not_declare_a_new_proof_directory(self):
        self.write("a/apply.py", "raise RuntimeError('must not execute')")
        register = 'lean_examples = ["a/apply.py"]'
        binary = str(self.root / "no-such-release/bin/lean")
        plan = self.invoke(register, "--list", "--lean", binary)
        self.assertEqual(plan["commands"][0]["argv"][-2:], ["--lean", binary])
        result = self.invoke(register, "--lean", binary, code=1)
        self.assertIn("Lean prerequisite failed", result["errors"][0])
        self.write("a/Proof.lean", "example : True := by trivial")
        result = self.invoke(register, "--list", code=1)
        self.assertIn("No proof replay for a", result["errors"])

    def test_optional_commands_are_listed_and_a_missing_toolchain_fails(self):
        self.write("a/verify.py", "raise RuntimeError('must not execute')")
        register = 'lean = ["a/verify.py"]\npdf = ["a/verify.py --pdf"]'
        binary = str(self.root / "no-such-release/bin/lean")
        plan = self.invoke(register, "--list", "--lean", binary)
        self.assertEqual(plan["totals"]["listed"], 1)
        self.assertEqual(plan["commands"][0]["argv"][-2:], ["--lean", binary])
        report = self.invoke(register, "--lean", binary, code=1)
        self.assertEqual(report["totals"]["skipped"], 2)
        self.assertIn("Lean prerequisite failed", report["errors"][0])


if __name__ == "__main__":
    unittest.main()
