# Information, consumer and company law

The five area surveys, dossiers, source references and two legislative comparisons are in [data.json](data.json). The legal baseline is 1 January 2025. The 2025 Act cited in DAT-02 is identified separately as later retrospective legislation. It explains why a present-day reconstruction of a historical provision can include words that had yet to be enacted at the time.

[Who received the requests?](../chapters/timeliness.md) explains the original reweighting of the Cabinet Office timeliness data. The extract and results under [evidence](evidence/) permit offline reproduction. The aggregate FOI statistics do not measure the impact of misrouting.

## Boundaries of the legislative tests

Run `python3 research/information/test_refactors.py` with Python 3.9 or later. The consumer model enumerates original time limits of 1 to 30 days, requests during that period and returns up to 60 days after the repair request. It compares stopping the original clock one day at a time with the inclusive interval in the replacement text. Eight test methods include explicit examples, an open repair and two deliberately incorrect calculations. The environmental model independently encodes both texts’ form, time and content tests, on working days already counted, and treats promptness as a separately supplied fact. Neither model interprets evidence or chooses a remedy. Statutory and practical limitations accompany the drafts.

## Checking the sources

[check_sources.py](check_sources.py) fetches selected point-in-time XML from The National Archives and checks that the identified provision occurs in each document. The [manifest](evidence/provisions.json) includes input URLs, XML hashes, restriction markers, observed timestamps and document URIs. Run `python3 research/information/check_sources.py` only when refreshing the manifest. This writes a new observation and requires network access and curl. Missing entries outside the selection signify no automatic check, rather than absence of an applicable provision.

The manifest deliberately omits flattened statutory text. XML can carry prospective, repealed, geographically varied and annotated content within the same response. A paragraph identifier and a successful download alone do not establish legal effect. The source links in the dossiers, commencement and saving provisions, decisions and comparison exercises supply the legal checks. The click-through FCA and ICO notices document specific events and do not establish an incidence rate. Numerical estimates of compliance savings remain unavailable.

Statutory material is Crown copyright and is used under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The project’s replacement clauses are independent proposals.
