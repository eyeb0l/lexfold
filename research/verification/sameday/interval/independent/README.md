# Independent calendar check

Run from the repository root with Python 3.11 or later. The commands use only
the standard library and need no PDFs or network access.

```sh
cd research/verification/sameday/interval/independent
python3 -B -m unittest discover -v
python3 -B calendar_check.py
python3 -B - <<'PY'
from calendar_check import grid
from hashlib import sha256
for block in grid():
    print(block.count("\n"), sha256(block.encode("ascii")).hexdigest())
PY
```

`grid() -> tuple[str, str]` returns requests then answers in the order specified
in [the interchange](../interchange.md). Each contains 9,819 LF-terminated lines.
The two cut-off blocks contain 285 and 1,344 rows. Each of the three calendar
blocks contains 2,730 rows. `replay(requests: str) -> str` rejects malformed
batches with `ValueError`. This is a small offline check. Work grows with the
number of days in each interval. The check enumerates possible missing dates
even outside the grid, credits one return day per outstanding day and advances
each deferred endpoint one day per intervening day.

`check_examples() -> list[dict]` checks the numeric claims in
[examples.json](examples.json) and returns the calculations printed by the
second command. The eight hand transcriptions cover five illustrations repeated
in three editions and three examples in 2026. The file records PDF hashes and
physical pages for inspection. The commands do not authenticate the PDFs or
verify transcription. The earlier examples do not supply both removal dates.
The 467-day illustration lacks both original endpoints. Example 8 has a malformed
year, a separately dated CRD and a second gap applied to both initial endpoints.

The inputs for this implementation were [the protocol](../protocol.md), the
interchange and four guidance PDFs. No other computation was inspected. The
checks cover stipulated day counts only. They do not reconstruct original
sentence dates, select an applicable rule or establish individual outcomes.
