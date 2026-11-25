# Evidence for housing, place and targeted repeal

The structured publication records are in `data.json`. The repeal analysis also appears in `research/chapters/repeal.md`. Sources were read retrospectively for the 1 January 2025 edition. The `evidence` directory preserves official legislative XML and its digest before compression. Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

Run the following from the repository root with Python 3.10 or newer.

```sh
python3 research/housing/verify_sources.py
python3 research/housing/test_drafts.py
```

The first command checks the compressed archive against the statutory URLs in the catalogue and verifies each decompressed file’s SHA-256. Add `--refresh` to fetch dated official representations and replace the local snapshots. A later editorial correction can change a historical representation. The snapshot retrieval time is distinct from the period when the law applied. Some sources use the original, made version, including commencement instruments. The 2001 English heritage order’s continuing modification is corroborated by the 1990 Act’s annotation. Judicial and empirical publications are linked separately in the records.

The second command compares the receipt-date models under the present and proposed text on 96 input combinations and exercises stipulated amount and date controls. It also compares the ordinary English demolition authorisation route on 144 combinations and exercises expected-result checks for access, statement and recipient. Deciding the underlying legal facts, the validity of consent, and liability is outside both models. The expiry of a calendar month is taken as a stipulated access predicate; the program never substitutes 30 days for a statutory month.

Two negative findings limit the implementation programme. The sources cannot quantify how often owners send notices to the wrong body, and survey evidence cannot support imposing common UK deadlines on distinct tenures. Piloting point-in-time annotations lets researchers test an accessibility intervention before using legislative time. Refresh the law, confirm historical savings and consult practising counsel before considering either refactor for legislation.
