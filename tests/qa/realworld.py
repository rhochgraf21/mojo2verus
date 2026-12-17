"""Run the translator on Mojo written by other people.

    .venv/bin/python tests/qa/realworld.py [-j 4] [--corpus manual|stdlib-tests] [--check] [--update-expect] [filter ...]

Corpora (Apache 2.0):
- `manual` (default): every program with a `main` under third_party/modular-stdlib/Mojo/docs/site/code, except the
  Python, C FFI, GPU and notebook sections. A program is in the corpus when `mojo run` accepts it and prints the
  same output twice (deterministic). The rest are listed as excluded, with the reason.
- `stdlib-tests`: the standard library's own tests (third_party/modular-stdlib/Mojo/stdlib/test, tag mojo/v1.2.0),
  except GPU and Python. A test is in the corpus when `mojo build` accepts it (with the test directory on the
  include path, for `test_utils`). Rejected tests are counted by reason. Tests that translate are then compared
  like manual programs. Results: out/qa/realworld_stdlib-tests.jsonl.

Each corpus program goes through fuzz.check_source: translate with --wrapping (no specifications, so nothing to
verify), compile, and compare the output with `mojo run`. Outcomes are fuzz.py's, plus `parse` (our front end
cannot parse the file). Results: out/qa/realworld.jsonl, work files in out/qa/realworld/. A run with a filter
updates only those files' entries.

The manual corpus is a regression gate: tests/qa/realworld_expect.json records each program's expected outcome.
`--check` fails (exit 1) when a program does worse than expected (match > not-comparable > rejected), or has an
outcome that is a finding (DIVERGE, COMPILE, CRASH, TIMEOUT). `--update-expect` records the outcomes of this run.
"""
import argparse
import json
import os
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuzz  # noqa: E402

ROOT = fuzz.ROOT
SRC = os.path.join(ROOT, "third_party", "modular-stdlib", "Mojo", "docs", "site", "code")
OUT = os.path.join(ROOT, "out", "qa", "realworld")
RESULTS = os.path.join(ROOT, "out", "qa", "realworld.jsonl")
SKIP = re.compile(r"python|c-ffi|gpu|notebook|interop|max", re.I)
TESTS = os.path.join(ROOT, "third_party", "modular-stdlib", "Mojo", "stdlib", "test")
EXPECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "realworld_expect.json")
FINDINGS = ("DIVERGE", "COMPILE", "CRASH", "TIMEOUT")
RANK = {"match": 3, "both-abort": 3, "not-comparable": 2, "rejected": 1, "parse": 1, "excluded": 0, "mojo-bug": 2}


def corpus(src: str = SRC, skip: re.Pattern = SKIP) -> list[str]:
    files = []
    for d, _, names in os.walk(src):
        for n in sorted(names):
            p = os.path.join(d, n)
            rel = os.path.relpath(p, src)
            if n.endswith(".mojo") and not skip.search(rel) \
                    and re.search(r"^(def|fn) main\(", open(p).read(), re.M):
                files.append(rel)
    return sorted(files)


def one(rel: str) -> dict:
    name = re.sub(r"[^A-Za-z0-9_]", "_", rel[:-5])
    d = os.path.join(OUT, name)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(d)
    src = open(os.path.join(SRC, rel)).read()
    path = os.path.join(d, os.path.basename(rel))
    open(path, "w").write(src)
    res = {"file": rel}
    mojo = fuzz.find_tool("mojo", "MOJO")
    o1, e1, c1 = fuzz.run([mojo, "run", path])
    if c1 == -999:
        return {**res, "outcome": "excluded", "message": "mojo run timed out"}
    if c1 != 0:
        lines = [ln for ln in e1.splitlines() if "error" in ln] or e1.strip().splitlines() or ["?"]
        return {**res, "outcome": "excluded", "message": f"mojo run fails (exit {c1}): {lines[0][-160:]}"}
    o2, _, c2 = fuzz.run([mojo, "run", path])
    if (o1, c1) != (o2, c2):
        return {**res, "outcome": "excluded", "message": "nondeterministic output"}
    r = fuzz.check_source(src, path, aborts=True)
    if r["outcome"] == "CRASH" and r.get("message", "").startswith("generated program does not parse"):
        r = {**r, "outcome": "parse", "message": r["message"].replace("generated program does not parse: ", "")}
    if r["outcome"] in ("match", "rejected", "parse", "both-abort"):
        shutil.rmtree(d)
    return {**res, "lines": len(src.splitlines()), "printed": bool(o1.strip()), **r}


def one_test(rel: str) -> dict:
    """A stdlib test: in the corpus when `mojo build` accepts it; then translated, and compared when it translates."""
    import tempfile
    res = {"file": rel}
    src = open(os.path.join(TESTS, rel)).read()
    mojo = fuzz.find_tool("mojo", "MOJO")
    with tempfile.TemporaryDirectory() as d:
        _, e, c = fuzz.run([mojo, "build", "-I", TESTS, os.path.join(TESTS, rel), "-o", os.path.join(d, "a.out")])
    if c != 0:
        lines = [ln for ln in e.splitlines() if "error" in ln] or ["?"]
        return {**res, "outcome": "excluded", "message": f"mojo build fails: {lines[0][-160:]}"}
    try:
        fuzz.translate(src, f"stdlib-test/{rel}", wrapping=True)
    except fuzz.Unsupported as ex:
        return {**res, "lines": len(src.splitlines()), "outcome": "rejected",
                "message": str(ex).strip().splitlines()[-1]}
    except fuzz.MojoSyntaxError as ex:
        return {**res, "lines": len(src.splitlines()), "outcome": "parse", "message": str(ex).strip().splitlines()[-1]}
    except Exception as ex:  # noqa: BLE001 - a translator crash is a finding
        return {**res, "outcome": "CRASH", "message": f"{type(ex).__name__}: {ex}"[:300]}
    name = re.sub(r"[^A-Za-z0-9_]", "_", rel[:-5])
    d = os.path.join(OUT, "stdlib-tests", name)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(d)
    path = os.path.join(d, os.path.basename(rel))
    open(path, "w").write(src)
    r = fuzz.check_source(src, path, aborts=True)
    if r["outcome"] in ("match", "both-abort"):
        shutil.rmtree(d)
    return {**res, "lines": len(src.splitlines()), **r}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-j", type=int, default=4)
    ap.add_argument("--corpus", choices=("manual", "stdlib-tests"), default="manual")
    ap.add_argument("filter", nargs="*")
    ap.add_argument("--check", action="store_true", help="compare with tests/qa/realworld_expect.json")
    ap.add_argument("--update-expect", action="store_true", help="record this run's outcomes as expected")
    a = ap.parse_args()
    tests = a.corpus == "stdlib-tests"
    src, skip = (TESTS, re.compile(r"python|gpu", re.I)) if tests else (SRC, SKIP)
    files = [f for f in corpus(src, skip) if not a.filter or any(x in f for x in a.filter)]
    os.makedirs(OUT, exist_ok=True)
    out_path = RESULTS.replace(".jsonl", "_stdlib-tests.jsonl") if tests else RESULTS
    old: dict[str, dict] = {}
    if a.filter and os.path.exists(out_path):
        old = {r["file"]: r for r in map(json.loads, open(out_path))}
    results = []
    with ThreadPoolExecutor(a.j) as ex:
        for r in ex.map(one_test if tests else one, files):
            results.append(r)
            if r["outcome"] in FINDINGS:
                print(f"{r['outcome']:8} {r['file']}", flush=True)
    merged = {**old, **{r["file"]: r for r in results}}
    with open(out_path, "w") as out:
        for f in sorted(merged):
            out.write(json.dumps(merged[f]) + "\n")
    counts: dict[str, int] = {}
    for r in results:
        counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    print(f"{len(results)} files: {counts}")
    if tests:
        return
    expect = json.load(open(EXPECT)) if os.path.exists(EXPECT) else {}
    if a.update_expect:
        expect.update({r["file"]: r["outcome"] for r in results})
        with open(EXPECT, "w") as f:
            json.dump(dict(sorted(expect.items())), f, indent=1)
            f.write("\n")
    if a.check:
        bad = []
        for r in results:
            want = expect.get(r["file"])
            if r["outcome"] in FINDINGS or (want is not None and RANK.get(r["outcome"], 0) < RANK.get(want, 0)):
                bad.append(f"{r['file']}: expected {want}, got {r['outcome']}: {(r.get('message') or '')[:200]}")
        better = [r["file"] for r in results if expect.get(r["file"]) and RANK.get(r["outcome"], 0) > RANK.get(expect[r["file"]], 0)]
        for b in bad:
            print("REGRESSION " + b)
        if better:
            print(f"{len(better)} improved (rerun with --update-expect): " + ", ".join(better))
        sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
