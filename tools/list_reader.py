"""Reading aids for the locations of definition lists in the January files."""
from collections import Counter, defaultdict

from library import ROUTES, instrument_id
from publisher import pinpoint
import neighbours

GROUPS = {
    "registered": ("Short introduction", "The words match one of the introductions specified before the count."),
    "other_single_lead": ("Other introduction", "A single text ends in a dash. Its words fall outside the first test."),
    "earlier_list": ("Glossary resumes", "The numbered part finishes a different definition. The list resumes the surrounding glossary."),
    "other_deeper": ("Two limbs", "The list follows the last limb. Read both limbs and the words introducing them."),
    "other_p2": ("Other paragraph", "Check the opening of the paragraph and any previous list to see how far these definitions reach."),
}

NOTES = {
    "ukpga/2003/1/section/41": ("detached", "The subsection request stops at “In this section—”. The definitions follow."),
    "ukpga/2003/1/section/60F": ("detached", "The same three words open a subsection that includes its definitions."),
    "ukpga/2003/1/section/115": ("detached#could-you-always-take-the-next-list", "Follow the meaning of “motor cycle” into the road traffic glossary."),
    "ukpga/2003/1/section/116": ("insertions", "The direction names (2). The revised text also inserts “or van” in (3)."),
    "ukpga/2003/1/section/669": ("detached#a-definition-on-each-side-of-the-border", "Two entries for “applicable amount” have the same identifier and different territorial qualifications."),
    "ukpga/2003/1/section/675": ("allowances", "Both Northern Ireland changes appear after (1). The Rule names (2)."),
    "ukpga/2003/1/section/688": ("insertions#why-we-looked-there", "One amendment covers the introductory words and the list that follows."),
    "ukpga/1988/52/section/185": ("detached#could-you-always-take-the-next-list", "The weight test ends before the definition of “motor cycle”."),
    "ukpga/1990/8/section/286": ("insertions#three-warnings-against-moving-the-words", "A mark beside a certificate belongs with the notice in (2)."),
    "ukpga/1990/8/section/318": ("insertions#three-warnings-against-moving-the-words", "Two instructions insert “it”. Check the note in (2)."),
    "ukpga/2007/3/section/55C": ("insertions#three-warnings-against-moving-the-words", "An amendment note names the preceding section."),
    "ukpga/2003/44/section/260": ("verbs", "The revised wording in (2C) keeps an extra “do”."),
    "ukpga/2003/44/section/261": ("departure", "The date tests in the saving and in this section refer to different events."),
}


def publish_lists(pub, names, address):
    found = neighbours.rows()
    counts = Counter(row["group"] for row in found)
    if counts.keys() != GROUPS.keys():
        raise ValueError("Check the readings of the neighbouring lists")
    seen = set()
    rows = []
    by_section = defaultdict(list)
    for item in found:
        key = item["instrument"]
        act = key.replace("/", "-")
        seen.add(key)
        place = pinpoint(item["mark"])
        kind, note = GROUPS[item["group"]]
        related = NOTES.get(item["parent"])
        row = dict(item, place=place, act=act, kind=kind, note=note, related=related,
                   atlas=instrument_id(key)+".html#"+address(item["parent"]),
                   source="https://www.legislation.gov.uk/"+item["parent_path"]+"/2025-01-01")
        rows.append(row)
        by_section[row["parent"]].append(row)
        words = " · ".join(item["labels"])
        pub.include("Definition list", "lists.html#"+row["id"], names[key]+" · "+place,
                    " ".join([item["mark"],item["path"],words,kind]), words or kind)
    acts = sorted(((key.replace("/", "-"), names[key]) for key in seen), key=lambda x: x[1])
    options = [
        ("act", "Legislation", acts),
        ("group", "What comes before", [(key, f"{text[0]} ({counts[key]})") for key,text in GROUPS.items()]),
        ("opening", "Words and structure", [("exact", "Matches the prison example"), ("other", "Other arrangements")]),
    ]
    pub.page("lists",ROUTES["lists"],"lists",current="atlas",rows=rows,options=options,
             description="Read 158 definition lists beside the numbered passages immediately before them on 1 January 2025.",
             index=("Evidence","Where definitions begin","16 instruments with lists immediately after numbered paragraphs."))
    return by_section, seen
