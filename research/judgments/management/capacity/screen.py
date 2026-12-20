"""Find leads in two frozen GOV.UK result sets. No network calls or published case text."""

from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
import gzip
import io
import json
import os
import re
import subprocess
import unicodedata

HERE = Path(__file__).resolve().parent
API = "https://www.gov.uk/api/search.json?filter_format=residential_property_tribunal_decision&"
SUFFIX = "&count=1000&fields=title,link,description,public_timestamp&order=-public_timestamp"
QUERIES = {
    "rtm-filter": API + "filter_tribunal_decision_sub_category=leasehold-disputes-management---right-to-manage" + SUFFIX,
    "rtm-lrm": API + "q=LRM" + SUFFIX,
}
CONTENT = "https://www.gov.uk/api/content/residential-property-tribunal-decisions/"
ASSETS = "https://assets.publishing.service.gov.uk/media/"
REGISTER = HERE / "attachments.json.gz"
# The reasons in Chandos Court are upright. The schedules that follow
# were scanned on their sides, without a rotation flag in the PDF.
CHANDOS = "21de14a0de9e5e61331b0406e97ea191da6f9396da5637ad143ed0b537ad558d"
ROTATION = {CHANDOS: {"from": 13, "through": 110, "clockwise": 270}}

# Remove spacing, including line endings, common ligatures and discretionary
# hyphens *before* searching. Digits, parentheses and bounded gaps matter.
# These are overlapping retrieval aids. A hit need not concern the issue.
PATTERNS = {
    "demise": (
        r"112\(4\)|whetherwithorwithoutoneormoreotherflats|"
        r"(?:morethanone|multiple|several|both|eachof(?:the|its)?\d+)(?:flat|unit)s?|"
        r"(?:single|same|one)(?:long|head|qualifying)?(?:lease(?!hold)|demise|underlease)|"
        r"\d+flats(?:demised|in(?:its|the)demise)|(?:a|an|one)(?:long|head|under)?lease.{0,49}\d+flats"
    ),
    "repeated": (
        r"(?:single|same|one)(?:person|tenant|member|leaseholder|company).{0,80}"
        r"(?:flat|multiple|joint|both|other|several)|"
        r"(?:owner|own|hold|held|leaseholder|lessee|tenant)s?(?:of|inrespectof)?"
        r"(?:both|two|three|four|five|several|multiple|morethanone)(?:ofthe)?(?:flats|leases|units)|"
        r"(?:flats|units)\d+(?:and|&)\d+.{0,58}(?:same|held|leaseholder|owner|member)|"
        r"(?:other|another|different)flat(?:orlease|s?.{0,29}joint)|"
        r"(?:twoproperties|sameconsentform|oneqtperflat|asingleqt)"
    ),
    "joint": (
        r"112\(5\)|75\(7\)|(?:article|art)26\([3456]\)|(?:article|art)27\(4\)|"
        r"(?:joint|coowner|cotenant).{0,91}(?:member|register|admit|participat|consent|appl[yi]|invit)|"
        r"(?:member|register|admit|invit|application).{0,75}(?:jointtenant|jointlease|jointowner)"
    ),
    "capacity": (
        r"in(?:his|their|its|her|an?|that|each|both|any)(?:other|different|personal|joint|individual)?"
        r"capacit(?:y|ies)|inrespectofthatflat|onbehalfof(?:both|theother|thejoint)|"
        r"(?:signed|acting).{0,42}(?:authority|behalf|jointtenant|director)"
    ),
    "entry": (
        r"(?:register|list)of(?:the|its|company)?members|companysregister|"
        r"companiesact(?:1985|2006)|(?:section|s)112\([123]\)|southallcourt|subscriber"
    ),
    "two": r"79\(4\)|(?:only|exactly)twoqualifying|twoqualifyingtenants.{0,35}both",
    "interval": r"107\(2\)|(?:14|fourteen)days.{0,54}(?:last|notice|claim|invit|chang|member|79|107)",
}

# A second screen looks for pairs of explicit dates exactly a fortnight
# apart. A pair may be two directions or a cancelled claim. Do not attribute
# it to an invitation or infer effective service without reading the case.
MONTHS = "January February March April May June July August September October November December".lower().split()
MONTH_NUMBERS = {abbr: n for n, month in enumerate(MONTHS, 1) for abbr in (month, month[:3])}
MONTH_NUMBERS["sept"] = 9
MONTH = "(?:" + "|".join(MONTH_NUMBERS) + ")"
DAY = r"(?P<day>\d{1,2})(?:\s*(?:st|nd|rd|th))?"
YEAR = r"(?P<year>20\d{2}|[012]\d)"
# Retain the narrower search for a day, full month and four-digit year.
# Recognise other forms separately. Restrict two-digit years to 00–29
# and use day before month in a numerical date unless the year comes first.
DATE_PATTERNS = {
    "written": rf"\b{DAY}\s+(?P<month>{'|'.join(MONTHS)})\s+(?P<year>20\d{{2}})\b",
    "named": rf"\b{DAY}[\s./-]*(?P<month>{MONTH})[\s.,/-]*{YEAR}\b",
    "numeric": (rf"(?<![\w/])(?P<day>\d{{1,2}})\s*(?P<sep>[./-])\s*(?P<month>\d{{1,2}})"
                rf"\s*(?P=sep)\s*{YEAR}\b(?!/)"),
    "iso": r"(?<![\w/])(?P<year>20\d{2})-(?P<month>\d{2})-(?P<day>\d{2})\b",
    # Match the first day in '5 and 19 April 2021'. The named pattern
    # reads the second day. Do not infer an unstated year across New Year.
    "shared_month": (rf"\b{DAY}\s*(?:and|to|&|[-–])\s*\d{{1,2}}(?:\s*(?:st|nd|rd|th))?"
                     rf"\s+(?P<month>{MONTH})[\s.,]+{YEAR}\b"),
}


def dated_parts(text):
    for kind, pattern in DATE_PATTERNS.items():
        for m in re.finditer(pattern, text, re.I):
            y, month = m["year"], m["month"].lower()
            number = int(month) if month.isdecimal() else MONTH_NUMBERS.get(month, 0)
            try:
                when = date(int(y) + (2000 if len(y) == 2 else 0), number, int(m["day"]))
            except ValueError:
                continue
            yield kind, m, when


def fortnights(pages):
    mentions, written = defaultdict(set), set()
    for sheet, page in enumerate(pages, 1):
        for kind, match, when in dated_parts(unicodedata.normalize("NFKC", page)):
            mentions[when].add(sheet)
            if kind == "written":
                written.add(when)
    pairs = []
    for start in sorted(mentions):
        end = start + timedelta(days=14)
        if end not in mentions:
            continue
        pair = dict(start=str(start), end=str(end), first=sorted(mentions[start]), last=sorted(mentions[end]))
        additional = [edge for edge, when in (("first", start), ("last", end)) if when not in written]
        if additional:
            pair["extended"] = additional
        pairs.append(pair)
    return pairs


# Suggest a place to read. A partial date cannot establish either a year or
# an interval. Treat a bare ordinal as potentially referring to either side
# of a nearby printed date. Keep the direction and both physical sheets.
INCOMPLETE = {
    "year": rf"\b{DAY}\s*(?:of\s+)?(?P<month>{MONTH})\b(?![\s,./-]*\d{{2,}})",
    "month-year": rf"\b(?P<day>[0-3]?\d)\s*(?:st|nd|rd|th)\b(?!\s*(?:of\s+)?{MONTH}\b)",
}


def leads(pages):
    full, partial = defaultdict(set), set()
    for sheet, page in enumerate(pages, 1):
        text = unicodedata.normalize("NFKC", page)
        used = []
        for _, m, when in dated_parts(text):
            used.append(m.span())
            if len(m["year"]) == 4:
                full[sheet].add(when)
        for missing, pattern in INCOMPLETE.items():
            for m in re.finditer(pattern, text, re.I):
                if any(a <= m.start() < b for a, b in used):
                    continue
                month = MONTH_NUMBERS[m["month"].lower()] if missing == "year" else None
                partial.add((sheet, int(m["day"]), month))
                used.append(m.span())
    for sheet, day, month in partial:
        for other in range(sheet-1, sheet+2):
            for anchor in full[other]:
                for span in (-14, 14):
                    proposed = anchor + timedelta(days=span)
                    if proposed.day == day and month in (None, proposed.month):
                        yield (str(anchor), str(proposed), "year" if month else "month-year", other, sheet)


def adjacent(pages, second, known):
    rows = []
    for name, texts in (("main", pages), ("pdfium", second)):
        for anchor, proposed, missing, first, other in sorted(set(leads(texts))):
            if min(anchor, proposed) not in known:
                rows.append(dict(reader=name, dated=anchor, suggested=proposed, missing=missing,
                                 dated_sheet=first, other_sheet=other))
    return rows


def second_reading(raw):
    """Compare the PDF text layer from another reader, without OCR or joining pages."""
    import pypdfium2
    pages = []
    with pypdfium2.PdfDocument(raw) as pdf:
        for page in pdf:
            try:
                text = page.get_textpage()
                try:
                    pages.append(text.get_text_bounded())
                finally:
                    text.close()
            finally:
                page.close()
    return pages


def check_dates(dates, sheets, name):
    check(isinstance(dates, list) and [p["start"] for p in dates] == sorted({p["start"] for p in dates})
          and all(set(p) - {"extended"} == {"start", "end", "first", "last"} and p["first"] and p["last"] and
                  date.fromisoformat(p["end"])-date.fromisoformat(p["start"]) == timedelta(days=14)
                  and ("extended" not in p or p["extended"] in (["first"], ["last"], ["first", "last"]))
                  for p in dates), "Check fortnight " + name)
    for pair in dates:
        for edge in ("first", "last"):
            pages = pair[edge]
            check(all(type(n) is int and 1 <= n <= sheets for n in pages) and pages == sorted(set(pages)),
                  "Check location " + name)


def check(test, message):
    if not test:
        raise ValueError(message)


def compact(text):
    return re.sub(r"[^a-z0-9()&]", "", unicodedata.normalize("NFKC", text).lower())


def locations(pages):
    """First sheet touched by each match, including matches across a break."""
    body, offsets, size = [], [], 0
    for page in pages:
        part = compact(page)
        offsets.append(size)
        body.append(part)
        size += len(part)
    content = "".join(body)
    return {name: starts for name, pattern in PATTERNS.items()
            if (starts := sorted({bisect_right(offsets, m.start()) for m in re.finditer(pattern, content)}))}


def digest(raw):
    return sha256(raw).hexdigest()


def copy(directory, name, url):
    path = directory / name
    meta = json.loads(path.with_suffix(".json").read_bytes())
    raw = path.read_bytes()
    check(meta["url"] == url and meta["http"] == 200 and "final" not in meta
          and meta["sha256"] == digest(raw) and meta["bytes"] == len(raw), "Receipt for " + name)
    return raw, {k: meta[k] for k in ("observed", "bytes", "sha256")}


def ocr_pages(raw, numbers):
    import pypdfium2
    adjustment = ROTATION.get(digest(raw))
    with pypdfium2.PdfDocument(raw) as pdf:
        for number in numbers:
            page = pdf[number - 1]
            try:
                turn = (adjustment["clockwise"] if adjustment and
                        adjustment["from"] <= number <= adjustment["through"] else 0)
                image = page.render(scale=2.3, rotation=turn).to_pil().convert("L")
                buffer = io.BytesIO()
                image.save(buffer, format="PNG")
                out = subprocess.run(["tesseract", "stdin", "stdout", "-l", "eng"], check=True,
                                     input=buffer.getvalue(), capture_output=True, timeout=60,
                                     env={**os.environ, "OMP_THREAD_LIMIT": "1"})
                yield number, out.stdout.decode()
            finally:
                page.close()


def extract(path, raw, kind):
    if kind != "pdf":
        word = subprocess.run(["textutil", "-convert", "txt", "-stdout", "-format", kind, str(path)],
                              check=True, capture_output=True)
        return [word.stdout.decode()], []
    import pypdf
    with pypdf.PdfReader(io.BytesIO(raw)) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
    numbers = [n for n, page in enumerate(pages, 1) if len(page.strip()) < 100]
    if numbers:
        for n, value in ocr_pages(raw, numbers):
            pages[n-1] = value
    return pages, numbers


def collate(directory):
    """Optional source-level replay from the unmodified responses and sidecars."""
    searches, listings = {}, {}
    for name, url in QUERIES.items():
        raw, receipt = copy(directory / "primary", name, url)
        data = json.loads(raw)
        results = {r["link"]: r["public_timestamp"] for r in data["results"]}
        check(data["start"] == 0 and len(results) == len(data["results"]) == data["total"],
              "Truncated or repeated result " + name)
        searches[name] = dict(url=url, total=data["total"], **receipt)
        for path, timestamp in results.items():
            event = listings.setdefault(path, dict(timestamp=timestamp, found=[]))
            check(event["timestamp"] == timestamp, "Different publication dates " + path)
            event["found"].append(name)
    entries = []
    order = sorted(listings, key=lambda p: (listings[p]["timestamp"], p), reverse=True)
    for i, link in enumerate(order):
        raw, rec = copy(directory / "ftt", f"entry-{i:03d}", "https://www.gov.uk/api/content" + link)
        listing = json.loads(raw)
        check(listing["base_path"] == link, "Unmatched GOV.UK page " + link)
        assets = []
        for j, a in enumerate(listing["details"]["attachments"]):
            name, url = f"p{i:03d}-{j}", a["url"]
            data, obs = copy(directory / "papers", name, url)
            kind = "pdf" if data.startswith(b"%PDF-") else url.rsplit(".", 1)[1].lower()
            check(kind in {"pdf", "docx", "doc"}, "Unexpected format " + name)
            pages, ocr = extract(directory / "papers" / name, data, kind)
            second = second_reading(data) if kind == "pdf" else []
            first, other = fortnights(pages), fortnights(second)
            known = {r["start"] for r in first + other}
            assets.append(dict(id=name, url=url, **obs, format=kind, sheets=len(pages), ocr=ocr,
                               sparse=[n for n, p in enumerate(pages, 1) if len(p.strip()) < 100],
                               hits=locations(pages), fortnights=first, pdfium=other if kind == "pdf" else None,
                               incomplete=adjacent(pages, second, known)))
        entries.append(dict(path=link, **listings[link], **rec, attachments=assets))
    return dict(searches=searches, patterns=PATTERNS, dates=DATE_PATTERNS, incomplete=INCOMPLETE,
                rotation=ROTATION, entries=entries)


def receipt(row):
    check(type(row["bytes"]) is int and row["bytes"] > 0
          and re.fullmatch(r"[0-9a-f]{64}", row["sha256"])
          and row["observed"].startswith("2026-12-20T") and row["observed"].endswith("+00:00"),
          "Missing raw receipt")


def validate(data):
    check(data["rotation"] == ROTATION, "Check OCR orientation")
    check(data["patterns"] == PATTERNS and data["searches"].keys() == QUERIES.keys(), "Check search boundaries")
    check(data["dates"] == DATE_PATTERNS and data["incomplete"] == INCOMPLETE, "Check calendar search")
    for name, url in QUERIES.items():
        row = data["searches"][name]
        receipt(row)
        check(row["url"] == url, "Check query " + name)
    entries = data["entries"]
    order = [(e["timestamp"], e["path"]) for e in entries]
    check(len(entries) == len({p for t, p in order}) == 370 and order == sorted(order, reverse=True),
          "Publication order or coverage")
    seen, assets, urls = Counter(), {}, set()
    for i, e in enumerate(entries):
        receipt(e)
        check(("https://www.gov.uk/api/content" + e["path"]).startswith(CONTENT)
              and e["found"] and e["found"] == [q for q in QUERIES if q in e["found"]]
              and e["attachments"], "Check listing " + str(i))
        seen.update(e["found"])
        for j, a in enumerate(e["attachments"]):
            name = f"p{i:03d}-{j}"
            receipt(a)
            check(a["id"] == name and a["url"].startswith(ASSETS) and a["url"] not in urls
                  and a["format"] in ("doc", "docx", "pdf") and a["url"].lower().endswith("." + a["format"])
                  and type(a["sheets"]) is int and a["sheets"] > 0, "Check file " + name)
            if a["format"] != "pdf":
                check(a["sheets"] == 1 and not a["ocr"], "Word document treated as single text")
            check(a["hits"].keys() <= PATTERNS.keys() and all(a["hits"].values()), "Unknown or empty result " + name)
            check_dates(a["fortnights"], a["sheets"], name)
            if a["format"] == "pdf":
                check_dates(a["pdfium"], a["sheets"], name)
            else:
                check(a["pdfium"] is None, "Word file in PDF-only check " + name)
            for pages in [a["ocr"], a["sparse"], *a["hits"].values()]:
                check(all(type(n) is int and 1 <= n <= a["sheets"] for n in pages)
                      and pages == sorted(set(pages)), "Check location " + name)
            assets[name] = a
            urls.add(a["url"])
    check(seen == {q: data["searches"][q]["total"] for q in QUERIES} == {"rtm-filter": 326, "rtm-lrm": 279},
          "Query coverage")
    files = list(assets.values())
    check(assets["p116-0"]["sha256"] == CHANDOS and
          assets["p116-0"]["ocr"] == list(range(1, 111)), "Check the scanned schedules")
    summary = {
        "searches": data["searches"], "both": sum(seen.values()) - len(entries),
        "listings": len(entries), "earliest_post": order[-1][0], "latest_post": order[0][0],
        "attachments": len(files), "different_files": len({r["sha256"] for r in files}),
        "formats": dict(Counter(r["format"] for r in files)),
        "pdf_sheets": sum(r["sheets"] for r in files if r["format"] == "pdf"),
        "ocr_sheets": sum(len(r["ocr"]) for r in files),
        "rotated_sheets": sum(v["through"] - v["from"] + 1 for v in ROTATION.values()),
        "still_short": sum(len(r["sparse"]) for r in files),
        "attachments_matching": {group: sum(group in r["hits"] for r in files) for group in PATTERNS},
        "matched_any": sum(bool(r["hits"]) for r in files),
        "dated_pairs": sum(len(a["fortnights"]) for a in files),
        "attachments_with_pairs": sum(bool(a["fortnights"]) for a in files),
    }
    check((summary["attachments"], summary["different_files"], summary["formats"], summary["pdf_sheets"],
           summary["ocr_sheets"], summary["still_short"]) ==
          (381, 377, {"pdf": 379, "doc": 1, "docx": 1}, 3590, 137, 23), "Recheck files or text extraction")
    return assets, summary


def calendar_review(assets, readings):
    """One review per candidate, retaining both readers' page lists and duplicate publications."""
    def candidates(field):
        return {(name, p["start"]): p for name, a in assets.items() for p in (a[field] or [])}

    first, second = candidates("fortnights"), candidates("pdfium")
    combined = first | second
    written = {k for series in (first, second) for k, p in series.items() if "extended" not in p}
    roles = {"deadline", "withdrawn", "withdrawal", "question", "admission", "registration",
             "discrepancy", "procedure", "claim", "charges", "other", "split"}
    distinct, classes, seen = {}, Counter(), set()
    for item in readings:
        key = item["copy"], item["start"]
        check(key in combined and key not in seen, "Missing source or duplicate date review " + str(key))
        seen.add(key)
        check(item["role"] in roles and item["note"].strip() and
              set(item["sheets"]) in ({"first"}, {"last"}, {"first", "last"}), "Calendar review " + str(key))
        for end, n in item["sheets"].items():
            check(type(n) is int and any(key in series and n in series[key][end] for series in (first, second)),
                  "Review cites an unobserved sheet " + str(key))
        repeated = assets[key[0]]["sha256"], key[1]
        reading = item["role"], item["sheets"], item["note"]
        check(distinct.setdefault(repeated, reading) == reading, "Inconsistent duplicate " + str(key))
        classes[item["role"]] += 1
    check(seen == combined.keys(), "Incomplete date review")
    return {"primary": len(first), "pdfium": len(second), "shared": len(first.keys() & second.keys()),
            "same_locations": sum(all(first[k][edge] == second[k][edge] for edge in ("first", "last"))
                                  for k in first.keys() & second.keys()),
            "written": len(written), "additional": len(combined.keys() - written),
            "candidates": len(seen), "attachments": len({k for k, d in seen}),
            "distinct_file_and_date": len(distinct), "categories": dict(classes),
            "after_split_digits": len(seen) - classes["split"],
            "distinct_after_split_digits": sum(r[0] != "split" for r in distinct.values()),
            "readings": readings}


def incomplete_review(assets, readings):
    """Check the search leads independently of the review of printed pairs."""
    leads_by_date = defaultdict(set)
    locations = set()
    for name, doc in assets.items():
        printed = {r["start"] for r in doc["fortnights"] + (doc["pdfium"] or [])}
        for hit in doc["incomplete"]:
            actual, guess = (date.fromisoformat(hit[f]) for f in ("dated", "suggested"))
            first, other = hit["dated_sheet"], hit["other_sheet"]
            method = hit["reader"]
            key = name, str(min(actual, guess))
            point = (name, method, actual, guess, hit["missing"], first, other)
            check(type(first) is int and type(other) is int and
                  1 <= min(first, other) <= max(first, other) <= doc["sheets"] and abs(first-other) <= 1 and
                  (method == "main" or method == "pdfium" and doc["format"] == "pdf") and
                  hit["missing"] in INCOMPLETE and point not in locations and
                  abs((actual-guess).days) == 14 and key[1] not in printed, "Bad date lead " + name)
            locations.add(point)
            leads_by_date[key].add(method)
    roles, reviewed = Counter(), {}
    for r in readings:
        key = r["copy"], r["start"]
        check(key in leads_by_date and key not in reviewed and r["note"].strip()
              and r["role"] in {"ordinal", "period", "context", "procedure", "claim", "receipt"},
              "Unexpected date lead review " + str(key))
        roles[r["role"]] += 1
        reviewed[key] = r
    check(reviewed.keys() == leads_by_date.keys(), "Missing date lead review")
    return {"attachments": len({name for name, _ in reviewed}), "candidates": len(reviewed),
            "both": sum(len(readers) == 2 for readers in leads_by_date.values()),
            "locations": len(locations), "categories": dict(roles),
            "limit": "One date is conjectural. Never add these leads to the count of observed pairs.",
            "readings": readings}


def review(copies=None):
    raw = gzip.decompress(REGISTER.read_bytes())
    data = json.loads(raw)
    assets, summary = validate(data)
    if copies:
        check(collate(copies) == data, "Fresh extraction differs from the December screen")
    readings = json.loads((HERE / "fortnights.json").read_bytes())
    incomplete = json.loads((HERE / "incomplete.json").read_bytes())
    return assets, dict(summary, register_sha256=digest(raw), review=calendar_review(assets, readings),
                        incomplete=incomplete_review(assets, incomplete))
