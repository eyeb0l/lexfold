"""Check which two NI deposit periods changed before the main comparison."""
from argparse import ArgumentParser
from datetime import date, timedelta
import gzip
import json

from check import (BASE, DEC, HERE, HOST, JAN, assert_words, body, check, load, one, resource, text)

CAPTURES = HERE / "deposits/evidence"
START = date(2023, 4, 1)
BEFORE = (START - timedelta(days=1)).isoformat()
AFTER = START.isoformat()
ARTICLE = "nisi/2006/1459/article/5B"
AMEND = "nia/2022/20/section/5/enacted"
POWER = "nia/2022/20/section/14/enacted"
ORDER = "nisr/2023/20/made"


def day(received, days):
    """Calendar illustration for a direct receipt after commencement, day one inclusive."""
    if type(received) is not date or not START < received <= date.fromisoformat(DEC):
        raise ValueError("Use a direct receipt after the change, through the comparison date")
    if type(days) is not int or days not in (28, 35):
        raise ValueError("Use one of the two revised periods")
    return (received + timedelta(days=days - 1)).isoformat()


def evidence():
    manifest = load(CAPTURES / "manifest.json")
    check(set(manifest) == {POWER, ORDER, AMEND, ARTICLE + "/" + BEFORE, ARTICLE + "/" + AFTER}
          and {r["file"] for r in manifest.values()} == {p.name for p in CAPTURES.glob("*.gz")},
          "Five NI controls")
    for r in manifest.values():
        check(r["observed"].startswith("2026-12-15T") and
              len(gzip.decompress((CAPTURES/r["file"]).read_bytes())) == r["bytes"], r["url"])
    roots = {k: resource(CAPTURES, k, r) for k, r in manifest.items()}
    original = load(BASE / "evidence/manifest.json")
    for when in (JAN, DEC):
        k = ARTICLE + "/" + when
        roots[k] = resource(BASE / "evidence", k, original[k])
    return roots


def evaluate(roots):
    row = one((r for r in load(BASE / "results.json")["rows"] if r["id"] == ARTICLE.replace("/", "-")),
              "the Northern Ireland comparison")
    check(row["status"] == "same" and row["dossiers"] == ["HOU-02"], "Original reading")
    assert_words(roots[POWER], "section-14-7", "Department for Communities may by order appoint")
    assert_words(roots[ORDER], "article-2", "specified in the Schedule", "1st April 2023")
    assert_words(roots[ORDER], "schedule", "Section 5 Increase in time limits for requirements relating to tenancy deposits")
    amend = roots[AMEND]
    assert_words(amend, "section-5", "In Article 5B of the 2006 Order")
    old, new, baseline, later = [roots[ARTICLE + "/" + d] for d in (BEFORE, AFTER, JAN, DEC)]
    check(body(new, ARTICLE) == body(baseline, ARTICLE) == body(later, ARTICLE),
          "Compare the three later versions, including the two original dates")
    assert_words(new, "article-5B-1", "as from the time when it is received", "in accordance with an approved scheme")
    assert_words(new, "article-5B-3", "landlord receives", "initial requirements", "beginning with the date")
    assert_words(new, "article-5B-5", "the tenant and any relevant person", "as may be prescribed")
    assert_words(new, "article-5B-6", "paragraph (5)", "beginning with the date", "received by the landlord")
    assert_words(new, "article-5B-12", "in accordance with arrangements made with the tenant", "on behalf of the tenant")
    receipt = date.fromisoformat(JAN)
    periods = {}
    for name, letter, anchor, paragraph, source, target in (
            ("initial", "a", "3", "(3)", 14, 28), ("information", "b", "6-b", "(6)(b)", 28, 35)):
        replacement = f'for “{source} days” substitute “{target} days”'
        assert_words(amend, "section-5-" + letter, "in paragraph " + paragraph, replacement)
        site = "article-5B-" + anchor
        before = text(old, site)
        check(before.count(f"{source} days") == 1
              and before.replace(f"{source} days", f"{target} days") == text(new, site),
              "Recheck paragraph " + paragraph)
        periods[name] = dict(paragraph=paragraph, former_days=source, days=target, last=day(receipt, target))
    check(text(old, "article-5B-5") == text(new, "article-5B-5"), "Recipients")
    return dict(comparison=row["id"], proposal="HOU-02", start=AFTER, received=JAN, periods=periods,
                assumption="A covered private tenancy in Northern Ireland. The landlord receives the deposit "
                           "directly well after commencement. No transition, agent or disputed date.",
                sources=dict(power=HOST+POWER, order=HOST+ORDER+"#schedule", amendment=HOST+AMEND,
                             before=HOST+ARTICLE+"/"+BEFORE, after=HOST+ARTICLE+"/"+AFTER,
                             article=row["before_url"], information=row["before_url"]+"#article-5B-6-b",
                             later=row["after_url"]))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = HERE / "deposits/results.json"
    result = evaluate(evidence())
    if args.write:
        path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    check(load(path) == result, "NI deposit results")
    print("Two substitutions checked at commencement and both comparison dates")


if __name__ == "__main__":
    main()
