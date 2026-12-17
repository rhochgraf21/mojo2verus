#!/usr/bin/env python3
"""Vacuity checker: is any verified function or loop body proved only because its context is contradictory?

For each verified program it takes the generated crate (from a previous `tests/run_tests.py` or
`tests/run_verus_port.py` run), inserts a probe at the entry of every executable/proof function and at the start
of every loop body, and re-runs Verus. A probe is a call to `proof fn m2v_vacuity_probe() requires false`: Verus
must report its precondition as not satisfied at every reachable probe (a failed precondition is not assumed
afterwards, so each probe is an independent check). A probe that verifies sits in a context that implies
`false`: an unsatisfiable precondition or invariant, a contradiction in the prelude or translation, or (for loop
bodies of fixed-input programs) a loop that provably never iterates.

Also checks the prelude itself: a probe in an empty function must fail with every prelude item and broadcast
lemma in scope.

    python3 tests/qa/vacuity.py [-j 4] [--ports] [filter ...]

Results: out/qa/vacuity.json and a summary on stdout.
"""

from __future__ import annotations

import concurrent.futures
import glob
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "out", "qa", "vacuity")
VERUS = os.environ.get("VERUS", "verus")

PROBE_FN = "pub proof fn m2v_vacuity_probe()\n    requires false,\n{\n}\n"
MARK = re.compile(r"\s*// @m (\S+)\s*$")
FN_HEAD = re.compile(r"^(\s*)pub (proof )?fn (\w+)")
LOOP_HEAD = re.compile(r"^(\s*)'m2v_\w+: (while|loop)\b")


def strip_marker(line: str) -> str:
    return MARK.sub("", line).rstrip()


def instrument(src: str) -> tuple[str, list[dict]]:
    """Insert probes; returns the new source and one record per probe (its line and Mojo location)."""
    lines = src.split("\n")
    out: list[str] = []
    probes: list[dict] = []
    generated = False
    pending: dict | None = None  # a function/loop header waiting for its opening `{`
    cur_fn = None
    cur_proof = False
    trusted = False
    for ln in lines:
        if ln.startswith("// @m generated"):
            generated = True
        if ln.strip() == "} // verus!":
            out.append(PROBE_FN)
        out.append(ln)
        if generated:
            continue
        s = strip_marker(ln)
        if "#[verifier::external_body]" in s:
            trusted = True
            continue
        m = FN_HEAD.match(s)
        if m and " spec fn " not in s:
            cur_fn, cur_proof = m.group(3), bool(m.group(2))
            mk = MARK.search(ln)
            pending = {"kind": "fn", "fn": cur_fn, "indent": m.group(1), "where": mk.group(1) if mk else "?",
                       "skip": trusted}
            trusted = False
            continue
        if " spec fn " in s:
            trusted = False
        m = LOOP_HEAD.match(s)
        if m and cur_fn is not None:
            mk = MARK.search(ln)
            pending = {"kind": "loop", "fn": cur_fn, "indent": m.group(1), "where": mk.group(1) if mk else "?",
                       "skip": False}
            continue
        if pending is not None and s.strip() == "{" and s.startswith(pending["indent"]) \
                and len(s) - len(s.lstrip()) == len(pending["indent"]):
            if not pending["skip"]:
                call = "m2v_vacuity_probe();" if cur_proof else "proof { m2v_vacuity_probe(); }"
                out.append(pending["indent"] + "    " + call)
                probes.append({"kind": pending["kind"], "fn": pending["fn"], "where": pending["where"],
                               "line": len(out)})
            pending = None
    return "\n".join(out), probes


def failed_probe_lines(text: str) -> set[int]:
    got = set()
    for m in re.finditer(r"error: precondition not satisfied\s*\n\s*--> [^\n]*main\.rs:(\d+):", text):
        got.add(int(m.group(1)))
    return got


def check_crate(name: str, crate: str) -> dict:
    main_rs = os.path.join(crate, "main.rs")
    if not os.path.exists(main_rs):
        return {"name": name, "status": "missing"}
    src = open(main_rs).read()
    new, probes = instrument(src)
    work = os.path.join(OUT, name.replace("/", "__"))
    if os.path.exists(work):
        shutil.rmtree(work)
    os.makedirs(work)
    for f in os.listdir(crate):
        if f.endswith(".rs"):
            shutil.copy(os.path.join(crate, f), work)
    open(os.path.join(work, "main.rs"), "w").write(new)
    p = subprocess.run([VERUS, os.path.join(work, "main.rs"), "--crate-type=lib", "--verify-root",
                        "--multiple-errors", "1000"], capture_output=True, text=True)
    text = p.stdout + p.stderr
    # a compile error or a timeout means the probes were not checked (match diagnostics, not echoed source)
    if re.search(r"^error\[E\d+\]|^error: .*(Resource limit|rlimit|timed out)", text, re.M):
        return {"name": name, "status": "unknown", "probes": len(probes), "message": text[-2000:]}
    failed = failed_probe_lines(text)
    vacuous = [pr for pr in probes if pr["line"] not in failed]
    return {"name": name, "status": "vacuous" if vacuous else "ok", "probes": len(probes), "vacuous": vacuous}


def prelude_self_check() -> dict:
    """An empty function's probe must fail with the whole prelude and every broadcast lemma in scope."""
    sample = os.path.join(ROOT, "out", "qa", "prelude_check.mojo")
    os.makedirs(os.path.dirname(sample), exist_ok=True)
    open(sample, "w").write("def f():\n    pass\n")
    sys.path.insert(0, os.path.join(ROOT, "src"))
    from mojo2verus.cli import check  # noqa: E402
    out = os.path.join(ROOT, "out", "qa", "prelude_check")
    r = check(sample, out, skip_mojo=True, verus_args=[])
    if not r.ok:
        return {"name": "prelude", "status": "error", "message": r.message}
    return check_crate("prelude", os.path.join(out, "crate"))


def corpus(ports: bool, only: list[str]) -> list[tuple[str, str]]:
    items = []
    for kind in ("pass", "diff"):
        for path in sorted(glob.glob(os.path.join(ROOT, "tests", kind, "*.mojo"))):
            base = os.path.basename(path)[:-5]
            items.append((f"{kind}/{base}", os.path.join(ROOT, "out", "tests", kind, base, "crate")))
    if ports:
        res = os.path.join(ROOT, "out", "verus_port_results.json")
        for r in json.load(open(res)):
            if r["expect"] == "ok" and r["got"] == "ok" and r["ok"]:
                f = r["file"][:-5]
                items.append((f"port/{f}", os.path.join(ROOT, "out", "verus_port", f, "crate")))
    if only:
        items = [it for it in items if any(o in it[0] for o in only)]
    return items


def main() -> int:
    args = sys.argv[1:]
    jobs = 4
    if args[:1] == ["-j"]:
        jobs, args = int(args[1]), args[2:]
    ports = "--ports" in args
    only = [a for a in args if a != "--ports"]
    os.makedirs(OUT, exist_ok=True)
    results = [prelude_self_check()]
    pre = results[0]
    print(f"prelude self-check: {'ok (the probe fails)' if pre['status'] == 'ok' else pre['status']}")
    items = corpus(ports, only)
    with concurrent.futures.ThreadPoolExecutor(jobs) as ex:
        for r in ex.map(lambda it: check_crate(*it), items):
            results.append(r)
            if r["status"] == "vacuous":
                for v in r["vacuous"]:
                    print(f"VACUOUS {r['name']}: {v['kind']} of `{v['fn']}` at {v['where']}")
            elif r["status"] not in ("ok",):
                print(f"{r['status'].upper()} {r['name']}")
    json.dump(results, open(os.path.join(ROOT, "out", "qa", "vacuity.json"), "w"), indent=1)
    counts: dict[str, int] = {}
    for r in results[1:]:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    nprobes = sum(r.get("probes", 0) for r in results[1:])
    nvac = sum(len(r.get("vacuous", [])) for r in results[1:])
    print(f"{len(results) - 1} programs, {nprobes} probes, {nvac} vacuous: {counts}")
    return int(not nprobes or any(r["status"] != "ok" for r in results))


if __name__ == "__main__":
    sys.exit(main())
