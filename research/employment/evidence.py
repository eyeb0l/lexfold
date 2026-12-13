"""Public source receipts. Network and pypdf are needed only for a fresh comparison."""

from argparse import ArgumentParser
from datetime import datetime, timezone
from html.parser import HTMLParser
from io import BytesIO
import json
import re
from subprocess import check_output

from workbook import BOOK_HASH, HERE, ODS_URL, digest, require

RECEIPT = HERE / "evidence/observations.json"
GOV = "https://www.gov.uk/"
ASSETS = "https://assets.publishing.service.gov.uk/media/"
LEAF = "Mr_M_Cope_v_Ramsay_Health_Care_UK_Operations_Limited_-_"
COURT = {
    "reasons": ASSETS + "69f488444b0f7395324fbbe3/" + LEAF + "2407426_2024_-_Reasons.pdf",
    "certificate": ASSETS + "6ab123b93f8e4e96a6a66ac1/" + LEAF + "2407426-2024.pdf",
    "corrected": ASSETS + "6ab123e6ce3f006bd4346d77/" + LEAF + "2407426.2024_Corr.pdf",
}
# Short markers check identity and selected passages. They do not verify their interpretation.
PAGES = {
    "publication": (GOV + "government/publications/check-employment-status-for-tax-cest-2019-enhancement",
                    ["30 April 2025", "tool logic: April 2025"]),
    "service": (GOV + "guidance/check-employment-status-for-tax",
                ["30 April 2025", "simplify the language"]),
    "tribunal": (GOV + "employment-tribunal-decisions/mr-m-cope-v-ramsay-health-care-uk-operations-ltd-2407426-slash-2024",
                 ["16 December 2025", "5 May 2026", "22 September 2026", "Corrected Reasons"]),
}
MANUAL = {
    "esm11006": ["will not affect the outcome", "does not know who the worker is"],
    "esm11045": ["pre-approved pool", "practical and plausible"],
    "esm11055": ["pointer towards self-employment", "hires and pays Jack", "company is the one to pay Jack"],
    "esm11105": ["true risk", "essential travel and accommodation"],
    "esm11125": ["not statutory benefits", "benefit in kind"],
    "esm11130": ["managing budgets", "delivering the appraisals"],
    "esm11135": ["own business name", "independent worker", "company uniform"],
    "esm11170": ["download or print", "does not keep a permanent record"],
}
for code, markers in MANUAL.items():
    PAGES[code] = (GOV + "hmrc-internal-manuals/employment-status-manual/" + code, markers)
ALL_URLS = {**{k: v[0] for k, v in PAGES.items()}, **COURT, "spreadsheet": ODS_URL}
RANGES = ("1–109 and headings", "110", "111–120")
PDF_PAGES = {"reasons": 33, "corrected": 34, "certificate": 1}


def no_space(text):
    return "".join(text.split())


def fingerprint(text):
    return {"characters": len(text), "sha256": digest(text.encode())}


class PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.parts = set(), []
        self.article = []
        self.active = self.hidden = False

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.add(dict(attrs).get("href"))
        if tag in {"script", "style"}:
            self.hidden = True
        if tag == "article":
            self.active = True

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = False
        if tag == "article":
            self.active = False

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)
            if self.active:
                self.article.append(data)


def html_receipt(key, raw):
    page = PageText()
    page.feed(raw.decode())
    page.close()
    body = " ".join(" ".join(page.parts).split())
    text = body
    if key in MANUAL:
        text = " ".join(" ".join(page.article).split())
        require(text.startswith(key.upper() + " - ") and "7 October 2026" in body,
                f"Manual identity or overall date for {key}")
    links = {"publication": [ODS_URL], "tribunal": list(COURT.values())}.get(key, [])
    require(set(links) <= page.links, f"Changed publication links for {key}")
    hits = [text.count(t) for t in PAGES[key][1]]
    require(all(hits), f"Missing phrase on {key} {hits}")
    return {"normalised": fingerprint(text), "marker_counts": hits, "links": links}


def ranges(pages):
    """Remove each printed page number before removing spacing. Leave case and punctuation."""
    parts = []
    for i, page in enumerate(pages, 1):
        text, changes = re.subn(rf"^\s*{i}\s+", "", page)
        require(changes == 1, f"Missing leading page number on {i}")
        parts.append(text)
    full = no_space("".join(parts))
    anchors = ("1.Thiscasewaslisted", "110.Iexplain", "111.Ihave", "QualifyingDisclosure121.")
    require(all(full.count(a) == 1 for a in anchors), "Ambiguous range boundary")
    indices = [full.index(a) for a in anchors]
    require(indices == sorted(indices), "Range order")
    return {key: full[start:end] for key, start, end in
            zip(RANGES, indices[:-1], indices[1:], strict=True)}


def pdf_receipt(key, raw):
    import pypdf

    require(pypdf.__version__ == "6.16.1", "Use pypdf 6.16.1 for text comparisons")
    pdf = pypdf.PdfReader(BytesIO(raw))
    require(len(pdf.pages) == PDF_PAGES[key], f"Wrong edition of {key}")
    pages = [p.extract_text() for p in pdf.pages]
    require("2407426/2024" in pages[0], "Case number")
    record = {"pages": len(pages)}
    if key == "certificate":
        require(all(no_space(t) in no_space(pages[0]) for t in
                    ("Rule 67", "block type at paragraph 110", "19 August 2026", "14 September 2026")),
                "Certificate target or date")
        return record
    blocks = ranges(pages)
    target = 26 if key == "reasons" else 27
    marker = "made a concession" if key == "reasons" else "NO CONCESSION"
    require(no_space(marker) in blocks["110"] and blocks["110"] in no_space(pages[target - 1]),
            "Wrong text or page for paragraph 110")
    require(all(no_space(t) in no_space(pages[13]) for t in
                ("April 2025", "reporting directly", "corporate benefits")), "Check paragraph 60")
    if key == "corrected":
        require("Onlinecheckers" in no_space(pages[28]), "Check paragraph 119")
    record.update(paragraph_110_page=target,
                  sections={name: fingerprint(text) for name, text in blocks.items()})
    return record


def capture():
    result = {}
    for key, url in ALL_URLS.items():
        raw = check_output(["curl", "--fail", "--silent", "--show-error", "--max-time", "60",
                            "--retry", "2", "--proto", "=https", url], timeout=200)
        row = {"url": url, "bytes": len(raw), "sha256": digest(raw)}
        if key in COURT:
            row.update(pdf_receipt(key, raw))
        elif key in PAGES:
            row.update(html_receipt(key, raw))
        result[key] = row
    return {"observed_utc": datetime.now(timezone.utc).date().isoformat(), "sources": result}


def check(data):
    rows = data["sources"]
    require(set(rows) == set(ALL_URLS), "Source coverage")
    for key, url in ALL_URLS.items():
        row = rows[key]
        require(row["url"] == url and row["bytes"] > 0 and re.fullmatch("[0-9a-f]{64}", row["sha256"]),
                f"Missing receipt or changed URL for {key}")
        if key in COURT:
            require(row["pages"] == PDF_PAGES[key], "Wrong page count")
        if key in PAGES:
            require(len(row["marker_counts"]) == len(PAGES[key][1]) and min(row["marker_counts"]) > 0,
                    f"Missing marker for {key}")
    require(rows["spreadsheet"]["sha256"] == BOOK_HASH and rows["publication"]["links"] == [ODS_URL],
            "Wrong ODS edition")
    require(rows["tribunal"]["links"] == list(COURT.values()), "Wrong tribunal documents")
    require([rows[key]["paragraph_110_page"] for key in ("reasons", "corrected")] == [26, 27],
            "Check the revised pagination")
    old, new = (rows[key]["sections"] for key in ("reasons", "corrected"))
    require(set(old) == set(new) == set(RANGES), "Coverage of comparison")
    require([k for k in RANGES if old[k] != new[k]] == ["110"], "Different edition comparison")
    return {key: [old[key]["characters"], new[key]["characters"]] for key in RANGES}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--compare-live", action="store_true")
    parser.add_argument("--candidate", type=str, help="Write new observations to a new file")
    args = parser.parse_args()
    if args.candidate or args.compare_live:
        fresh = capture()
        check(fresh)
        if args.candidate:
            with open(args.candidate, "x", encoding="utf-8") as output:
                json.dump(fresh, output, indent=2, ensure_ascii=False)
                output.write("\n")
    if args.compare_live or not args.candidate:
        saved = json.loads(RECEIPT.read_text(encoding="utf-8"))
        print("Compared section lengths", check(saved))
        if args.compare_live:
            for key, before in saved["sources"].items():
                after = fresh["sources"][key]
                if before == after:
                    continue
                require(key in PAGES and before["normalised"] == after["normalised"],
                        f"Published content changed for {key}")
                print(key, "response changed but normalised text is stable")
            print("Fresh content checks passed")


if __name__ == "__main__":
    main()
