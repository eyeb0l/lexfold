"""Optional second parse of the archived HTML with Beautiful Soup and Soup Sieve."""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import re
import sys

from bs4 import BeautifulSoup
import soupsieve

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]
from assets import documents


def check(condition, context):
    if not condition:
        raise ValueError(context)


def run():
    results = json.loads((HERE/"results.json").read_text())
    rows = defaultdict(list)
    for row in results["rows"]:
        if row["status"] == "located":
            rows[results["documents"][row["key"]]["html"]].append(row)
    seen = set()
    for url, _, receipt, raw in documents():
        if url not in rows:
            continue
        page = BeautifulSoup(raw.decode("utf-8"), "lxml")
        check(len(page.find_all(id="viewLegSnippet")) == 1, url)
        spans = defaultdict(list)
        for span in page.find_all("span"):
            for css_class in span.get("class", []):
                spans[css_class].append(span)
        for row in rows.pop(url):
            context = (row["key"], row["ref"])
            check(receipt["sha256"] == results["documents"][row["key"]]["html_sha256"], context)
            cls, ordinal = row["number_class"], row["class_ordinal"]
            check(1 <= ordinal <= len(spans[cls]), context)
            span = spans[cls][ordinal-1]
            # With one root, a specified tag at a fixed type index, then its
            # first child, the selector can match at most one element.
            selector = row["number_css"]
            check(re.fullmatch(r"#viewLegSnippet > h[1-6]:nth-of-type\([1-9]\d*\)"
                               r" > span\." + re.escape(cls) + r":nth-child\(1\)", selector), context)
            check(soupsieve.match(selector, span), context)
            check(" ".join(span.get_text().split()) == row["number_text"], context)
            title = span.find_next_sibling("span")
            check(title is not None and " ".join(title.get_text().split()) == row["title"], context)
            check((url, cls, ordinal) not in seen, context)
            seen.add((url, cls, ordinal))
        page.decompose()
    check(not rows and len(seen) == results["summary"]["located"], "Incomplete replay")
    print(f"{len(seen)} distinct number spans passed CSS, ordinal, number and title checks.")


if __name__ == "__main__":
    run()
