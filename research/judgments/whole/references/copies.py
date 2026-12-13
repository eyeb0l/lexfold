"""Check the other in-period HTML pages separately. No extra vote for a duplicate."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from itertools import pairwise
from pathlib import Path

from phrases import scan

PLAN = "19759673d006ef37e479661f882358fe67dc0724b91618d0ca5d5b0d73218d91"
HERE = Path(__file__).resolve().parent


def extract(root, page):
    from originals import source, web

    article = web(root, {"html": page["receipt"]})
    source.require(len(article.lines) == page["blocks"]
                   and source.fingerprint(" ".join(article.lines)) == page["sha256"],
                   "Alternative HTML text changed")
    starts, _ = source.sequence(article.lines, article.kinds)
    rows = []
    for n, (b, end) in enumerate(pairwise(starts), 1):
        stream, _ = scan(list(enumerate(article.lines[b-1:end-1], b)))
        if stream[2]:
            rows.append([n, stream])
    return len(starts) - 1, rows


def shifted(page, original):
    """Adjust only the eight block positions observed after the missing heading."""
    rows = deepcopy(original)
    moved = []
    if page["case"] == "UKSC/2024/0088":
        for n, stream in rows:
            if n >= 212:
                for hit in stream[0]:
                    moved.append([n, hit[1], hit[1] - 1])
                    hit[1] -= 1
                    hit[2] -= 1
    return rows, moved


def project(editions, cases, records, evidence, root=None):
    require = editions.require
    require(sha256((HERE / "alternates.md").read_bytes()).hexdigest() == PLAN, "Copy plan changed")
    pages = editions.prior.load(editions.prior.STUDY / "readings.json")["pages"]
    chosen = {c["html"]["citation"]: (c, r, e)
              for c, r, e in zip(cases, records, evidence, strict=True)}
    copies = []
    for page in pages:
        cite, receipt = page["citation"], page["receipt"]
        if cite not in chosen:
            continue
        c, record, main = chosen[cite]
        if receipt["url"] == c["html"]["url"]:
            continue
        require(page["handed"] == c["html"]["handed"] and receipt["http"] == 200,
                "Alternative has wrong date or URL")
        baseline = [[n, h] for n, h, *_ in main["spans"]]
        expected, moved = shifted(page, baseline)
        count, rows = extract(root, page) if root else (len(record["passages"]), expected)
        require(count == len(record["passages"]) and editions.canonical(rows) == editions.canonical(expected),
                f"Review alternate {page['case']}")
        copies.append(dict(citation=cite, chosen=c["html"]["url"], other=receipt["url"],
                           same_article=page["sha256"] == c["article"]["sha256"], paragraphs=count,
                           primary=sum(len(r[0]) for _, r in rows), reverse=sum(len(r[3]) for _, r in rows),
                           directions=sum(r[2] for _, r in rows), blocks=moved,
                           sha256=editions.prior.digest([count, rows])))
    return dict(plan=PLAN, judgments=len({c["citation"] for c in copies}), pages=len(copies),
                primary=sum(c["primary"] for c in copies), reverse=sum(c["reverse"] for c in copies),
                directions=sum(c["directions"] for c in copies),
                different_articles=sum(not c["same_article"] for c in copies), copies=copies)
