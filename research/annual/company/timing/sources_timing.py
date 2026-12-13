"""Read the frozen CLML. Check each amendment against both receiving texts."""
from __future__ import annotations

from datetime import date
import gzip
from hashlib import sha256
import json
from xml.etree import ElementTree as ET

from calendar_check import ASSENT, DAY, HERE, LAST_START, require, unique

L = "{http://www.legislation.gov.uk/namespaces/legislation}"
M = "{http://www.legislation.gov.uk/namespaces/metadata}"
VERSIONS = {"prior": ASSENT - DAY, "assent": ASSENT, "later": date(2026, 12, 1)}
IDENTITY = "http://www.legislation.gov.uk/"
PROTOCOL = "6ad4d4ea575393b670a2bd930ed11c6bd692e3146f87ce40707e6d8a33019757"
VOID = "Unless the Secretary of State directs otherwise, a certificate that is revoked is treated as never having had effect."


def one(root, path):
    matches = root.findall(path)
    require(len(matches) == 1, f"Expected one {path}, found {len(matches)}")
    return matches[0]


def node(root, ident):
    return one(root, f".//*[@id='{ident}']")


def words(n):
    return " ".join("".join(n.itertext()).split())


def read(folder, name, act, part, version):
    manifest = json.loads((HERE / folder / "manifest.json").read_text(), object_pairs_hook=unique)
    record = manifest[name]
    url = "https://www.legislation.gov.uk/" + "/".join(filter(None, (act, part, version, "data.xml")))
    require(record["http"] == 200 and record["url"] == url, "Wrong resource " + name)
    data = gzip.decompress((HERE / folder / record["file"]).read_bytes())
    require(sha256(data).hexdigest() == record["sha256"], "Changed response " + name)
    root = ET.fromstring(data)
    require(root.tag == L + "Legislation" and root.get("IdURI") == IDENTITY + "id/" + act and
            root.get("DocumentURI") == IDENTITY + act + "/" + version, "Wrong identity or date " + name)
    return root, record


def captures():
    collection = {}
    index = {}

    def add(key, *args):
        collection[key], index[key] = read(*args)

    add("act", "../../evidence", "ukpga/2025/8/enacted", "ukpga/2025/8", "", "enacted")
    for name, day in VERSIONS.items():
        add(name, "../evidence", name + ".xml", "ukpga/2009/4", "part/14A", str(day))
        suffix = "-later" if name == "later" else ""
        add("film-" + name, "prior" if name == "prior" else "film", "film" + suffix + ".xml",
            "ukpga/1985/21", "schedule/1", str(day))
        add("claims-" + name, "retry" if name == "prior" else "evidence", "claims" + suffix + ".xml",
            "ukpga/1998/36", "schedule/18/part/9D", str(day))
    return collection, index


def subsections(root, number, size):
    """Count direct children only. Quoted subsections must stay in their amendment."""
    section = node(root, "section-" + number)
    parts = section.findall(f"./{L}P1para/{L}P2")
    require([p.get("id") for p in parts] == [f"section-{number}-{i}" for i in range(1, size + 1)],
            "Unexpected sequence in section " + number)
    return {i: one(p, L + "P2para") for i, p in enumerate(parts, 1)}


def inline(instruction):
    text = words(one(instruction, f".//{L}InlineAmendment"))
    require(text.startswith("“") and text.endswith("”"), "Quotation marks")
    return text[1:-1]


def paragraphs(n):
    bits = n.findall(L + "P3")
    require([words(one(p, L + "Pnumber")) for p in bits] == ["a", "b"], "Two paragraphs expected")
    return [words(one(p, L + "P3para")) for p in bits]


def signature(parts):
    """Keep paragraph order, labels, punctuation and words. Ignore layout whitespace."""
    return [words(p) for p in parts.values()]


def change(fa, old, current, step, section):
    """Apply the four instructions to the old text, using scope rather than hrefs."""
    require(f"Section {section} of CTA 2009" in words(fa[step]) and
            f"subsections ({step + 1}) to ({step + 4})" in words(fa[step]), "Instruction range")
    changed = [i for i in old if words(old[i]) != words(current[i])]
    require(changed == [2, 3, 6, 7, 8], "Changed subsections in " + section)
    # (2) Remove the dash and both old paragraphs. (3) Retain the introductory words.
    intro = words(one(old[2], L + "Text"))
    require(intro.endswith("if—") and "including the dash" in words(fa[step + 1]), "Opening words")
    require(words(current[2]) == intro[:-1] + " " + inline(fa[step + 1]), "Interim insertion")
    require(words(one(old[3], L + "Text")) == words(one(current[3], L + "Text")) and
            paragraphs(current[3]) == paragraphs(one(fa[step + 2], L + "BlockAmendment")),
            "Completion insertion")
    # (6) Only the opening words are replaced. The reliance limitation remains.
    before, mark, tail = words(old[6]).partition("that period, ")
    require(before.startswith("If, after the end of an accounting period, a certificate ceases") and
            mark and tail.endswith("in that period in reliance on that certificate.") and
            words(current[6]) == inline(fa[step + 3]) + ", " + tail, "Revocation insertion")
    replacements = one(fa[step + 4], L + "BlockAmendment").findall(L + "P2")
    require([words(one(n, L + "Pnumber")) for n in replacements] == ["7", "8"] and
            [words(one(n, L + "P2para")) for n in replacements] ==
            [words(current[i]) for i in (7, 8)], "Substituted direction or day")
    return changed


def requirements(prior, current, issuer):
    old_pre = paragraphs(prior[2])
    old_final = paragraphs(prior[3])
    require("at the end of that period" in old_pre[0] and
            "at the end of the completion period" in old_final[0] and
            all("return for that period is accompanied by the certificate" in p
                for p in (old_pre[1], old_final[1])), "Former tests")
    require("superseded by a final certificate" in words(prior[7]) and
            "in respect of all accounting periods" in words(prior[8]) and
            issuer in words(prior[8]), "Former consequences")
    require("accompanied by a valid interim certificate" in words(current[2]), "Interim route")
    final, alternative = paragraphs(current[3])
    require("and any subsequent accounting period" in words(current[3]) and
            all("return for the completion period is accompanied by" in p for p in (final, alternative)) and
            final.endswith("valid final certificate, or") and "has abandoned" in alternative and
            alternative.endswith("valid interim certificate."), "Completion and abandonment")
    require("subject to subsections (5) and (6)" in words(current[4]) and
            "does not meet the British certification condition in the completion period" in words(current[5])
            and "in any pre-completion period" in words(current[5]), "Earlier periods")
    require("is revoked after" in words(current[6]) and "is submitted" in words(current[6]) and
            issuer in words(current[7]) and "to the extent that a direction" in words(current[7]) and
            "treated as having effect" in words(current[7]), "Revocation and preservation")
    require(words(current[8]) == "For the purposes of this section, a certificate is valid if "
            "it has effect on the day on which the production company’s company tax return is submitted.",
            "Ordinary date test")


def ancillary(data, edition):
    cta, claims, film = (data[k + edition] for k in ("", "claims-", "film-"))
    for ref in ("1179DY", "1179FQ"):
        require("abandons" in words(node(cta, "section-" + ref + "-2")) and
                "before the completion period" in words(node(cta, "section-" + ref + "-4")),
                "Definition of completion")
    if edition != "prior":
        require("submission of a film, television programme or video game certificate after the end"
                in words(node(cta, "section-1179AA-7")), "Exception to period-end assessment")
    for ledger, ref, work in ((film, "2", "film"), (cta, "1179DL", "programme"), (cta, "1179FE", "video game")):
        for number, marker in ((3, "before"), (4, "after")):
            require(f"granted {marker} the {work} is completed" in words(node(ledger, f"section-{ref}-{number}")),
                    "Time of certificate grant")
    for ref in ("1179DM", "1179FF"):
        require("expire after a specified period" in words(node(cta, "section-" + ref + "-2")) and
                "may revoke the certificate" in words(node(cta, "section-" + ref + "-3")) and
                words(node(cta, "section-" + ref + "-4")).endswith(VOID), "Issuer rules " + ref)
    require("expire after a specified period" in words(node(film, "section-3-3")) and
            "ceases to have effect when a final certificate is issued" in words(node(film, "section-3-3"))
            and "shall revoke" in words(node(film, "section-3-4")) and
            words(node(film, "section-3-4")).endswith(VOID), "Film issuer rules")
    require("audiovisual expenditure credit or video game expenditure credit" in
            words(node(claims, "schedule-18-paragraph-83S-za")) and
            "must be made by being included in the claimant company's tax return" in
            words(node(claims, "schedule-18-paragraph-83T-1")) and
            "return originally made or by amendment" in words(node(claims, "schedule-18-paragraph-83T-2")),
            "Claim-bearing return")


def verify(data):
    require(sha256((HERE / "../protocol.md").read_bytes()).hexdigest() == PROTOCOL, "Protocol changed")
    act = data["act"]
    require(one(act, f".//{M}EnactmentDate").get("Date") == str(ASSENT), "Royal Assent")
    fa = subsections(act, "27", 15)
    require(words(fa[14]) == "The amendments made by this section have effect in relation to claims "
            "made on or after the day on which this Act is passed.", "Claim date")
    start = f"{LAST_START.day} October {LAST_START.year}"
    require(words(one(fa[15], L + "Text")) == "In relation to an accounting period beginning on or before "
            + start + ", sections 1179DJ(8) and 1179FC(8) of CTA 2009 (as inserted by subsections (6) and "
            "(11)) have effect as if they read as follows—", "Period threshold")
    alternate = one(fa[15], f"./{L}BlockAmendment/{L}P2")
    require(words(one(alternate, L + "Pnumber")) == "8" and
            paragraphs(one(alternate, L + "P2para")) == [
                "it has effect on the day on which the production company’s company tax return is submitted, or",
                "it had effect on the last day of the accounting period to which the return relates."],
            "Alternative day test")
    result = {}
    for section, step, issuer in (("1179DJ", 2, "1179DM"), ("1179FC", 7, "1179FF")):
        before, at, after = (subsections(data[edition], section, 8) for edition in VERSIONS)
        require(signature(at) == signature(after), "Later receiving text differs in " + section)
        result[section] = change(fa, before, at, step, section)
        requirements(before, at, issuer)
    for edition in VERSIONS:
        ancillary(data, edition)
    commencement = one(fa[14], f".//{L}InternalLink")
    return dict(protocol=PROTOCOL, claim_from=str(ASSENT), alternative_through_start=str(LAST_START),
                commencement_link=dict(label=words(commencement), **commencement.attrib),
                versions=[str(d) for d in VERSIONS.values()], changed=result)
