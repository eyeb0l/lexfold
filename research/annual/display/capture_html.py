"""Make a separate, paced collection of the remaining as-enacted pages."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))

from audit import load_json, SITE, require
from editions import acquire

PARTS=("blocks/whole","blocks/limits/evidence")
FOLDER=HERE/"evidence"


def selection():
    documents=[doc for file in ["results.json","primary/results.json"]
               for doc in load_json(HERE.parent/file)["documents"]]
    rows={SITE+doc["key"]:doc for doc in documents}
    require(len(rows)==len(documents)==73 and sum(row["counts"].get("links",0) for row in rows.values())==19976,
            "Check original scope and extension")
    return rows


def existing():
    all_urls=selection()
    result={}
    for name in PARTS:
        directory=HERE.parent/name
        for record in load_json(directory/"manifest.json").values():
            if record["url"] in all_urls and record.get("http")==200:
                require(record["url"] not in result,"Competing editions")
                result[record["url"]]=(directory,record)
    return result


def remaining():
    previous=existing()
    return {doc["key"].replace("/","-")+".html":url for url,doc in selection().items() if url not in previous}


def fetch(directory):
    acquire(directory,remaining(),purpose="Whole pages in the UK 2025 legislation collection")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("destination",type=Path)
    dest=cli.parse_args().destination.resolve()
    if dest==FOLDER.resolve():
        cli.error("Use a new directory for an independent observation.")
    fetch(dest)
