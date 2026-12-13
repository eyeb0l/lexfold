"""Extract and check the final-stage panels of 15 Scottish Parliament Bill pages.

The required argument is a directory of local, unmodified responses (01.html
through 15.html). Neither command contacts a website.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urljoin

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "evidence" / "pages.json"
ORIGIN = "https://www.parliament.scot"
SLUGS = (
    "prisoners-early-release-scotland-bill",
    "social-security-amendment-scotland-bill",
    "judicial-factors-scotland-bill",
    "scottish-elections-representation-and-reform-bill",
    "police-ethics-conduct-and-scrutiny-scotland-bill",
    "welfare-of-dogs-scotland-bill",
    "budget-scotland-no4-bill-session-6",
    "regulation-of-legal-services-scotland-bill",
    "care-reform-scotland-bill",
    "scottish-languages-bill",
    "education-scotland-bill",
    "victims-witnesses-and-justice-reform-scotland-bill",
    "housing-scotland-bill-session-6",
    "criminal-justice-modernisation-and-abusive-domestic-behaviour-reviews-scotland-bill",
    "land-reform-scotland-bill",
)
DATES = r"(\d{1,2} [A-Z][a-z]+ 20\d\d)"
MONTHS = "January February March April May June July August September October November December".split()


def require(value, message):
    if not value:
        raise ValueError(message)


def url(n):
    return ORIGIN + "/bills-and-laws/bills/s6/" + SLUGS[n-1]


def cut(raw, n):
    """Keep the two text regions only, without navigation, names or graphics."""
    text = raw.decode("utf-8")
    heading, end = "Final version of the Bill", "The Bill ended Stage 3"
    require(text.count(heading) == text.count(end) == 1, "Ambiguous final stage")
    start = text.index(heading)
    finish = text.index("</p>", text.index(end, start)) + len("</p>")
    final = text[start:finish]
    require(text.lower().count("printing changes after") == final.lower().count("printing changes after"),
            "Printing notice outside the final stage")
    begin = text.index("The Bill was passed on ", finish)
    destination = text.index(f"www.legislation.gov.uk/asp/2025/{n}/", begin)
    act = text[begin:text.index("</a>", destination) + len("</a>")]
    return {"page": url(n), "raw_sha256": sha256(raw).hexdigest(), "raw_bytes": len(raw),
            "final_stage": final, "act": act}


class Links(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.rows = []
        self.link = None
        self.feed(content)
        self.close()
        require(self.link is None, "Unclosed link")

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            require(self.link is None and "href" in dict(attrs), "Bad link")
            self.link = dict(attrs)["href"]
            self.label = []

    def handle_data(self, data):
        if self.link is not None:
            self.label.append(data)

    def handle_endtag(self, tag):
        if tag == "a":
            require(self.link is not None, "Unexpected closing tag")
            self.rows.append((self.link, " ".join("".join(self.label).split())))
            self.link = None


def day(value):
    number, month, year = value.split()
    return datetime(int(year), MONTHS.index(month) + 1, int(number)).date().isoformat()


def parse(n, item):
    require(item["page"] == url(n) and item["raw_bytes"] > 0 and
            re.fullmatch("[a-f0-9]{64}", item["raw_sha256"]), f"Bad page {n}")
    final, act = item["final_stage"], item["act"]
    require(final.startswith("Final version of the Bill") and "The Bill ended Stage 3" in final,
            "Truncated final stage")
    # The Police Bill page prints 'became and Act'.
    dates = re.findall("The Bill was passed on " + DATES + " and became and? Act on " + DATES, act)
    require(len(dates) == 1, "Missing date of passage or assent")
    passed, assent = map(day, dates[0])
    require(day(re.search("The Bill ended Stage 3 on " + DATES, final)[1]) == passed < assent,
            "Stage dates disagree")
    links = Links(act).rows
    require(len(links) == 1 and re.fullmatch(
        rf"https://www\.legislation\.gov\.uk/asp/2025/{n}/(contents/)?enacted", links[0][0]),
        "The Bill page identifies another Act")
    row = {"number": n, "title": links[0][1], "act": links[0][0], "passed": passed,
           "assent": assent, "bill_page": item["page"], "page_sha256": item["raw_sha256"],
           "notice": None}
    entries = Links(final).rows
    postings = re.findall(r"\bposted\s+" + DATES, unescape(final))
    require(len(entries) == len(postings) and len(entries) in (1, 2), "Unexpected publication list")
    for i, ((href, label), posted) in enumerate(zip(entries, postings)):
        link = urljoin(ORIGIN, href)
        require(link.startswith(ORIGIN + "/-/media/files/legislation/bills/s6-bills/") and
                link.endswith(".pdf") and ("as passed" in label.lower()) and
                ("printing changes after" in label.lower()) == bool(i), "Check publication type")
        row["notice" if i else "bill"] = {"url": link, "posted": day(posted)}
    require(final.lower().count("printing changes after") == len(entries) - 1,
            "Expected notice has no link")
    return row


def load(folder):
    return [cut((folder / f"{i:02}.html").read_bytes(), i) for i in range(1, len(SLUGS)+1)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    panels = load(args.directory)
    for i, item in enumerate(panels, 1):
        parse(i, item)
    if args.record:
        for i, item in enumerate(panels, 1):
            stamp = (args.directory / f"{i:02d}.html").stat().st_mtime
            item["saved"] = datetime.fromtimestamp(stamp, timezone.utc).isoformat()
        ARCHIVE.write_text(json.dumps(panels, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        stored = json.loads(ARCHIVE.read_text(encoding="utf-8"))
        for item in stored:
            item.pop("saved")
        require(stored == panels, "Original page or cut differs")
    print(f"Checked {len(panels)} Scottish Parliament Bill pages")
