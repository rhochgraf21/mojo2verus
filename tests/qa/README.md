# QA tools

Four tools that test the translator itself rather than one program. Run them from the repository root after
`source env.sh`, with the project's Python (`.venv/bin/python`). Results go to `out/qa/`. `docs/VALIDATION.md`
records the latest results.

| Tool | Checks | Needs | Time (4 cores) |
|---|---|---|---|
| `vacuity.py` | no verified function or loop body is proved only because its context is contradictory | crates from a previous `tests/run_tests.py` (and, with `--ports`, `tests/run_verus_port.py`) run | ~25 min with `--ports` |
| `mutate.py` | a small bug in verified code makes verification fail | Mojo and Verus | ~1 h at `--max 8` |
| `fuzz.py` (with `gen.py`, `reduce.py`) | generated programs print the same through `mojo run` and through the compiled translation | Mojo and Verus | ~2 h for 3,000 seeds |

## vacuity.py

```
.venv/bin/python tests/qa/vacuity.py [-j 4] [--ports] [filter ...]
```
Inserts a probe (a call to a `requires false` proof function) at the entry of every executable and proof
function and at the start of every loop body of each generated crate, and re-runs Verus. Every probe must fail.
- `prelude self-check: ok (the probe fails)`: the prelude and its broadcast lemmas are not contradictory.
- `VACUOUS name: fn of f at file:line`: that location is reachable only from a contradictory context: an
  unsatisfiable `@requires` or invariant, a contradiction in the translation, or (for a loop body) a loop that
  provably never runs. A vacuous function in `tests/pass` or `tests/diff` is a bug to fix; in a port, compare with
  the original Verus test first.
- `UNKNOWN`: Verus did not finish checking (a compile error or a resource limit); the message is in
  `out/qa/vacuity.json`.

## mutate.py

```
.venv/bin/python tests/qa/mutate.py [-j 4] [--max 20] [filter ...]
```
Makes single-change mutants of the executable lines of `tests/pass` and `tests/diff` programs (comparisons,
arithmetic, boolean operators, integer literals ±1, deleted assignments) and checks each one. Mutants Mojo rejects
are `invalid` and not counted. Results:
- `killed`: rejected by the translator or Verus. This is the expected result.
- `survived (same output)`: still verifies, and prints the same: usually an equivalent mutant (`>` vs `>=` where
  the two cases agree).
- `survived (output differs)`: the specifications do not pin this behavior. That is a weak specification, not a
  soundness bug, unless the mutant's output contradicts a proved postcondition. Check each one.
- `survived`: a library file without `main` (no output to compare).

Files with `# check-flags:` are skipped. Mutants and their crates are kept in `out/qa/mutants/`.

## fuzz.py, gen.py and reduce.py

```
.venv/bin/python tests/qa/fuzz.py [-j 4] [--resume] [--mojo-only] [--features a,b] [--no a,b] [first_seed] [count]
.venv/bin/python tests/qa/gen.py SEED [feature,...]     # print one generated program
.venv/bin/python tests/qa/reduce.py SEED                # shrink a failing seed to out/qa/fuzz/SEED/min.mojo
```
`gen.py` writes a random, well-typed program for a seed from feature generators (`FEATURES` in `gen.py`):
- **scalar code:** `scalar`, `loops`, `bools`
- **functions:** `funcs`, `args`, `recursion`, `errors`
- **Optional and match:** `optional`, `match`, `variant`
- **compound values:** `tuples`, `array`, `structs`
- **generic code:** `generics`, `traits`, `closures`
- **collections:** `simd`, `lists`, `comprehension`, `sets`, `dicts`, `spans`
- **other:** `strings`, `iterators`
- **concurrency and memory:** `async_`, `tasks`, `pointers`

Each feature is included with its own probability. `--features` forces exactly those features on, and `--no` drops
some from the default mix. The program's `# features:` line records what it uses. Every intermediate value is
printed.

The programs avoid undefined or unmodeled behavior by construction:
- divisors are never 0 (or -1 for signed types)
- shifts are masked
- indices are reduced modulo the length
- `.value()` and `v[T]` are guarded
- byte slices use statically known ASCII bounds
- `for ... in range(...)` loops have no `else` (Mojo 1.2 miscompiles it; `docs/semantics-facts.md`)

`fuzz.py` translates each program with `--wrapping` and compiles it without verifying it. Per seed this takes
one `mojo run` and one `verus --compile --no-verify`, about 2.5 s on 4 cores. Results:
- `match`: same stdout and exit code
- `DIVERGE`: different output, a translator bug or an unrecorded Mojo behavior
- `COMPILE`: the translation does not compile
- `CRASH`: the translator raised an exception
- `TIMEOUT`: a step ran longer than 300 s
- `rejected`: a clean "unsupported" error, counted per message
- `mojo`: Mojo rejected the program, a generator bug (`--mojo-only` checks only this, quickly)
- `mojo-bug`: Mojo failed on a valid program in a known way (`KNOWN_MOJO_BUGS` in `fuzz.py`)
- `not-comparable`: the translation reached an opaque stdlib function (Phase C), which has no executable model. It
  printed `M2V-OPAQUE-UNRUN` and stopped, and its output up to that point matched Mojo's. Output that differs before
  the marker is still `DIVERGE`.

Results are appended to `out/qa/fuzz.jsonl` as they finish, so `--resume` continues an interrupted run. The summary
groups failures by their first differing output label or error, and counts outcomes per feature. Failing seeds
keep their files in `out/qa/fuzz/<seed>/` (program, erased copy, crate, both outputs).

`reduce.py` deletes blocks and lines (or empties a block's body) while the program keeps failing the same way, and
writes `min.mojo`. "The same way" means the same outcome, the same Rust error code, or a divergence at the same
output label. It takes a few minutes. Turn the result into a `tests/diff` or `tests/fail` test, then fix the
translator.

**Triage.** A failure is one of three things:
- **a translator bug:** a regression test in `tests/diff` or `tests/fail`, and a fix
- **a generator mistake:** fix `gen.py`
- **a Mojo bug** (wrong code, a compiler crash, or a valid program Mojo cannot build): a probe in
  `tests/facts/` that reproduces it, with its observed output in the header, and a row in `docs/semantics-facts.md`. A wrong-code
  bug means the translator must reject the construct, or make the case an obligation.

## prove_fuzz.py: the soundness oracle

```
.venv/bin/python tests/qa/prove_fuzz.py [-j 4] [--features a,b] [--sabotage] [first_seed] [count]
```
Generates arithmetic-only programs (no bitwise operators, literal divisors, so Verus can compute the values). For
each integer printed at the top level of `main`, it inserts two probes after the print:
- `m2v_probe(v != printed)` must fail; if it verifies, the outcome is `UNSOUND`
- `m2v_probe(v == printed)` should verify; if not, Verus could not compute the value (incompleteness)

A probe is informative when its true claim verified. `ERROR` means Verus did not finish (resource limit, or an
early error), and nothing is concluded. `--sabotage` plants a wrong prelude postcondition, and the oracle must
report UNSOUND. Results: out/qa/prove.jsonl.

## fuzz.py --strict

Translates without `--wrapping`, from programs with mostly small values. A run that stops at a Rust overflow
panic where Mojo wrapped, with the same output up to there, is `obligation`: the case verification rejects.
Results: out/qa/fuzz_strict.jsonl. Use seeds that differ from wrapping runs (the work directories are shared).

## spec_check.py: runtime spec checking

```
.venv/bin/python tests/qa/spec_check.py [-j 2] [--samples 30] [--resume] [filter ...]
```
For every verified function with `@ensures` (pass, diff and ok ports), two modes:
- **generated inputs:** values of every supported type are built through the program's own constructors.
  `@requires` and `@wf` must hold, and they are re-checked on the values Mojo actually built. A harness calls the
  function under `mojo run` and prints arguments and results.
- **in-situ:** the function itself is instrumented, and the program's own `main` runs. This reaches functions
  with ghost permissions, raw pointers and tokens.

`@ensures` is then evaluated exactly in Python. Results:
- `VIOLATION`: a clause is false on a concrete input, or verified code crashed. Resource exhaustion (memory,
  timeouts, recursion depth) does not count.
- `harness`: the generated program did not build. That is a checker problem.

The summary counts functions with at least one decided clause, lists functions that ran with every clause
unknown, and says why clauses were unknown. Harnesses get 3 GB of address space each; keep `-j` at 2 and do not
run other heavy jobs at the same time. Results: out/qa/spec_check.jsonl.

## realworld.py

`.venv/bin/python tests/qa/realworld.py [-j 3] [filter ...]` runs the example programs of the Mojo manual
(`third_party/modular/Mojo/docs/site/code`) through the same pipeline as `fuzz.py`. Programs `mojo run` rejects, or
whose output varies between runs, are `excluded`. `parse` means our front end cannot parse the file. Results:
out/qa/realworld.jsonl.

`--corpus stdlib-tests` runs the stdlib's own test suite (`third_party/modular-stdlib/Mojo/stdlib/test`) instead.
Results: out/qa/realworld_stdlib-tests.jsonl.

## conformance.py

`.venv/bin/python tests/qa/conformance.py [-n 20] [-j 4] [--seed 0] [family ...]` checks the precise stdlib models
(Phase D) against Mojo. Per API family it generates random-input programs that call the modeled APIs and print
every result. Inputs include the bounds of the integer types, short Lists and small strings. It runs them through
`fuzz.check_source`. Every outcome must be `match`, or `not-comparable` where an API's run stops at an unreproduced
message (a failing `std.testing` assertion's text). A `DIVERGE` is a model bug. The families are:
- `testing`: `assert_*`, `assert_raises`
- `any_all_swap`, `enumerate_zip`
- `strings`: `atol` on inputs near its edges, `removeprefix`/`removesuffix`, `*`, `ascii_ljust`/`rjust`/`center`,
  `is_ascii_digit`, ordering
- `bits`: `std.bit` on six integer types, from the bounds of each type; unsigned values above 2^(bits-1) are left
  out, since `next_power_of_two` shifts by the full width there and Mojo's result is unspecified

Results: out/qa/conformance.jsonl, with the
work files of failing programs in out/qa/conformance/.

## coverage.sh

`FUZZ_COUNT=500 tests/qa/coverage.sh` translates the regression tests, the ports and generated programs under
`coverage`, with translation only, in a few minutes. It writes `out/qa/coverage/{tests,ports,fuzz,all}.txt`
and `map.md`, which has per-function coverage and the functions no corpus, or only the hand-written tests, reach.

## Running one program without verification

```
.venv/bin/python -m mojo2verus.cli check --diff --no-verify [--wrapping] prog.mojo
```
This translates and compiles the program, runs it, and compares the output with `mojo run`, skipping
verification. Outside `@wrapping` an overflow or an out-of-range index is unchecked here: verification is what
rules them out.
