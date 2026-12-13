"""Connect first returns to the later reasons. This checks records, not legal conclusions."""
from argparse import ArgumentParser
from collections import Counter
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SETS = ("ash", "elm", "oak")
ANSWERS = ("applied", "aside", "unclear")
FILES = ["protocol.md", "comparison.md", "key.json", "later.json",
         *(f"{name}{suffix}.json" for name in SETS for suffix in ("-questions", "")),
         *(f"../{name}/results.json" for name in ("intersection", "locations", "finder"))]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def keyed(rows, field):
    data = {row[field]: row for row in rows}
    require(len(data) == len(rows), f"Repeated {field}")
    return data


def earlier_answer(row):
    seen = row["finding"] != "unseen"
    require(row["finding"] in (*ANSWERS, "unseen") and row["reason"], row["id"])
    for field in ("url", "answer", "speaker", "pin"):
        require(bool(row[field]) if seen else row[field] is None, row["id"] + " " + field)
    if seen:
        require(row["url"].startswith("https://") and row["citation"] and row["court"], row["id"])
        date.fromisoformat(row["date"])


def build():
    blobs = {f: (HERE / f).read_bytes() for f in FILES}
    digests = {f: sha256(blob).hexdigest() for f, blob in blobs.items()}
    require(digests == json.loads((HERE / "inputs.json").read_bytes()), "Review changed first returns or sources")

    def read(name):
        return json.loads(blobs[name + ".json"])

    questions, answers = {}, {}
    for group in SETS:
        prompts = keyed(read(group + "-questions"), "id")
        replies = keyed(read(group), "id")
        require(list(prompts) == list(replies) and all(s.startswith(group + "-") for s in prompts), group)
        questions.update(prompts)
        answers.update(replies)
    links = read("key")
    responses = keyed(read("later"), "key")
    sample = {}
    for row in read("../intersection/results")["records"]:
        if (row["authority"] == "shared" and row["overlap"] == "same"
                and row["paper"] == row["web"] == "holds"):
            match = re.fullmatch(r"\[(\d+)\] UKSC (\d+)", row["citation"])
            require(match is not None, row["citation"])
            sample["-".join(match.groups())] = row
    require(len(links) == len(sample) == 47 and links.keys() == questions.keys()
            and set(links.values()) == responses.keys() == sample.keys(), "Changed comparison population")
    locations = keyed(read("../locations/results")["records"], "citation")
    finder = keyed(read("../finder/results")["records"], "citation")
    reverse = {case: item for item, case in links.items()}
    records = []
    for key, source in sample.items():
        case = source["citation"]
        item = reverse[key]
        earlier = answers[item]
        earlier_answer(earlier)
        later = responses[key]
        pins = later["pins"]
        require(later["address"] in pins and len(set(pins)) == len(pins)
                and later["attributed"] in ANSWERS and later["response"] in ANSWERS
                and later["account"] and later["use"], "Later account " + case)
        location = locations[case]
        volume = finder[case]
        require(location["pdf"] == volume["pdf"], "Different judgment " + case)
        pages = {str(n): volume["paragraphs"][str(n)]["page"] for n in pins}
        require(all(1 <= p <= location["pages"] for p in pages.values()), case)
        records.append(dict(key=key, citation=case, case=source["case"], prompt=questions[item],
                            earlier=earlier, later=later, html=location["html"], pdf=location["pdf"],
                            pdf_pages=pages))
    counts = Counter((r["earlier"]["finding"], r["later"]["attributed"]) for r in records)
    table = {a: {b: counts[a, b] for b in ANSWERS} for a in (*ANSWERS, "unseen")}
    summary = dict(selected=len(records), possible_exposure=sum(bool(r["exposure"]) for r in answers.values()),
                   earlier_by_attribution=table, response=Counter(r["response"] for r in responses.values()))
    return dict(scope="47 selected issues. First AI returns. Earlier links and reported readings have "
                "not been independently verified. Unseen means original reasons unavailable to the reader. "
                "Applied includes an alternative ground. No conclusion about binding authority.",
                fields="Earlier finding concerns use in the original reasons. Attributed describes how "
                "the Supreme Court portrays that use. Response describes what the Supreme Court itself did. "
                "PDF pages count from the first sheet of the later judgment.",
                inputs_sha256=digests, summary=summary, records=records)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rebuild from the fixed inputs")
    result = build()
    output = HERE / "results.json"
    encoded = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode()
    if parser.parse_args().write:
        output.write_bytes(encoded)
    require(output.read_bytes() == encoded, "Comparison has changed")
    print(result["summary"])
