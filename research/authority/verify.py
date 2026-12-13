"""Audit the case histories offline. Source recapture is a separate operation."""

import gzip
import hashlib
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urldefrag, urlsplit
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / "evidence"
RECORDS = HERE / "records.json"
RECEIPTS = EVIDENCE / "receipts.json"
MODEL = HERE / "Savings.lean"
HISTORY = HERE / "History.lean"
HISTORIES = ("holiday-pay", "pleural-plaques", "parallel-laws")
# Two interventions may concern the same case while targeting different points.
# These are editorial decisions. They are deliberately not inferred from the quotes.
RELATIONS = {
    "agnew-link": ("approves", "bear-link"),
    "agnew-gap": ("rejects", "bear-gap"),
    "demello-transfer": ("applies", "agnew-gap"),
    "deksne-report": ("reports", "agnew-gap"),
    "afshar-appeal": ("questions", "wages-limit"),
    "scots-change": ("displaces", "rothwell-damage"),
    "axa-scope": ("explains", "rothwell-damage"),
    "ni-change": ("displaces", "rothwell-damage"),
    "jwanczuk-follow": ("follows", "odonnell-reading"),
    "jwanczuk-practice": ("rejects", "jwanczuk-follow"),
    "jwanczuk-merits": ("reverses", "jwanczuk-follow"),
}
ORIGINS = {
    "bear-link": "states",
    "bear-gap": "states",
    "wages-limit": "legislates",
    "agnew-route": "states",
    "rothwell-damage": "states",
    "odonnell-reading": "states",
    "augustine-facts": "explains",
    "augustine-test": "states",
}
# The full court and opinion labels identify distinct decisions in this sample.
# The hearing below and the appeal have separate IDs even in the same case.
ACTOR_IDS = {
    "Employment Appeal Tribunal · Langstaff J": "bear",
    "Supreme Court · Lord Kitchin and Lady Rose for a unanimous court": "agnew",
    "Employment Appeal Tribunal · HHJ Auerbach": "demello",
    "Employment Appeal Tribunal · Andrew Burns KC": "deksne",
    "Employment Tribunal · Employment Judge Hyams": "afshar",
    "House of Lords · Lord Hoffmann, [2007] UKHL 39": "rothwell",
    "Supreme Court · Lord Hope": "axa",
    "Northern Ireland Court of Appeal · Stephens LJ for the court": "odonnell",
    "Court of Appeal of England and Wales · Underhill LJ": "jwanczuk-ewca",
    "Supreme Court · Lord Reed and Lady Simler for a unanimous court": "jwanczuk",
    "Supreme Court · Lady Simler for a unanimous court": "augustine",
}
# Event ID -> acting decision, supporting judgment, original decision date.
LATER_REPORTS = {
    "rothwell-damage": ("rothwell", "axa", "2007-10-17"),
    "jwanczuk-follow": ("jwanczuk-ewca", "jwanczuk", "2023-10-11"),
}
# The selected spans start and finish at paragraph boundaries, not PDF page breaks.
WINDOWS = {"agnew": (121, 123), "demello": (69, 70), "deksne": (5, 5)}
APPROVED_HOSTS = {
    "assets.publishing.service.gov.uk",
    "supremecourt.uk",
    "www.judiciaryni.uk",
    "www.legislation.gov.uk",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"duplicate key {key}")
            result[key] = value
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def digest(value):
    if isinstance(value, str):
        value = value.encode("utf-8")
    return hashlib.sha256(value).hexdigest()


def normalise(value):
    return " ".join(value.split())


def iso(value):
    result = date.fromisoformat(value)
    require(result.isoformat() == value, f"not a YYYY-MM-DD date: {value}")
    return result


def english_date(text):
    """Read the dates printed in these orders, independent of the system locale."""
    match = re.search(r"(\d{1,2})(?:st|nd|rd|th) ([A-Z][a-z]+) (\d{4})\.$", text)
    require(match, "no appointed date at the end of the provision")
    day, month, year = match.groups()
    months = "January February March April May June July August September October November December"
    return date(int(year), months.split().index(month) + 1, int(day))


def all_events(data):
    return (event for history in data["histories"] for event in history["events"])


def citations(data):
    for event in all_events(data):
        for ref in event["evidence"]:
            yield event, ref


def actor_id(event):
    actor = ACTOR_IDS.get(event["actor"])
    require(actor, f"{event['id']}: wrong opinion attributed")
    return actor


def judicial_entries(data):
    """Rebuild the bounded Lean example from the checked dates and editorial links."""
    lines = []
    for event in all_events(data):
        sources = {
            ref["source"]
            for ref in event["evidence"]
            if data["sources"][ref["source"]]["kind"] == "judgment"
        }
        if not sources:
            continue
        require(len(sources) == 1, f"{event['id']}: split the judicial accounts")
        source = next(iter(sources))
        day = iso(event["date"]).toordinal()
        dated = iso(data["sources"][source]["date"]).toordinal()
        target = f'some "{event["target"]}"' if "target" in event else "none"
        lines.append(
            f'  ⟨"{event["id"]}", "{actor_id(event)}", {day}, '
            f'"{source}", {dated}, .{event["relation"]}, {target}⟩'
        )
    return "def entries : List Entry := [\n" + ",\n".join(lines) + "\n]"


def check_history(data, code):
    require(
        code.count(judicial_entries(data)) == 1,
        "Lean judicial entries differ from the records",
    )
    for name, day in (("baseline", data["baseline"]), ("review", data["observed"])):
        line = f"def {name} : Nat := {iso(day).toordinal()}"
        require(line in code.splitlines(), f"{name}: wrong Lean ledger date")


def source_id(ref):
    return (ref["source"], ref["pinpoint"])


def xml_capture(key, source, blob):
    root = ET.fromstring(blob)
    identifier = root.findtext(".//{http://purl.org/dc/elements/1.1/}identifier")
    require(
        identifier == source["url"].replace("https:", "http:", 1),
        f"{key}: wrong official document or version",
    )
    return root


def xml_text(root, anchor):
    matches = [item for item in root.iter() if item.get("id") == anchor]
    require(len(matches) == 1, f"{anchor}: missing or ambiguous XML address")
    return normalise("".join(matches[0].itertext()))


def check_xml_ref(ref, root, fragment):
    address = ref["xml"]
    kind, number, *sub = address.split("-")
    prefix = {
        "section": "s",
        "article": "art",
        "regulation": "reg",
        "paragraph": "para",
    }
    label = f"{prefix[kind]} {number}" + "".join(f"({value})" for value in sub)
    require(label == ref["pinpoint"], f"{address}: wrong printed locator")
    # These two publisher HTML pages omit first-level paragraph anchors.
    html_id = {
        ("ni", "section-1-1"): "section-1",
        ("deduction", "regulation-1-2"): "regulation-1",
    }.get((ref["source"], address), address)
    require(fragment == html_id, f"{address}: wrong HTML fragment")
    require(
        xml_text(root, address).count(ref["quote"]) == 1,
        f"{address}: quote missing or ambiguous",
    )


def word_test(receipts, term="overruled"):
    """Re-run the literal query against frozen, unordered token fingerprints."""
    expected = {
        "overruled": {"agnew": False, "demello": False, "deksne": True},
        "error": {"agnew": True, "demello": True, "deksne": False},
    }
    results = {}
    for key, (first, last) in WINDOWS.items():
        window = receipts["judgments"][key]["window"]
        require(window["paragraphs"] == [first, last], f"{key}: changed test passage")
        words = window["vocabulary"]
        require(
            words
            and words == sorted(set(words))
            and all(re.fullmatch(r"[a-f0-9]{64}", item) for item in words),
            f"{key}: invalid word set",
        )
        # Separate positive controls prevent an empty or mismatched window looking clean.
        require(
            all(
                digest(word) in words
                for word in ("bear", "scotland", "three", "months")
            ),
            f"{key}: missing positive controls",
        )
        results[key] = digest(term) in words
    require(
        results == expected[term],
        f"unexpected literal search result for {term}: {results}",
    )
    return results


def check_dates(events, sources, observed):
    for event in events.values():
        when = iso(event["date"])
        require(when <= observed, f"{event['id']}: future event")
        for ref in event["evidence"]:
            key = ref["source"]
            if sources[key]["kind"] != "judgment":
                continue
            decided = iso(sources[key]["date"])
            require(decided <= observed, f"{key}: future authority")
            if event["id"] in LATER_REPORTS:
                actor, reporter, reported_date = LATER_REPORTS[event["id"]]
                require(
                    decided > when == iso(reported_date)
                    and actor != reporter
                    and reporter == key
                    and "later account" in event["scope"],
                    f"{key}: expected a later account",
                )
            else:
                actor = key
                require(decided == when, f"{key}: event date differs from decision")
            require(actor_id(event) == actor, f"{event['id']}: wrong opinion attributed")


def check_statutory_dates(xml, events, baseline, model):
    # Compare commencement, application and the saved classes separately.
    application = english_date(xml_text(xml["deduction"], "regulation-4"))
    require(
        application == iso(events["wages-limit"]["date"]), "wrong presentation date"
    )
    dates = {"baseline": iso(baseline), "july2010": date(2010, 7, 1)}
    for name, statute, order, point in (
        ("scotland", "scotland", "scotorder", "scots-change"),
        ("northernIreland", "ni", "niorder", "ni-change"),
    ):
        dates[name] = english_date(xml_text(xml[order], "article-2"))
        require(
            dates[name] == iso(events[point]["date"]), f"{point}: wrong commencement"
        )
        root = xml[statute]
        settlement = xml_text(root, "section-4-3-a")
        require(
            "always had effect" in xml_text(root, "section-4-2")
            and "settled before" in settlement
            and "subsection (2)" in settlement
            and "determined before that date" in xml_text(root, "section-4-3-b"),
            f"{statute}: recheck the statutory exception",
        )
    for key, value in dates.items():
        matches = re.findall(rf"^def {key} : Nat := (\d+)$", model, re.MULTILINE)
        require(matches == [str(value.toordinal())], f"{key}: wrong Lean date")
    return dates


def check_working_time(xml, agnew):
    """Test just the named limbs. An absent token is no conclusion about rights."""
    for key, address, expected in (
        ("niworking98", "regulation-30-2-a", 0),
        ("niworking16", "regulation-43-2-a", 0),
        ("niwages", "article-55-3-a", 1),
    ):
        value = xml_text(xml[key], address)
        hits = re.findall(r"\bseries\b", value, re.IGNORECASE)
        require(len(hits) == expected, f"{key}: recheck wording on a series")
    for pin, count in (("[73]", 2), ("[78]", 1)):
        row = agnew["workingTime"][pin]
        require(
            row["seriesCount"] == count
            and row["regulations"] == ["43(2)(a)", "30(2)(a)"]
            and re.fullmatch("[0-9a-f]{64}", row["paragraphSHA256"]),
            f"Agnew {pin}: recheck the two working time provisions",
        )
    require(
        agnew["workingTime"]["[78]"]["paragraphSHA256"]
        == agnew["extracts"]["[78]"]["paragraphSHA256"],
        "Agnew [78]: query and quotation use different passages",
    )


def check_judgment_receipts(judgments):
    reported = {actor for actor, _, _ in LATER_REPORTS.values()}
    require(
        set(judgments) == set(ACTOR_IDS.values()) - reported,
        "judgment coverage changed",
    )
    for key, doc in judgments.items():
        require(re.fullmatch("[0-9a-f]{64}", doc["sha256"]), f"{key}: invalid PDF hash")
        require(doc["extracts"], f"{key}: no extracts")
        for pin, row in doc["extracts"].items():
            require(
                re.fullmatch("[0-9a-f]{64}", row["paragraphSHA256"]),
                f"{key} {pin}: invalid paragraph hash",
            )
            require(
                0 < row["paragraphStartPage"] <= row["page"] <= doc["pages"],
                f"{key} {pin}: invalid PDF page range",
            )
        if key in WINDOWS:
            require(
                re.fullmatch("[0-9a-f]{64}", doc["window"]["sha256"]),
                f"{key}: invalid passage hash",
            )


def verify(data, receipts):
    require(data["observed"] == receipts["observed"], "wrong observation date")
    require(data["baseline"] == "2025-01-01", "baseline moved")
    require(tuple(h["id"] for h in data["histories"]) == HISTORIES, "history change")
    events = {}
    for history in data["histories"]:
        require(
            history["test"]["question"] and history["test"]["answer"],
            f"{history['id']}: missing challenge",
        )
        last = date.min
        for event in history["events"]:
            key = event["id"]
            require(
                key not in events and event["evidence"], f"{key}: duplicate or empty"
            )
            require(
                all(
                    event.get(field, "").strip()
                    for field in ("claim", "actor", "scope", "label")
                ),
                f"{key}: incomplete statement",
            )
            when = iso(event["date"])
            require(when >= last, f"{key}: events out of sequence")
            last = when
            target = event.get("target")
            if target:
                require(
                    target in events and iso(events[target]["date"]) <= when,
                    f"{key}: invalid, forward or circular target",
                )
            events[key] = event
    links = {
        k: (e["relation"], e["target"]) for k, e in events.items() if "target" in e
    }
    require(links == RELATIONS, "point, direction or kind of treatment changed")
    require(
        {k: e["relation"] for k, e in events.items() if "target" not in e} == ORIGINS,
        "starting points changed",
    )
    sources = data["sources"]
    require(sources == receipts["sources"], "source titles, dates or URLs changed")
    require(
        set(sources) == {ref["source"] for _, ref in citations(data)}, "source coverage"
    )
    require(
        set(receipts["xml"]) | set(receipts["judgments"]) == set(sources),
        "missing or unused receipt",
    )
    require(
        not (set(receipts["xml"]) & set(receipts["judgments"])), "mixed source types"
    )
    check_judgment_receipts(receipts["judgments"])
    for key, source in sources.items():
        parts = urlsplit(source["url"])
        require(
            parts.scheme == "https" and parts.netloc in APPROVED_HOSTS,
            f"{key}: unexpected address",
        )
        require(
            source["kind"] in {"judgment", "legislation", "explanatory notes"}
            and (source["kind"] == "judgment") == (key in receipts["judgments"]),
            f"{key}: source type mismatch",
        )
    check_dates(events, sources, iso(data["observed"]))
    xml = {}
    for key, expected in receipts["xml"].items():
        blob = gzip.decompress((EVIDENCE / f"{key}.xml.gz").read_bytes())
        require(digest(blob) == expected, f"{key}: source digest mismatch")
        xml[key] = xml_capture(key, sources[key], blob)
    check_statutory_dates(
        xml, events, data["baseline"], MODEL.read_text(encoding="utf-8")
    )
    check_working_time(xml, receipts["judgments"]["agnew"])
    expected_pins = {
        (key, pin): row
        for key, doc in receipts["judgments"].items()
        for pin, row in doc["extracts"].items()
    }
    word_counts = Counter()
    xml_pins = set()
    for event, ref in citations(data):
        key, pin = source_id(ref)
        source = sources[key]
        url, fragment = urldefrag(ref["href"])
        require(url == source["url"], f"{key}: link and source conflict")
        require(
            ref["quote"] and normalise(ref["quote"]) == ref["quote"],
            f"{key} {pin}: malformed quotation",
        )
        word_counts[key] += len(ref["quote"].split())
        if key in xml:
            check_xml_ref(ref, xml[key], fragment)
            require((key, pin) not in xml_pins, f"{key} {pin}: duplicate quotation")
            xml_pins.add((key, pin))
            continue
        row = expected_pins.pop((key, pin), None)
        require(
            row and row["event"] == event["id"], f"{key} {pin}: wrong event or locator"
        )
        require(
            row["page"] > 0 and f"page={row['page']}" == fragment,
            f"{key} {pin}: wrong PDF page",
        )
        require(ref["quote"] == row["excerpt"], f"{key} {pin}: quote mismatch")
        require(
            row["offset"] >= 0
            and row["offset"] + len(ref["quote"]) <= row["characters"],
            f"{key} {pin}: quotation outside paragraph",
        )
    require(not expected_pins, "missing judgment anchors")
    require(len(xml_pins) == 20, "statutory or explanatory anchors changed")
    require(max(word_counts.values()) <= 25, "use short quotations only")
    # Textual control. We compare both limbs of each regulation, not the whole regimes.
    for suffix in ("a", "b"):
        address = f"regulation-5-2-{suffix}"
        require(
            xml_text(xml["parttime"], address) == xml_text(xml["niparttime"], address),
            f"{address}: parallel texts differ",
        )
    for term in ("overruled", "error"):
        word_test(receipts, term)
    gap = (iso(events["deksne-report"]["date"]) - iso(events["agnew-gap"]["date"])).days
    require(gap == 377, "changed interval")
    check_history(data, HISTORY.read_text(encoding="utf-8"))
    return (
        f"{len(data['histories'])} histories, {len(events)} events, "
        f"{sum(1 for _ in citations(data))} quotations, {len(xml)} XML captures, "
        f"{len(receipts['judgments'])} judgment receipts. "
        f"Selected passages: 'overruled' no/no/yes, 'error' yes/yes/no. Gap: {gap} days."
    )


if __name__ == "__main__":
    print(verify(read(RECORDS), read(RECEIPTS)))
