"""Run the should-pass / should-fail corpus, and test `mojo2verus build` and what it reports (`cli/build`).

pass/*.mojo must verify (and, if they have `main`, match `mojo run` output).
diff/*.mojo must verify and match `mojo run` output (with `# expect-unverified`, for run-time-only constructs
  such as untracked memory or function values with unprovable preconditions: verification must run and fail,
  and the unverified compiled translation must match).
fail/*.mojo must fail; header comments state how:
  # expect-error: <substring of the output>
  # expect-mojo: <line>        (a Verus diagnostic must map back to this Mojo line)
  # expect-stage: <parse|mojo|translate|verus>
"""

import glob
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from mojo2verus.cli import build, check, differential, verdict  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def expectations(path):
    exp = {}
    for line in open(path):
        m = re.match(r"#\s*expect-(error|mojo|stage):\s*(.*)$", line.strip())
        if m:
            exp.setdefault(m.group(1), []).append(m.group(2).strip())
    return exp


def verus_features(only):
    """Probes of the Verus features the emitter relies on (or deliberately avoids)."""
    import subprocess
    failures = total = 0
    for path in sorted(glob.glob(os.path.join(HERE, "verus_features", "*.rs"))):
        name = f"verus_features/{os.path.basename(path)}"
        if only and not any(o in name for o in only):
            continue
        total += 1
        expect_fail = open(path).readline().startswith("// expect-fail")
        p = subprocess.run([os.environ["VERUS"], path, "--crate-type=lib"], capture_output=True, text=True)
        ok = (p.returncode != 0) == expect_fail
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
        if not ok:
            print("     " + (p.stdout + p.stderr).replace("\n", "\n     "))
        failures += not ok
    return failures, total


def build_command(only):
    """`mojo2verus build` writes a program that runs, and writes nothing if the file fails to verify or has no main.
    What was trusted instead of proved is reported."""
    import subprocess
    # name -> (source, expected failing stage, or None if it must build, the lines that must be reported as trusted)
    cases = {
        "ok": ("@requires(n < 100)\n@ensures(result == n + 1)\ndef inc(n: Int) -> Int:\n    return n + 1\n\n\n"
               "def main():\n    print(inc(41))\n", None, []),
        "unverified": ("def inc(n: Int) -> Int:\n    return n + 1\n\n\ndef main():\n    print(inc(41))\n", "verus", []),
        "no_main": ("def same(n: Int) -> Int:\n    return n\n", "build", []),
        "trusted": ("def inc(n: Int) -> Int:\n    assume(n < 100)\n    return n + 1\n\n\n@trusted\n@ensures(result == 0)\n"
                    "def zero() -> Int:\n    return 1\n\n\ndef main():\n    print(inc(40) + zero())\n", None, [2, 8]),
    }
    failures = total = 0
    for case, (src, stage, trusted) in cases.items():
        name = f"cli/build_{case}"
        if only and not any(o in name for o in only):
            continue
        total += 1
        out = os.path.join(HERE, "..", "out", "tests", "cli", case)
        os.makedirs(out, exist_ok=True)
        path, exe = os.path.join(out, "prog.mojo"), os.path.join(out, "prog")
        with open(path, "w") as f:
            f.write(src)
        if os.path.exists(exe):
            os.remove(exe)
        r = build(os.path.relpath(path), out, exe)
        if stage is None:
            ok = r.ok and subprocess.run([exe], capture_output=True, text=True).stdout == "42\n"
        else:
            ok = not r.ok and r.stage == stage and not os.path.exists(exe)
        lines = [int(x) for x in re.findall(r"^TRUSTED .*:(\d+):\d+$", r.message, re.M)]
        ok = ok and lines == trusted and (not trusted or verdict(r) != "verified")
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
        if not ok:
            print(f"     stage {r.stage}: " + r.message.replace("\n", "\n     "))
        failures += not ok
    return failures, total


def main():
    only = sys.argv[1:]
    failures, total = verus_features(only)
    f, n = build_command(only)
    failures, total = failures + f, total + n
    compared = partial = 0
    for kind in ("pass", "diff", "fail"):
        for path in sorted(glob.glob(os.path.join(HERE, kind, "*.mojo"))):
            name = f"{kind}/{os.path.basename(path)}"
            if only and not any(o in name for o in only):
                continue
            total += 1
            out = os.path.join(HERE, "..", "out", "tests", kind, os.path.basename(path)[:-5])
            t0 = time.time()
            flags = re.findall(r"^#\s*check-flags:\s*(.*)$", open(path).read(), re.M)
            r = check(os.path.relpath(path), out, skip_mojo=False, verus_args=[],
                      wrapping=any("--wrapping" in f for f in flags))
            problems = []
            d = None
            unverified = kind == "diff" and re.search(r"^#\s*expect-unverified\b", open(path).read(), re.M)
            if unverified:
                # run-time-only constructs (untracked memory): verification must fail on their unprovable
                # preconditions, and the compiled translation must still match Mojo
                if r.ok or r.stage != "verus":
                    problems.append(f"expected to fail verification on untracked memory, got stage {r.stage}")
                else:
                    d = differential(os.path.relpath(path), out, verify=False)
                    if not d.ok:
                        problems.append(f"differential mismatch:\n{d.message}")
            elif kind in ("pass", "diff"):
                if not r.ok:
                    problems.append(f"expected to verify, failed at {r.stage}:\n{r.message}")
                elif kind == "diff" or re.search(r"^def main\(", open(path).read(), re.M):
                    d = differential(os.path.relpath(path), out)
                    if not d.ok:
                        problems.append(f"differential mismatch:\n{d.message}")
            else:
                exp = expectations(path)
                if r.ok:
                    problems.append("expected failure, but it verified")
                else:
                    for s in exp.get("stage", []):
                        if r.stage != s:
                            problems.append(f"expected stage {s}, got {r.stage}")
                    for e in exp.get("error", []):
                        if e not in r.message:
                            problems.append(f"missing expected error text {e!r}")
                    for ln in exp.get("mojo", []):
                        if not re.search(rf"\[mojo: [^\]]*{re.escape(os.path.basename(path))}:{ln}:\d+\]", r.message):
                            problems.append(f"no diagnostic mapped to Mojo line {ln}")
                    if problems:
                        problems.append(f"output (stage {r.stage}):\n{r.message}")
            if d and d.ok:
                if d.message.startswith("not comparable"):
                    partial += 1
                    print(f"{name}: {d.message}")
                else:
                    compared += 1
            dt = time.time() - t0
            status = "ok  " if not problems else "FAIL"
            print(f"{status} {name}  ({dt:.1f}s)")
            for p in problems:
                print("     " + p.replace("\n", "\n     "))
            failures += bool(problems)
    print(f"\n{total - failures}/{total} passed")
    print(f"Differential runs: {compared} complete matches, {partial} prefix comparisons")
    return int(bool(failures) or not total)


if __name__ == "__main__":
    sys.exit(main())
