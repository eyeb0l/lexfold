# Referee’s reading of twelve judgments

I reviewed the five disagreements, five pairs marked open and two pairs marked yes with no shared paragraph number. These are editorial recommendations after the [planned readings](../protocol.md) closed. The original answers remain visible in [results.json](results.json). Agreement and adjudication are fallible. This selection cannot measure the frequency of overruling.

I asked whether a majority rejects a legal proposition attributable to an identifiable earlier decision. A considered rejection of a dictum can qualify even if the result stands. I traced each point from its source to the Court’s own reasons, including separate opinions. A quotation or a different result on different facts is insufficient.

| Citation | HTML / PDF | Editorial | Decisive passage and limit |
|---|---|---|---|
| [2024] UKSC 28 | open / none | open | [Tesco ¶80](https://supremecourt.uk/uploads/uksc_2022_0133_judgment_1c3393923c.pdf#page=29) sets a test of grave doubt over compensation. Fothergill may concern quantifiability on its facts. Only Lord Leggatt attacks Reda’s generalisation at ¶127. |
| [2024] UKSC 40 | yes / none | yes | [Cobalt ¶69](https://supremecourt.uk/uploads/uksc_2022_0174_judgment_6e0d636f68.pdf#page=21) expressly overrules a binding ratio below for the sake of other cases. The appeal is dismissed at ¶162. Excluding all decisions in the same litigation would give none. |
| [2024] UKSC 43 | open / open | yes | [Hirachand ¶14](https://supremecourt.uk/uploads/uksc_2022_0015_judgment_c4635a07b1.pdf#page=5) leaves the two cases unnamed. [Cohen J ¶¶51–55](https://caselaw.nationalarchives.gov.uk/ewhc/fam/2020/1134) identifies Bullock v Denton as allowing a contribution, incompatible with [the prohibition at ¶85](https://supremecourt.uk/uploads/uksc_2022_0015_judgment_c4635a07b1.pdf#page=22). Open on the Supreme Court text alone. |
| [2025] UKSC 11 | open / open | open | [Spitalfields ¶84](https://supremecourt.uk/uploads/uksc_2023_0121_judgment_1ce2c22ed8.pdf#page=24) declines to endorse a dictum. [Hartlands ¶123](https://www.judiciaryni.uk/files/judiciaryni/decisions/Hartlands%20%28NI%29%20Limited%27s%20Application.pdf#page=39) reserved other circumstances. The absolute vote denied at ¶86 was counsel’s argument. |
| [2025] UKSC 15 | open / open | none | [Abbasi ¶157](https://supremecourt.uk/uploads/uksc_2023_0052_0053_judgment_updated_May_20f91d06e1.pdf#page=51) disavows tolerating infringements. I read [Ward ¶¶179–181](https://caselaw.nationalarchives.gov.uk/ewhc/fam/2010/16) as describing experience on general evidence. An implied judgment on the weight of abuse remains arguable. |
| [2025] UKSC 30 | open / open | open | [Shvidler ¶153](https://supremecourt.uk/uploads/uksc_2024_0045_0055_judgment_b490db4480.pdf#page=44) questions the procedural label in [In re B ¶¶87–88](https://supremecourt.uk/uploads/uksc_2013_0022_judgment_298efa52dc.pdf#page=34). Both envisage remaking after material error if the case is not remitted. |
| [2025] UKSC 33 | yes / yes | yes | [Hopcraft ¶199](https://supremecourt.uk/uploads/uksc_2024_0157_0158_0159_judgment_updated_3rd_Sept_4a120f2cfa.pdf#page=65) requires fiduciary loyalty despite Wood. [Disclosure at ¶225](https://supremecourt.uk/uploads/uksc_2024_0157_0158_0159_judgment_updated_3rd_Sept_4a120f2cfa.pdf#page=73) rejects Hurstanger’s split standard even though the duty point sufficed. |
| [2025] UKSC 43 | none / yes | yes | [Mitchell ¶82](https://supremecourt.uk/uploads/uksc_2024_0075_0076_judgment_beb05d4339.pdf#page=26) rejects a narrow formulation in George Wimpey ¶35 about proof of joint intention. The result on construction stands. |
| [2025] UKSC 48 | yes / yes | yes | [Evans ¶102](https://supremecourt.uk/uploads/uksc_2023_0172_0177_judgment_f5229abd4f.pdf#page=31) rejects Le Patourel’s inference about weak claims. [Evidence at ¶152](https://supremecourt.uk/uploads/uksc_2023_0172_0177_judgment_f5229abd4f.pdf#page=46) applies the rule while endorsing the fairness reasoning in [Qualcomm ¶¶19–23](https://www.catribunal.org.uk/sites/cat/files/2023-02/2023.02.17_1382_Final%20Ruling%20%28Strike%20out%29%20%5B2023%5D%20CAT%209.pdf#page=8). |
| [2025] UKSC 49 | none / yes | yes | [Kolicaj ¶21](https://supremecourt.uk/uploads/uksc_2025_0043_judgment_9526f1bffd.pdf#page=10) identifies the temporal restriction in [Chimi ¶61](https://tribunalsdecisions.service.gov.uk/utiac/2023-ukut-00115). The tribunal assesses the decision as maintained after new evidence, ¶¶62–65. |
| [2026] UKSC 11 | yes / none | yes | [Kession ¶61](https://supremecourt.uk/uploads/uksc_2024_0114_judgment_b06648d630.pdf#page=18) rejects the exclusive purpose attributed to section 39(3) in [Ovcharenko ¶33](https://www.bailii.org/ew/cases/EWHC/QB/2017/2114.html). It preserves Anderson’s distinction at ¶76. |
| [2026] UKSC 14 | open / open | open | [Gatwick ¶61](https://supremecourt.uk/uploads/uksc_2025_0067_0068_judgment_e21e2e373c.pdf#page=19)(iii) disagrees conditionally. The JobKeeper ruling may turn on different wording or facts. LCA Marrickville is distinguished at ¶¶105–106. |

**Seven yes, four open, one none found.** Each judgment counts once. The two disjoint pairs concern different legal questions. A common classification can therefore conceal different reasons.

## Sources and replay

The register preserves each original record under `web` and `paper`. Top-level fields give my assessment. The Court’s HTML and one-based PDF viewer pages link to the editions in the six manifests. Printed pagination may differ. For Gatwick the link goes to ¶61(iii) on viewer page 19. The original PDF reading records the paragraph start on page 18.

I checked the 24 local files against their SHA-256 receipts before extracting text. I used Beautiful Soup for HTML and pypdf for PDF, read passages in context and checked 132 paragraph references across 92 PDF pages. The seven linked supplementary primary checks online are outside the sealed exercise. For Bullock the evidence is Cohen J’s account. I did not read the unreported decision itself.

Run from this directory with Python 3.

```sh
python3 -B verify.py
python3 -B -m unittest discover -s . -p 'test_verify.py'
python3 -B verify.py --court /tmp/lexfold-pubtools/court
```

The first two commands work offline from the checkout. The third also requires the private `observed/` and `editions/` folders. It checks both editions’ bytes and the presence of the linked paragraph numbers in HTML. The PDF page map was checked during reading. The verifier checks links against that map and the manifests. It cannot verify a legal interpretation or continued online availability.
