#!/usr/bin/env python3
"""Mutation testing of verified programs: does a small bug in verified code make verification fail?

Mutants change executable code only (lines that spec erasure leaves untouched, so `@requires`/`@ensures`,
`prove(...)` and invariants stay as written). One change per mutant:
- comparison swaps (`<` <-> `<=`, `>` <-> `>=`, `==` <-> `!=`)
- arithmetic swaps (`+` <-> `-`, `*` -> `+`, `//` <-> `%`)
- integer literal +1 / -1
- `and` <-> `or`, dropping a `not`
- deleting one simple statement (an assignment, augmented assignment, `append`)

Lines of `main` are not mutated (it has no specification; changing its inputs shows nothing).

Per mutant: `check` (with `mojo build`; mutants Mojo rejects are discarded). Outcomes:
- killed: rejected by the translator or not verified
- survived: still verifies. For programs with `main`, the mutant's `mojo run` output is compared with the
  original's: `survived (same output)` may be an equivalent mutant; `survived (output differs)` means the
  specs do not pin that behavior. Survivors are listed for review: one whose output contradicts a proved
  property would be a soundness bug.

    python3 tests/qa/mutate.py [-j 4] [--max 20] [filter ...]

Results: out/qa/mutants.json and a summary.
"""

from __future__ import annotations

import concurrent.futures
import glob
import json
import os
import random
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from mojo2verus.cli import MOJO_LIB, check, find_tool  # noqa: E402
from mojo2verus.erase import erase_source  # noqa: E402

OUT = os.path.join(ROOT, "out", "qa", "mutants")
SWAPS = [(r"<=", "<"), (r"(?<![<>=!])<(?![<=])", "<="), (r">=", ">"), (r"(?<![<>=!-])>(?![>=])", ">="),
         (r"==", "!="), (r"!=", "=="), (r"(?<![+\-*/=<>!])\+(?![=])", "-"), (r"(?<![+\-*/=<>!e])-(?![=>\d])", "+"),
         (r"(?<![*])\*(?![*=])", "+"), (r"//(?!=)", "%"), (r"(?<![/%])%(?!=)", "//"),
         (r"\band\b", "or"), (r"\bor\b", "and"), (r"\bnot ", "")]
SIMPLE_STMT = re.compile(r"^\s+(\w[\w.\[\]]*\s*(=|\+=|-=|\*=)\s*[^=].*|\w+\.append\(.*\))\s*$")


def code_part(line: str) -> tuple[str, str]:
    """The line without a trailing comment, and the comment (mutations stay out of comments)."""
    if "#" in line and '"' not in line:
        i = line.index("#")
        return line[:i], line[i:]
    return line, ""


def mutants(src: str, path: str) -> list[tuple[str, str]]:
    """All single-change mutants of executable lines: (description, mutated source)."""
    erased = erase_source(src, path).split("\n")
    lines = src.split("\n")
    out = []
    fn = None
    for k, (ln, er) in enumerate(zip(lines, erased)):
        m = re.match(r"\s*(?:async )?def (\w+)", ln)
        if m:
            fn = m.group(1)
        if fn == "main":
            continue  # `main` has no specification: changing the inputs it passes shows nothing
        if ln != er or not ln.startswith("    ") or ln.strip().startswith(("#", "@", "def ", "struct ", "var ")
                                                                           ) and not ln.strip().startswith("var "):
            continue
        if '"' in ln or "'" in ln:
            continue  # leave lines with string literals alone
        code, comment = code_part(ln)
        for pat, rep in SWAPS:
            for m in re.finditer(pat, code):
                new = code[:m.start()] + rep + code[m.end():]
                out.append((f"line {k + 1}: `{m.group(0)}` -> `{rep or 'drop'}`", "\n".join(
                    lines[:k] + [new + comment] + lines[k + 1:])))
        for m in re.finditer(r"(?<![\w.])(\d+)(?![\w.])", code):
            v = int(m.group(1))
            for d in (1, -1):
                if v + d < 0:
                    continue
                new = code[:m.start()] + str(v + d) + code[m.end():]
                out.append((f"line {k + 1}: {v} -> {v + d}", "\n".join(lines[:k] + [new + comment] + lines[k + 1:])))
        if SIMPLE_STMT.match(code):
            indent = code[: len(code) - len(code.lstrip())]
            out.append((f"line {k + 1}: delete `{code.strip()}`",
                        "\n".join(lines[:k] + [indent + "pass" + comment] + lines[k + 1:])))
    return out


def mojo_output(path: str, d: str) -> tuple[str, int]:
    mojo = find_tool("mojo", "MOJO")
    erased = os.path.join(d, "erased_run.mojo")
    open(erased, "w").write(erase_source(open(path).read(), path))
    try:
        p = subprocess.run([mojo, "run", "-I", MOJO_LIB, erased], capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return "<timeout>", -1
    return p.stdout, p.returncode


def run_mutant(job: tuple[str, int, str, str, bool, tuple[str, int]]) -> dict:
    name, k, desc, src, has_main, orig_out = job
    d = os.path.join(OUT, name.replace("/", "__"), str(k))
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, os.path.basename(name) + ".mojo")
    open(path, "w").write(src)
    r = check(path, d, skip_mojo=False, verus_args=[])
    res = {"file": name, "mutant": k, "change": desc}
    if not r.ok and r.stage in ("mojo", "parse"):
        res["outcome"] = "invalid"
    elif not r.ok:
        res["outcome"] = "killed"
        res["by"] = r.stage
    elif not has_main:
        res["outcome"] = "survived"
    else:
        out = mojo_output(path, d)
        res["outcome"] = "survived (same output)" if out == orig_out else "survived (output differs)"
        if out != orig_out:
            res["output"] = out[0][-500:]
    return res


def main() -> int:
    args = sys.argv[1:]
    jobs, cap = 4, 20
    while args and args[0] in ("-j", "--max"):
        if args[0] == "-j":
            jobs = int(args[1])
        else:
            cap = int(args[1])
        args = args[2:]
    only = args
    files = sorted(glob.glob(os.path.join(ROOT, "tests", "pass", "*.mojo")) +
                   glob.glob(os.path.join(ROOT, "tests", "diff", "*.mojo")))
    files = [f for f in files if not only or any(o in f for o in only)]
    jobs_list = []
    for f in files:
        name = os.path.relpath(f, os.path.join(ROOT, "tests"))[:-5]
        src = open(f).read()
        if re.search(r"^#\s*check-flags:", src, re.M):
            continue
        ms = mutants(src, f)
        random.Random(name).shuffle(ms)
        has_main = bool(re.search(r"^def main\(", src, re.M))
        orig = ("", 0)
        if has_main:
            os.makedirs(os.path.join(OUT, name.replace("/", "__")), exist_ok=True)
            orig = mojo_output(f, os.path.join(OUT, name.replace("/", "__")))
        for k, (desc, msrc) in enumerate(ms[:cap]):
            jobs_list.append((name, k, desc, msrc, has_main, orig))
    print(f"{len(files)} files, {len(jobs_list)} mutants", flush=True)
    results = []
    with concurrent.futures.ThreadPoolExecutor(jobs) as ex:
        for r in ex.map(run_mutant, jobs_list):
            results.append(r)
            if r["outcome"].startswith("survived"):
                print(f"{r['outcome']:26} {r['file']} {r['change']}", flush=True)
    json.dump(results, open(os.path.join(ROOT, "out", "qa", "mutants.json"), "w"), indent=1)
    valid = [r for r in results if r["outcome"] != "invalid"]
    counts: dict[str, int] = {}
    for r in valid:
        counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    killed = counts.get("killed", 0)
    print(f"{len(valid)} valid mutants (of {len(results)}): {counts}; kill rate {killed / max(1, len(valid)):.0%}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
