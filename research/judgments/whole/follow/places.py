"""Find the words within each proposed paragraph. No judgment text in public outputs."""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from directions import HERE, load, require

PLACES = "08591d213ba2f7a6c0c2153704f53662760d4ecb745046f8df93df2e4b45671f"
READINGS = "d11c98fa4d51bdec07a60dbec5f9ee624e4b3fad1bb697849b5e54e468242f34"
PAPERS = "3fad63b93c727c2bc0d78603b25620400e4df416b4fbf4bf416c7241996ebd20"


def scope(cases, rows, places):
    # Retain the two new misses from the challenge. A subdivision can move within a paragraph.
    needed = {k for k, v in rows.items()
              if v["reading"][0] == "miss" or v.get("challenge", [None])[0] == "miss"}
    require(places.keys() == needed, "Wrong set of location notes")
    later = []
    for k, labels in places.items():
        r = rows[k]
        book = cases[k.rsplit(".", 2)[0]]["locations"]
        aids = r["reading"][1] or r["targets"]
        require(isinstance(labels, list) and [p["n"] for p in labels] == aids, "Missing or wrong paragraph")
        for p in labels:
            require(set(p) == {"n", "page", "label", "start", "length", "sha256"} and
                    all(type(p[x]) is int for x in ("page", "n", "start", "length")) and
                    p["start"] >= 0 and p["length"] >= 20 and p["label"].startswith(str(p["n"])),
                    "Malformed location note")
            a, b = str(p["n"]), str(p["n"] + 1)
            first = book[a]["page"]
            require(first <= p["page"] <= book[b]["page"], "Outside the paragraph")
            if first != p["page"]:
                later.append(k)
    return later


def normal(text):
    return "".join(ch for ch in text.lower() if ch.isalnum())


def check(pin, text, page_a, page_b):
    body = normal(text)
    a = pin["start"]
    selected = body[a:a + pin["length"]]
    require(len(selected) == pin["length"] and body.count(selected) == 1 and
            sha256(selected.encode()).hexdigest() == pin["sha256"], "Web selection changed")
    require(selected in normal(page_a) and selected in normal(page_b), "Words absent from selected PDF page")


def replay(root, private, cases, places):
    import pypdf
    import pypdfium2
    docs = load(HERE.parent.parent / "papers.json", PAPERS)["documents"]
    count = 0
    for case in sorted({k.rsplit(".", 2)[0] for k in places}):
        source = cases[case]
        doc = docs[source["citation"]]["document"]
        raw = (root / doc["file"]).read_bytes()
        require(sha256(raw).hexdigest() == doc["sha256"] and doc["url"] == source["pdf"],
                "Different PDF edition")
        text = load(private / (case + ".json"))
        reader = pypdf.PdfReader(BytesIO(raw))
        with pypdfium2.PdfDocument(raw) as alt:
            for k, labels in places.items():
                if k.rsplit(".", 2)[0] != case:
                    continue
                for p in labels:
                    index = p["page"] - 1
                    a = reader.pages[index].extract_text()
                    page = alt[index]
                    span = page.get_textpage()
                    try:
                        check(p, text[str(p["n"])], a, span.get_text_bounded())
                    except ValueError as exc:
                        raise ValueError(f"{k} at {p['label']} on page {p['page']}: {exc}") from exc
                    finally:
                        span.close()
                        page.close()
                    count += 1
    return count


if __name__ == "__main__":
    from directions import inventory
    p = ArgumentParser(description=__doc__)
    p.add_argument("--originals", type=Path, help="Parent of the Court editions directory")
    args = p.parse_args()
    cases, _ = inventory()
    places = load(HERE / "places.json", PLACES)
    later = scope(cases, load(HERE / "results.json", READINGS)["rows"], places)
    print(len(places), "directions,", len(later), "continuation pages", later)
    if args.originals:
        import worksheets
        with TemporaryDirectory() as folder:
            sheets = Path(folder) / "sheets"
            worksheets.write(args.originals, sheets)
            print(replay(args.originals / "editions", sheets, cases, places), "local passages verified")
