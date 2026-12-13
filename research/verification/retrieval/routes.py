"""Predefined routes for the nested-address check, conditional on the frozen list."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = "https://www.legislation.gov.uk/"
DATE = "2025-01-01"


def selection():
    return json.loads((HERE / "selection.json").read_text())


def xml(uri):
    assert uri.startswith(BASE.replace("https:", "http:")) and uri.endswith("/" + DATE)
    return uri.replace("http:", "https:", 1) + "/data.xml"


def routes(row):
    pairs = {role: xml(row[role]) for role in ("DocumentURI", "parent", "p1", "neighbour")}
    address = row["DocumentURI"].split("/")
    i = -3 if address[-2] == "scotland" else -2
    for label in dict.fromkeys(row["labels"]):
        if label != address[i]:
            other = address[:]
            other[i] = label
            pairs["spelling-" + label] = xml("/".join(other))
    return pairs


def existing():
    for name in ("evidence", "control"):
        folder = HERE.parent / "twin" / name
        for record in json.loads((folder / "manifest.json").read_text()).values():
            yield record["url"], (folder, record)


def remaining():
    known = dict(existing())
    return list(dict.fromkeys(url for row in selection() for url in routes(row).values()
                              if url not in known))


if __name__ == "__main__":
    print(" ".join(url[len(BASE):] for url in remaining()))
