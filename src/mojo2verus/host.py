"""Compile-time queries of the host (`CompilationTarget.is_x86()`, `has_accelerator()`, ...).

Their values differ between machines and proofs can use them, so they are read from the Mojo compiler that builds
the program and never assumed."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from functools import lru_cache
from typing import Optional

# the no-argument Bool methods of `CompilationTarget`
TARGET_METHODS = (
    "has_sse4", "has_avx", "has_avx2", "has_avx512f", "has_intel_amx", "has_fma", "has_vnni", "has_neon",
    "has_neon_int8_dotprod", "has_neon_int8_matmul", "is_x86", "is_arm", "is_riscv", "is_rv32", "is_rv64",
    "is_apple_m1", "is_apple_m2", "is_apple_m3", "is_apple_m4", "is_apple_m5", "is_apple_silicon", "is_neoverse_n1",
    "is_linux", "is_macos")
HOST_QUERIES = TARGET_METHODS + ("has_accelerator",)


class HostUnknown(Exception):
    pass


def find_tool(name: str, env: str) -> Optional[str]:
    return shutil.which(os.environ.get(env) or name)


@lru_cache(maxsize=None)
def _probe(mojo: str) -> dict[str, bool]:
    """Every query's value, printed by a program built as `mojo2verus check` builds the user's."""
    calls = [f"CompilationTarget.{q}()" for q in TARGET_METHODS] + ["has_accelerator()"]
    src = ("from std.sys import has_accelerator\nfrom std.sys.info import CompilationTarget\n\n\ndef main():\n"
           + "".join(f'    print("{q}", {c})\n' for q, c in zip(HOST_QUERIES, calls)))
    with tempfile.TemporaryDirectory() as d:
        path, exe = os.path.join(d, "host.mojo"), os.path.join(d, "host")
        with open(path, "w") as f:
            f.write(src)
        p = subprocess.run([mojo, "build", path, "-o", exe], capture_output=True, text=True)
        if p.returncode == 0:
            p = subprocess.run([exe], capture_output=True, text=True)
    values = {q: v == "True" for q, _, v in (line.partition(" ") for line in p.stdout.splitlines())
              if v in ("True", "False")}
    if p.returncode != 0 or set(values) != set(HOST_QUERIES):
        raise HostUnknown(f"querying Mojo for the host failed: {(p.stdout + p.stderr).strip()}")
    return values


def host_query(name: str) -> bool:
    mojo = find_tool("mojo", "MOJO")
    if not mojo:
        raise HostUnknown("its value depends on the machine, and mojo was not found (set MOJO or put it on PATH)")
    return _probe(mojo)[name]
