"""Measured stdlib coverage: which stdlib APIs the translator uses in programs whose outcome a gate checks.

Translates (without verifying) every regression test in tests/pass and tests/diff (run_tests.py checks that they
verify, or fail only where they must, and match Mojo), and every manual example `tests/qa/realworld_expect.json`
expects to match or be not comparable (realworld.py --check). The emitter reports each stdlib API it translates
and at which level (src/mojo2verus/apilog.py). The result, `docs/api_evidence.json`, maps each API to its best
level and the programs that use it; tools/stdlib_inventory.py builds docs/STDLIB-COVERAGE.md from it.

    python3 tools/api_evidence.py          # about a minute; no Mojo or Verus needed
"""
from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "third_party", "modular-stdlib", "Mojo", "docs", "site", "code")
OUT = os.path.join(ROOT, "docs", "api_evidence.json")
RANK = {"precise": 3, "run-only": 2, "opaque": 1}


def programs() -> list[tuple[str, bool]]:
    out = []
    for kind in ("pass", "diff"):
        for p in sorted(glob.glob(os.path.join(ROOT, "tests", kind, "*.mojo"))):
            flags = re.findall(r"^#\s*check-flags:\s*(.*)$", open(p).read(), re.M)
            out.append((p, any("--wrapping" in f for f in flags)))
    expect = json.load(open(os.path.join(ROOT, "tests", "qa", "realworld_expect.json")))
    for rel, want in sorted(expect.items()):
        if want in ("match", "not-comparable"):
            out.append((os.path.join(SRC, rel), True))
    return out


def run(item: tuple[str, bool], log: str) -> bool:
    path, wrapping = item
    env = dict(os.environ, M2V_API_LOG=log, PYTHONPATH=os.path.join(ROOT, "src"))
    cmd = [sys.executable, "-m", "mojo2verus", "translate", path] + (["--wrapping"] if wrapping else [])
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=ROOT)
    return r.returncode == 0


def main() -> None:
    items = programs()
    with tempfile.TemporaryDirectory() as d:
        logs = [os.path.join(d, f"{k}.jsonl") for k in range(len(items))]
        with ThreadPoolExecutor(max_workers=int(os.environ.get("JOBS", "4"))) as ex:
            ok = list(ex.map(lambda k: run(items[k], logs[k]), range(len(items))))
        evidence: dict[str, dict] = {}
        for lg in logs:
            if not os.path.exists(lg):
                continue
            for line in open(lg):
                h = json.loads(line)
                rel = os.path.relpath(h["file"], ROOT) if os.path.isabs(h["file"]) else h["file"]
                e = evidence.setdefault(h["api"], {"tier": h["tier"], "programs": []})
                if RANK[h["tier"]] > RANK[e["tier"]]:
                    e["tier"] = h["tier"]
                if rel not in e["programs"]:
                    e["programs"].append(rel)
    failed = [os.path.relpath(p, ROOT) for (p, _), good in zip(items, ok) if not good]
    for e in evidence.values():
        e["programs"].sort()
    json.dump({"programs": len(items), "not_translated": failed,
               "apis": dict(sorted(evidence.items()))}, open(OUT, "w"), indent=1)
    print(f"{len(items)} programs ({len(failed)} not translated: {failed[:5]}), {len(evidence)} APIs used")


if __name__ == "__main__":
    main()
