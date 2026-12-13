"""Account for notices on both copies of the source provision."""
from hashlib import sha256
import re

from library import RESEARCH, ROUTES, read, url

BASE = RESEARCH / "changes/notices/register"
PAGE = "notices-register"
RESULT = read(BASE / "results.json")


def origins():
    for notice in RESULT["notices"]:
        label = f'Notice {notice["ordinal"]} · {notice["target_title"]} {notice["target"]}'
        yield PAGE + "#notice-" + str(notice["ordinal"]), label, [
            notice["url"], notice["xml_url"], notice["earlier_xml_url"]]
    for reading in RESULT["readings"]:
        yield PAGE + "#reading-" + str(reading["ordinals"][0]), reading["title"], [
            source["url"] for source in reading["sources"]]

MEASUREMENTS = {
    "same": "Matched",
    "changed": "Changed",
    "unresolved": "Unresolved",
}
RESPONSES = {
    1: ("Keep the old words", "leave"),
    11: ("No appointment found", "open"),
    16: ("Include the exemption for a new case outside the savings", "change"),
}


def comparison():
    """Show the supplied words beside a trial edit. Never overwrite the recorded text."""
    notices = {n["ordinal"]: n for n in RESULT["notices"]}
    items = {row["ordinal"]: row for row in RESULT["contrasts"]["examples"]}
    groups = []
    for reading in RESULT["readings"]:
        first = reading["ordinals"][0]
        if first not in RESPONSES:
            continue
        rows = []
        for n in reading["ordinals"]:
            example = items.pop(n)
            edit, = example["replacements"]
            words = example["earlier_words"]
            if (words != example["later_words"] or words.count(edit["old"]) != 1
                    or sha256(words.encode()).hexdigest() != example["later_sha256"]):
                raise ValueError(f"Check the passage for notice {n}")
            # XML spans around cross-references can introduce a space before
            # punctuation. Only show the first clause of the long definition.
            passage = re.sub(r" +([,;])", r"\1", words)
            if n == 11:
                passage = passage.split(";")[0] + " …"
            left, right = passage.split(edit["old"])
            rows.append(dict(number=n, target=notices[n]["target"], left=left.rstrip(),
                             right=right, old=edit["old"], new=edit["new"]))
        label, action = RESPONSES[first]
        groups.append(dict(title=notices[first]["target_title"], rows=rows,
                           label=label, action=action, number=first, reason=reading["conclusion"]))
    if items:
        raise ValueError("Other matching notices")
    return groups


def readings():
    prior = read(RESEARCH / "changes/results.json")["rows"]
    earlier = {row["after_url"]: row for row in prior}
    entries = {row["ordinal"]: row for row in RESULT["notices"]}
    for reading in RESULT["readings"]:
        rows = [entries[n] for n in reading["ordinals"]]
        head = rows[0]
        target = earlier[head["url"]]
        if any(row["url"] != head["url"] or row["comparison"] != target["status"] for row in rows):
            raise ValueError("Check the target and date comparison")
        exact = reading["ordinals"]
        title = ("Notice " + str(exact[0]) if len(exact) == 1 else
                 f"Notices {exact[0]}–{exact[-1]}")
        codes = [f for n in rows for f in n["in_force"]]
        flags = []
        if any("Date" in f for f in codes):
            flags.append("dated")
        if any(f.get("Prospective") == "true" for f in codes):
            flags.append("prospective")
        if any(f.get("Applied") == "false" for f in codes):
            flags.append("unapplied")
        if "dated" in flags and "prospective" in flags:
            flags.append("both")
        yield dict(reading, identifier=exact[0], caption=title, notices=rows, flags=flags,
                   statute=head["target_title"], reference=target["provision"],
                   comparison=head["comparison"], measurement=MEASUREMENTS[head["comparison"]],
                   side_by_side=url("comparison#" + target["id"]))


def publish(pub):
    groups = list(readings())
    filters = [
        ("entry", "Notice contains", [("dated", "A date"), ("prospective", "Prospective"),
                                    ("both", "Both date and prospective"),
                                    ("unapplied", "Applied set to false")]),
        ("text", "Whole provision", list(MEASUREMENTS.items())),
    ]
    for group in groups:
        for n in group["notices"]:
            text = " ".join([n["source_title"], n["provision"], n["type"], group["reason"],
                             group["title"], group["conclusion"], group["test"]])
            pub.include("Notice", url(PAGE + "#notice-" + str(n["ordinal"])),
                        f'{n["target_title"]} · {n["target"]} · Notice {n["ordinal"]}', text,
                        group["setting"])
    pub.page(PAGE, ROUTES[PAGE], "notice_register", current="report", groups=groups, options=filters,
             description="Trace 23 notices in 11 provisions to the words they would change, the relevant dates and the competing readings.",
             index=("Evidence", "Notices of change", "Check 23 amendment notices in 14 groups against the source provisions."))
