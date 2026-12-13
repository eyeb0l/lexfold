"""Check the nine notes offline. With --fetch, re-read selected public pages and PDFs."""
import argparse
import gzip
import hashlib
import io
import json
import re
import subprocess
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, urlsplit
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[1]
NOTES = HERE.parent / "work.json"
RECEIPTS = HERE / "observations.json"

# Document numbers count from one within the named proposal. Page 0 means HTML.
# Each test looks for short source fragments, never for the legal conclusion.
CHECKS = {
    "TX-01/4": {0: ["More than 80 per cent", "less than £1000 after a claim"]},
    "TX-01/5": {0: ["80 per cent or more", "remove the following year"]},
    "TX-01/6": {26: ["A356 is less than £1,000", "A356 is less than box A358"],
                27: ["Claim to reduce", "lower of A359 and A360"]},
    "EM-01/1": {0: ["download or print", "Unable to make a determination", "save and return"]},
    "EM-01/2": {0: ["reject a substitute", "putting incorrect answers"]},
    "EM-01/3": {0: ["14 October 2026", "Great Britain", "carry out the work personally"]},
    "EM-02/1": {5: ["no set rota"], 9: ["able to cover the desk", "after 00:00"]},
    "EM-02/2": {4: ["14 days only is well founded"]},
    "EM-02/3": {8: ["residual 14 days"], 23: ["figure of £750", "cross appeal must be dismissed"]},
    "SS-01/1": {2: ["£725.34", "£722.00", "£27.60", "£697.74", "£1,264.83"],
                10: ["correctly reported and received"], 11: ["uniform"], 13: ["refuse the appeal"]},
    "SS-01/2": {0: ["27 November 2026", "26 October 2026"]},
    "SS-01/4": {0: ["usually be adjusted automatically", "tell us in your online account"]},
    "RG-01/1": {0: ["21 April 2026", "£2,006", "£1,934", "£3,086", "£2,974"]},
    "RG-01/2": {0: ["SQE1 £1,934 and SQE2 £2,974", "recognition within the UK",
                    "Recognition for professionals outside the UK"]},
    "RG-01/4": {0: ["no statutory requirement for regulators to input information"]},
    "RG-02/1": {4: ["England and Wales"], 6: ["3-month period", "a new document will be required",
                                         "share this document directly"]},
    "RG-02/2": {0: ["upload a certificate of good standing", "within 3 months"]},
    "RG-02/3": {0: ["accept third-party requests", "no fee for this application"]},
    "PR-01/2": {0: ["NHS LPP/2022/012", "27/03/2024", "27/03/2028"]},
    "CJ-01/1": {0: ["19 August 2025", "within 14 days of your claim being issued",
                    "within 14 days of the claim being issued"]},
    "CJ-01/2": {0: ["fifth day after", "irrespective of whether", "rule 7.4(1)(b)",
                    "within 14 days of service of the particulars"]},
    "CJ-01/3": {0: ["within 14 days after service of the claim form", "four months after"]},
    "CJ-01/4": {0: ["clear days", "the day on which the period begins", "16 October"]},
    "CJ-01/5": {0: ["other than a claim form, served within the United Kingdom"]},
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def compact(text):
    return " ".join(text.split())


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.anchors = set()
        self.hidden = False

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden = True
        for key, value in attrs:
            if key == "id" or (tag == "a" and key == "name"):
                self.anchors.add(value)

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = False

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def fetch(label, link):
    url, fragment = urldefrag(link)
    require(urlsplit(url).hostname in {
        "www.gov.uk", "assets.publishing.service.gov.uk", "www.regulated-professions.service.gov.uk",
        "www.sra.org.uk", "lawsoc-ni.org", "www.noecpc.nhs.uk", "www.justice.gov.uk"
    }, f"Not a public page selected for replay: {url}")
    response = subprocess.check_output([
        "curl", "--fail", "--silent", "--show-error", "--location", "--max-time", "30",
        "--proto", "=https", "--write-out", "%{http_code}", url
    ])
    raw = response[:-3]
    require(response[-3:] == b"200", f"Unexpected response for {url}")
    tests = CHECKS[label]
    if 0 in tests:
        page = Page()
        page.feed(raw.decode("utf-8"))
        require(not fragment or fragment in page.anchors, f"Missing anchor in {link}")
        passages = {0: compact(" ".join(page.parts))}
    else:
        from pypdf import PdfReader
        require(raw.startswith(b"%PDF-"), f"Expected PDF at {url}")
        pdf = PdfReader(io.BytesIO(raw))
        require(fragment in {f"page={n}" for n in tests}, f"Unchecked PDF link at {link}")
        passages = {n: compact(pdf.pages[n - 1].extract_text()) for n in tests}
    hits = {str(n): [passages[n].count(term) for term in terms] for n, terms in tests.items()}
    check_hits(label, hits)
    return {"url": url, "observed": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "http": 200, "sha256": digest(raw), "counts": hits}


def check_hits(label, hits):
    require(set(hits) == {str(n) for n in CHECKS[label]}, f"Missing page in {label}")
    for n, terms in CHECKS[label].items():
        counts = hits[str(n)]
        require(len(counts) == len(terms), f"Missing counts: {label}")
        for term, count in zip(terms, counts):
            require(type(count) is int and count > 0, f"{label} page {n}, missing {term!r}")
    if label == "RG-01/2":
        require(hits["0"][0] == 2, "Expected two occurrences of the pair of old fees")


def legislative_sources(urls):
    pending = set(urls)
    for study in ("formal", "changes"):
        directory = RESEARCH / study / "evidence"
        for entry in read(directory / "manifest.json").values():
            url = entry["url"].removesuffix("/data.xml")
            if url not in pending:
                continue
            raw = gzip.decompress((directory / entry["file"]).read_bytes())
            require(digest(raw) == entry["sha256"], f"Changed CLML: {url}")
            identifier = ElementTree.fromstring(raw).findtext(".//{http://purl.org/dc/elements/1.1/}identifier")
            require(urlsplit(identifier).hostname == "www.legislation.gov.uk"
                    and urlsplit(identifier).path == urlsplit(url).path, f"Wrong identifier: {url}")
            pending.remove(url)
    require(not pending, f"Missing archived statutory sources: {pending}")


def notices(urls):
    records = read(HERE / "notices.json")
    require({f"https://www.find-tender.service.gov.uk/Notice/{key}/PDF" for key in records} == urls,
            "Notice addresses differ from the checked notes")
    nhs = records["000595-2026"]
    require(nhs["published"][:10] == "2026-01-06" < "2026-02-23" < nhs["old"] == "2026-03-26"
            and "2027-03-01" < nhs["new"] == "2028-03-27" < "2028-09-27" < "2029-02-23",
            "Check the actual change, the proposed extension and the statutory limits")
    a, b = records["005237-2025"], records["005238-2025"]
    require(a["published"] == b["published"] == "2025-02-14 16:19"
            and a["original"] == b["original"] == "2025/S 000-005205"
            and {a["field"], b["field"]} == {"II.1.7", "V.2.4"}
            and a["new"] == b["new"] == "5000000.00", "East Suffolk corrections do not pair")
    hull = records["080117-2025"]
    require(int(hull["new"]) - int(hull["old"]) == hull["variation_gbp"] == 44000,
            "Hull variation arithmetic")


def examples(notes):
    # Only the stated examples. Tax amounts use pence and assume a valid reduction claim.
    require(90000 < 100000 == 500000 - 400000 == 500000 // 5 and 90000 // 2 == 45000,
            "Initial threshold and subsequent claim")
    require(72534 - 2760 == 69774 < 72200 < 72534, "Riley earnings")
    require((2006 + 3086, 1934 + 2974, 5092 - 4908) == (5092, 4908, 184), "Examination fees")
    issue, particulars = date(2026, 11, 2), date(2026, 11, 17)
    deemed, period = issue + timedelta(days=5), timedelta(days=14)
    require(deemed == date(2026, 11, 7) and deemed.weekday() == 5, "Fifth day falls on Saturday")
    require(issue + period == date(2026, 11, 16) < particulars <= deemed + period
            and particulars.weekday() == 1 and particulars + period == date(2026, 12, 1),
            "Two certificate dates")
    for key, markers in {
        "TX-01": ["£5,000", "£4,000", "£1,000", "£900", "£450"],
        "SS-01": ["£725.34", "£27.60", "£697.74", "£722", "£1,264.83"],
        "RG-01": ["£5,092", "£4,908", "£184"],
        "PR-01": ["23 February 2026", "27 March 2028", "27 September 2028", "23 February 2029"],
        "PR-02": ["4.19 pm", "2025/S 000-005205", "II.1.7", "V.2.4", "5,000,000", "£88,000", "£132,000"],
        "CJ-01": ["Monday 2 November 2026", "Saturday 7 November", "16 November",
                  "Tuesday 17 November", "1 December"],
    }.items():
        text = " ".join(notes[key][field] for field in ("title", "evidence", "consequence"))
        require(all(marker in text for marker in markers), f"Worked example has changed: {key}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="repeat 24 HTML/PDF observations")
    parser.add_argument("--candidate", type=Path, help="write a new, separate record with --fetch")
    args = parser.parse_args()
    if args.candidate and not args.fetch:
        parser.error("--candidate requires --fetch")
    notes = read(NOTES)
    require(set(notes) == {d["id"] for d in read(RESEARCH / "work/data.json")["dossiers"]},
            "Proposal IDs differ")
    links = {f"{key}/{n}": item["url"] for key, row in notes.items()
             for n, item in enumerate(row["sources"], 1)}
    urls = {urldefrag(link).url for link in links.values()}
    statutory = {url for url in urls if urlsplit(url).hostname == "www.legislation.gov.uk"}
    manual = {url for url in urls if urlsplit(url).hostname == "www.find-tender.service.gov.uk"}
    require({urldefrag(links[label]).url for label in CHECKS} == urls - statutory - manual,
            "Source selection has changed")
    legislative_sources(statutory)
    notices(manual)
    examples(notes)
    saved = {} if args.candidate else read(RECEIPTS)
    if not args.candidate:
        require(set(saved) == set(CHECKS), "Receipt list has changed")
        for label, row in saved.items():
            require(datetime.fromisoformat(row["observed"]).date() == date(2026, 12, 13),
                    f"Unexpected day of observation: {label}")
            require(row["url"] == urldefrag(links[label]).url and row["http"] == 200
                    and re.fullmatch("[a-f0-9]{64}", row["sha256"]), f"Bad receipt: {label}")
            check_hits(label, row["counts"])
    if args.fetch:
        fresh = {label: fetch(label, links[label]) for label in CHECKS}
        if args.candidate:
            with args.candidate.open("x", encoding="utf-8") as out:
                json.dump(fresh, out, ensure_ascii=False, indent=2)
                out.write("\n")
        else:
            print("Changed response bytes:", [key for key in fresh if fresh[key]["sha256"] != saved[key]["sha256"]])
    print(f"{len(notes)} proposals, {len(urls)} documents, {len(statutory)} archived XML, "
          f"{len(CHECKS)} {'refetched' if args.fetch else 'recorded'} HTML/PDF, {len(manual)} transcribed notices")


if __name__ == "__main__":
    main()
