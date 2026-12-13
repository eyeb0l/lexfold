"""Extra controls for the date, historical application and statutory title reviews."""
import argparse
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
SPEC=importlib.util.spec_from_file_location("capture",HERE.parents[1]/"validation/references/collect.py")
CAPTURE=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CAPTURE)

TEXTS=(
    "ukpga/2026/2/section/1/enacted",
    "ukpga/2026/2/section/49/enacted",
    "ukpga/2020/17/section/277A/2026-03-22",
    "ukpga/2020/17/section/277A/2026-12-01",
    "ukpga/2020/17/section/278/2026-12-01",
    "asc/2026/6/section/19/enacted",
    "asc/2026/7/schedule/5/paragraph/11/enacted",
    "asc/2026/6/section/19/enacted/welsh",
    "asc/2026/7/schedule/5/paragraph/11/enacted/welsh",
    "wsi/2015/1987/made",
    "ukpga/2004/5/section/62/2026-12-01",
    "anaw/2016/1/section/45/2026-12-01/welsh",
    "ssi/2011/176/regulation/43/2026-12-01",
    "ssi/2011/176/regulation/10/2026-12-01",
    "uksi/2026/1202/regulation/10/made",
    *["ukpga/2020/17/section/"+s+"/2026-07-14" for s in ("277","277A","278","286","286A")],
    "ukpga/2020/17/section/286/2026-12-01",
    "asc/2026/6/section/326/enacted",
    "asc/2026/6/section/326/enacted/welsh",
    "asc/2026/7/enacted",
    "asc/2026/6/enacted",
)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("location",type=Path)
    args=parser.parse_args()
    if args.location.resolve()==HERE/"evidence":
        parser.error("Preserve published observations. Use a temporary location.")
    CAPTURE.gather(args.location,TEXTS)
