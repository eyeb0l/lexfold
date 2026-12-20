# Which paragraph 25?

Read the [chapter](essay.md), the [order of work](plan.md) and the [comparison](results.json). This study follows three entries in the [earlier register](../whose/results.json). It leaves the first readings untouched. It addresses a direction to the right paragraph number in the wrong work, and records a separate difference in Swedish that emerged during the comparison.

## Scope

On 15 December 2026 the [Publications Office catalogue](https://publications.europa.eu/resource/cellar/dc604c51-c76d-11e6-a6db-01aa75ed71a1/rdf/object/full) listed 23 language expressions of CELEX 62015CJ0272. We took all 23. These are versions of **one** judgment, delivered on 21 December 2016. The Court’s report identifies English as the language of the case. Similar wording, shared case identifiers or a majority of versions cannot establish an official correction or the provenance of a numerical difference. We did not assess the linguistic accuracy of the translations.

The [receipts](receipts.json) identify one work record, 27 PDF catalogue records, 27 PDF reports and 23 XHTML editions. A CELEX lookup requested the relevant language and format. The Publications Office returned a CELLAR address. We requested those items over HTTPS. The PDF metadata links the language expression to the file. The XHTML receipt also records the CELEX lookup and the supplied address. The PDF and web files have the same language identifier. The catalogue and format checks do not establish byte equality with any original EUR-Lex URL. The reports remain with the publisher. The collection distributes the [numbers and digests](fields.json).

## Reading the fields

* Find the numbered table cell once in the XHTML and require the printed number to agree. At [29], [30] and [32] take the first integer in the reasoning, before any case links. The same operation at [25] gives point 65 of the Opinion. The first number at [26] may be part of the date of a judgment. There is no equivalent internal direction to code there.
* Read the strings beginning EU:C: independently of link targets. For each authority take the one or two following numbers called for by the English and French passages. At [26] the four widths are 1, 1, 1 and 1. At [29] they are 2, 1 and 1. At [30] they are 1, 2 and 2. Count both ends of a range. This procedure is specific to these passages. It cannot establish an absence of additional unlinked references elsewhere. Compare each identifier and the link on the case number with their destinations. Compare each linked paragraph number with the fragment **and** its owner. No request to those outgoing targets is inferred.
* In the PDFs require pypdf and PDFium to agree on length. Follow the consecutive paragraph markers 25 to 33 in the PDFium text, ignoring the report’s own running ECLI in the numerical comparison. Each page in the table is where the paragraph **starts**. Require the printed authorities, following numbers and internal directions to agree with the separate XHTML extraction in each language. Text digests cover the comparison blocks with whitespace collapsed. They are format-specific and may include page furniture.
* In the English and German reports of *Faust*, CELEX 61981CJ0052, compare [25], [26] and the opening of [27] on page 17 of each file, printed page 3762. The rejection of the discrimination argument and the new plea based on legitimate expectations are separate. The Swedish [30] of *Swiss International* uses 26 both for the internal direction and for *Faust*. Only the second sends us to the wrong proposition. The English-language reports for *Fazenda Pública* and *CG* supply controls where following the direction works. The tests locate the marked passages. The assessments of their relevance are editorial.
* The original four PDF references were among the [outstanding destinations](../../../../verification/pinpoints/README.md). The new links reach official Publications Office items whose lengths and passages we checked. We leave the original EUR-Lex URLs in the register. Count a PDF destination as checked only for the actual bytes available at that address.

## Replay

Run here with the repository’s Python version.

```sh
python3 -BS verify.py
python3 -BS -m unittest discover -s . -p test_reports.py
python3 -B verify.py --copies /path/to/official-responses
```

The first two commands compare the distributed fields, captions, page positions and receipts. The last uses the pinned PDF libraries and requires all 78 original responses, named as in the receipts. It checks the byte counts and SHA-256 digests before repeating the extraction. The commands make no network requests. A changed response should be recorded separately. They do not test live redirects, reader comprehension or judicial intent.
