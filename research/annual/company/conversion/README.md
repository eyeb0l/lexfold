# Two applications and a six-month window

A producer who first makes a complete application on 30 April 2025 has a problem if an ordinary certificate is still effective. [The study](essay.md) explains why we put the last day for the exception at 29 April. [A second legal reading](referee/README.md) tests that conclusion against other routes and possible objections. [The protocol](protocol.md) separates that question of interpretation from an experiment with twelve possible checks.

## What the records show

* [documents.json](documents.json) follows section 15 of the Finance (No. 2) Act 2024 as enacted and on 19 and 20 March 2025, 29 April 2025 and 1 December 2026. Only subsection (8) changes between these readings. The date limbs in subsection (6) remain. The comparison includes the appointed day, the overlap bar, calendar months, evidence of application and the separate rules for claiming. The [dated XML receipts](evidence/manifest.json) identify each response.
* [Five official prints](print/manifest.json) cover the Act, the appointment, the 2024 regulations with their explanatory memorandum and the 2006 regulations. The dated XML requests for the two sets of regulations returned 404. The made texts establish what was made. They cannot by themselves establish the state of every requirement on 29 April 2025.
* The manual and the GOV.UK content API yielded matching paragraphs. The extraction records the section identifier, wording, timestamps and digests. The text describes getting in touch with the BFI. We have no record of what the BFI did with an application on 30 April. The Treasury letter and the decision in *Pacitti Jones* are comparators. Neither decides the question about this film. A direct request for the Third Report of the Joint Committee on Statutory Instruments returned 403. The [article](essay.md#two-instruments-made-on-the-same-day) gives the reading links and page numbers for both committee reports. Those page readings are separate from the offline checks.
* [cases.json](cases.json) counts 182 days from 30 October through 29 April inclusive. The old provision was omitted for claims made from 20 March, twelve days before the first possible enhanced claim. It also contains seven different fact patterns, the answers of each check and the branches of the interview. Its first digest ties the exercise to the document record.

## Fixed and adaptive questions

The dated sweep tries 5,863 combinations. Several combinations produce the same answer under every proposed check. The [fixed-list proof](minimum/README.md) works with the order of the events and their position relative to the cut-offs. It proves the minimum for each of four assumptions about days shared by successive events. It takes the legal inputs as given.

With separate days the displayed files A to F have codes 1000, 0012, 0001, 0002, 0022 and 0122 respectively. The [question tree](cases.json) starts at the empty string in `adaptive.steps`. For each yes append Y, for each no append N. Our reading gives YNYY. The Python check follows all twelve paths and verifies the remaining candidates after every answer. Four binary questions can identify one of twelve consistent rules. Three have only eight possible endings. This adaptive result uses the tree and counting, outside the Lean proof. If consistency is itself in question, keep all six answers. Of 64 possible strings, 52 would rule out the whole set.

## Replay

From this directory, with Python 3.11 or later, the following commands need only the standard library and the published inputs. Reproduce the whole research tree together as the document check also reads the neighbouring Act and company studies.

```sh
python3 -BS documents.py
python3 -BS cases.py
python3 -BS -m unittest test_cases
python3 -BS minimum/verify.py
```

With the PDF dependencies installed, run `python3 -B documents.py --pdf` to extract the five prints again. For a separate replay using original external files, pass `--originals DIRECTORY`. The directory must contain `manual.html`, `manual.json`, `draft.html`, `minister.pdf`, `pacitti.pdf` and `observations.json`. Use the original bytes matching the recorded hashes. The observations file maps the five filenames to their corresponding `external.receipts` records and `jcsi.pdf` to `external.committee` in [documents.json](documents.json). A fresh copy of a changing manual may differ. Keep any new observations separately.

The [proof instructions](minimum/README.md#reproduce) cover compiling and checking the exported declarations. The website builder also recomputes the six answer rows, the twelve columns and the interview paths. [Publication tests](../../../../tests/test_filing.py) exercise damaged dates, answers and branches.
