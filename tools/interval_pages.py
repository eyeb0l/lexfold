"""Group archived pages by the places that qualify the date of their wording."""
from collections import defaultdict

from library import RESEARCH, read

LAYERS = [
    ("warnings", "Heading"),
    ("qualification", "Status line"),
    ("timeline", "Timeline"),
]
EXAMPLES = {
    "111": ("Procurement Act", "s 1", "2023/54/section/1"),
    "110": ("Sentencing Act", "Sch 22 para 101", "2020/17/schedule/22/paragraph/101"),
    "011": ("Immigration Act", "s 15", "1971/77/section/15"),
    "010": ("Online Safety Act", "s 71", "2023/50/section/71"),
    "001": ("Immigration Act", "Sch 4A para 28", "1971/77/schedule/4A/paragraph/28"),
}


def figure():
    result = read(RESEARCH / "verification/intervals/display/results.json")
    groups = defaultdict(list)
    for row in result["records"]:
        if row["response"] != "verified" or row["html"]["qualification"] is None:
            raise ValueError(f"Cannot classify {row['url']}")
        if row["html"]["body"] == "letters":
            key = "".join("1" if row["html"][k] else "0" for k, _ in LAYERS)
            groups[key].append(row)
    if groups.keys() != EXAMPLES.keys():
        raise ValueError("Revisit the examples of warning locations")
    examples = []
    for code, (label, number, suffix) in EXAMPLES.items():
        url = f"https://www.legislation.gov.uk/ukpga/{suffix}/{result['cutoff']}"
        example, = (r["html"] for r in groups[code] if r["url"] == url)
        lines = [(title, example[k] if isinstance(example[k], str) else " · ".join(example[k]))
                 for k, title in LAYERS if example[k]]
        examples.append(dict(label=label, number=number, url=url,
                             flags=code, count=len(groups[code]), lines=lines))
    return dict(layers=LAYERS, examples=examples, total=sum(map(len, groups.values())))
