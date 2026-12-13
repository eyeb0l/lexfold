"""Check the blind reading and five dated HMRC text extracts without network access."""

from datetime import datetime
import gzip
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
READING = "1954a970baffa76cf3db0bd22ebba43f4d2c78e662efea8fce90187185f002ae"
MANIFEST = "53a9467ad2ab742218a4b8ff8876dc16d302c66d271915ab0d1ad614a7273f52"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(folder=HERE):
    require(sha256((folder / "first-reading.md").read_bytes()).hexdigest() == READING, "Reading changed")
    require((folder / "first-reading.sha256").read_text() == f"{READING}  first-reading.md\n", "Digest changed")
    evidence = folder / "evidence"
    data = (evidence / "manifest.json").read_bytes()
    require(sha256(data).hexdigest() == MANIFEST, "Archive manifest changed")
    pages = {}
    for name, record in json.loads(data).items():
        stamp = datetime.fromisoformat(record["memento"]).strftime("%Y%m%d%H%M%S")
        url = f"https://webarchive.nationalarchives.gov.uk/ukgwa/{stamp}id_/{record['source']}"
        require(record["url"] == url and name.endswith(stamp[:8] + ".txt"), "Memento mismatch")
        text = gzip.decompress((evidence / record["file"]).read_bytes())
        require(sha256(text).hexdigest() == record["sha256"], f"Extract changed in {name}")
        pages[name] = text.decode("utf-8")

    for day in ("20250304", "20250402"):
        text = pages[f"crec081300-{day}.txt"]
        require("in date at the time the claim is submitted" in text and
                "the certificate must be uploaded again" in text, f"Manual wording on {day}")
    require("no restrictions on how much earlier" in pages["crec081100-20250307.txt"], "Early form")
    require("date of the claim is the date that the tax return is filed" in pages["crec082000-20250307.txt"],
            "Claim timing")
    public = pages["public-20250320.txt"]
    require("digital version of the British Film Institute" in public and
            "(DCMS) reference number" in public and "before or on the same day" in public, "Public guidance")
    return len(pages)


if __name__ == "__main__":
    print(f"Verified first reading and {verify()} archived HMRC texts")
