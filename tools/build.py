"""Build Lexfold from local evidence, without a server or a network request."""
from __future__ import annotations

import shutil

import implementation
import direction_reader
import report_entries
import notices
import propositions
import enactments

from atlas import atlas_pages
from authorities import publish_authorities
from downloads import archive_for, publish
from evidence import comparison, histories, rules, versions
from judicial import decisions
from library import (
    ROOT,SITE,RESEARCH,DOWNLOAD,ROUTES,area_id,articles,catalogue,read,url,priorities,draft_baselines,
)
from pointers import origins, publish_pointers
import quotations
import annotations
import shared
from proofs import proof_reader, calendar_reader
from publisher import Publisher, full_date
from reading import chapter_pages,record_pages

ACCESS = {
    "archived-xml-matched":"Archived XML matched",
    "xml-locator-matched":"XML locator matched",
    "xml-contents-locator-matched":"Contents matched",
    "accessible":"Page retrieved",
    "reading-only":"Read without a direct request",
    "pdf-signature-verified":"PDF retrieved",
    "transport-restricted-or-unavailable":"Direct request failed",
    "interstitial":"Access page returned",
    "inspect-xml-identity":"Check the locator",
    "verify-xml-manually":"Manual check needed",
    "inspect-format":"Check file format",
}


def outstanding_pages(retries, followups):
    """Attach each failed PDF count once, including files cited by another edition."""
    records = {}
    for response in retries["documents"]:
        url = response["url"]
        key, label = url, None
        if key not in followups:
            # A report or comparison can cite an adjacent edition. Keep its
            # actual label so the page is not attributed to the host record.
            evidence = sorted((key, ref["label"]) for key, note in followups.items()
                              for ref in note["evidence"] if ref["url"].split("#")[0] == url)
            if not evidence:
                raise ValueError("Unmatched page check " + url)
            key, label = evidence[0]
        route = None
        if url.startswith("https://eur-lex.europa.eu/"):
            route = ("twentyfive.html", "Check the alternative official reports")
        elif url.startswith("https://www.find-tender.service.gov.uk/"):
            route = ("corrections.html", "Compare the official data releases")
        bill = retries["bill"]
        note = bill["finding"] if bill["url"].split("#")[0] == url else None
        records.setdefault(key, []).append(dict(url=url, label=label, pages=response["wanted"],
                                                route=route, note=note))
    return records


def source_pages(pub, registry, chapters, areas, items):
    access=read(ROOT/"docs/source-access.json")
    receipts={r["url"]:r for r in access["sources"]}
    checks=read(RESEARCH/"verification/reviews.json")
    followups={r["url"]:r for r in checks}
    if len(followups)!=len(checks) or not followups.keys()<=receipts.keys():
        raise ValueError("Check source addresses for the follow-up readings")
    retries=read(RESEARCH/"verification/pinpoints/retries.json")
    missing=outstanding_pages(retries, followups)
    if not missing.keys() <= registry.keys():
        raise ValueError("Missing source record for PDF page check")
    links={a["name"]:(url(area_id(a["name"])),a["name"]) for a in areas}
    links.update({k:(url(k),v["title"]) for k,v in chapters.items()})
    links.update({k:(url(k),k) for k in items})
    links.update({k+" review":(url("reviews#"+k),k+" review") for k in items})
    links.update({k+" reassessment":(url(k+"#reassessment"),k+" reassessment") for k in items})
    links.update({k+" source law":(url(k+"#words"),k+" source law") for k in draft_baselines()})
    authority=read(RESEARCH/"authority/records.json")
    links.update({"histories#"+e["id"]:(url("histories#"+e["id"]), e["label"])
                  for h in authority["histories"] for e in h["events"]})
    links.update({"comparison#"+r["id"]:(url("comparison#"+r["id"]),
                  "Compare " + r["title"] + " · " + r["provision"])
                  for r in read(RESEARCH/"changes/results.json")["rows"]})
    links.update({"rules#"+s["id"]:(url("rules#"+s["id"]),s["title"])
                  for s in read(RESEARCH/"formal/results.json")["studies"]})
    for j in read(RESEARCH/"judgments/results.json")["records"]:
        key="decisions#uksc-"+j["key"]
        links[key]=(url(key),j["short"]+" "+j["citation"])
    for note in read(RESEARCH/"judgments/whole/review/results.json")["records"]:
        if note.get("additional"):
            key = "readings#" + note["id"]
            links[key] = (url(key), note["citation"] + " · Further reading")
    for r in read(RESEARCH/"judgments/statutes/results.json")["records"]:
        key="authorities#"+r["id"]
        links[key]=(url(key),r["citation"]+" · "+r["title"])
    links.update({key:(url(key),label) for key,label,_ in origins()})
    links.update({key:(url(key),label) for origin in (quotations, annotations, shared, direction_reader, report_entries, notices) for key,label,_ in origin.origins()})
    links.update({key:(url(key),label) for key,label,_ in implementation.origins()})
    entries=[]
    for ref in registry.values():
        receipt=receipts.get(ref["url"])
        note=followups.get(ref["url"])
        uses=[]
        for origin in ref["usedBy"]:
            if origin not in links:
                raise ValueError(f"Unknown source owner {origin}")
            uses.append(links[origin])
        status=ACCESS[receipt["status"]] if receipt else "No observation"
        search=" ".join([ref["url"],ref["title"],ref["publisherHost"],ref["kind"],
            " ".join(ref["usedBy"])," ".join(label for _,label in uses)])
        if note:
            search+=" "+" ".join([note["judgement"],note["title"],note["label"]]+[e["label"] for e in note["evidence"]])
        date=(receipt.get("checked_utc") or access["checked_utc"])[:10] if receipt else None
        path=receipt.get("archive","") if receipt else ""
        entry=dict(ref,receipt=receipt, access=status, date=full_date(date) if date else "",
                   missing=missing.get(ref["url"], []),
                   review=note,archive_name=archive_for(path),
                   uses=uses,host=ref["publisherHost"].removeprefix("www."),search=search)
        entries.append(entry)
        pub.include("Sources","sources.html#s-"+entry["id"],entry["title"],search,entry["host"])
    options=[]
    for field,key,title in (("kind","kind","Type"),("access","check","Access check")):
        options.append((key,title,[(v,v) for v in sorted({r[field] for r in entries})]))
    methods=sorted({(r["outcome"],r["label"]) for r in checks},key=lambda pair:pair[1])
    options.append(("reading","Follow-up", [("any","All follow-ups"),("pdf","PDF page count outstanding")]+methods))
    pub.page("sources",ROUTES["sources"],"sources",items=sorted(entries,key=lambda e:e["title"].casefold()),options=options,
             reviewed=len(checks), retried=full_date(retries["date"]),
             page_count=sum(len(r["wanted"]) for r in retries["documents"]),
             description="Search the evidence and access checks for the legislative studies, cases and proposals.")


def build():
    DOWNLOAD.mkdir(parents=True,exist_ok=True)
    shutil.copytree(ROOT/"web/assets",SITE/"assets",dirs_exist_ok=True,ignore=shutil.ignore_patterns(".*"))
    pub=Publisher()
    chapters=articles()
    dossiers,drafts,areas,reviews=catalogue()
    registry={r["url"]:r for r in read(ROOT/"data/sources.json")}
    guide=read(ROOT/"data/guide.json")
    stages=priorities()
    analysis=read(ROOT/"data/analysis.json")
    changes=read(RESEARCH/"changes/results.json")
    territories=read(RESEARCH/"territories/results.json")
    names={d["id"]:d["title"] for d in analysis["summary"]}
    items={item["id"]:item["title"] for item in dossiers+drafts}
    pub.page("index","How UK law fits together","home",body_class="cover",
             counts=dict(proposals=len(dossiers),drafts=len(drafts),instruments=len(names)),
             description="Lexfold follows everyday questions through UK legislation and judgments to assess what could safely be simplified.")
    chapter_pages(pub,chapters,stages,guide)
    record_pages(pub,chapters,dossiers,drafts,areas,reviews,guide,stages,registry,changes)
    histories(pub,chapters,guide)
    laws,cases=publish_authorities(pub,chapters)
    decisions(pub,chapters,cases)
    publish_pointers(pub,chapters)
    enactments.publish(pub)
    quotations.publish(pub,chapters)
    annotations.publish(pub)
    notices.publish(pub)
    shared.publish(pub)
    implementation.publish(pub,chapters)
    rules(pub,chapters)
    proof_reader(pub,chapters,drafts)
    propositions.publish(pub)
    calendar_reader(pub,chapters)
    versions(pub,chapters,names)
    comparison(pub,chapters,changes,items)
    atlas_pages(pub,analysis,territories,changes,laws)
    source_pages(pub,registry,chapters,areas,items)
    publish(pub,chapters,dossiers,drafts,areas,reviews,registry,stages,guide)
    pub.page("search","Search Lexfold","search",kinds=sorted({doc[0] for doc in pub.documents}),
             sections=[(key,text) for key,text in ROUTES.items() if key not in {"search","index"}],
             description="Search the entire research publication, including the proposals, studies, instruments, judgments and citations.")
    pub.write_search()
    extra={p.stem for p in SITE.glob("*.html")}-pub.keys
    if extra:
        raise ValueError(f"Review obsolete HTML pages: {sorted(extra)}")
    print(f"Built {len(pub.keys)} pages, {len(pub.documents)} search entries and {len(registry)} source records.")


if __name__=="__main__":
    build()
