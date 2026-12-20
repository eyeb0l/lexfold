"""Reader texts and case order. No answers, analysis, files from sessions or random draw."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
FIRST_ROW = (1, 2, 8, 3, 7, 4, 6, 5)
ORDERS = tuple("".join(str((n-1+i) % 8 + 1) for n in FIRST_ROW) for i in range(8))


def cases():
    return json.loads((HERE/"cases.json").read_bytes())["cases"]


def reference(name):
    text = (HERE.parent/name).read_text(encoding="utf-8")
    if text.count("Version 2") != 1:
        raise ValueError("Check the source sheet and card")
    return text.replace("Version 2", "Version 3")


def prompt(case):
    answer = "Assessed £{:,}. ".format(case["assessed"])
    a, *other = case["deductions"]
    if other:
        b, = other
        answer += f"Two records give adjusted deductions of £{a:,} or £{b:,}. "
    else:
        answer += f"Adjusted deductions £{a:,}. "
    if case["claim"] is None:
        return answer + "No claim."
    return answer + ("A timely reduction claim states that tax after deductions for 2024–25 will be £{:,}. "
                     "It is valid on either record.".format(case["claim"]))


def task(case):
    return (case["id"] + "\n\n" + prompt(case) +
            "\n\nDecision ____________________________________________________"
            "\n\nWorking and sources _________________________________________"
            "\n\nFurther working _____________________________________________"
            "\n\nChecks needed _______________________________________________"
            "\n\nConfidence, if you wish     Low  /  Medium  /  High")


def readers():
    documents = {name: reference(name) for name in ("card.md", "sources.md")}
    intro = (HERE/"intro.md").read_text(encoding="utf-8")
    for form in "AB":
        documents[f"{form}/intro.md"] = intro.format(form=form)
    for case in cases():
        documents[case["id"][0]+"/"+case["id"]+".md"] = "# " + task(case) + "\n"
    return documents


REVIEW = ("file", "fifth", "excess_1", "excess_2", "each_1", "each_2", "instruction", "provisions", "reason")


def review():
    text = (HERE/"review.md").read_text(encoding="utf-8").rstrip() + "\n"
    table = [",".join(REVIEW)]
    for case in cases():
        text += "\n## " + case["id"] + "\n\n" + prompt(case) + "\n"
        table.append(case["id"] + ","*(len(REVIEW)-1))
    return {"brief.md": text, "return.csv": "\n".join(table)+"\n"}
