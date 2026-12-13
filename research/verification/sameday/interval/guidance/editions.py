"""Trace guidance dates to archived GOV.UK releases and two independent PDF readings."""
from argparse import ArgumentParser
from contextlib import closing
from datetime import date, datetime
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
CATALOGUE = HERE / "receipts.json"
REPORT = HERE / "readings.json"
EXAMPLES = HERE.parent / "independent" / "examples.json"
PAGE = {"2022": (22,24,25,26,42), "2024": (24,26,27,28,44), "2025": (21,23,24,25,41),
        "2026": (13,21,23,24,25,27)}
COLUMNS = {
    "earlier-467": "removal custody reception days first last",
    "earlier-1": "sentence removal crd expiry custody removal crd days days custody release expiry",
    "earlier-2": ("sentence removal crd expiry custody separate removal crd days days custody "
                  "release expiry release"),
    "earlier-3": "sentence removal crd expiry custody days removal crd days candidate expiry release",
    "earlier-4": "sentence earliest crd removal custody expiry days custody release",
    "2026-6": "sentence crd expiry earliest removal custody first last days crd days release expiry days new_expiry",
    "2026-7": "sentence crd expiry earliest removal custody first last days custody days release new_expiry",
    "2026-8": ("sentence crd expiry earliest removal custody released rearrested first malformed "
               "days custody days initial_release initial_expiry extra_first extra_last extra_days "
               "initial_release extra_days release initial_expiry extra_days new_expiry"),
}
GOV = "https://www.gov.uk/government/publications/early-removal-of-foreign-national-prisoners-psi-042013"
ARCHIVE = "https://webarchive.nationalarchives.gov.uk/ukgwa/"
ASSETS = "https://assets.publishing.service.gov.uk/"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def text_hash(text):
    return digest(text.encode("utf-8"))


def physical_pages(year, key):
    if year == "2026":
        return [{"2026-6": 24, "2026-7": 25, "2026-8": 27}[key]]
    first, second = PAGE[year][2:4]
    if key == "earlier-467":
        return [first]
    return [first, second] if key == "earlier-1" else [second]


class Attachments(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()

    def handle_starttag(self, tag, attrs):
        href = dict(attrs).get("href") or ""
        if tag == "a" and href.startswith(ASSETS) and href.lower().endswith(".pdf"):
            self.urls.add(href)


def normalise(text):
    return "".join(text.lower().split())


def segment(text, start, end=None):
    require(text.count(start) == 1, "Start of passage " + start)
    block = text.split(start, 1)[1]
    if end is not None:
        require(block.count(end) == 1, "End of passage " + end)
        block = block.split(end, 1)[0]
    return block


def illustrated(key, text):
    numbers = re.findall(r"[0-9]{2}/[0-9]{2}/[0-9]{2,5}|[0-9]+(?:ual)?days", text)
    fields = COLUMNS[key].split()
    require(len(numbers) == len(fields), "Field count in " + key)
    values = {}
    for field, value in zip(fields, numbers, strict=True):
        if field == "malformed":
            require(value == "16/04/20222" and value + "(inclusive)" in text, "Unexpected period date")
        elif field in {"days", "extra_days"}:
            suffix = "ualdays" if field == "extra_days" else "days"
            require(value.endswith(suffix), "Units of " + field)
            value = int(value.removesuffix(suffix))
        else:
            day, month, year = value.split("/")
            require(len(year) in (2,4), "Unexpected year in " + value)
            value = date(int(year)+(2000 if len(year)==2 else 0),int(month),int(day)).isoformat()
        require(values.get(field, value) == value, "Repeated field disagrees in " + key + "/" + field)
        values[field] = value
    places = {"UK": "removedfromtheukearlyunderers", "prison": "removalfromprison:",
              "unspecified": "removedearlyundererson"}
    if key == "earlier-467":
        places["prison"] = "removedfromprisonundererson"
    found = [name for name, wording in places.items() if wording in text]
    require(len(found) == 1, "Removal event in " + key)
    return dict(removal_event=found[0], **values)


def observations(year, pages):
    def location(page, names):
        for name, fragment in names.items():
            require(pages[page].count(fragment) == 1, f"Missing or ambiguous {year}/{page}/{name}")
        return list(names)

    if year != "2026":
        travel, rule, first, second, faq = PAGE[year]
        tests = {
            travel: location(travel, {
                "overnight_before_flight": "morningflightandmayneedtobeheldovernight",
                "removal_centre": "overnightinanimmigrationremovalcentre",
            }),
            rule: location(rule, {
                "opening_earlier_UK": "removedfromtheukundertheersbefore28june2022",
                "opening_later_UK": "removedfromtheukundertheersonorafterthatdate",
                "later_heading_prison": "removedfromprisonundertheersonorafter28/06/2022",
                "later_body_UK": "removedfromtheukunderersonorafter28june2022",
                "earlier_heading_prison": "removedfromprisonundertheersbefore28/06/2022",
                "earlier_body_prison": "removedfromprisoncustodyundertheersbefore28june2022",
            }),
            first: location(first, {"earlier_prison": "removalfromprisonundertheerstookplacebefore28june2022"}),
            faq: location(faq, {
                "earlier_prison": "removalfromprisonundertheerstookplacebefore28june2022",
                "later_prison": "removalfromprisonundertheerstookplaceonorafter28june2022",
            }),
        }
        both = pages[first] + pages[second]
        examples = {"earlier-467": illustrated("earlier-467", segment(pages[first], "forexample:", "ifremovalundertheerstookplacebeforeinitial"))}
        markers = [f"7.{4+n}example{n}:" for n in range(1,5)] + ["re-releasedatesforthoseremoved"]
        for i, (start, end) in enumerate(zip(markers, markers[1:]), 1):
            key = f"earlier-{i}"
            examples[key] = illustrated(key, segment(both,start,end))
    else:
        tests = {
            13: location(13, {"transfer": "2.27anfnp", "qualification": "ideally,fnpsshouldnot",
                              "hours": "48hoursbeforethetravelarrangements"}),
            21: location(21, {"morning": "sundaymorningflight", "centre": "initiallybetoanimmigrationremovalcentre"}),
            23: location(23, {"later_prison": "removedfromprisoncustodyunderersonorafterthe28june2022",
                              "earlier_prison": "removedfromprisoncustodyunderersbeforethe28june2022",
                              "exception": "willnotautomaticallycountastimeserved"}),
            24: location(24, {"postponed": "2.92allreleasedates", "start": "betweenthedateofremovalfromprisoncustody"}),
            25: location(25, {"earlier_balance": "2.98theoutstandingcustodialperiod",
                              "day_after": "fromthedayafterremovalfromprisoncustody",
                              "first_day": "appliedfromthedateofarrest", "cap": "cannotservebeyondthisdate"}),
            27: location(27, {"centre": "2.107timespentinanimmigrationremovalcentre",
                              "failed_removal": "2.108failedremovals", "exception": "2.109otherthanthescenario"}),
        }
        examples = {}
        for n, page, end in [(6,24,"2.94"),(7,25,None),(8,27,"2.107")]:
            key = "2026-" + str(n)
            examples[key] = illustrated(key, segment(pages[page],"example"+str(n)+"sds",end))
    return {str(p): items for p, items in tests.items()}, examples


def read_pages(year, file, issued):
    from pypdf import PdfReader
    from pypdfium2 import PdfDocument
    first = PdfReader(file)
    pages, hashes = {}, {}
    with PdfDocument(file) as second:
        require(len(first.pages) == len(second), "Readers disagree on page count")
        for n in PAGE[year]:
            value = normalise(first.pages[n-1].extract_text())
            with closing(second[n-1]) as page, closing(page.get_textpage()) as text:
                require(value == normalise(text.get_text_bounded()), "Reader disagreement " + str(n))
            match = re.match(r"page([0-9]+)psi04/2013(?:(?:updateissued|re-issued)([0-9/]{10}|tbc))?",value)
            require(match, "Page and issue header")
            stamp = match[2]
            if year == "2024" and n == 44:
                require(stamp == "tbc", "2024 FAQ issue header")
            elif year == "2025" and n == 41:
                require(stamp is None, "2025 FAQ issue header")
            else:
                require(stamp == date.fromisoformat(issued).strftime("%d/%m/%Y"), "Issue header")
            pages[n] = value[match.end():]
            hashes[str(n)] = dict(printed=int(match[1]), header=stamp, characters=len(value),
                                  page_sha256=text_hash(value), body_sha256=text_hash(pages[n]))
    markers, examples = observations(year,pages)
    return dict(pages=len(first.pages), matched=hashes, markers=markers, examples=examples)


def acquire(directory, book, data):
    contents, names = {}, {}
    for row in book.values():
        path = directory / row["file"]
        raw = path.read_bytes()
        require(len(raw) == row["bytes"] and digest(raw) == row["sha256"], "Changed original " + path.name)
        if path.suffix == ".html":
            reader = Attachments()
            reader.feed(raw.decode("utf-8"))
            reader.close()
            require(len(reader.urls) == 1, "Unexpected attachments")
            contents[path.name] = next(iter(reader.urls))
        elif path.suffix == ".pdf":
            names[path.name] = path
    issue = {}
    for year, record in data["editions"].items():
        issue[year] = read_pages(year, names[record["pdf"]], record["issued"])
    return dict(links=contents, editions=issue, receipts_sha256=digest(CATALOGUE.read_bytes()),
                examples_sha256=digest(EXAMPLES.read_bytes()))


def check(book, data, report):
    require(report["receipts_sha256"] == digest(CATALOGUE.read_bytes()), "Receipts changed")
    require(report["examples_sha256"] == digest(EXAMPLES.read_bytes()), "Calendar transcription changed")
    require(len(book) == len({v["file"] for v in book.values()}) == 16, "Original inventory")
    require(set(data["editions"]) == set(report["editions"]) == set(PAGE), "Editions")
    seen, addresses, landing = {}, {}, {}
    for key, row in book.items():
        require(row["http"] == 200 and row["bytes"] > 0, "Unsuccessful capture")
        require(re.fullmatch(r"[a-f0-9]{64}",row["sha256"]), "Invalid digest")
        if key == "20261213-direct":
            require(row["file"] == "psi-2026.pdf", "Direct source")
            continue
        when = datetime.fromisoformat(row["memento"])
        target = ARCHIVE + when.strftime("%Y%m%d%H%M%S") + "id_/" + row["source"]
        require(row["url"] == target and row["code"] == 307, "Memento does not match returned URL")
        require(when <= datetime.fromisoformat(row["observed"]), "Observation predates its memento")
        if row["source"] == GOV:
            landing[row["file"]] = report["links"][row["file"]]
        else:
            require(row["source"].startswith(ASSETS), "Unexpected PDF publisher")
            seen[row["file"]] = row
            addresses.setdefault(row["source"],set()).add(row["sha256"])
    require(len(landing) == 9 and landing == report["links"] and len(seen) == 6, "Archive sample")
    require(set(landing.values()) == set(addresses) and len(addresses) == 4, "Different release links")
    require(all(len(v)==1 for v in addresses.values()), "Two versions at one PDF address")
    chronology = [(row["memento"],landing[row["file"]]) for row in book.values() if row.get("source")==GOV]
    expected = [(y,seen[data["editions"][y]["pdf"]]["source"]) for y,count in
                (("2022",4), ("2024",3), ("2025",1), ("2026",1)) for _ in range(count)]
    require([x[1] for x in sorted(chronology)] == [x[1] for x in expected], "Release order changed")
    active = book["20261213-direct"]
    require({active["sha256"]} == addresses[active["url"]] == {data["editions"]["2026"]["sha256"]},
            "March guidance and direct download")
    reference = None
    cases = {row["id"]:row for row in data["examples"]}
    require(set(cases) == set(COLUMNS), "Example identifiers")
    checked = 0
    for year, observed in report["editions"].items():
        claim = data["editions"][year]
        require(seen[claim["pdf"]]["sha256"] == claim["sha256"], "Transcribed edition")
        require(list(observed["matched"]) == list(map(str,PAGE[year])), "Page inventory")
        for page, row in observed["matched"].items():
            require(0 < row["printed"] <= int(page) <= observed["pages"], "Page range")
            require(row["characters"] > 0 and all(re.fullmatch(r"[a-f0-9]{64}",row[f])
                    for f in ("page_sha256","body_sha256")), "Page fingerprint")
            if (year,page) not in {("2024","44"),("2025","41")}:
                require(date.fromisoformat(claim["issued"]).strftime("%d/%m/%Y") == row["header"], "Date of issue")
        require(len(observed["markers"]) == (6 if year=="2026" else 4), "Page marker count")
        if year != "2026":
            returns = [observed["matched"][str(n)]["body_sha256"] for n in PAGE[year][1:4]]
            if reference is None:
                reference = returns
            require(returns == reference, "An earlier return passage changed")
        expected = {k for k,r in cases.items() if year in r["physical_pages"]}
        require(set(observed["examples"]) == expected, "Examples by edition")
        for key, values in observed["examples"].items():
            claim = cases[key]
            require(claim["physical_pages"][year] == physical_pages(year, key), "Illustration location")
            fields = claim["inputs"].copy()
            fields.update(fields.pop("further_gap",{}))
            fields.update({"new_expiry" if k=="expiry" and key.startswith("2026") else k:v
                           for k,v in claim["published"].items()})
            for name, value in fields.items():
                if value is not None:
                    require(values.get(name)==value, f"{year} {key}: {name} is not the extracted value")
            checked += 1
    require(checked == 18, "Illustration count")
    return checked


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--originals",type=Path,help="Directory containing the 16 files in receipts.json")
    parser.add_argument("--record",action="store_true")
    options = parser.parse_args()
    if options.record and not options.originals:
        parser.error("Recording requires --originals")
    catalogue, examples = load(CATALOGUE), load(EXAMPLES)
    record = acquire(options.originals,catalogue,examples) if options.originals else load(REPORT)
    count = check(catalogue,examples,record)
    if options.record:
        REPORT.write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n", encoding="utf-8")
    require(record == load(REPORT), "Changed PDF observations")
    print(f"Checked {count} illustrations across four editions",
          "against originals with two PDF readers" if options.originals else "from the recorded fields")
