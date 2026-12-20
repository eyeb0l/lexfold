"""Issue earlier-court questions and reconcile a saved review locally."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit

import earlier_return

ROOT = Path(__file__).resolve().parents[1]
EARLIER = ROOT / "research/judgments/whole/earlier"
PACK = "earlier-questions.zip"


def studies():
    original = (EARLIER / "results.json").read_bytes()
    review = json.loads((EARLIER / "review/results.json").read_bytes())
    if sha256(original).hexdigest() != review["first_sha256"]:
        raise ValueError("The follow-up and the original must concern the same returns")
    return json.loads(original)["records"], review


def kit():
    first, review = studies()
    # Use the original questions, never the case key or prose from an answer.
    prompts = [p for batch in ("ash", "elm", "oak")
               for p in json.loads((EARLIER / f"{batch}-questions.json").read_bytes())]
    recorded = {r["prompt"]["id"]: r["prompt"] for r in first}
    if (len(first) != len(earlier_return.IDS) or tuple(p["id"] for p in prompts) != earlier_return.IDS
            or any(recorded.get(p["id"]) != p for p in prompts)):
        raise ValueError("Question list differs from the comparison")
    known = {r["earlier"]["id"]: r["earlier"] for r in first}
    found = {r["id"]: r["review"] for r in review["records"] if "review" in r}
    questions = ["# What did the earlier court decide?"]
    sources = ["# Optional routes to earlier decisions",
               "Check each reference against the document itself. Party order, dates and citations can differ. "
               "A link may cover a whole volume. Read the relevant report. Where no link is given, "
               "try the citation in a library or authorised reporting service."]
    for prompt in prompts:
        key = prompt["id"]
        questions.extend([f"## {key} · {prompt['title']}", prompt["question"]])
        if key in found:
            url = review["sources"][key]["url"]
            citation = found[key]["citation"]
        else:
            url = known[key]["url"]
            citation = known[key]["citation"]
        entry = f"* **{key}** · {citation or prompt['title']}"
        if url:
            parsed = urlsplit(url)
            if parsed.scheme != "https" or not parsed.hostname or parsed.fragment or parsed.query:
                raise ValueError("Use a whole earlier source for " + key)
            entry += f" · <{url}>"
        sources.append(entry)
    return {
        "README.md": (ROOT / "docs/EARLIER-READER.md").read_bytes(),
        "questions.md": ("\n\n".join(questions) + "\n").encode(),
        "sources.md": ("\n\n".join(sources) + "\n").encode(),
        "blank.json": (json.dumps(earlier_return.blank(), indent=2) + "\n").encode(),
        "check.py": Path(earlier_return.__file__).read_bytes(),
    }


def compare(raw, assignment, receipt):
    rows, digest = earlier_return.check(raw, assignment, kit())
    if digest != receipt:
        raise ValueError("The return, assignment or question pack has changed since the receipt")
    first, review = studies()
    original = {r["prompt"]["id"]: r for r in first}
    next_reading = {r["id"]: r["review"]["finding"] if "review" in r else "unseen"
                    for r in review["records"]}
    return [(r["id"], original[r["id"]]["earlier"]["finding"],
             next_reading.get(r["id"], "unassigned"), r["finding"], r["exposure"],
             original[r["id"]]["later"]["attributed"]) for r in rows]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("response", type=Path)
    parser.add_argument("receipt")
    parser.add_argument("ids", nargs="*", help="Use the original assignment. Defaults to all 47.")
    args = parser.parse_args()
    if args.response.resolve().is_relative_to(ROOT):
        parser.error("Keep private returns outside the publication tree")
    try:
        rows = compare(args.response.read_bytes(), args.ids or earlier_return.IDS, args.receipt)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print("ID\tFirst reader\tFollow-up\tNew reader\tExposure\tLater court's account")
    for row in rows:
        print(*row, sep="\t")


if __name__ == "__main__":
    main()
