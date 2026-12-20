# Right-to-manage membership counts

The [chapter](essay.md) separates a membership test on 21 January 2022 from an invitation issue decided in 2026. The [capture manifest](evidence/manifest.json) identifies the four versions of Part 2 Chapter 1 of the Commonhold and Leasehold Reform Act 2002. Read sections 72(1), 75, 78(1), 79(1)–(5), 81(2) and 112 with the assumptions in [the independent implementation](independent/README.md). The decisive paragraphs in *Avon* are 9, 15, 30–34 and 73–81. Compare *A1 Properties* at 67–69 and 91–92. Both judgments have separate paper and web readings in the [case register](../whole/results.json).

Run from the repository root with Python 3.11 or later.

```sh
python3 -BS tests/research.py judgments/management
python3 -BS tests/research.py judgments/management --lean /path/to/lean
```

The first command compares a grid of counts with the independent Python implementation and checks the recorded results. The second also builds the proof modules, compares each line with the Lean computation, rejects changes to the propositions and passes the exports to the six proof checkers. See [the replay guide](../../../docs/REPLAY.md) for tool versions.

A qualifying flat and a qualifying tenant are different units. The original model assumes a one-to-one correspondence. It omits joint leases, multiple holdings and all non-numerical tests. The arithmetic can show how far a paraphrase drifts under these assumptions. The court’s reading of the earlier decision and the facts supporting the inputs remain editorial judgements.

The [holdings extension](holdings/README.md) checks the choice of unit against English tribunal decisions, keeps admissions distinct from agreements and invitations, and compares two statutory periods. It adds a separate module and tests. The two commands above include both studies.
