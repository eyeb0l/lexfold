"""Reconstruct a publication from the two archives and compare derived artefacts."""

import hashlib, json, subprocess, sys, tempfile, zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="lexfold-rebuild-") as temp:
    path = Path(temp)
    for name in ["research-materials.zip", "official-captures.zip"]:
        with zipfile.ZipFile(root / "site/downloads" / name) as z:
            z.extractall(path)
    for tool in [
        "tools/corpus.py",
        "tools/diagnostics.py",
        "tools/corpus_sensitivity.py",
        "tools/definitions.py",
        "research/empirical/analyse.py",
        "research/information/foi_timeliness.py",
        "tools/build.py",
        "tests/audit.py",
    ]:
        stdout = subprocess.check_output([sys.executable, tool], cwd=path, text=True)
        print(tool, stdout.splitlines()[-1][:200], flush=True)
    for f in [
        "corpus.json.gz",
        "analysis.json",
        "definitions.json",
        "sensitivity.json",
        "instruments.csv",
    ]:
        assert (path / "data" / f).read_bytes() == (root / "data" / f).read_bytes(), f
    pages = list((root / "site").glob("*.html"))
    diffs = [
        p.name for p in pages if p.read_bytes() != (path / "site" / p.name).read_bytes()
    ]
    assert not diffs, diffs
    for f in [
        "catalogue.json",
        "report.md",
        "draft-legislation.md",
        "reviews.json",
        "executive-summary.md",
    ]:
        assert (path / "site/downloads" / f).read_bytes() == (
            root / "site/downloads" / f
        ).read_bytes(), f
    print(
        "Independent extraction and offline rebuild reproduced",
        len(pages),
        "HTML pages and checked research exports byte for byte.",
    )
