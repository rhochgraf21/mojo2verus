"""Translator type model: Mojo types, their Rust/Verus exec spelling and their spec view."""

from __future__ import annotations

import re

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class IntInfo:
    rust: str
    bits: int
    signed: bool

    @property
    def min(self) -> int:
        return -(1 << (self.bits - 1)) if self.signed else 0

    @property
    def max(self) -> int:
        return (1 << (self.bits - 1)) - 1 if self.signed else (1 << self.bits) - 1


# Mojo 1.2 integer types (Int is Scalar[DType.int], 64-bit on the pinned target; see docs/semantics-facts.md).
INT_TYPES: dict[str, IntInfo] = {
    "Int": IntInfo("i64", 64, True),
    "UInt": IntInfo("u64", 64, False),
    "Int8": IntInfo("i8", 8, True),
    "Int16": IntInfo("i16", 16, True),
    "Int32": IntInfo("i32", 32, True),
    "Int64": IntInfo("i64", 64, True),
    "Int128": IntInfo("i128", 128, True),
    "UInt8": IntInfo("u8", 8, False),
    "Byte": IntInfo("u8", 8, False),
    "UInt16": IntInfo("u16", 16, False),
    "UInt32": IntInfo("u32", 32, False),
    "UInt64": IntInfo("u64", 64, False),
    "UInt128": IntInfo("u128", 128, False),
}

RUST_INTS = {info.rust: info for info in INT_TYPES.values()}


@dataclass(frozen=True)
class RType:
    """kind: int | bool | unit | struct | list | optional | specint | specnat | seq | error | tuple | array |
    dict | set | map | sset | variant (name = generated enum) | span (name = mut | imm)"""
    kind: str
    name: str = ""  # mojo name for int/struct
    args: tuple["RType", ...] = field(default_factory=tuple)

    # ---- classification
    @property
    def is_int(self) -> bool:
        return self.kind == "int"

    @property
    def is_spec_int(self) -> bool:
        return self.kind in ("specint", "specnat")

    @property
    def is_integral(self) -> bool:
        return self.is_int or self.is_spec_int

    @property
    def int_info(self) -> IntInfo:
        assert self.kind == "int"
        return INT_TYPES[self.name]

    @property
    def trivial(self) -> bool:
        """Passed by value in Rust (Copy) and implicitly copyable in Mojo."""
        if self.kind in ("int", "bool", "unit", "specint", "specnat"):
            return True
        if self.kind in ("tuple", "optional", "variant", "entry", "simd"):
            return all(a.trivial for a in self.args)
        if self.kind in ("ptr", "float", "codepoint", "pptr", "atomicid", "raw", "layout", "thinfn", "dtype"):
            return True
        return False

    # ---- spellings
    def rust(self) -> str:
        if self.kind == "int":
            return self.int_info.rust
        if self.kind == "bool":
            return "bool"
        if self.kind == "unit":
            return "()"
        if self.kind == "struct":
            return self.name
        if self.kind == "list":
            return f"Vec<{self.args[0].rust()}>"
        if self.kind == "optional":
            return f"Option<{self.args[0].rust()}>"
        if self.kind == "specint":
            return "int"
        if self.kind == "specnat":
            return "nat"
        if self.kind == "seq":
            return f"Seq<{self.args[0].rust()}>"
        if self.kind == "tuple":
            inner = ", ".join(a.rust() for a in self.args)
            return f"({inner},)" if len(self.args) == 1 else f"({inner})"
        if self.kind in ("array", "simd"):
            return f"[{self.args[0].rust()}; {self.name}]"
        if self.kind == "error":
            return "MojoError"
        if self.kind == "variant":
            return self.name
        if self.kind == "string":
            return "MString"
        if self.kind == "entry":
            return f"({self.args[0].rust()}, {self.args[1].rust()})"
        if self.kind in ("coro", "task", "taskgroup"):
            return "()"  # not materialized: the translator defers the call to the await/join
        if self.kind == "codepoint":
            return "u32"  # a Unicode scalar value
        if self.kind == "ptr":
            return "i64"  # an offset into its region (the region is tracked by the translator)
        if self.kind == "kdict":  # a Dict keyed by a struct (run-time model, emit.keyed_types)
            return "MKDict_" + re.sub(r"[^0-9A-Za-z]+", "_", self.args[0].rust() + "__" + self.args[1].rust()).strip("_")
        if self.kind == "kset":
            return "MKSet_" + re.sub(r"[^0-9A-Za-z]+", "_", self.args[0].rust()).strip("_")
        if self.kind == "thinfn":
            return f"M2vFn_{self.name}"  # a function value (one enum per function type; emit.thin_fns)
        if self.kind == "layout":
            return "i64"  # `Layout[T]`: the element count (args[0] is T)
        if self.kind == "dtype":
            return "u8"  # a DType value at run time: its code (Emitter.DTYPE_TABLE)
        if self.kind == "cells":
            return f"MRegion<{self.args[0].rust()}>"  # an owned `Allocation[T]` field (lifetimes.owned_allocations)
        if self.kind == "raw":
            return "MRaw"  # an untracked pointer (prelude `m2v_heap`); the element type is args[0]
        if self.kind == "float":
            return "f64" if self.name == "Float64" else "f32"
        if self.kind == "region":
            return f"MRegion<{self.args[0].rust()}>"
        if self.kind == "arc":
            return f"MArc<{self.args[0].rust()}>"
        if self.kind == "sstr":
            return "Seq<u8>"
        if self.kind == "dict":
            return f"MDict_{self.args[0].rust()}<{self.args[1].rust()}>"  # ordered model (collections_rs.py)
        if self.kind == "set":
            return f"MSet_{self.args[0].rust()}"
        if self.kind == "map":
            return f"Map<{self.args[0].rust()}, {self.args[1].rust()}>"
        if self.kind == "sset":
            return f"Set<{self.args[0].rust()}>"
        if self.kind == "span":
            return f"[{self.args[0].rust()}]"
        if self.kind == "token":
            if self.name == "PointsTo":
                return f"PointsTo<{self.args[0].rust()}>"
            if self.name == "PtrPointsTo":
                return f"simple_pptr::PointsTo<{self.args[0].rust()}>"
            if self.name.startswith("Permission"):
                return self.name  # vstd `atomic::PermissionU64` ...
            if self.name.startswith("AtomicInvariant:"):
                pred = self.name.split(":", 1)[1]
                return f"AtomicInvariant<{self.args[0].rust()}, {self.args[1].rust()}, M2vPred_{pred}>"
            return self.name  # a `tracked` value
        if self.kind == "pcell":
            return f"PCell<{self.args[0].rust()}>"
        if self.kind == "pptr":
            return f"PPtr<{self.args[0].rust()}>"
        if self.kind == "tmap":
            return f"Map<{self.args[0].rust()}, {self.args[1].rust()}>"  # a tracked map of tokens
        if self.kind == "patomic":
            return f"PAtomic{self.name}"
        if self.kind == "atomicid":
            return "AtomicCellId"
        if self.kind == "cellid":
            return "CellId"  # a parameter's base slice (`&[T]` / `&mut [T]`) plus offset/length
        raise ValueError(self)

    def __str__(self) -> str:
        if self.kind in ("int", "struct", "float"):
            return self.name
        if self.kind == "list":
            return f"List[{self.args[0]}]"
        if self.kind == "optional":
            return f"Optional[{self.args[0]}]"
        if self.kind == "seq":
            return f"Seq[{self.args[0]}]"
        if self.kind == "tuple":
            return f"Tuple[{', '.join(map(str, self.args))}]"
        if self.kind == "array":
            return f"Array[{self.args[0]}, {self.name}]"
        if self.kind == "simd":
            e = self.args[0]
            dt = "bool" if e.kind == "bool" else e.name.lower()
            return f"SIMD[DType.{dt}, {self.name}]"
        if self.kind == "error":
            return "Error"
        if self.kind == "variant":
            return f"Variant[{', '.join(map(str, self.args))}]"
        if self.kind in ("string", "sstr"):
            return "String"
        if self.kind == "coro":
            return f"Coroutine[{self.args[0]}]"
        if self.kind == "task":
            return f"Task[{self.args[0]}]"
        if self.kind == "taskgroup":
            return "TaskGroup"
        if self.kind == "ptr":
            return f"Pointer[mut={self.name.startswith('mut')}, {self.args[0]}]"
        if self.kind == "region":
            return f"Allocation[{self.args[0]}]"
        if self.kind == "arc":
            return f"ArcPointer[{self.args[0]}]"
        if self.kind in ("dict", "map"):
            return f"Dict[{self.args[0]}, {self.args[1]}]"
        if self.kind in ("set", "sset"):
            return f"Set[{self.args[0]}]"
        if self.kind == "span":
            return f"Span[mut={self.name == 'mut'}, {self.args[0]}]"
        if self.kind == "token":
            if self.name.startswith("AtomicInvariant:"):
                return f"AtomicInvariant[{self.args[0]}, {self.args[1]}, \"{self.name.split(':', 1)[1]}\"]"
            return f"{self.name}[{self.args[0]}]" if self.name in ("PointsTo", "PtrPointsTo") else self.name
        if self.kind == "pcell":
            return f"PCell[{self.args[0]}]"
        if self.kind == "pptr":
            return f"PPtr[{self.args[0]}]"
        if self.kind == "tmap":
            return f"TrackedMap[{self.args[0]}, {self.args[1]}]"
        if self.kind == "patomic":
            return f"PAtomic{self.name}"
        return {"bool": "Bool", "unit": "None", "specint": "int", "specnat": "nat"}.get(self.kind, self.kind)


BOOL = RType("bool")
UNIT = RType("unit")
INT = RType("int", "Int")
SPECINT = RType("specint")
CODEPOINT = RType("codepoint", "Codepoint")
SPECNAT = RType("specnat")


def int_type(name: str) -> RType:
    return RType("int", "UInt8" if name == "Byte" else name)  # `Byte` is an alias of UInt8


def list_of(t: RType) -> RType:
    return RType("list", "", (t,))


def optional_of(t: RType) -> RType:
    return RType("optional", "", (t,))


def seq_of(t: RType) -> RType:
    return RType("seq", "", (t,))


ERROR = RType("error")
STRING = RType("string")  # exec: prelude MString (UTF-8 bytes)
SSTR = RType("sstr")  # spec view of a String: Seq<u8>
WRITER = RType("string", "writer")  # the `Some[Writer]` argument of `write_to`: the String being written
BYTE = RType("int", "UInt8")


def tuple_of(ts: list[RType]) -> RType:
    return RType("tuple", "", tuple(ts))


def simd_of(t: RType, w: int) -> RType:
    return RType("simd", str(w), (t,))


def array_of(t: RType, n: int) -> RType:
    return RType("array", str(n), (t,))
