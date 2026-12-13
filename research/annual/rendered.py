"""Request the section or schedule paragraph containing each flagged passage.

The as-enacted XML drives the sample. A current page is not substituted for
either requested edition. A missing response remains an observation.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re

from audit import study
from editions import acquire, URLS as EXISTING, DATES
from register import HERE, SITE, require

FOLDER=HERE/"rendered"


def provision(event):
    address=event["source"]["address"]
    prefix=SITE+event["key"].removesuffix("/enacted")+"/"
    require(address.startswith(prefix), "Confirm host provision " + address)
    m=re.match(r"(section/[^/]+|schedule/[^/]+/paragraph/[^/]+)/",address.removeprefix(prefix))
    require(m, "Unrecognised provision " + address)
    return prefix+m[1]


def urls(report):
    pages={provision(event) for event in report["flags"]}
    pages.add(SITE+"asp/2025/4/section/3")
    urls={}
    for page in sorted(pages):
        for date in DATES:
            url=page+"/"+date
            name=url.removeprefix(SITE).replace("/","-")+".html"
            if url not in EXISTING.values():
                urls[name]=url
    return urls


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    if args.folder.resolve()==FOLDER.resolve():
        parser.error("Keep the publication. Select a new directory.")
    acquire(args.folder,urls(study()[0]))
