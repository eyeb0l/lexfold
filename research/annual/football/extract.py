"""Compare locally supplied Parliament originals with the retained extracts. No network."""
import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
STORE = HERE / "evidence"
API = "https://bills-api.parliament.uk/api/v1/"
CATALOGUE = API + "Bills/3832/Publications"
PRINTS = {
    "5901041.xml": (56544, 5216),
    "5901059.html": (57769, 5630),
    "5901082.xml": (59797, 6230),
}


def digest(body):
    return hashlib.sha256(body).hexdigest()


def serial(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def cut(name, data):
    if name == "bill.json":
        x = json.loads(data)
        ids = {number for number, _ in PRINTS.values()}
        selected = [p for p in x["publications"] if p["id"] in ids]
        if x["billId"] != 3832 or sorted(p["id"] for p in selected) != sorted(ids):
            raise ValueError("unexpected catalogue")
        return serial({"billId": x["billId"], "publications": selected})
    if name not in PRINTS:
        raise ValueError("unknown print")
    if name.endswith(".xml"):
        # Retain identity and the entire body, including schedules. Omit the covers,
        # personal metadata, preface, preamble and conclusions.
        head = data[:data.index(b"</meta>") + len(b"</meta>")]
        head, n = re.subn(rb"<TLCPerson [^>]+/>", b"", head)
        if n != 1 or data.count(b"<body>") != 1 or data.count(b"</body>") != 1:
            raise ValueError("unexpected Bill structure")
        body = data[data.index(b"<body>"):data.index(b"</body>") + len(b"</body>")]
        result = head + b"\n  " + body + b"\n </bill>\n</akomaNtoso>\n"
        ET.fromstring(result)
    else:
        result = data[data.index(b"<section "):data.rindex(b"</section>") + len(b"</section>")]
        if result.count(b"<section ") != result.count(b"</section>"):
            raise ValueError("unbalanced extract")
    if b"person-" in result or b"TLCPerson" in result or b"@parliament." in result:
        raise ValueError("review personal metadata before archiving")
    return result


def inventory(originals, *, record=False):
    records = {}
    prior = {} if record else json.loads((STORE / "manifest.json").read_bytes())
    for name in ["bill.json", *PRINTS]:
        path = originals / name
        data = path.read_bytes()
        if name == "bill.json":
            url = CATALOGUE
            saved = STORE / "catalogue.json"
        else:
            publication, doc = PRINTS[name]
            url = API + f"Publications/{publication}/Documents/{doc}/Download"
            saved = STORE / (name + ".gz")
        extract = cut(name, data)
        observed = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")
        records[name] = {
            "url": url, "saved_utc": observed if record else prior[name]["saved_utc"],
            "original_bytes": len(data), "original_sha256": digest(data),
            "extract": saved.name, "extract_sha256": digest(extract),
        }
        if record:
            saved.write_bytes(gzip.compress(extract, mtime=0) if saved.suffix == ".gz" else extract)
        else:
            actual = saved.read_bytes()
            if saved.suffix == ".gz":
                actual = gzip.decompress(actual)
            if extract != actual or records[name] != prior[name]:
                raise ValueError(f"source or extract changed for {name}")
    if record:
        (STORE / "manifest.json").write_bytes(serial(records))
    elif records != prior:
        raise ValueError("unexpected source inventory")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("--record", action="store_true", help="replace the four archived extracts and manifest")
    args = parser.parse_args()
    inventory(args.originals, record=args.record)
    print("Checked three Bill prints and the publication list.")
