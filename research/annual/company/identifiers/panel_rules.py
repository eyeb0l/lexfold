"""Check the subordinate legislation independently of the reference identifiers."""
import re
from observed import act, check, digest, manifest, pdf_compare, source, text, unique

FOLDER = "identifiers/panels"
NS = "{http://www.legislation.gov.uk/namespaces/legislation}"
START = "26th December 2023"
DOC = "uksi/2023/"


def scope():
    step = act(FOLDER, "authority.xml", DOC+"779/regulation/4/made/data.xml")
    check("come into force on 29th August 2023" in text(unique(step,"regulation-4")) and
          "paragraphs (2), (7) and (9), so far as conferring a power to make regulations" in
          text(unique(step,"regulation-4-jj-ii")), "Power only")
    dates = act(FOLDER, "appointment.xml", DOC+"1382/made/data.xml")
    check("come into force on "+START in text(unique(dates,"regulation-7")) and
          "section 46 (composition of Panels), so far as it is not already in force" in
          text(unique(dates,"regulation-7-c")), "Check commencement")
    saving = text(unique(dates,"regulation-17"))
    check("Sections 1MA(1) and 2LA(1)" in saving and "do not apply to appointments" in saving and
          "appointments were made before "+START in saving, "Check the saving")
    rules = act(FOLDER,"terms.xml",DOC+"1273/made/data.xml")
    check("come into force on "+START in text(unique(rules,"regulation-1-2")), "Date of exclusions")
    result = {}
    for section,index,expected in (("1MA","1",["1O","1Q","138IA"]),("2LA","2",["138JA"])):
        clause = text(unique(rules,"regulation-2-"+index))
        check(clause.startswith(index+" Section "+section+"(1) of the 2000 Act (composition of Panels) "
                                "does not apply in relation to"), "Wrong disqualification")
        actual = re.findall(r"a member of the panel established under section (\w+) of the 2000 Act",clause)
        check(actual==expected,"Panel identification")
        result[section]=dict(paragraph=index, sections=actual, text_sha256=digest(clause.encode()))
    exception = text(unique(rules,"regulation-2-2"))
    check("who is not appointed under section 138JA(8)" in exception and
          "only receives remuneration from the PRA for their work on the panel" in exception and
          "in addition to the remuneration described in paragraph (a)" in exception and
          "from the Payment Systems Regulator" in exception, "PRA exclusions")
    powers = act(FOLDER,"context.xml","ukpga/2000/8/section/138JA/2026-12-01/data.xml")
    check("at least two individuals who are employed by PRA-authorised persons" in
          text(unique(powers,"section-138JA-8")) and "such other persons as it considers appropriate"
          in text(unique(powers,"section-138JA-9")), "Different appointment categories")
    return dict(power="2023-08-29",remaining="2023-12-26",preserved="before 2023-12-26",
                provisions=result,source="SI 2023/1273 as made",
                dates_available={k:r["http"] for k,r in manifest(FOLDER).items() if r["http"]!=200})


def check_prints():
    def passages(*patterns):
        def project(*pages):
            out=[]
            for page,needles in zip(pages,patterns,strict=True):
                compact = re.sub(r"\s+","",page)
                for needle in needles:
                    value = re.sub(r"\s+","",needle)
                    check(value in compact, "Check printed panel text "+needle)
                    out.append(digest(value.encode()))
            return out
        return project

    docs = [
        ("power",779,[3],passages(["(jj) in section 46 (composition of panels)",
            "paragraphs (2), (7) and (9), so far as conferring a power to make regulations"])),
        ("appointment",1382,[5,8],passages(
            ["come into force on 26th December 2023","section 46 (composition of Panels)"],
            ["17. Sections 1MA(1) and 2LA(1)","made before 26th December 2023"])),
        ("copy",1273,[1,2],passages(
            ["come into force on 26th December 2023", "Section 1MA(1) of the 2000 Act"],
            ["Section 2LA(1) of the 2000 Act", "who is not appointed under section 138JA(8)",
             "only receives remuneration from the PRA for their work on the panel"])),
        ("explanatory",1273,[3],passages(
            ["These provisions are not yet in force", "to panel appointments made before the prohibitions",
             "to remunerate members of the specified statutory panels for their work on that panel"]))]
    out={}
    for key,number,page_numbers,project in docs:
        file = "uksiem_20231273_en_001.pdf" if key=="explanatory" else f"uksi_2023{number:04}_en.pdf"
        doc = source(FOLDER,key+".pdf",DOC+f"{number}/pdfs/"+file)
        out[key] = pdf_compare(doc,page_numbers,project)
    return out
