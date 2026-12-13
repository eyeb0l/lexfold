"""Obtain the enclosing Acts for the second, exploratory presentation check."""
from pathlib import Path
import sys

from survey import check, HERE, SITE
from editions2025 import DATES, acquire

FOLDER=HERE/"whole"


def requests():
    return {f'{doc["key"].split("/enacted")[0].replace("/","-")}-{day}.html':
            SITE+doc["key"].split("/enacted")[0]+"/"+day
            for doc in check()["documents"] if doc["group"]!="control"
            and any(len(row["alternatives"])==1 for row in doc["crossing"]) for day in DATES}


if __name__=="__main__":
    if len(sys.argv)!=2 or Path(sys.argv[1]).resolve()==FOLDER.resolve():
        raise SystemExit("Choose a separate folder to check another edition.")
    acquire(Path(sys.argv[1]), requests(),purpose="UK 2025 linked references across amendments")
