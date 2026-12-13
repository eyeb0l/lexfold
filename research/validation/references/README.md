# Checking a title, a label and a position

Start with the [reading](essay.md) and the [scope set before the census](protocol.md). The Scottish example prompted the count. Its three readings are separate from the 61 instruments in that count.

## Reproduce the study offline

Use Python 3.10 or newer. The default commands use the standard library and leave the evidence and results untouched. Run them from the project root.

```sh
python3 -B -S research/validation/references/verify.py
python3 -B -S -m unittest discover -s research/validation/references -p 'test_*.py'
```

For the downloadable edition, extract `research-materials.zip` and `official-captures.zip` into the same directory. Place the separate `analysis.json` download in `data/` alongside `data/raw/`. Keep the research directories together. The checks also read the annual title registers, an enacted Scottish Act from the annual study and three statutory captures from the judgments study.

The first command recomputes [results.json](results.json) and checks the entire serialised record. It prints the main counts and the sensitivity check. The tests independently select the lists from the XML trees. They also change private copies of documents, receipts, references and labels to check which differences the replay detects. Leave the collection scripts and the result replacement option `--write` out of a replay.

The default run checks the archived 2013 Act PDF by digest. For text checks of PDF pages 160, 235 and 248, use the following additional command with `pypdf` installed. We used version 6.16.1. The comparison removes whitespace because the extractor sometimes splits a printed word.

```sh
python3 -B research/validation/references/verify.py --pdf
```

## Read the record

| Field | What to check |
|---|---|
| `bills` | Three Lords texts are available. A zero means the search ran. A null means no XML was available for comparison. One Commons request received HTTP 403 and two more were withheld. |
| `titles`, `reference` | The exact title search covers UK Public General Acts in 1995 and 2010 and Acts of the Scottish Parliament in 2010. Compare the two years in the amendment to clause 43, HL Bill 146 clause 47(2)(b), the enacted section 46(2)(b) and the dated Immigration Act. |
| `candidate.readings` | For each of three dates compare the item carrying the label with the item at position 28. The Scottish Act and the commencement order in `evidence/` let you check the insertion, the separate sentencing qualification and the order’s timing rule. |
| `enterprise` | Compare each date’s labels **and** text. In `differences`, `label` is the requested paragraph and `there` is what an ordinal lookup would reach. The [minister comparison](minister/minister.md) is an additional check outside the original result fields. |
| `lists`, `main`, `quotes` | Each list has its own index within its instrument. Only direct list items count towards its size. The 117 main lists contain 310 items, 242 with explicit labels. The 13 lists in block quotations or amendments are reported separately. |
| `controls`, `sensitivity` | Six affected lists were compared with separately captured provisions. Removing parentheses accounts for six labels. Four still contain letters outside the Roman sequence. The four recognised numerals leading elsewhere all belong to the same CMA list. |

## Limits of the evidence

The census selects lists explicitly marked `Type="roman"` in the body and schedules, including seven under tables. It counts unlabelled items when locating a position and makes no prediction about how they display. None of the 130 lists supplies a starting number. The procedure cannot measure how often readers count positions or infer legal consequences from those counts.

The replay checks the retained versions, including the dates on their identifiers. It does not repeat the Commons PDF searches, the review of Hansard or the search for later corrections. A match across sources can identify a plausible destination. It cannot change a printed year, establish the result in an individual case or replace consideration of commencement, savings and transitional provisions.

Contains Parliamentary information licensed under the [Open Parliament Licence v3.0](https://www.parliament.uk/site-information/copyright/open-parliament-licence/).
