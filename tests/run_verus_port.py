#!/usr/bin/env python3
"""Run the Mojo ports of Verus's own test suite and compare verdicts with the originals.

Each `tests/verus_port/<verus file>/<case>.mojo` is a hand port of one `#[test]` case from
`verus/source/rust_verify_test/tests/<verus file>.rs` (or of a file in `verus/examples/`). Its header says
which case it ports and what Verus expects:

    # verus-test: integers.rs::test1_fails
    # verus-expect: ok          -- Verus verifies the original
    # verus-expect: fail 1      -- Verus reports exactly 1 verification failure (`assert_one_fails`)
    # verus-expect: fail        -- at least one verification failure
    # verus-expect: reject      -- Verus rejects the original before verification (type/mode error);
                                   the port must be rejected too (by Mojo, the translator, or rustc)

Only the translated program is verified (`--verify-root`); the prelude is verified by tests/run_tests.py.

    python3 tests/run_verus_port.py [-j 4] [filter ...]
"""

from __future__ import annotations

import glob
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

from mojo2verus.cli import check  # noqa: E402

RESULTS = re.compile(r"verification results:: (\d+) verified, (\d+) errors")


def header(path: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in open(path):
        m = re.match(r"#\s*(verus-test|verus-expect|check-flags):\s*(.*)$", line.strip())
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def run_one(path: str) -> dict:
    h = header(path)
    expect = h.get("verus-expect", "")
    rel = os.path.relpath(path, os.path.join(HERE, "verus_port"))
    out = os.path.join(HERE, "..", "out", "verus_port", rel[:-5])
    t0 = time.time()
    r = check(os.path.relpath(path), out, skip_mojo=False, verus_args=["--verify-root"],
              wrapping="--wrapping" in h.get("check-flags", ""))
    m = RESULTS.search(r.message) if r.stage == "verus" else None
    errors = int(m.group(2)) if m else None
    if r.ok and "NOT VERIFIED:" in r.message:
        # generic code nothing instantiates is not checked: a verdict about it would be vacuous
        return {"file": rel, "verus_test": h.get("verus-test", ""), "expect": expect,
                "got": "ok, but generic code is unverified (never instantiated)", "ok": False,
                "seconds": round(time.time() - t0, 1), "message": r.message[-3000:]}
    if expect == "ok":
        ok = r.ok
        got = "ok" if r.ok else f"{r.stage} failure"
    elif expect.startswith("fail"):
        want = expect.split()[1:] if len(expect.split()) > 1 else None
        ok = not r.ok and r.stage == "verus" and errors is not None and errors >= 1 \
            and (want is None or errors == int(want[0]))
        got = "ok" if r.ok else (f"fail {errors}" if errors is not None else f"{r.stage} failure")
    elif expect == "reject":
        ok = not r.ok and (r.stage != "verus" or errors is None)
        got = "ok" if r.ok else (f"fail {errors}" if errors is not None else f"rejected at {r.stage}")
    else:
        ok, got = False, "missing `# verus-expect:` header"
    return {"file": rel, "verus_test": h.get("verus-test", ""), "expect": expect, "got": got, "ok": ok,
            "seconds": round(time.time() - t0, 1), "message": "" if ok else r.message[-3000:]}


def main() -> int:
    args = sys.argv[1:]
    report_only = "--report-only" in args
    if report_only:
        args.remove("--report-only")
    jobs = 4
    if args[:1] == ["-j"]:
        jobs, args = int(args[1]), args[2:]
    paths = sorted(glob.glob(os.path.join(HERE, "verus_port", "**", "*.mojo"), recursive=True))
    if args:
        paths = [p for p in paths if any(a in p for a in args)]
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        results = list(ex.map(run_one, paths))
    for res in results:
        print(f"{'ok  ' if res['ok'] else 'FAIL'} {res['file']}  [{res['verus_test']}] expect {res['expect']}, "
              f"got {res['got']} ({res['seconds']}s)")
        if not res["ok"]:
            print("     " + res["message"].strip().replace("\n", "\n     ")[:1500])
    passed = sum(r["ok"] for r in results)
    known = known_differences()
    for r in results:
        r["known"] = known.get(r["file"]) if not r["ok"] else None
    os.makedirs(os.path.join(HERE, "..", "out"), exist_ok=True)
    with open(os.path.join(HERE, "..", "out", "verus_port_results.json"), "w") as f:
        json.dump(results, f, indent=1)
    kd = [r for r in results if r["known"]]
    other = [r for r in results if not r["ok"] and not r["known"]]
    print(f"\n{passed}/{len(results)} verdicts match Verus")
    if kd:
        cats: dict[str, int] = {}
        for r in kd:
            cats[r["known"][0]] = cats.get(r["known"][0], 0) + 1
        print(f"{len(kd)} known differences (tests/verus_port/KNOWN_DIFFERENCES.md): " +
              ", ".join(f"{c} {n}" for c, n in sorted(cats.items())))
    print(f"{len(other)} other mismatches")
    if not results:
        return 1
    if report_only:
        return int(not passed or any(r["got"] == "ok" and not r["known"] for r in other))
    return int(bool(other))


def known_differences() -> dict[str, tuple[str, str]]:
    """`| port | category | reason |` rows of tests/verus_port/KNOWN_DIFFERENCES.md."""
    path = os.path.join(HERE, "verus_port", "KNOWN_DIFFERENCES.md")
    out: dict[str, tuple[str, str]] = {}
    if os.path.exists(path):
        for line in open(path):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 3 and cells[0].strip("`").endswith(".mojo"):
                out[cells[0].strip("`")] = (cells[1], cells[2])
    return out


if __name__ == "__main__":
    sys.exit(main())
