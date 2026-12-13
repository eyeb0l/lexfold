"""Preserve the printed Scottish election Bill editions used for comparison."""
from __future__ import annotations

import argparse
from pathlib import Path

from editions import acquire
from register import HERE

BASE = "https://www.parliament.scot/-/media/files/legislation/bills/s6-bills/"
ELECTION = BASE + "scottish-elections-representation-and-reform-bill/"
BILLS = {
    "introduced.pdf": ELECTION + "introduction/bill-as-introduced.pdf",
    "stage2.pdf": ELECTION + "stage-2/bill-as-amended-at-stage-2.pdf",
    "passed.pdf": ELECTION + "stage-3/bill-as-passed.pdf",
    "stage3.pdf": ELECTION + "stage-3/marshalled-list-of-amendments-for-stage-3.pdf",
    "printing.pdf": ELECTION + "stage-3/spbill42bpcs062024.pdf",
    "minutes.pdf": "https://www.parliament.scot/-/media/files/chamber-office/minutes-of-proceedings/december-2024/chamber_minutes_20241217.pdf",
}
PATH = HERE / "bills"


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    if args.folder.resolve()==PATH.resolve():
        parser.error("Keep the published evidence. Choose a separate folder.")
    acquire(args.folder, BILLS)
