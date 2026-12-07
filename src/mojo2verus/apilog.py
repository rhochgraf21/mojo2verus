"""Measured stdlib coverage: which standard library APIs a translation actually used, and at which level.

Enabled by `M2V_API_LOG=<file>` (tools/api_evidence.py sets it). The emitter reports each stdlib API it translates
(a call, a type, a member, a trait bound); when the whole program translates, the hits are appended to the file
as JSON lines `{"file": ..., "api": "collections.list.List.append", "tier": "precise"}`. A translation that is
rejected records nothing, so every hit comes from a program the translator accepted; `tools/api_evidence.py`
keeps only programs whose tests pass.

Levels: "precise" (modeled with a specification), "run-only" (runs like Mojo; programs using it never verify),
"opaque" (proofs assume nothing about the result).
"""
from __future__ import annotations

import json
import os
import sys
from functools import lru_cache
from typing import Optional

LOG = os.environ.get("M2V_API_LOG")

RANK = {"precise": 3, "run-only": 2, "opaque": 1}

# the translator's type kinds -> the stdlib type they model
KIND_OWNER = {
    "list": "collections.list.List", "dict": "collections.dict.Dict", "set": "collections.set.Set",
    "optional": "collections.optional.Optional", "string": "collections.string.string.String",
    "span": "collections.span.Span", "array": "collections.array.Array",
    "simd": "simd.SIMD", "int": "simd.SIMD", "float": "simd.SIMD", "bool": "builtin.bool.Bool",
    "tuple": "builtin.tuple.Tuple", "codepoint": "collections.string.codepoint.Codepoint",
    "variant": "utils.variant.Variant", "error": "builtin.error.Error",
    "raw": "memory.pointer.Pointer", "ptr": "memory.pointer.Pointer", "region": "memory.alloc.Allocation",
    "arc": "memory.arc_pointer.ArcPointer", "kdict": "collections.dict.Dict", "kset": "collections.set.Set",
    "layout": "memory.alloc.Layout",
}
RUN_ONLY_KINDS = {"raw", "kdict", "kset", "thinfn"}
# names Mojo makes visible without an import (the prelude), by package
AUTO_PACKAGES = ("builtin", "collections", "simd", "io", "iter", "memory", "reflection", "traits", "math", "utils",
                 "sys")


@lru_cache(maxsize=1)
def _index() -> dict[str, list[tuple[str, str, str]]]:
    """name -> [(qualified name, owner, kind)] over the whole public stdlib API."""
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, "..", "..", "tools"))
    import stdlib_inventory as inv  # noqa: E402
    out: dict[str, list[tuple[str, str, str]]] = {}
    for mod, path in inv.modules():
        for kind, owner, name in inv.scan(path):
            qual = ".".join(x for x in (mod, owner, name) if x)
            if all(c[0] != qual for c in out.get(name, [])):
                out.setdefault(name, []).append((qual, owner, kind))
    return out


@lru_cache(maxsize=4096)
def resolve(name: str, module: Optional[str] = None, owner: str = "") -> Optional[str]:
    """The qualified name of a stdlib item `name` (a member of `owner` when given), imported from `module`
    (`std.memory`) or visible without an import; None when it is not unique."""
    cands = [(q, o, k) for q, o, k in _index().get(name, []) if (o == owner if owner else not o)]
    if owner:
        return cands[0][0] if len(cands) == 1 else None
    if module:
        m = module[4:] if module.startswith("std.") else module
        mine = [c for c in cands if c[0].startswith(m + ".") or c[0] == m]
        if len(mine) == 1:
            return mine[0][0]
    auto = [c for c in cands if c[0].split(".")[0] in AUTO_PACKAGES]
    if len(auto) == 1:
        return auto[0][0]
    if len(cands) == 1:
        return cands[0][0]
    return None


class Hits:
    def __init__(self) -> None:
        self.hits: dict[str, str] = {}

    def add(self, qual: Optional[str], tier: str) -> None:
        if not LOG or not qual:
            return
        if qual.startswith("std."):
            qual = qual[4:]
        old = self.hits.get(qual)
        if old is None or RANK[tier] > RANK[old]:
            self.hits[qual] = tier

    def method(self, owner_qual: Optional[str], name: str, tier: str) -> None:
        if not LOG or not owner_qual:
            return
        mod, _, owner = owner_qual.rpartition(".")
        q = f"{owner_qual}.{name}"
        if any(c[0] == q for c in _index().get(name, [])):
            self.add(q, tier)
            self.add(owner_qual, tier)

    def flush(self, file: str) -> None:
        if not LOG or not self.hits:
            return
        with open(LOG, "a", encoding="utf-8") as f:
            for q, t in sorted(self.hits.items()):
                f.write(json.dumps({"file": file, "api": q, "tier": t}) + "\n")
