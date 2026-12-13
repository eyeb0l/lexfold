# Replay the research offline

Use **Python 3.11 or later** from a complete checkout. From the repository root, run the core checks with the standard library.

```sh
python3 -B -S tests/research.py
```

The launcher uses the current Python executable. It runs one command at a time in a fresh process, so studies can use the same module names. Allow several minutes and space for a temporary copy of the research, data, documentation, tools, tests and, for the static reading comparison, the built pages. It needs neither Git nor a server.

**Starting from the release archives?** Extract all three archives into one fresh directory. These are `research-materials.zip`, `official-captures.zip` and `companion-captures.zip`. The archives omit derived data and the built readings. With the [build dependencies](../requirements.txt) installed, run the following preparation once in that directory before the research command. These steps write the derived data and site.

```sh
python3 -B tools/corpus.py
python3 -B tools/diagnostics.py
python3 -B tools/corpus_sensitivity.py
python3 -B tools/definitions.py
python3 -B tools/passages.py
python3 -B tools/build.py
```

## Choose what to run

Paths are relative to `research/`. A directory includes its descendants. A leading `research/` is optional. Overlapping selections run each registered command once.

```sh
python3 -B -S tests/research.py --list
python3 -B -S tests/research.py annual/company/switch judgments/chronology
python3 -B -S tests/research.py research/authority/test_authority.py
python3 -B -S tests/research.py --json verification/repeated
```

`--list` checks the register and shows the command lines, disabled profiles and exclusions without starting a study. Its commands assume a disposable copy. In particular, running the empirical and territorial analysis scripts directly would replace files in the current tree.

For a **full replay of the registered commands**, supply the installed PDF and HTML readers and the real Lean executable. The launcher does not download or install anything.

```sh
python3 -B -S tests/research.py --pdf --css --lean /path/to/lean-4.36.0/bin/lean
```

Each option also works independently. Add `--extras-only` to omit the core commands on a second pass.

| Option | Additional checks | Local dependencies used for this edition |
| --- | --- | --- |
| `--pdf` | Re-extract text and compare print evidence from the archived files. Run the annual and immigration suites with their PDF cases enabled. | pypdf 6.16.1 and pypdfium2 5.7.1 |
| `--css` | Re-parse the archived HTML and check the [printed-number selectors](../research/annual/display/localise/README.md). | Beautiful Soup 4.14.3, lxml 6.1.0 and Soup Sieve 2.8.3 |
| `--lean FILE` | Invoke each study’s proof driver, including the checks and negative controls specified by that study. | Complete [Lean 4.36.0 toolchain](../research/formal/README.md), commit `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9` |

Use the interpreter in which the optional Python packages are installed. The launcher removes `-S` for PDF and CSS children only. The Lean path must point to the unpacked release beside `leanexport`. A version-manager proxy could try to fetch tools before a version check. The launcher checks the release and commit before starting proofs. Individual drivers enforce their own proof conditions. For example, the [annual certificate](../research/annual/certificate/README.md) checks generated source and runs kernel tests, while the [formal study](../research/formal/README.md) also uses six export checkers.

## Read the result

The exit status is **0** when all enabled commands and the inventory check succeed, **1** on a failed replay or inventory mismatch and **2** for invalid options, selections or register syntax. A successful listing covers the inventory only. Other registered commands continue after a failed study. An unavailable requested Lean toolchain fails the run and marks its dependent commands as skipped.

Command totals include scripts, proof replays and test suites. The separate `unittest` count covers the explicitly registered suites. Cases run inside another verifier, repeated by a PDF pre-check, arithmetic comparisons, examples and Lean declarations are excluded from this count. The core run shows the names of the two optional PDF cases skipped by their own decorators. An empty suite or an unexpected skip fails the command. The PDF pass runs both affected suites in full, so adding their second-pass counts to the core counts would double-count cases.

`--json` writes one object to standard output. Its `action` distinguishes listing from execution. `commands` gives each selected command’s argument vector, profile and status. An executed command includes timing and, when launched, a return code. Failures include diagnostics. `totals` counts commands by status. `tests_run` and `tests_skipped` are separate case counts. `errors` records inventory and prerequisite failures. `excluded` explains which scripts are outside the replay.

## Evidence and limits

The launcher copies the inputs into temporary storage, disables bytecode and clears Python path and optimisation overrides for child processes. It removes the temporary copy on exit. Before each analysis that writes by default, it removes the **temporary** output files and requires them to be regenerated byte for byte, then restores the original copies for subsequent checks. It also compares the FOI decomposition printed to standard output with the saved JSON. The printed-number recovery and static fidelity commands use `--check`. The fidelity report includes page hashes, so even navigation changes can require a separately reviewed report update.

The launcher uses an allow-list of reviewed commands. It does not enforce a network sandbox. It omits live requests, source acquisition, private originals, supplementary captures, fieldwork operations and browser automation. Some offline checks read prior observations or proof receipts. Those checks do not repeat a visit, extract text from an absent document, run a browser or prove the legal interpretation. The core pass does not execute Lean. The release audit, archive rebuild, publication-wide pinpoint checks and browser tests have separate entry points.

## Register another study

1. Read the new script and its instructions. Confirm the specific offline invocation, inputs, generated files and dependencies.
2. Add its path and any reviewed arguments to [tests/research.toml](../tests/research.toml). Use `checks` for plain commands, `unittest` for a single discoverable file and `direct` for a script running its own unittest CLI. Register extra invocations under `pdf`, `css` or `lean`. For applications of a proof already registered elsewhere, use `lean_examples`. Both kinds of Lean entry take just the script path. Only `lean` declares a new set of proofs for the reading edition. Classify exceptions under `acquisition`, `originals`, `private`, `planning` or `library` with no arguments.
3. If a command uses a new flag, writes by default or has a deliberate optional skip, review the corresponding rule in [the launcher](../tests/research.py). Preserve assertions and require independent output comparisons for writers.
4. Run `python3 -B -S tests/research.py --list`, then replay the affected directory and any relevant extras. Run `python3 -B -S tests/test_research_runner.py` for the launcher's synthetic controls.

The inventory scans every study even with a filter. It flags missing registered files, conventional test and verification names, Python main guards, common unittest entry points and Lean source directories without a proof driver. It never executes an unregistered file by discovery. Review new modes of an existing script separately.
