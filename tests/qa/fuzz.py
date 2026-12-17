#!/usr/bin/env python3
"""Differential fuzzing: generated programs (tests/qa/gen.py) through `mojo run` and the compiled translation.

Each program is translated with `--wrapping` and compiled WITHOUT verification (`verus --compile --no-verify`):
this tests what the translation means, independently of proofs. Per seed: translate, then one `mojo run` of the
erased source and one compile + run of the translation. Outcomes:
- match: identical stdout and exit code
- DIVERGE: different output or exit code (a translation bug, or a Mojo behavior not yet recorded)
- COMPILE: the translation does not compile (a translator bug for a program it accepted)
- CRASH: the translator raised an unexpected exception
- TIMEOUT: `mojo run`, the compile or the translated program did not finish
- rejected: the translator rejected the program cleanly (counted per message, for coverage)
- mojo: Mojo rejected the generated program (a generator bug)

    python3 tests/qa/fuzz.py [-j 4] [--resume] [--mojo-only] [--strict] [--features a,b] [--no a,b] [first [count]]

`--strict` translates without `--wrapping` (the default verification mode) from programs with mostly small
values; Rust's overflow checks stay on in the compiled translation. A run that stops at an overflow panic where
Mojo wrapped, with the same output up to there, is outcome `obligation`: the case verification rejects. Strict
results go to out/qa/fuzz_strict.jsonl (use seeds that differ from wrapping runs; the work directories are
shared).

`--mojo-only` only checks that Mojo accepts the generated programs (generator validation). Failing programs are
kept in out/qa/fuzz/<seed>/ (program, erased copy, crate, outputs). Results are appended to out/qa/fuzz.jsonl as
they finish (a seed run again is appended, and its last result counts; `--resume` skips seeds already there); the summary groups divergences by their first differing
output line and lists outcomes per feature.
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from gen import FEATURES, generate  # noqa: E402
from mojo2verus import prelude  # noqa: E402
from mojo2verus.build import Unsupported  # noqa: E402
from mojo2verus.cli import (MOJO_LIB, OPAQUE_EXIT, OPAQUE_MARK, comparable_output, erased_buildable, find_tool,  # noqa: E402
                            translate, write)
from mojo2verus.parse import MojoSyntaxError  # noqa: E402

OUT = os.path.join(ROOT, "out", "qa", "fuzz")
RESULTS = os.path.join(ROOT, "out", "qa", "fuzz.jsonl")
TIMEOUT = 300
# a Mojo compile error: a diagnostic at a position, or the driver's own failure (e.g. LLVM lowering)
MOJO_ERROR = re.compile(r"\.mojo:\d+:\d+: error:|mojo: error: failed to|LLVM ERROR|Please submit a bug report")
# Mojo compiler bugs the generator can still hit: reported as `mojo-bug`, not as generator errors
KNOWN_MOJO_BUGS = [
    ("a nested-awaited async function does not lower", re.compile(r"cannot guarantee tail call due to mismatched")),
]


def run(cmd: list[str]) -> tuple[str, str, int]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return "", "", -999
    return p.stdout, p.stderr, p.returncode


def first_difference(a: str, b: str) -> str:
    """The label (first word) of the first output line that differs: groups divergences by construct."""
    la, lb = a.split("\n"), b.split("\n")
    for x, y in zip(la, lb):
        if x != y:
            return (x or y).split(" ")[0][:40] or "<empty>"
    return "<length>" if len(la) != len(lb) else "<exit code>"


def run_seed(seed: int, features: dict, mojo_only: bool, strict: bool = False) -> dict:
    d = os.path.join(OUT, str(seed))
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(d)
    path = os.path.join(d, f"g{seed}.mojo")
    src = generate(seed, features, strict)
    open(path, "w").write(src)
    m = re.search(r"^# features: (.*)$", src, re.M)
    res = {"seed": seed, "features": m.group(1).split() if m else []}
    r = check_source(src, path, mojo_only, strict)
    if r["outcome"] in ("match", "rejected", "obligation"):
        shutil.rmtree(d)
    return {**res, **r}


def check_source(src: str, path: str, mojo_only: bool = False, strict: bool = False, aborts: bool = False) -> dict:
    """Run one program (already written at `path`) through Mojo and the translation; the outcome and details.
    Work files go next to `path`."""
    d = os.path.dirname(path)
    res: dict = {}
    mojo, verus = find_tool("mojo", "MOJO"), find_tool("verus", "VERUS")
    rel = os.path.relpath(path, ROOT)
    try:
        erased_path = os.path.join(d, "erased", os.path.basename(path))
        write(erased_path, erased_buildable(src, rel))
        rust = None
        if not mojo_only:
            try:
                rust = translate(src, rel, wrapping=not strict)
            except Unsupported as e:
                return {**res, "outcome": "rejected", "message": str(e).strip().splitlines()[-1]}
        mo, me, mc = run([mojo, "run", "-I", MOJO_LIB, erased_path])
        if mc == -999:
            return {**res, "outcome": "TIMEOUT", "message": "mojo run"}
        if mc != 0 and MOJO_ERROR.search(me):
            for bug, sig in KNOWN_MOJO_BUGS:
                if sig.search(me):
                    return {**res, "outcome": "mojo-bug", "message": bug}
            return {**res, "outcome": "mojo", "message": me[-1500:]}
        if mojo_only:
            return {**res, "outcome": "match"}
        crate = os.path.join(d, "crate")
        write(os.path.join(crate, "main.rs"), rust)
        write(os.path.join(crate, "mojo_prelude.rs"), prelude.generate())
        exe = os.path.join(d, "translated.bin")
        co, ce, cc = run([verus, os.path.join(crate, "main.rs"), "--compile", "--no-verify", "-o", exe])
        if cc == -999:
            return {**res, "outcome": "TIMEOUT", "message": "compile"}
        if cc != 0:
            return {**res, "outcome": "COMPILE", "message": (co + ce)[-3000:]}
        to, te, tc = run([exe])
        if tc == -999:
            return {**res, "outcome": "TIMEOUT", "message": "translated program"}
        if tc == OPAQUE_EXIT and OPAQUE_MARK in to:
            # an opaque stdlib function has no executable model: only the output before it is compared
            before = to[:to.index(OPAQUE_MARK)]
            if comparable_output(mo).startswith(comparable_output(before)):
                return {**res, "outcome": "not-comparable",
                        "message": to[to.index(OPAQUE_MARK):].strip().splitlines()[0]}
        if (comparable_output(mo), mc) == (comparable_output(to), tc):
            return {**res, "outcome": "match"}
        if strict and tc == 101 and "with overflow" in te and mo.startswith(to):
            # Rust's overflow check stopped the strict translation where Mojo wrapped silently: exactly the
            # case verification rejects (an overflow obligation), and the output agreed up to that point
            why = [ln for ln in te.splitlines() if "with overflow" in ln]
            return {**res, "outcome": "obligation", "message": (why or [te.strip()])[0][:200]}
        if aborts and mc != 0 and tc == 101 and comparable_output(mo).startswith(comparable_output(to)):
            # both stopped at a run-time error (an index out of bounds, `.value()` of an empty Optional): Mojo
            # with its message, the translation with a Rust panic, after the same output; the case verification
            # rules out (a precondition). Only for outside code (`aborts`): generated programs never stop this way
            return {**res, "outcome": "both-abort", "message": (te.strip().splitlines() or [""])[0][:200]}
        open(os.path.join(d, "mojo.out"), "w").write(f"{mo}\n[exit {mc}]\n")
        open(os.path.join(d, "translated.out"), "w").write(f"{to}\n[exit {tc}]\n")
        return {**res, "outcome": "DIVERGE", "label": first_difference(mo, to),
                "message": f"mojo (exit {mc}):\n{mo[-1200:]}\ntranslation (exit {tc}):\n{to[-1200:]}"}
    except MojoSyntaxError as e:
        return {**res, "outcome": "CRASH", "message": f"generated program does not parse: {e}"}
    except Exception:  # noqa: BLE001 - a translator crash is a finding
        return {**res, "outcome": "CRASH", "message": traceback.format_exc()[-3000:]}


def summary(results: list[dict]) -> None:
    counts: dict[str, int] = {}
    for r in results:
        counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    print(f"{len(results)} programs: {counts}")
    groups: dict[str, list[int]] = {}
    for r in results:
        if r["outcome"] == "DIVERGE":
            groups.setdefault(r.get("label", "?"), []).append(r["seed"])
        elif r["outcome"] in ("COMPILE", "CRASH", "TIMEOUT", "mojo", "mojo-bug"):
            msg = r.get("message", "").strip().splitlines()
            groups.setdefault(f"{r['outcome']}: {msg[-1][:100] if msg else ''}", []).append(r["seed"])
    for g, seeds in sorted(groups.items(), key=lambda x: -len(x[1])):
        print(f"  {len(seeds):4} x {g}  (seeds {', '.join(map(str, seeds[:8]))})")
    feats: dict[str, dict[str, int]] = {}
    for r in results:
        for f in r.get("features", []):
            c = feats.setdefault(f, {})
            c[r["outcome"]] = c.get(r["outcome"], 0) + 1
    if feats:
        print("per feature:")
        for f, c in sorted(feats.items()):
            print(f"  {f:12} {sum(c.values()):5}  " + "  ".join(f"{k} {v}" for k, v in sorted(c.items())))
    rej: dict[str, int] = {}
    for r in results:
        if r["outcome"] == "rejected":
            msg = re.sub(r"^\S+:\d+:\d+: ", "", r["message"])
            msg = re.sub(r"-?\d{6,}", "N", msg)
            rej[msg] = rej.get(msg, 0) + 1
    for msg, n in sorted(rej.items(), key=lambda x: -x[1])[:20]:
        print(f"  rejected x{n}: {msg[:150]}")


def main() -> int:
    args = sys.argv[1:]
    jobs, resume, mojo_only, strict = 4, False, False, False
    only: list[str] = []
    skip: list[str] = []
    rest = []
    while args:
        a = args.pop(0)
        if a == "-j":
            jobs = int(args.pop(0))
        elif a == "--resume":
            resume = True
        elif a == "--mojo-only":
            mojo_only = True
        elif a == "--strict":
            strict = True
        elif a == "--features":
            only = args.pop(0).split(",")
        elif a == "--no":
            skip = args.pop(0).split(",")
        else:
            rest.append(a)
    first = int(rest[0]) if rest else 0
    count = int(rest[1]) if len(rest) > 1 else 100
    for f in only + skip:
        if f not in FEATURES:
            sys.exit(f"unknown feature {f}; features: {', '.join(FEATURES)}")
    # `--features`: exactly these, always included; `--no`: the default mix without these
    features = {f: 1.0 for f in only} if only else {f: w for f, w in FEATURES.items() if f not in skip}
    global RESULTS
    if strict:
        RESULTS = RESULTS.replace("fuzz.jsonl", "fuzz_strict.jsonl")
    os.makedirs(OUT, exist_ok=True)
    done: dict[int, dict] = {}
    if resume and os.path.exists(RESULTS):
        for line in open(RESULTS):
            r = json.loads(line)
            done[r["seed"]] = r  # a seed that was run again: the last result counts
    seeds = [s for s in range(first, first + count) if s not in done]
    lock = threading.Lock()
    results = [r for s, r in done.items() if first <= s < first + count]
    with concurrent.futures.ThreadPoolExecutor(jobs) as ex:
        for r in ex.map(lambda s: run_seed(s, features, mojo_only, strict), seeds):
            results.append(r)
            with lock:
                if not mojo_only:
                    with open(RESULTS, "a") as f:
                        f.write(json.dumps(r) + "\n")
            if r["outcome"] not in ("match", "rejected", "obligation"):
                head = r.get("message", "").strip().splitlines()
                print(f"{r['outcome']:8} seed {r['seed']}: {r.get('label', '')} {head[-1] if head else ''}"[:220],
                      flush=True)
    summary(results)
    return int(any(r["outcome"] in {"DIVERGE", "COMPILE", "CRASH", "TIMEOUT"} for r in results))


if __name__ == "__main__":
    sys.exit(main())
