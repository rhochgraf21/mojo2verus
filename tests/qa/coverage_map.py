#!/usr/bin/env python3
"""Summarize tests/qa/coverage.sh's reports per translator function: statement coverage by each corpus.

    python3 tests/qa/coverage_map.py out/qa/coverage

Writes out/qa/coverage/map.md: per file the totals, then every function with at least 5 statements, with its
coverage by the regression tests, the Verus ports, the fuzzer's programs and all three together. It lists the
functions no corpus reaches, and those only the hand-written tests reach (fuzzing does not check their
translation).
"""

from __future__ import annotations

import json
import os
import sys

GROUPS = ["tests", "ports", "fuzz", "all"]


def main() -> int:
    out = sys.argv[1]
    data = {g: json.load(open(os.path.join(out, f"{g}.json")))["files"] for g in GROUPS}
    lines = ["# Translator coverage", "",
             "Statement coverage of `src/mojo2verus` by corpus (translation only; tests/qa/coverage.sh).", "",
             "| File | statements | tests | ports | fuzz | all |", "|---|---|---|---|---|---|"]
    files = sorted(data["all"])
    for f in files:
        s = data["all"][f]["summary"]
        row = [f"`{os.path.basename(f)}`", str(s["num_statements"])]
        for g in GROUPS:
            gs = data[g].get(f, {}).get("summary")
            row.append(f"{gs['percent_covered']:.0f}%" if gs else "-")
        lines.append("| " + " | ".join(row) + " |")
    unreached, tests_only = [], []
    for f in files:
        if os.path.basename(f) in ("__init__.py", "__main__.py") or "_vendor" in f:
            continue
        lines += ["", f"## {os.path.basename(f)}", "", "| Function | statements | tests | ports | fuzz | all |",
                  "|---|---|---|---|---|---|"]
        funcs = data["all"][f].get("functions", {})
        for name, fd in sorted(funcs.items(), key=lambda x: x[1]["summary"]["percent_covered"]):
            n = fd["summary"]["num_statements"]
            if not name or n < 5:
                continue
            row = [f"`{name}`", str(n)]
            pct = {}
            for g in GROUPS:
                gf = data[g].get(f, {}).get("functions", {}).get(name)
                pct[g] = gf["summary"]["percent_covered"] if gf else 0.0
                row.append(f"{pct[g]:.0f}%")
            lines.append("| " + " | ".join(row) + " |")
            if pct["all"] == 0:
                unreached.append(f"{os.path.basename(f)}:{name}")
            elif pct["fuzz"] == 0 and pct["ports"] == 0:
                tests_only.append(f"{os.path.basename(f)}:{name}")
    lines += ["", "## Not reached by any corpus", ""] + [f"- `{u}`" for u in unreached]
    lines += ["", "## Reached only by the hand-written tests", ""] + [f"- `{u}`" for u in tests_only]
    open(os.path.join(out, "map.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:4 + 2 + len(files)]))
    print(f"\n{len(unreached)} functions (>= 5 statements) not reached; {len(tests_only)} reached only by tests")
    return 0


if __name__ == "__main__":
    sys.exit(main())
