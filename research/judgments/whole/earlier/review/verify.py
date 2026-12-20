"""Replay the follow-up without altering the first comparison or fetching judgments."""
from argparse import ArgumentParser
from collections import Counter
from datetime import date, datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
WHOLE = HERE.parent.parent
FIRST = "bbf2ace5a5a0b6a8c776651b2e95e0bc5897e8319d94367a2c4c5fe0a7c836dd"
REVIEWED = "2026-12-15"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    values = dict(pairs)
    require(len(values) == len(pairs), "Duplicate JSON key")
    return values


def load(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def check_source(key, source):
    kind = source["kind"]
    require(kind in ("court", "report", "order", "transcription"), key)
    require(source["http"] == 200 and source["bytes"] > 0
            and re.fullmatch("[a-f0-9]{64}", source["sha256"]), key + " receipt")
    parsed = urlsplit(source["url"])
    timestamp = datetime.fromisoformat(source["observed"])
    require(parsed.scheme == "https" and parsed.hostname and not parsed.fragment
            and timestamp.tzinfo and timestamp.date().isoformat() == REVIEWED, key + " source")
    if kind == "transcription":
        locators = source.get("paragraphs", source.get("blocks"))
        require(locators and sorted(set(locators)) == locators and min(locators) > 0
                and not parsed.path.endswith(".pdf"), key + " text addresses")
        return
    require(parsed.path.endswith(".pdf"), key + " PDF")
    if kind in ("order", "report"):
        require(source["catalogue"].startswith("https://archive.org/metadata/")
                and re.fullmatch("[a-f0-9]{40}", source["sha1"]), key + " catalogue")
        places = source["printed"]
        # Both the printed numbers and the physical sheets are consecutive here.
        require(len({page - int(n) for n, page in places.items()}) == 1
                and max(map(int, places)) - min(map(int, places)) + 1 == len(places),
                key + " incomplete print run")
    else:
        places = source["starts"]
    pages = [places[str(n)] for n in sorted(map(int, places))]
    require(pages and pages == sorted(pages) and 1 <= pages[0] <= pages[-1] <= source["pages"],
            key + " paragraph or print page")


def check_copies(directory, sources):
    """Optional. Check only copies supplied by the reader under the documented names."""
    for key, source in sources.items():
        ext = ".html" if source["kind"] == "transcription" else ".pdf"
        data = (directory / (key + ext)).read_bytes()
        require(len(data) == source["bytes"] and sha256(data).hexdigest() == source["sha256"],
                key + " different file")
        require((ext == ".pdf") == data.startswith(b"%PDF-"), key + " file type")
        for n in source.get("paragraphs", []):
            require(data.count(f' id="para-{n}"'.encode()) == 1, key + " paragraph " + str(n))


def build(readings, outstanding, sources):
    original = HERE.parent / "results.json"
    require(sha256(original.read_bytes()).hexdigest() == FIRST, "First comparison changed")
    first = load(original)["records"]
    missing = {r["prompt"]["id"] for r in first if r["earlier"]["finding"] == "unseen"}
    require(len(missing) == 16 and missing | {"oak-4"} == readings.keys() | outstanding.keys()
            and not readings.keys() & outstanding.keys(), "Follow-up must cover each selected issue once")
    finder = {v["citation"]: v for v in load(WHOLE / "finder/results.json")["records"]}
    papers = {v["citation"]: v for year in (2024, 2026)
              for v in load(WHOLE / f"paper{year}/manifest.json")}
    for key, source in sources.items():
        check_source(key, source)
    require(len({s["sha256"] for s in sources.values()}) == len(sources), "Repeated document")
    used = set()
    rows = []
    for r in first:
        q = r["prompt"]["id"]
        if q not in readings and q not in outstanding:
            continue
        earlier, later = r["earlier"], r["later"]
        row = dict(id=q, question=r["prompt"]["question"],
                   first={k: earlier[k] for k in ("name", "citation", "court", "date", "finding", "lead")},
                   later=dict(citation=r["citation"], name=r["case"], **later))
        if q in outstanding:
            gap = outstanding[q]
            require(set(gap) in ({"lead", "search", "next"}, {"lead", "search", "next", "order"})
                    and all(gap.values()) and gap["lead"].startswith("https://"), q + " lead only")
            row["outstanding"] = gap
            if "order" in gap:
                order = gap["order"]
                require(sources[q]["kind"] == "order" and order["limit"] and order["record"]
                        and date.fromisoformat(order["date"]) < date.fromisoformat(order["published"]),
                        q + " order only")
        else:
            note = readings[q]
            require(sources[q]["kind"] in ("court", "report", "transcription")
                    and all(note.get(k) for k in ("speaker", "answer", "use", "challenge",
                                                  "later_reading", "sensitivity"))
                    and note["finding"] in ("applied", "aside", "unclear"), q + " reasons")
            identity = {k: note.get(k, earlier[k]) for k in ("name", "citation", "court", "date")}
            require(all(identity.values()) and date.fromisoformat(identity["date"]) < date.fromisoformat(
                papers[r["citation"]]["handed"]), q + " identity")
            if q == "oak-4":
                separate = note["distinction"]
                require(note["finding"] == "aside" and separate["finding"] == "applied"
                        and separate["question"] != row["question"] and separate["reason"],
                        "Keep the two insurance questions separate")
            row["review"] = identity | note
            if related := note.get("related"):
                require(related["source"] in sources and related["source"] not in (q, r["key"])
                        and related["decision"] and related["role"] and related["reading"], q + " other proceeding")
                used.add(related["source"])
        if q in readings or "order" in outstanding[q]:
            used.update((q, r["key"]))
            witness = sources[r["key"]]
            paper = papers[r["citation"]]
            volume = finder[r["citation"]]
            require(witness["url"] == paper["url"] == volume["pdf"] == r["pdf"]
                    and witness["sha256"] == paper["sha256"], q + " later edition")
            require(r["pdf_pages"].items() <= witness["starts"].items()
                    and all(volume["paragraphs"][p]["page"] == n
                            for p, n in witness["starts"].items()), q + " later pages")
        rows.append(row)
    require(used == sources.keys(), "Unattached or missing document")
    recovered = [q for q in readings if q in missing]
    orders = [q for q in outstanding if "order" in outstanding[q]]
    summary = dict(first_unseen=len(missing), reasons_recovered=len(recovered),
                   recovered_by_source=Counter(sources[q]["kind"] for q in recovered),
                   order_only=len(orders), no_text=len(outstanding)-len(orders),
                   reasons_still_unverified=len(outstanding))
    return dict(reviewed=REVIEWED, first_sha256=FIRST,
                scope="Unblinded AI follow-up to the 16 gaps and the disputed insurance reading. "
                      "First answers and later attributions are preserved. No estimate of accuracy.",
                fields="Sources use the question id, the later case key or the related source key. "
                       "PDF pages count from one. Starts map paragraph numbers to physical pages. "
                       "Printed maps report pages to physical pages. Orders and leads supply no reasons.",
                summary=summary, records=rows, sources=sources)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--copies", type=Path, help="Check the 24 separately supplied response bodies")
    args = parser.parse_args()
    result = build(*(load(HERE / name) for name in ("readings.json", "outstanding.json", "sources.json")))
    if args.copies:
        check_copies(args.copies, result["sources"])
    target = HERE / "results.json"
    if args.write:
        target.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    else:
        require(result == load(target), "Stale follow-up")
    print(result["summary"])
