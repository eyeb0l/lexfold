"""Whole-frame controls, in memory only. Never alter the two source archives."""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1])]
from recover import H, L, SITE, analyse, need
from assets import documents
from blocks.survey import inputs


def run():
    results = json.loads((HERE/"results.json").read_text())
    baseline = defaultdict(dict)
    for row in results["rows"]:
        need(row["status"] == "located", "Review open records before the challenge")
        baseline[row["key"]][row["ref"]] = row
    pages = {url.removeprefix(SITE): raw for url, _, _, raw in documents()}
    total = 0
    for _, key, _, _, root in inputs():
        if key not in baseline:
            continue
        actual = baseline.pop(key)
        page = ET.fromstring(pages[key])
        # Rename the target addresses, never their printed labels. Also remove
        # every title attribute, including descriptions on the source links.
        renamed = {ref: f"blind-{i}" for i, ref in enumerate(reversed(sorted(actual)), 1)}
        for item in root.iter():
            if item.get("id") in renamed:
                item.set("id", renamed[item.get("id")])
            if item.tag == L+"InternalLink" and item.get("Ref") in renamed:
                item.set("Ref", renamed[item.get("Ref")])
        spans = defaultdict(list)
        for item in page.iter():
            item.attrib.pop("title", None)
            if item.tag == H+"a":
                prefix, sep, fragment = item.get("href", "").partition("#")
                if sep and fragment in renamed and prefix in ("", SITE+key):
                    item.set("href", prefix+"#"+renamed[fragment])
            if item.tag == H+"span":
                for cls in item.get("class", "").split():
                    if cls.startswith("LegP1No"):
                        spans[cls].append(item)
        blind = {renamed[ref]: row for ref, row in actual.items()}

        def results_for_page():
            rows = analyse(key, root, page)
            need({r["ref"]:r["pointers"] for r in rows} ==
                 {ref:r["pointers"] for ref, r in blind.items()}, "Frame changed in "+key)
            return rows

        for row in results_for_page():
            need(row["status"] == "located" and row["number_css"] == blind[row["ref"]]["number_css"],
                 "Address or tooltip dependency in "+key)
        # Insert extra ordinary words just before each actual body. Leave the
        # number, local title, surrounding IDs and introductory words untouched.
        parents = {c: n for n in page.iter() for c in n}
        snippet = next(n for n in page.iter() if n.get("id") == "viewLegSnippet")
        numbers = [spans[r["number_class"]][r["class_ordinal"]-1] for r in actual.values()]
        additions = []
        for span in numbers:
            inserted = ET.Element(H+"p")
            inserted.text = "Additional condition."
            snippet.insert(list(snippet).index(parents[span])+1, inserted)
            additions.append(inserted)
        for row in results_for_page():
            need(row["status"] == "open" and row["reason"] == "Body token sequence differs",
                 "Accepted altered body or failed for another reason in "+key)
        for added in additions:
            snippet.remove(added)
        # Now vary the number labels alone. Preserve heading text and body.
        for span in numbers:
            span.append(ET.Element(H+"span"))
            span[-1].text = "X-invalid"
        for row in results_for_page():
            need(row["status"] == "open" and row["candidates"]["quoted_pair"] == 0,
                 "Accepted altered number or failed for another reason in "+key)
        total += len(blind)
    need(not baseline and total == results["summary"]["targets"], "Incomplete challenge")
    print(f"{total} labels recovered after reference renaming and tooltip removal.")
    print(f"{total} altered bodies and {total} altered numbers correctly left open.")


if __name__ == "__main__":
    run()
