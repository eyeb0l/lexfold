"""Compare explicitly introduced definitions in the frozen English-language CLML sample."""
import csv
from collections import Counter, defaultdict
import gzip
import hashlib
import json
import re
import unicodedata
import xml.etree.ElementTree as ET

from corpus import DATA, DATE, LEG

# The grammar deliberately accepts only a term at the start of a Text unit.
# It misses scoped introductions, unquoted terms, bilingual pairs and many lists.
INTRO = re.compile(
    r'^["“]([^"“”]{1,120})["”]\s+((?:means|includes|does not include|has the '
    r'(?:same )?meaning)\b.*)$', re.I
)
SUBSTANTIVE = {"P1", "P2", "P3", "P4", "P5", "P6", "P7"}
OMIT = {
    "Commentaries", "Footnotes", "Versions", "ExplanatoryNotes", "BlockAmendment",
    "BlockExtract", "InlineAmendment", "InlineExtract", "Metadata",
}
OMIT_TAGS = {LEG + tag for tag in OMIT}
TYPOGRAPHY = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})


def normalise(value):
    return " ".join(unicodedata.normalize("NFC", value).split())


def scan(record, clusters):
    path = DATA / "raw" / (record["id"].replace("/", "-") + ".xml.gz")
    content = gzip.decompress(path.read_bytes())
    digest = hashlib.sha256(content).hexdigest()
    if digest != record["sha256"]:
        raise ValueError(f"Source digest mismatch: {path}")
    root = ET.fromstring(content)
    if DATE not in root.get("DocumentURI", ""):
        raise ValueError(f"Source date mismatch: {path}")
    counts = Counter()
    found = set()

    def visit(node, provision=None, pin=None, status=None):
        if not node.tag.startswith(LEG) or node.tag in OMIT_TAGS:
            return
        tag = node.tag[len(LEG):]
        if tag == "P1":
            provision = node.get("DocumentURI")
            pin = provision
        elif tag in SUBSTANTIVE:
            pin = node.get("DocumentURI", pin)
        status = node.get("Status", status)
        if tag == "Text" and provision:
            counts["textUnits"] += 1
            if any(child.tag in OMIT_TAGS for child in node.iter()):
                counts["unitsWithQuotedBlocksExcluded"] += 1
                return
            original = normalise("".join(node.itertext()))
            match = INTRO.fullmatch(original)
            if not match:
                return
            counts["introductions"] += 1
            term = normalise(match[1]).translate(TYPOGRAPHY).casefold()
            rhs = match[2].translate(TYPOGRAPHY)
            # Drop list joins only when delimited by an explicit list separator.
            rhs = re.sub(r"[;,]\s+(?:and|or)$", "", rhs)
            rhs = rhs.rstrip(".,;").strip()
            if (rhs.endswith(("—", "–", "-", ":")) or re.search(r"\.(?:\s*\.){2}", original)
                    or "…" in original or rhs.casefold() in {"means", "includes"}):
                counts["openOrEllipticalIntroductions"] += 1
                return
            counts["retained"] += 1
            found.add(term)
            clusters[term][rhs].append((record["id"], pin.replace("http://", "https://"), status or ""))
            return
        for child in node:
            visit(child, provision, pin, status)

    visit(root)
    return {"id": record["id"], "title": record["title"], "sha256": digest,
            "source": record["source"], **dict(counts), "distinctTerms": len(found)}


def main():
    clusters = defaultdict(lambda: defaultdict(list))
    with (DATA / "instruments.csv").open(newline="") as source:
        instruments = [scan(record, clusters) for record in csv.DictReader(source)]
    shared = []
    for term, variants in sorted(clusters.items()):
        instruments_for_term = {doc for hits in variants.values() for doc, _, _ in hits}
        if len(instruments_for_term) < 2:
            continue
        wording = []
        for rhs, hits in sorted(variants.items()):
            wording.append({"formula": rhs, "instruments": len({doc for doc, _, _ in hits}),
                            "occurrences": [{"instrument": doc, "pin": pin, "status": status}
                                            for doc, pin, status in hits]})
        shared.append({"term": term, "instruments": len(instruments_for_term), "variants": wording})
    exact = sum(1 for cluster in shared for variant in cluster["variants"] if variant["instruments"] >= 2)
    terms_with_exact = sum(any(v["instruments"] >= 2 for v in c["variants"]) for c in shared)
    result = {
        "cutoff": DATE,
        "method": "English-language leading quoted term and specified operator in one CLML Text unit under an addressable P1. Case-fold label only. Standardise Unicode, whitespace, typography and list punctuation. Formula identity tests text, including local references, without resolving them. Counts refer to occurrences in supplied editorial versions. Check local qualifications, status and underlying scope.",
        "metrics": {
            "instruments": len(instruments), "instrumentsWithMatches": sum(r.get("retained", 0) > 0 for r in instruments),
            **{key: sum(r.get(key, 0) for r in instruments) for key in
               ("textUnits", "unitsWithQuotedBlocksExcluded", "introductions", "openOrEllipticalIntroductions", "retained")},
            "distinctTerms": len(clusters), "crossInstrumentTerms": len(shared),
            "termsWithCrossInstrumentExactFormula": terms_with_exact,
            "crossInstrumentExactTermFormulas": exact,
            "crossInstrumentTermsWithMultipleFormulas": sum(len(c["variants"]) > 1 for c in shared),
        },
        "instruments": instruments, "sharedTerms": shared,
    }
    (DATA / "definitions.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result["metrics"], indent=2))


if __name__ == "__main__":
    main()
