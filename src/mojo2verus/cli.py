"""mojo2verus command line: erase / translate / check / build."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, fields, is_dataclass
from typing import Optional

from . import ast as A, prelude
from .build import Unsupported, build_module
from .emit import emit_module
from .erase import erase_source
from .host import find_tool
from .parse import MojoSyntaxError, Span

MARKER = re.compile(r"// @m (\S+):(\d+):(\d+)\s*$")
RUST_LOC = re.compile(r"-->\s+(\S+?):(\d+):(\d+)")


@dataclass
class Result:
    ok: bool
    stage: str
    message: str


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def has_main(src: str) -> bool:
    return re.search(r"^def main\(", src, re.M) is not None


def erased_buildable(src: str, path: str) -> str:
    """Erased copy plus a dummy `main` for library files, appended after the last line (positions unchanged)."""
    erased = erase_source(src, path)
    if not has_main(erased):
        erased = erased.rstrip("\n") + "\n\n\ndef main():\n    pass\n"
    return erased


# the `m2v` Mojo package (PCell/PointsTo, mapped to vstd's cells)
MOJO_LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "mojo_lib")


def run_mojo(erased_path: str, out_dir: str) -> Result:
    mojo = find_tool("mojo", "MOJO")
    if not mojo:
        return Result(False, "mojo", "mojo not found (set MOJO or put it on PATH)")
    p = subprocess.run([mojo, "build", "-I", MOJO_LIB, erased_path, "-o", os.path.join(out_dir, "erased.bin")],
                       capture_output=True, text=True)
    if p.returncode != 0:
        return Result(False, "mojo", p.stdout + p.stderr)
    return Result(True, "mojo", "")


def translate(src: str, path: str, wrapping: bool = False) -> str:
    return emit_module(build_module(src, path), wrapping=wrapping)


def trusted_parts(src: str, path: str) -> list[str]:
    """What the file asks Verus to believe without proof: its `assume` statements and `@trusted` functions."""
    found = set()

    def walk(x) -> None:
        if isinstance(x, (list, tuple)):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            walk(list(x.values()))
        elif is_dataclass(x) and not isinstance(x, Span):
            if isinstance(x, A.SpecStmt) and x.kind == "assume":
                found.add((x.span.line, x.span.col, "assume", str(x.span)))
            if isinstance(x, A.FuncDef) and "trusted" in x.specs.flags:
                found.add((x.span.line, x.span.col, f"@trusted `{x.name}`", str(x.span)))
            for f in fields(x):
                walk(getattr(x, f.name))

    walk(build_module(src, path))
    return [f"TRUSTED (not proved): {what} at {at}" for _, _, what, at in sorted(found)]


def verdict(r: Result) -> str:
    """How to describe a file that passed `check`."""
    if "NOT VERIFIED:" in r.message:
        return "partially verified"
    return "verified except trusted parts" if "TRUSTED (not proved):" in r.message else "verified"


def source_map(rust: str) -> dict[int, str]:
    """Rust line (1-based) -> nearest Mojo location at or above it."""
    m: dict[int, str] = {}
    last = None
    for i, line in enumerate(rust.split("\n"), 1):
        mm = MARKER.search(line)
        if mm:
            last = f"{mm.group(1)}:{mm.group(2)}:{mm.group(3)}"
        elif line.strip() == "// @m generated":
            last = None  # translator-generated support code: no Mojo location
        if last:
            m[i] = last
    return m


def map_diagnostics(text: str, rust: str, rust_file: str) -> str:
    """Append the Mojo location to every `--> main.rs:L:C` line of Verus output."""
    smap = source_map(rust)
    lines = rust.split("\n")
    out = []
    for line in text.split("\n"):
        mm = RUST_LOC.search(line)
        if mm and os.path.basename(mm.group(1)) == os.path.basename(rust_file):
            ln = int(mm.group(2))
            exact = MARKER.search(lines[ln - 1]) if 0 < ln <= len(lines) else None
            loc = f"{exact.group(1)}:{exact.group(2)}:{exact.group(3)}" if exact else smap.get(ln)
            if loc:
                line = f"{line}    [mojo: {loc}]"
        out.append(line)
    return "\n".join(out)


def run_verus(crate_dir: str, rust: str, extra: list[str]) -> Result:
    verus = find_tool("verus", "VERUS")
    if not verus:
        return Result(False, "verus", "verus not found (set VERUS or put it on PATH)")
    main_rs = os.path.join(crate_dir, "main.rs")
    p = subprocess.run([verus, main_rs, "--crate-type=lib", *extra], capture_output=True, text=True)
    text = map_diagnostics(p.stdout + p.stderr, rust, main_rs)
    return Result(p.returncode == 0, "verus", text)


ABORT_LOCATION = re.compile(r"^ABORT: \S*:\d+:\d+: ", re.M)


OPAQUE_MARK = "M2V-OPAQUE-UNRUN: "  # printed by the prelude's `mojo_opaque_unrun`
OPAQUE_EXIT = 86


def comparable_output(out: str) -> str:
    """Program output as differential runs compare it: Mojo's `abort` message carries a source location
    (`ABORT: file:line:col: msg`) that the translation cannot reproduce, so the location is dropped."""
    return ABORT_LOCATION.sub("ABORT: ", out)


def differential(path: str, out_dir: str, verify: bool = True) -> Result:
    """Compile the verified translation and compare its output with `mojo run` on the erased source.

    With `verify=False` the translation is compiled without verifying it: this tests what the translation means
    for programs that have no proofs (generated programs, mutants). Operations that are proof obligations in
    verified code (overflow outside @wrapping, out-of-range indexes) are then unchecked."""
    mojo = find_tool("mojo", "MOJO")
    verus = find_tool("verus", "VERUS")
    if not mojo or not verus:
        return Result(False, "differential", "both mojo and verus are required for --diff")
    erased_path = os.path.join(out_dir, "erased", os.path.basename(path))
    main_rs = os.path.join(out_dir, "crate", "main.rs")
    exe = os.path.join(out_dir, "translated.bin")
    m = subprocess.run([mojo, "run", "-I", MOJO_LIB, erased_path], capture_output=True, text=True)
    c = subprocess.run([verus, main_rs, "--compile", "-o", exe] + ([] if verify else ["--no-verify"]),
                       capture_output=True, text=True)
    if c.returncode != 0:
        return Result(False, "differential", "compiling the translation failed:\n" + c.stdout + c.stderr)
    r = subprocess.run([exe], capture_output=True, text=True)
    if r.returncode == OPAQUE_EXIT and OPAQUE_MARK in r.stdout:
        # the translation reached an opaque stdlib function (no executable model): only the output before it
        # can be compared
        before = r.stdout[:r.stdout.index(OPAQUE_MARK)]
        if not comparable_output(m.stdout).startswith(comparable_output(before)):
            return Result(False, "differential", f"output before an opaque call differs:\nmojo:\n{m.stdout}\n"
                                                 f"translation:\n{r.stdout}")
        what = r.stdout[r.stdout.index(OPAQUE_MARK) + len(OPAQUE_MARK):].strip().splitlines()[0]
        return Result(True, "differential", f"not comparable after the opaque call `{what}` (output agrees before it)")
    if (comparable_output(m.stdout), m.returncode) != (comparable_output(r.stdout), r.returncode):
        return Result(False, "differential",
                      f"mojo (exit {m.returncode}):\n{m.stdout}\ntranslation (exit {r.returncode}):\n{r.stdout}")
    return Result(True, "differential", m.stdout)


def check(path: str, out_dir: str, skip_mojo: bool, verus_args: list[str], wrapping: bool = False) -> Result:
    src = open(path).read()
    rel = os.path.relpath(path)
    os.makedirs(out_dir, exist_ok=True)
    try:
        erased = erased_buildable(src, rel)
    except MojoSyntaxError as e:
        return Result(False, "parse", str(e))
    erased_path = os.path.join(out_dir, "erased", os.path.basename(path))
    write(erased_path, erased)
    if not skip_mojo:
        r = run_mojo(erased_path, out_dir)
        if not r.ok:
            return r
    try:
        rust = translate(src, rel, wrapping)
    except Unsupported as e:
        return Result(False, "translate", str(e))
    crate = os.path.join(out_dir, "crate")
    write(os.path.join(crate, "main.rs"), rust)
    write(os.path.join(crate, "mojo_prelude.rs"), prelude.generate())
    r = run_verus(crate, rust, verus_args)
    m = re.search(r"^// m2v-unverified: (.*)$", rust, re.M)
    if m:
        note = (f"NOT VERIFIED: generic code with no instantiation in this program: {m.group(1)} "
                "(mojo2verus verifies generic code per instantiation)")
        r = Result(r.ok, r.stage, f"{r.message.rstrip()}\n{note}\n")
    trusted = trusted_parts(src, rel)
    if r.ok and trusted:
        r = Result(r.ok, r.stage, "\n".join([r.message.rstrip(), *trusted]) + "\n")
    return r


def build(path: str, out_dir: str, exe: str, wrapping: bool = False) -> Result:
    """Check a program and, only if it verifies, write the executable `mojo build` made from its erased source."""
    if not has_main(open(path).read()):
        return Result(False, "build", "no `main` function to build (use `mojo2verus check` for a library file)")
    if os.path.isdir(exe) or (os.path.exists(exe) and os.path.samefile(exe, path)):
        return Result(False, "build", f"cannot write the program to {exe} (choose another path with -o)")
    r = check(path, out_dir, False, [], wrapping)
    if r.ok:
        try:
            shutil.copy2(os.path.join(out_dir, "erased.bin"), exe)
        except OSError as ex:
            return Result(False, "build", f"cannot write the program: {ex}")
    return r


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="mojo2verus")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="erase specs, mojo build, translate, run Verus")
    c.add_argument("file")
    c.add_argument("--out", default="out")
    c.add_argument("--skip-mojo", action="store_true")
    c.add_argument("--verus-arg", action="append", default=[])
    c.add_argument("--diff", action="store_true", help="also run the translation against `mojo run` (needs main)")
    c.add_argument("--wrapping", action="store_true",
                   help="Mojo's wrapping integer semantics in every function (as if each had @wrapping)")
    c.add_argument("--no-verify", action="store_true",
                   help="translate and (with --diff) run without verifying: tests the translation's meaning only")
    b = sub.add_parser("build", help="check a program and, if it verifies, write its executable")
    b.add_argument("file")
    b.add_argument("-o", dest="exe", help="path of the executable (default: the file's name without .mojo)")
    b.add_argument("--out", default="out")
    b.add_argument("--wrapping", action="store_true")
    t = sub.add_parser("translate", help="print the generated Verus crate root")
    t.add_argument("file")
    t.add_argument("--wrapping", action="store_true")
    e = sub.add_parser("erase", help="print the spec-erased Mojo source")
    e.add_argument("file")
    sub.add_parser("prelude", help="print the generated prelude")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        r = check(a.file, a.out, a.skip_mojo, a.verus_arg + (["--no-verify"] if a.no_verify else []), a.wrapping)
        if r.ok and a.diff:
            d = differential(a.file, a.out, verify=not a.no_verify)
            if not d.ok:
                print(f"FAILED at differential: {a.file}\n{d.message.strip()}")
                return 1
            print(f"differential: {d.message}" if d.message.startswith("not comparable") else
                  f"differential: output matches mojo run ({len(d.message.splitlines())} lines)")
        if r.ok and a.no_verify:
            print(f"translated (NOT verified): {a.file}")
            return 0
        if r.ok:
            if a.verus_arg or a.skip_mojo:
                print(f"custom check succeeded (verification scope may be limited): {a.file}")
            else:
                print(f"{verdict(r)}: {a.file}")
            if r.message.strip():
                print(r.message.strip())
            return 0
        print(f"FAILED at {r.stage}: {a.file}\n{r.message.strip()}")
        return 1
    if a.cmd == "build":
        exe = a.exe or os.path.splitext(os.path.basename(a.file))[0]
        r = build(a.file, a.out, exe, a.wrapping)
        if not r.ok:
            print(f"FAILED at {r.stage}: {a.file}\n{r.message.strip()}")
            return 1
        print(f"{verdict(r)}: {a.file}")
        if r.message.strip():
            print(r.message.strip())
        print(f"built: {exe}")
        return 0
    if a.cmd == "translate":
        try:
            print(translate(open(a.file).read(), os.path.relpath(a.file), a.wrapping), end="")
        except Unsupported as ex:
            print(f"error: {ex}", file=sys.stderr)
            return 1
        return 0
    if a.cmd == "erase":
        print(erase_source(open(a.file).read(), a.file), end="")
        return 0
    if a.cmd == "prelude":
        print(prelude.generate(), end="")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
