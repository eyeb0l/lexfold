"""Replay the published comparisons without making any network requests."""

import argparse
from datetime import date, datetime, time, timedelta
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urldefrag, urlsplit
from xml.etree import ElementTree


HERE = Path(__file__).resolve().parent


def check(condition, message):
    if not condition:
        raise ValueError(message)


def documents(observations, records, pdf_dir):
    count = 0
    for key, page in observations["pages"].items():
        citations = {urldefrag(s["url"]).url for s in records[key]["sources"]}
        check(page["url"] in citations, f"{key} missing source page")
        check(page["observed_utc"][:10] == observations["observed_on"], key)
        for item in [page, *page["links"]]:
            check(re.fullmatch("[a-f0-9]{64}", item["sha256"]), f"{key} invalid digest")
            check(item["bytes"] > 0, f"{key} empty response")
        for link in page["links"]:
            count += 1
            check(link["pdf"] in citations, f"{key} missing PDF citation")
            if pdf_dir is not None:
                path = pdf_dir / Path(urlsplit(link["pdf"]).path).name
                data = path.read_bytes()
                check(data.startswith(b"%PDF-"), f"{path.name} is not a PDF")
                check(len(data) == link["bytes"], f"{path.name} length differs")
                check(sha256(data).hexdigest() == link["sha256"], f"{path.name} digest differs")
    check(count == 4, "Expected two books and two blank forms")
    result = "File contents were not checked" if pdf_dir is None else "All four PDF digests matched"
    print(f"HOU-01 and HOU-03 cover four cited PDFs. {result}.")


def days_after(start, end, excluded):
    first = date.fromisoformat(start)
    last = date.fromisoformat(end)
    dates = (first + timedelta(days=i) for i in range(1, (last - first).days + 1))
    return sum(d.weekday() < 5 and d.isoformat() not in excluded for d in dates)


def scotland(cases):
    first, second = cases
    registration = days_after(first["start"], first["registered"], first["excluded_weekdays"])
    payment = days_after(first["start"], first["paid_to_scheme"], first["excluded_weekdays"])
    check(registration == 30 and payment == first["working_days_to_payment"] == 34, first["reference"])
    later = days_after(second["received"], second["paid_to_scheme"], second["excluded_weekdays"])
    check(later == second["working_days_to_payment"] == 30, second["reference"])
    print("HOU-02 reproduces days 30 and 34 in the first case and day 30 from receipt in the second.")


def notices_of_planning_decisions(records):
    key = "uksi/2015/595/article/35/2026-12-01"
    url = "https://www.legislation.gov.uk/" + key
    for proposal in ("ENV-01", "LOC-01"):
        check(url in {s["url"] for s in records[proposal]["sources"]}, f"{proposal} article 35 citation")
    receipt = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))[key]
    check(receipt["url"] == url + "/data.xml" and receipt["http"] == 200, "Article 35 receipt")
    data = gzip.decompress((HERE / receipt["file"]).read_bytes())
    check(sha256(data).hexdigest() == receipt["sha256"], "Article 35 digest")
    article = ElementTree.fromstring(data).find(".//*[@id='article-35']")
    check(article is not None and article.get("DocumentURI") == url.replace("https:", "http:"),
          "Wrong instrument, article or date")
    for suffix, phrase in (
        ("1-za-i", "exemptions, transitional arrangements"),
        ("1-za-ii", "earlier biodiversity gain plan"),
        ("1-a-i", "for each condition imposed"),
        ("1-b", "their full reasons for the refusal"),
        ("1A", "do not include a condition under paragraph 13 of Schedule 7A"),
    ):
        part = article.find(f".//*[@id='article-35-{suffix}']")
        check(part is not None and phrase in " ".join(" ".join(part.itertext()).split()),
              f"Article 35 wording at {suffix}")
    print("ENV-01 and LOC-01 identify the same dated article and five passages in the captured text.")


def wressle(application):
    study = application["study"]
    citations = application["forecast"]["citations"]
    check([c["study_date"] for c in citations] == [study["dates"]["2"], study["dates"]["3"]],
          "The two forecast passages must point to the two dated versions")
    oil, gas = study["table_6"]
    existing, extension, total = study["table_7"]
    check(oil["product"] == "oil" and oil["wells"] == [2, 3], "Extension oil")
    check(gas["product"] == "gas" and gas["wells"] == [1, 2, 3], "Extension gas")
    check(existing["scope"] == "Wressle 1 oil", "Existing well")
    for case in ("A", "B"):
        check(oil[case] + gas[case] == extension[case], f"Extension total in scenario {case}")
        check(all(row[case] == total[case] for row in citations), f"Forecast range in scenario {case}")
        # Table 7 expressly warns that the displayed rounded figures need not add up.
        check(existing[case] + extension[case] - total[case] == 1, f"Displayed difference in {case}")
    print(f"ENV-02 scenario B gives {extension['B']:,} for the extension and {total['B']:,} "
          "for the field. The rounded rows exceed each published field total by one tonne.")


def notices(examples):
    for stop, expected in examples:
        when = datetime.fromisoformat(stop)
        check(when.second == when.microsecond == 0, "Tests are specified only at whole minutes")
        ten = when.replace(hour=10, minute=0)
        if when.time() < time(8):
            deadline = ten
        elif when.time() <= time(16, 30):
            deadline = when + timedelta(hours=2)
        else:
            deadline = ten + timedelta(days=1)
        check(deadline == datetime.fromisoformat(expected), f"Deadline after {stop}")
    print(f"TRA-01 reproduces {len(examples)} stop reports on either side of the two time boundaries.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf-dir", type=Path, help="Directory of the four scheme PDFs, if available")
    args = parser.parse_args()
    observations = json.loads((HERE / "observations.json").read_text(encoding="utf-8"))
    records = json.loads((HERE.parent / "housing.json").read_text(encoding="utf-8"))
    documents(observations, records, args.pdf_dir)
    scotland(observations["HOU-02"])
    notices_of_planning_decisions(records)
    wressle(observations["ENV-02"])
    notices(observations["TRA-01"]["minute_examples"])


if __name__ == "__main__":
    main()
