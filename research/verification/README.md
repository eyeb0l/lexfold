# If a source does not open

The [access register](../../docs/source-access.json) answers a narrow question. Did an address return a recognisable document when requested? A PDF header proves very little about the page cited. A failed request can leave a parliamentary print accessible through another service.

The [readings](reviews.json) keep the result of the request separate from the claim made about the text. We started with the [52 exceptions recorded at 08:29 UTC](transport/frozen.json) on 13 December 2026 and kept the initial [order and judgements](transport/readings.json). The [first check](transport/README.md) identifies the method used for each. The five additional New Zealand addresses concern the subsequent examination of the certification procedure. We later checked two Commons prints used in the calculation study. An indexed extract of the first and a page of the second are available. These seven additions sit outside the original selection. The supporting links inside each receipt are leads for checking it, outside the count of citations in the articles and proposals.

## Three questions that needed another source

- **Which page?** Parliament’s [catalogue of publications](https://bills-api.parliament.uk/api/v1/Bills/3825/Publications) identifies the [PDF](https://bills-api.parliament.uk/api/v1/Publications/56527/Documents/5211/Download#page=101) and [HTML](https://bills-api.parliament.uk/api/v1/Publications/56527/Documents/5212/Download#sec_78) of HL Bill 40 as introduced on 23 October 2024. Two local PDF readers agree on both sides of the page break at clause 78. The printed pages are 91–92. The PDF pages are 101–102. The deemed start is in subsection (5) on the latter page. The [record](supplement/bill.json) preserves the comparison and the digests of all three files. It does not contain a full Bill.
- **Is a correction listed?** The [resources for the Border Security, Asylum and Immigration Act 2025](https://www.legislation.gov.uk/ukpga/2025/31/resources) opened on a fresh request. The publisher listed the explanatory note. There was no linked correction slip there or on the dated listing. The [other addresses](supplement/resources/manifest.json) include the unsuccessful request and the main text as a control. These pages cannot establish that no correction was issued elsewhere.
- **Which law was in force?** The [New Zealand note](new-zealand/README.md) checks both neighbouring texts and the intervening amendment. It also checks a real certificate against later committee amendments. The 1 July 2024 PDF remains unavailable to the original client.

The article’s citation always goes to the original address. A follow-up retains its earlier reading when later evidence narrows the gap. Search extracts have been labelled separately. These are documentary checks by AI readers, pending independent human review. Agreement between two text extractors cannot establish an interpretation.

## Reproduce the checks

Run from the repository root. The default uses only the included files. It checks the frozen selection and pairings, receipt digests, catalogue headings and links, negative controls, the stored Bill comparison and the New Zealand table. It compares the complete output with the published readings.

```sh
python3 -B -S research/verification/supplement/pins.py
python3 -B -S -m unittest discover -s research/verification/supplement
```

To repeat the Bill comparison from publisher files, install the PDF dependencies and supply a new directory for the downloads. New replies can change. The script requires the recorded hashes even on a successful HTTP response.

```sh
python3 -B research/verification/supplement/pins.py --fetch /tmp/lexfold-bill-40
```

Use `--originals DIRECTORY` to read existing copies of the three originals named in the record. Use `--write` to regenerate the public readings after editorial review. Readings based on an index may change on a later search and are not independently reproduced by the offline script.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

Contains Parliamentary information licensed under the [Open Parliament Licence v3.0](https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/).
