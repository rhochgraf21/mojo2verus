#!/usr/bin/env python3
"""Shrink a failing fuzz program (tests/qa/fuzz.py) while it keeps failing the same way.

    python3 tests/qa/reduce.py SEED            # out/qa/fuzz/SEED/gSEED.mojo
    python3 tests/qa/reduce.py path/to/prog.mojo

Delta debugging over lines: it repeatedly tries to delete a statement together with its indented block (a whole
function, loop, `if`, ...), then single lines, then to replace a block's body by `pass`. A deletion is kept when
the program still fails with the same outcome: DIVERGE (and the same first differing output label, when the
program still prints it), COMPILE with the same Rust error code, or CRASH. Programs that no longer build in Mojo
are rejected automatically, since they no longer fail the same way. The result is written next to the input as
`min.mojo`, ready to be turned into a `tests/diff` or `tests/fail` regression test.
"""

from __future__ import annotations

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

from fuzz import OUT, check_source  # noqa: E402


def signature(r: dict) -> tuple:
    o = r["outcome"]
    if o == "COMPILE":
        codes = re.findall(r"error\[(E\d+)\]", r.get("message", ""))
        return (o, codes[0] if codes else "")
    if o == "DIVERGE":
        return (o,)
    return (o,)


def block_end(lines: list[str], i: int) -> int:
    """The end of line i's block: the line and the lines indented under it."""
    ind = len(lines[i]) - len(lines[i].lstrip())
    j = i + 1
    while j < len(lines) and (not lines[j].strip() or len(lines[j]) - len(lines[j].lstrip()) > ind):
        j += 1
    return j


def main() -> int:
    arg = sys.argv[1]
    path = os.path.join(OUT, arg, f"g{arg}.mojo") if arg.isdigit() else arg
    work = os.path.join(os.path.dirname(path), "reduce")
    os.makedirs(work, exist_ok=True)
    trial = os.path.join(work, os.path.basename(path))
    lines = open(path).read().rstrip("\n").split("\n")

    def test(cand: list[str]) -> dict:
        src = "\n".join(cand) + "\n"
        open(trial, "w").write(src)
        return check_source(src, trial)

    first = test(lines)
    want = signature(first)
    label = first.get("label")
    if want[0] not in ("DIVERGE", "COMPILE", "CRASH", "TIMEOUT"):
        print(f"the program does not fail ({first['outcome']})")
        return 1
    print(f"reducing {path}: {want} {label or ''}, {len(lines)} lines", flush=True)

    def same(r: dict, cand: list[str]) -> bool:
        if signature(r) != want:
            return False
        # a divergence must stay at the same output label while the program still prints that label
        return want[0] != "DIVERGE" or label is None or r.get("label") == label or not any(
            ln.strip().startswith(f'print("{label}') for ln in cand)

    cur = lines
    tries = 0
    changed = True
    while changed:  # passes top to bottom: delete each block, else empty its body
        changed = False
        i = 0
        while i < len(cur):
            ln = cur[i]
            if not ln.strip() or ln.lstrip().startswith("#") or ln.strip() == "pass":
                i += 1
                continue
            b = block_end(cur, i)
            options = [cur[:i] + cur[b:]]
            if ln.rstrip().endswith(":") and b - i > 2:
                ind = len(cur[i + 1]) - len(cur[i + 1].lstrip())
                options.append(cur[:i + 1] + [" " * ind + "pass"] + cur[b:])
            for cand in options:
                tries += 1
                if same(test(cand), cand):
                    cur = cand
                    changed = True
                    print(f"  {len(cur)} lines (try {tries})", flush=True)
                    break
            else:
                i += 1
    out = os.path.join(os.path.dirname(path), "min.mojo")
    open(out, "w").write("\n".join(cur) + "\n")
    print(f"{len(lines)} -> {len(cur)} lines after {tries} tries: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
