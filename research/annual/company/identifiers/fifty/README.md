# What the fifty links actually identify

We found **no convincing wrong numbered destination** among the 50 occurrences passing both tests in the [protocol](../protocol.md). There were 38 distinct targets in 12 insertions or substitutions. Two candidates omit later words. Even an exact match can leave a decisive restriction outside the quotation.

| Receiving Act on 1 January 2025 | Occurrences | Distinct targets | Occurrences with the same target text and structure |
| --- | ---: | ---: | ---: |
| Town and Country Planning Act 1990 | 13 | 11 | 11 |
| Financial Services and Markets Act 2000 | 35 | 25 | 35 |
| Companies Act 2006 | 2 | 2 | 2 |
| Total | 50 | 38 | 48 |

## Suggested passage

What would we miss by reading the amendment? Take two links in Schedule 7A to the Town and Country Planning Act 1990. One ends a range at paragraph 12. The other sends us to paragraph 14 for a biodiversity gain plan. Both codes find the right paragraph in [the Environment Act 2021 insertion](https://www.legislation.gov.uk/ukpga/2021/30/schedule/14/2025-01-01). But by 1 January 2025 paragraph 12 had gained [a definition of offsite habitat](https://www.legislation.gov.uk/ukpga/2023/55/section/135) and paragraph 14 had gained [a rule about the power to prescribe how plans are submitted](https://www.legislation.gov.uk/ukpga/2023/55/section/124/enacted). The two files bear the same date. The words differ.

Now read [section 60 of the Financial Services and Markets Act 2023](https://www.legislation.gov.uk/ukpga/2023/29/section/60). The list in the new section 415AA(1) matches the revised list exactly. Just **after** the quotation, section 60(4) limits the amendments to persons who cease to be authorised on or after 20 July 2022. Neither copy of the list tells you that.

## What was tested

[Readings](readings.json) gives each interpretation, common words, rival readings and supporting provisions. [Evidence](evidence.json) records the comparison under the same group and one-based link ordinal in the receiving Act. We read the revised provisions before comparing the candidates. The selection and codes were known. This was an exploratory reading, without blinding or independent professional review.

* The printed number is one component of a reference. In Schedule 19C paragraphs 4(2) and 5(1), four links form two references to 3(1). In section 309B(5) the reference to (4) selects only (b) to (d). In section 309F(1) the preceding 309B rules out the tempting local (4). The [commencement provision](https://www.legislation.gov.uk/ukpga/2023/29/section/86) singles out regulation-making power at assent.
* For each pair the editorial notes on the source provision and target number cite the same precise instruction. The comparison preserves nested lists, provision numbers and text, collapsing whitespace and ignoring inline markup. Removing only the two recorded additions restores both earlier targets. One of the 50 source occurrences is itself in the changed paragraph 14. In the Companies Act, (2) and (4) have XML identifiers ending in `2n1` and `4n1`.
* Even the nearest dated elements around paragraph 12 agree. Both give a start of 12 February 2024 and an end of 1 May 2025, with E+W as the nearest extent. These are editorial markers. The extra definition survives this check. Notes on wider Parts flag possible modifications. Their presence does not establish that a particular modification applies.

The [February](https://www.legislation.gov.uk/uksi/2024/92/pdfs/uksi_20240092_en.pdf#page=2) and [April](https://www.legislation.gov.uk/uksi/2024/452/pdfs/uksi_20240452_en.pdf#page=2) commencement instruments confirm the additions. Check [transitions](https://www.legislation.gov.uk/uksi/2024/44/pdfs/uksi_20240044_en.pdf), [irreplaceable habitat](https://www.legislation.gov.uk/uksi/2024/48/pdfs/uksi_20240048_en.pdf#page=2) and [phased development](https://www.legislation.gov.uk/uksi/2024/50/pdfs/uksi_20240050_en.pdf#page=2) before applying the general text. Other checks included [panel exceptions](https://www.legislation.gov.uk/uksi/2023/1273/pdfs/uksi_20231273_en.pdf#page=2) and [financial regulatory savings](https://www.legislation.gov.uk/uksi/2023/936/pdfs/uksi_20230936_en.pdf#page=2) [as amended](https://www.legislation.gov.uk/uksi/2023/1382/pdfs/uksi_20231382_en.pdf#page=8). These external checks are separate from the offline replay. We draw no conclusion about individual cases, website behaviour or reliability beyond this selected set.

## Replay

From the repository root, using only the Python standard library, run

```sh
python3 -B research/annual/company/identifiers/fifty/verify.py
python3 -B -m unittest discover -s research/annual/company/identifiers/fifty -p 'test_verify.py'
```

The verifier checks all 61 XML editions and digests against [the catalogue](../../../../../data/instruments.csv), recomputes the selection, reconciles it with [the parent results](../results.json), checks the recorded witnesses and compares the rebuilt evidence byte for byte. Only `--record` rewrites the evidence file. The reasoning remains open to review.

Contains public sector information from The National Archives and contributing legislatures licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
