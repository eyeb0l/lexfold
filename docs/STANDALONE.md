# Check a Lean reading copy

Save one `.lean` file from the proof catalogue and run Lean 4.36.0 on it.
This command checks the judgment dates from the directory containing
`Timeline.lean`.

```sh
/path/to/lean-4.36.0/bin/lean Timeline.lean
```

The file needs only Lean and its standard library. There is no Python step,
package installation or companion file. A successful check exits with code 0.
Most files are silent. The authority and annual certificate files also print
which axioms the named proofs use.

## What is in the files

Each of the 34 [registered Lean studies](../tests/research.toml) has one
reading copy. The catalogue lists the 374 results named by the studies’
independent statement checks. Each line number refers to the downloaded file,
starting at 1. Displayed theorem headers collapse whitespace. The full source
gives the surrounding namespace, variables and definitions.

The [adapter](../tools/standalone.py) copies the research sources in dependency
order. Between files it adds a newline and removes the next file’s local
import or repeated `import Init`. It preserves proofs, definitions and data.

| Download | Sources included in the copy |
| --- | --- |
| `Authority.lean` | Both `Savings` and `History`, including the dated entries |
| `Timeline.lean` | `Timeline`, the 92 pairs in `Decisions` and the proofs in `Observed` |
| `Certificate.lean` | The complete uncompressed [annual certificate](../research/annual/certificate/README.md), including the 19,542 link records and intermediate proofs |
| `Holdings.lean` | `Membership` followed by the [joint and multiple holdings study](../research/judgments/management/holdings/README.md) |
| `Capacity.lean` | The [shared and separate questions study](../research/judgments/management/capacity/README.md), including both tests for missing records |
| `Filing.lean` | `Timing` followed by `Filing` |
| `Inputs.lean` and `Carry.lean` | Each includes `Switch` before its own study |
| `Review.lean` | The formal study’s `Rules` followed by the validation study’s `Boundaries` |

The catalogue counts imported results under their originating study only.
For the annual certificate it lists the two structural theorems and the
annual totals. The intermediate proofs remain in the file. The separate
module downloads used for development can still require their local imports.

## Check all published copies offline

Use Python 3.11 or later from the repository root. The first command checks the
adapter with the standard library. The second compares every published file
with its sources byte for byte, then checks each copy in its own empty
directory, with Lean warnings treated as errors.

```sh
python3 -B -S tests/test_standalone.py
python3 -B -S tools/standalone.py --lean /path/to/lean-4.36.0/bin/lean
```

The default directory is `site/downloads`. Use `--downloads DIR` to check a
different set of copies. Supply the unpacked executable beside `leanexport`.
The launcher checks version 4.36.0 and commit
`611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9` before compiling. It does not
fetch a toolchain.

## What a successful check means

Lean checks that the proofs establish their statements under the definitions
and assumptions in the file. It cannot establish that the inputs were
transcribed correctly, that a model represents the law or that a proposed
rule would work in practice.

For the independent type checks, comparisons, deliberate changes and proof
exports, follow the [research replay instructions](REPLAY.md). The registered
drivers for the annual certificate, authority and territories use Lean
directly. The other 31 also run six checkers on exported proofs. The
standalone command does not repeat those study-specific tests.
