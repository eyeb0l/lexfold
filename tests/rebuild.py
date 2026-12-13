"""Reconstruct a publication from the three numbered archives and compare derived artefacts."""

import hashlib, subprocess, sys, tempfile, zipfile
from pathlib import Path

if not __debug__:
    raise SystemExit("Release checks require Python assertions. Remove -O or -OO and unset PYTHONOPTIMIZE.")

root = Path(__file__).resolve().parents[1]


def manifest(site):
    hashes={}
    for item in site.rglob("*"):
        if item.is_file() and not item.name.startswith("."):
            with item.open("rb") as stream:
                hashes[item.relative_to(site).as_posix()]=hashlib.file_digest(stream,"sha256").hexdigest()
    return hashes


with tempfile.TemporaryDirectory(prefix="lexfold-rebuild-") as temp:
    path = Path(temp).resolve()
    original=manifest(root/"site")
    included=set()
    for name in ["research-materials.zip", "official-captures.zip", "companion-captures.zip"]:
        with zipfile.ZipFile(root / "site/downloads" / name) as z:
            for member in z.namelist():
                assert member not in included and (path/member).resolve().is_relative_to(path),member
                included.add(member)
            z.extractall(path)
    for tool in [
        "tools/corpus.py",
        "tools/diagnostics.py",
        "tools/corpus_sensitivity.py",
        "tools/definitions.py",
        "tools/passages.py",
        "research/empirical/analyse.py",
        "research/information/foi_timeliness.py",
        "tools/build.py",
        "tests/audit.py",
    ]:
        stdout = subprocess.check_output([sys.executable, "-B", tool], cwd=path, text=True)
        print(tool, stdout.splitlines()[-1][:200], flush=True)
    for f in [
        "corpus.json.gz",
        "analysis.json",
        "definitions.json",
        "sensitivity.json",
        "instruments.csv",
        "passages.json",
    ]:
        assert (path / "data" / f).read_bytes() == (root / "data" / f).read_bytes(), f
    output=manifest(path/"site")
    diffs = sorted(k for k in original.keys()|output.keys() if original.get(k)!=output.get(k))
    assert not diffs, diffs
    print(
        "Independent extraction and offline rebuild reproduced",
        len(original), "files, including", sum(k.endswith(".html") for k in original),
        "HTML pages and all downloads, byte for byte.",
    )
