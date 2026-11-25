"""Inspect the frozen dataset without importing any website or external packages."""

import argparse
from collections import deque
import gzip, json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="op", required=True)
    for cmd in ["find", "edges", "effects", "preamble", "path"]:
        parser = sub.add_parser(cmd)
        parser.add_argument(
            "term",
            help="heading or URI substring" if cmd == "find" else "instrument ID",
        )
        if cmd == "path":
            parser.add_argument("target")
    args = cli.parse_args()
    if args.op == "path":
        graph = json.loads((DATA / "analysis.json").read_text())["graph"]
        nodes = deque([(args.term, [args.term])])
        seen = {args.term}
        while nodes:
            current, path = nodes.popleft()
            if current == args.target:
                print(" → ".join(path))
                return
            for edge in graph:
                if (
                    edge["source"] == current
                    and edge["inSample"]
                    and edge["target"] not in seen
                ):
                    target = edge["target"]
                    seen.add(target)
                    nodes.append((target, [*path, target]))
        print("No path in the measured in-sample graph.")
        return
    documents = json.load(gzip.open(DATA / "corpus.json.gz"))["records"]
    if args.op == "find":
        for doc in documents:
            for p in doc["provisions"]:
                if args.term.lower() in (p["uri"] + " " + p["heading"]).lower():
                    print(json.dumps(p, ensure_ascii=False))
        return
    doc = next((d for d in documents if d["id"] == args.term), None)
    if doc is None:
        cli.error("Instrument not in sample")
    for row in doc[
        {"effects": "effects", "edges": "edges", "preamble": "enactingText"}[args.op]
    ]:
        print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()
