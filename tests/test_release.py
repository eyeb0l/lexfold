"""Release checks must stop before a Python flag can suppress their tests."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class ReleaseChecks(unittest.TestCase):
    def test_optimisation_cannot_silence_audit_or_comparison(self):
        # Use isolated copies with no site or dependencies. The guard must
        # run before inspecting an archive, importing the builder or writing.
        with tempfile.TemporaryDirectory() as work:
            for name in ("audit.py", "rebuild.py"):
                path = shutil.copyfile(Path(__file__).with_name(name), Path(work) / name)
                for options, level in [(["-O"], ""), (["-OO"], ""), ([], "1"), ([], "2")]:
                    with self.subTest(name=name, options=options, level=level):
                        child = subprocess.run(
                            [sys.executable, "-S", "-B", *options, str(path)],
                            env={**os.environ, "PYTHONOPTIMIZE": level},
                            cwd=work, capture_output=True, text=True, check=False,
                        )
                        self.assertNotEqual(child.returncode, 0)
                        self.assertIn("Release checks require Python assertions", child.stderr)
                        self.assertEqual(child.stdout, "")


if __name__ == "__main__":
    unittest.main()
