#!/usr/bin/env python3
"""Soundness oracle: Verus must not prove a value the program does not compute.

    python3 tests/qa/prove_fuzz.py [-j 4] [--features a,b] [--sabotage] [first_seed] [count]

`--sabotage` is the oracle's self-test: it gives `mojo_wrapping_add_i64` a wrong postcondition (one too large) in
the crate's prelude copy (the prelude is not re-verified, `--verify-root`), so programs that add Ints must come out
`UNSOUND`.

For each generated program (tests/qa/gen.py, wrapping mode), every top-level `print("vN", vN)` of an integer
variable in `main` gets a unique label, and `mojo run` gives the value each one printed. Two probes go into the
translated `main` right after each such print:
- a WRONG claim, `m2v_probe(vN != <printed value>)`: Verus must report it. If it verifies, the translation's model
  of the program is wrong: outcome `UNSOUND`.
- the TRUE claim, `m2v_probe(vN == <printed value>)`: it should verify; when it does not, Verus could not compute
  the value (loops without invariants, calls without postconditions, bit-vector reasoning). This is incompleteness,
  not a bug, and is counted.
A probe is a call to `proof fn m2v_probe(b: bool) requires b`. A failed precondition is not assumed afterwards (a
failed `assert` would be), so each probe is an independent check. Verification errors elsewhere in the program
(obligations Verus cannot discharge) do not matter.

Outcomes per program: `ok` (every wrong claim refuted), `UNSOUND`, `skip` (no probes, rejected by the translator,
or Mojo failed), `ERROR` (Verus did not run to the end). Results: out/qa/prove.jsonl and a summary.
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from gen import FEATURES, INTS, generate  # noqa: E402
from mojo2verus import prelude  # noqa: E402
from mojo2verus.build import Unsupported  # noqa: E402
from mojo2verus.cli import MOJO_LIB, erased_buildable, find_tool, translate, write  # noqa: E402

OUT = os.path.join(ROOT, "out", "qa", "prove")
RESULTS = os.path.join(ROOT, "out", "qa", "prove.jsonl")
RUST = {"Int": "i64", "Int8": "i8", "Int16": "i16", "Int32": "i32", "Int64": "i64", "Int128": "i128",
        "UInt8": "u8", "UInt16": "u16", "UInt32": "u32", "UInt64": "u64", "UInt128": "u128"}
SABOTAGE = False
PROBE_FN = "pub proof fn m2v_probe(b: bool)\n    requires b,\n{\n}\n"
TOP_DECL = re.compile(r"^    var (\w+): (\w+) = ")
TOP_PRINT = re.compile(r'^    print\("(\w+)", (\w+)\)$')
MARK = re.compile(r"// @m \S+?:(\d+):\d+\s*$")


def label_prints(src: str) -> tuple[str, dict[str, tuple[str, str, int]]]:
    """Give each top-level print of a top-level integer variable a unique label: label -> (var, type, line)."""
    lines = src.split("\n")
    types: dict[str, str] = {}
    probes: dict[str, tuple[str, str, int]] = {}
    in_main = False
    for i, ln in enumerate(lines):
        if ln.startswith("def main("):
            in_main = True
            continue
        if not in_main:
            continue
        m = TOP_DECL.match(ln)
        if m and m.group(2) in INTS:
            types[m.group(1)] = m.group(2)
        m = TOP_PRINT.match(ln)
        if m and m.group(1) == m.group(2) and m.group(2) in types:
            lab = f"{m.group(2)}_at{i + 1}"
            lines[i] = f'    print("{lab}", {m.group(2)})'
            probes[lab] = (m.group(2), types[m.group(2)], i + 1)
    return "\n".join(lines), probes


def run(cmd: list[str], timeout: int = 600) -> tuple[str, int]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "<timeout>", -999
    return p.stdout + p.stderr, p.returncode


def check_seed(seed: int, features: dict) -> dict:
    d = os.path.join(OUT, str(seed))
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(d)
    src, probes = label_prints(generate(seed, features, arith=True))
    path = os.path.join(d, f"p{seed}.mojo")
    open(path, "w").write(src)
    res = {"seed": seed}
    if not probes:
        shutil.rmtree(d)
        return {**res, "outcome": "skip", "why": "no probes"}
    rel = os.path.relpath(path, ROOT)
    try:
        rust = translate(src, rel, wrapping=True)
    except Unsupported:
        shutil.rmtree(d)
        return {**res, "outcome": "skip", "why": "rejected"}
    erased = os.path.join(d, "erased", os.path.basename(path))
    write(erased, erased_buildable(src, rel))
    out, rc = run([find_tool("mojo", "MOJO"), "run", "-I", MOJO_LIB, erased], 300)
    if rc != 0:
        shutil.rmtree(d)
        return {**res, "outcome": "skip", "why": "mojo failed"}
    values = {}
    for ln in out.split("\n"):
        parts = ln.split(" ")
        if len(parts) == 2 and parts[0] in probes and re.fullmatch(r"-?\d+", parts[1]):
            values[parts[0]] = int(parts[1])
    # place the probes: after the last Rust line of each labeled print (main is straight-line at top level)
    rl = rust.split("\n")
    start = next((i for i, ln in enumerate(rl) if "pub fn main_impl" in ln), None)
    if start is None:
        return {**res, "outcome": "ERROR", "why": "no main_impl"}
    inserts: dict[int, list[tuple[str, str]]] = {}
    for lab, (var, t, line) in probes.items():
        if lab not in values:
            continue
        last = None
        for i in range(start, len(rl)):
            m = MARK.search(rl[i])
            if m and int(m.group(1)) == line:
                last = i
        if last is None:
            continue
        lit = f"{values[lab]}{RUST[t]}" if values[lab] >= 0 else f"({values[lab]}{RUST[t]})"
        ind = re.match(r"\s*", rl[last]).group(0)
        inserts.setdefault(last, []).append((f"{ind}proof {{ m2v_probe({var} != {lit}); }}  // m2v-wrong {lab}",
                                             f"{ind}proof {{ m2v_probe({var} == {lit}); }}  // m2v-true {lab}"))
    new: list[str] = []
    kinds: dict[int, tuple[str, str]] = {}
    for i, ln in enumerate(rl):
        if ln.strip() == "} // verus!":
            new.append(PROBE_FN)
        if re.match(r"pub fn ", ln):  # termination is not what this tests (generated loops have no decreases)
            new.append("#[verifier::exec_allows_no_decreases_clause]")
        new.append(ln)
        for wrong, true in inserts.get(i, []):
            for p in (wrong, true):
                new.append(p)
                kinds[len(new)] = ("wrong" if "m2v-wrong" in p else "true", p.rsplit(" ", 1)[-1])
    if not kinds:
        shutil.rmtree(d)
        return {**res, "outcome": "skip", "why": "no probes placed"}
    crate = os.path.join(d, "crate")
    write(os.path.join(crate, "main.rs"), "\n".join(new))
    pre = prelude.generate()
    if SABOTAGE:  # self-test: a wrong prelude postcondition must make the oracle report UNSOUND
        bad = "ensures r as int == wrap_i64(a as int + b as int),"
        assert bad in pre
        pre = pre.replace(bad, "ensures r as int == wrap_i64(a as int + b as int + 1),", 1)
    write(os.path.join(crate, "mojo_prelude.rs"), pre)
    text, rc = run([find_tool("verus", "VERUS"), os.path.join(crate, "main.rs"), "--crate-type=lib", "--verify-root",
                    "--multiple-errors", "1000"])
    # only a finished verification run says anything: an early error (a mode or termination check) verifies nothing
    if rc == -999 or "verification results::" not in text \
            or re.search(r"^error\[E\d+\]|^error: .*(Resource limit|rlimit|timed out)", text, re.M):
        return {**res, "outcome": "ERROR", "why": "verus did not finish", "message": text[-1500:]}
    failed = {int(m.group(1)) for m in re.finditer(
        r"error: precondition not satisfied\s*\n\s*--> [^\n]*main\.rs:(\d+):", text)}
    wrong_ok = [lab for ln, (k, lab) in kinds.items() if k == "wrong" and ln not in failed]
    true_fail = [lab for ln, (k, lab) in kinds.items() if k == "true" and ln in failed]
    n = sum(1 for k, _ in kinds.values() if k == "wrong")
    # an informative probe: Verus proved the true value, so refuting the wrong one actually tested the model
    informative = sum(1 for ln, (k, lab) in kinds.items() if k == "true" and ln not in failed)
    r = {**res, "probes": n, "incomplete": len(true_fail), "informative": informative}
    if wrong_ok:
        return {**r, "outcome": "UNSOUND", "labels": wrong_ok}
    shutil.rmtree(d)
    return {**r, "outcome": "ok"}


def main() -> int:
    args = sys.argv[1:]
    jobs, only = 4, []
    rest = []
    while args:
        a = args.pop(0)
        if a == "-j":
            jobs = int(args.pop(0))
        elif a == "--sabotage":
            global SABOTAGE
            SABOTAGE = True
        elif a == "--features":
            only = args.pop(0).split(",")
        else:
            rest.append(a)
    first = int(rest[0]) if rest else 0
    count = int(rest[1]) if len(rest) > 1 else 50
    features = {f: 1.0 for f in only} if only else dict(FEATURES)
    os.makedirs(OUT, exist_ok=True)
    results = []
    with concurrent.futures.ThreadPoolExecutor(jobs) as ex:
        for r in ex.map(lambda s: check_seed(s, features), range(first, first + count)):
            results.append(r)
            with open(RESULTS, "a") as f:
                f.write(json.dumps(r) + "\n")
            if r["outcome"] in ("UNSOUND", "ERROR"):
                print(f"{r['outcome']} seed {r['seed']}: {r.get('labels', r.get('why'))}", flush=True)
    counts: dict[str, int] = {}
    for r in results:
        counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    probes = sum(r.get("probes", 0) for r in results)
    inc = sum(r.get("incomplete", 0) for r in results)
    inf = sum(r.get("informative", 0) for r in results)
    print(f"{count} programs: {counts}; {probes} wrong claims checked (each must fail); {inf} informative "
          f"(the true value was proved); {inc} true claims not proved (incompleteness)")
    return int(not probes or any(r["outcome"] in {"ERROR", "UNSOUND"} for r in results))


if __name__ == "__main__":
    sys.exit(main())
