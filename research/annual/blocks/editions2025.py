"""Fetch both directions for the six Acts with a unique local counterpart."""
from __future__ import annotations

from pathlib import Path
import re
import sys

from survey import HERE, SITE, audit, check
from editions import acquire

CAPTURES=HERE/"editions"
DATES=("enacted","2026-12-01")


def documents():
    requests=set()
    for doc in check()["documents"]:
        if doc["group"]=="control":
            continue
        act=doc["key"].split("/enacted")[0]
        series,year,n=act.split("/")
        if doc["controls"] or any(len(r["alternatives"])==1 for r in doc["crossing"]):
            requests.add(SITE+act+f"/pdfs/{series}_{year}{int(n):04d}_en.pdf")
        for row in doc["crossing"]:
            if len(row["alternatives"])!=1:
                continue
            for b in (row["block"],row["target"]["block"]):
                url=doc["blocks"][str(b)]["address"]
                path=re.match(r"(section/[^/]+|schedule/[^/]+/paragraph/[^/]+)/",url.removeprefix(SITE+act+"/"))
                if not path:
                    raise ValueError("Review locator "+url)
                requests.update(SITE+act+"/"+path[1]+"/"+date for date in DATES)
    return requests


def existing():
    for folder in (HERE.parent/"rendered", HERE.parent/"partials/evidence", HERE.parent/"printing/controls"):
        for row in audit.load_json(folder/"manifest.json").values():
            if not row.get("failure"):
                yield row["url"],(folder,row)


def requested():
    def label(url):
        return url.rsplit("/",1)[1] if url.endswith(".pdf") else url.removeprefix(SITE).replace("/","-")+".html"
    return {label(u):u for u in sorted(documents()-dict(existing()).keys())}


if __name__=="__main__":
    if len(sys.argv)!=2 or Path(sys.argv[1]).resolve()==CAPTURES.resolve():
        raise SystemExit("Give a separate folder for new responses.")
    acquire(Path(sys.argv[1]),requested(),purpose="UK 2025 transfer of amendment references")
