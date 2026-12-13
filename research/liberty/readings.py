"""Enumerate the answer sets independently of Lean and derive the paragraph windows."""

from hashlib import sha256
from itertools import combinations, product

from documents import require

# In the XML and judgment studies a key denotes a source. Here it denotes a
# selected passage within a single judgment. Listed pages locate the passages used.
PASSAGES = {
    "bridge": (
        40,
        41,
        16,
        "Conditional",
        "Keeping the earlier interpretation would put this draft outside the Minister’s power.",
    ),
    "summary": (
        53,
        53,
        21,
        "Summary, parts (vii) and (viii)",
        "Express overruling and competence on the referred question.",
    ),
    "first": (203, 203, 70, "Guidance", "No deprivation on the court’s view of MIG."),
    "second": (204, 204, 70, "Guidance", "No deprivation on the court’s view of MEG."),
    "reserved": (
        205,
        205,
        71,
        "Reservation",
        "No fresh conclusion on P. Both candidate answers remain.",
    ),
    "overrule": (
        207,
        207,
        71,
        "Conclusion",
        "Express rejection of the earlier interpretation.",
    ),
    "minister": (
        208,
        208,
        71,
        "Conclusion",
        "Within competence on the referred question.",
    ),
    "revision": (209, 209, 71, "Qualification", "Further revision is needed."),
}
QUESTIONS = {
    "unchanged": "Does the earlier interpretation remain intact?",
    "mig": "Would the 2026 approach find a deprivation for MIG on the facts described?",
    "meg": "Would the 2026 approach find a deprivation for MEG on the facts described?",
    "p": "Would the 2026 approach find a deprivation for P on the facts described?",
    "competent": "Would issuing this draft be within the Minister’s power on the Article 5 question?",
    "ready": "Does this draft need no further revision in light of the judgment?",
}
ROLES = {
    53: "Summary of the court’s conclusion",
    74: "Discussion of objections in an earlier judgment",
    187: "The effect of objections being overridden",
    205: "Reservation about one person’s case",
    207: "Overruling in the conclusion",
}
FULL = frozenset(PASSAGES)


def subsets(words):
    sequence = list(words)
    for k in range(1 + len(sequence)):
        for subset in combinations(sequence, k):
            yield frozenset(subset)


def ordered(keys):
    return [key for key in PASSAGES if key in keys]


def mask(selection):
    return sum(1 << i for i, key in enumerate(PASSAGES) if key in selection)


def possibilities():
    return [
        dict(zip(QUESTIONS, reversed(bits)))
        for bits in product([False, True], repeat=6)
    ]


def supported(selection, records):
    # Each passage eliminates rows from the initial set. The reservation does
    # not have a filter. A separate tag preserves its evidential significance.
    tests = {
        "bridge": lambda x: not (x["unchanged"] and x["competent"]),
        "summary": lambda x: (not x["unchanged"]) and x["competent"],
        "first": lambda x: not x["mig"],
        "second": lambda x: not x["meg"],
        "overrule": lambda x: not x["unchanged"],
        "minister": lambda x: x["competent"],
        "revision": lambda x: not x["ready"],
    }
    require(set(selection) <= FULL, "Unknown passage")
    keep = set(range(len(records)))
    for key, check in tests.items():
        if key in selection:
            keep.intersection_update(i for i, row in enumerate(records) if check(row))
    return frozenset(keep)


def marks(selection):
    return {
        "express_reservation": "reserved" in selection,
        "express_overruling": bool({"summary", "overrule"}.intersection(selection)),
    }


def window(hits, radius):
    require(type(radius) is int and radius >= 0, "A radius is a non-negative integer")
    # A multi-paragraph record is present only if it is captured in full.
    span = {
        n
        for hit in hits
        for n in range(hit - radius, hit + radius + 1)
        if 1 <= n <= 209
    }
    return frozenset(
        k
        for k, (start, end, *_) in PASSAGES.items()
        if set(range(start, end + 1)) <= span
    )


def smallest(sets):
    return [ordered(s) for s in sets if not any(other < s for other in sets)]


def split_summary(accepted):
    """Count 53(vii) and 53(viii) separately, with their original meanings."""
    sources = [k for k in PASSAGES if k != "summary"] + ["53(vii)", "53(viii)"]
    same = 0
    tagged = 0
    total = 0
    for keys in subsets(sources):
        total += 1
        selection = keys & FULL
        if "53(vii)" in keys:
            selection |= {"overrule"}
        if "53(viii)" in keys:
            selection |= {"minister"}
        if accepted[selection] == accepted[FULL]:
            same += 1
            tagged += marks(selection) == marks(FULL)
    require((total, same, tagged) == (512, 42, 18), "Review summary sensitivity")
    return {"selections": total, "same_answers": same, "same_answers_and_marks": tagged}


def transcript_line(s, accepted):
    tags = "".join(str(int(b)) for b in marks(s).values())
    table = "".join("1" if n in accepted else "0" for n in range(64))
    return f"{mask(s)},{tags},{table}\n"


def analyse(sources):
    matches = sources["matches"]
    hits = [row["paragraph"] for row in matches]
    require(hits == list(ROLES), "Review the role of every word match")
    base = sources["documents"]["reference"]["url"]
    ledger = [
        dict(
            key=key,
            paragraphs=[start, end],
            page=page,
            href=f"{base}#page={page}",
            role=role,
            reading=reading,
        )
        for key, (start, end, page, role, reading) in PASSAGES.items()
    ]
    options = possibilities()
    accepted = {s: supported(s, options) for s in subsets(PASSAGES)}
    require(len(accepted) == 256 and len(options) == 64, "Incomplete enumeration")
    expected = accepted[FULL]
    require(expected == {16, 24}, "Check the two completions of P")
    same = [s for s in accepted if accepted[s] == expected]
    records = [s for s in same if marks(s) == marks(FULL)]
    require(
        len(smallest(same)) == 3 and len(smallest(records)) == 2,
        "Unexpected number of inclusion-minimal selections",
    )

    def describe(s):
        table = accepted[frozenset(s)]
        require(bool(table), "The passages are inconsistent")
        findings = {}
        for key in QUESTIONS:
            values = {options[i][key] for i in table}
            findings[key] = next(iter(values)) if len(values) == 1 else None
        require(findings["p"] is None, "Candidate answers about P must remain open")
        return dict(
            retained=ordered(s), completions=len(table), answers=findings, **marks(s)
        )

    windows = [dict(radius=r, **describe(window(hits, r))) for r in range(3)]
    require(
        [r["completions"] for r in windows] == [16, 8, 2], "Unexpected window results"
    )
    hit_pages = sorted({row["page"] for row in matches})
    pages = describe(
        {key for key, (_, _, page, *_) in PASSAGES.items() if page in hit_pages}
    )
    require(
        pages["completions"] == windows[1]["completions"]
        and pages["answers"] != windows[1]["answers"],
        "Check the difference between complete pages and neighbouring paragraphs",
    )
    lines = "".join(transcript_line(s, accepted[s]) for s in sorted(accepted, key=mask))
    return {
        "questions": QUESTIONS,
        "sources": ledger,
        "word_roles": [dict(**hit, role=ROLES[hit["paragraph"]]) for hit in matches],
        "full": describe(FULL),
        "possible_completions": [options[i] for i in sorted(expected)],
        "windows": windows,
        "sensitivity": {
            "matching_pdf_pages": dict(pages=hit_pages, **pages),
            "split_summary": split_summary(accepted),
            "without_reservation": describe(FULL - {"reserved"}),
            "without_summary_or_direct": describe(FULL - {"summary", "overrule"}),
            "only_condition_and_overruling": describe({"bridge", "overrule"}),
        },
        "selections": len(accepted),
        "candidate_rows": len(options),
        "comparisons": len(accepted) * len(options),
        "same_answers": len(same),
        "same_answers_and_marks": len(records),
        "minimal_for_answers": smallest(same),
        "minimal_for_answers_and_marks": smallest(records),
        "transcript_sha256": sha256(lines.encode()).hexdigest(),
    }, lines
