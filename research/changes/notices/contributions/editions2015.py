"""Separate collection of public editions for comparison with the 2015 XML controls."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/"annual"))

from editions import SITE, acquire

PATH=HERE/"pages"
DOCUMENTS={
    "enacted.html":SITE+"ukpga/2015/5/schedule/1/enacted",
    "2026-12-01.html":SITE+"ukpga/2015/5/schedule/1/2026-12-01",
    "printed.pdf":SITE+"ukpga/2015/5/pdfs/ukpga_20150005_en.pdf",
}

if __name__=="__main__":
    if len(sys.argv)!=2 or Path(sys.argv[1]).resolve()==PATH.resolve():
        raise SystemExit("Give a fresh directory to store the editions.")
    acquire(Path(sys.argv[1]), DOCUMENTS, purpose="UK 2015 contributions amendment comparison")
