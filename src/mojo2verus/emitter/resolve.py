"""Emitter mixin: Output helpers and type resolution."""

from __future__ import annotations

from dataclasses import replace
from typing import Callable, Optional

from .. import apilog, ast as A
from ..parse import Span
from ..types import (BOOL, CODEPOINT, ERROR, INT, INT_TYPES, SPECINT, SPECNAT, SSTR, STRING, UNIT, WRITER, RType,
                     array_of, int_type, list_of, optional_of, seq_of, simd_of, tuple_of)
from .. import simd_rs
from .common import (Ctx, StrConst, StructInfo, err, rname)


class ResolveMixin:
    # ------------------------------------------------------------- output helpers

    def line(self, text: str, span: Optional[Span] = None) -> None:
        if self.cur is not None and self.cur.pre:
            pending, self.cur.pre = self.cur.pre, []
            for t, sp in pending:
                self.line(t, sp)
        marker = f"  // @m {span}" if span else ""
        self.lines.append("    " * self.indent + text + marker)

    def capture(self, fn: Callable[[], None]) -> list[str]:
        """Run an emission and return its lines (relative indentation) instead of emitting them."""
        saved_lines, saved_indent = self.lines, self.indent
        saved_pre = None
        if self.cur is not None:
            saved_pre, self.cur.pre = self.cur.pre, []
        self.lines, self.indent = [], 0
        try:
            fn()
            return self.lines
        finally:
            self.lines, self.indent = saved_lines, saved_indent
            if self.cur is not None and saved_pre is not None:
                self.cur.pre = saved_pre

    def put_lines(self, lines: list[str]) -> None:
        for ln in lines:
            self.lines.append("    " * self.indent + ln)

    # ------------------------------------------------------------- type resolution

    def resolve_type(self, t: Optional[A.TypeRef], spec_fn: bool = False) -> RType:
        if t is None:
            return UNIT
        n = t.name
        if apilog.LOG and not self._peeking and n[:1].isupper() and n not in self.tenv:
            q = self.api_name(n, None)
            if q is not None:
                r_ = self._resolve_type(t, spec_fn)
                self.apihits.add(q, self.api_tier(r_))
                return r_
        return self._resolve_type(t, spec_fn)

    def _resolve_type(self, t: A.TypeRef, spec_fn: bool = False) -> RType:
        n = t.name
        if n.startswith("Self.") and n[5:] in self.tenv:
            n = n[5:]
        if self.uses_reflect and n.endswith(".T") and not t.args and self.cur is not None:
            rt = self.reflect_type(A.Attribute(t.span, A.Name(t.span, n[:-2]), "T"), self.cur)
            if rt is not None:
                return rt  # `h.T` of `comptime h = reflect[S].field["name"]`
        if n in self.tenv and not t.args:
            b = self.tenv[n]
            if isinstance(b, RType):
                return SPECINT if spec_fn and b == INT else b
            raise err(t.span, f"`{n}` is a compile-time value, not a type")
        if n == "Codepoint" and not t.args:
            return CODEPOINT
        if n == "m2v_Writer":
            return WRITER  # a `Some[Writer]` argument of `write_to`: the String being written
        if n == "VariadicList" and t.args and "VariadicList" not in self.structs:
            # the type `*values: T` has inside the function: a read-only list of the values
            return list_of(self.resolve_type(t.args[0], spec_fn))
        if n == "StringDict" and len(t.args) == 1 and "StringDict" not in self.structs and self.stringdict_imported:
            # the type of `**kwargs`: modeled as a Dict with String keys (insertion order, the same lookups)
            return RType("dict", "", (STRING, self.resolve_type(t.args[0], spec_fn)))
        if n == "ArcPointer" and len(t.args) == 1 and "ArcPointer" not in self.structs and self.arc_imported:
            # shared ownership: every copy refers to the same value, and a write through one is seen by all
            return RType("arc", "", (self.resolve_type(t.args[0], spec_fn),))
        if n == "OwnedPointer" and len(t.args) == 1 and "OwnedPointer" not in self.structs:
            # unique ownership, never copied or aliased (and never recursive): the value itself; `p[]` is p
            return self.resolve_type(t.args[0], spec_fn)
        if n in self.type_aliases and not t.args:
            return self.resolve_type(self.type_aliases[n], spec_fn)
        if n in self.type_aliases and t.args and any(a.name == "_" for a in self.type_aliases[n].args):
            # a partially bound alias (`comptime StringKeyDict = Dict[String, _]`): the `_`s take the arguments
            base = self.type_aliases[n]
            it = iter(t.args)
            try:
                filled = [next(it) if a.name == "_" else a for a in base.args]
            except StopIteration:
                raise err(t.span, f"`{n}` needs {sum(a.name == '_' for a in base.args)} parameters")
            if next(it, None) is not None:
                raise err(t.span, f"too many parameters for `{n}`")
            return self.resolve_type(replace(base, args=filled), spec_fn)
        if n in self.param_aliases:
            ex = self.expand_param_alias(n, [self.typeref_expr(a) for a in t.args], t.span)
            return self.resolve_type(self.type_from_expr(ex), spec_fn)
        if "." in n and not t.args:
            base, attr = n.split(".", 1)
            b = self.member_of(base, attr)
            if isinstance(b, RType):
                return SPECINT if spec_fn and b == INT else b
            if b is not None:
                raise err(t.span, f"`{n}` is a compile-time value, not a type")
        if "." in n and t.args and n.split(".", 1)[0] in self.generic_structs:
            # `CompTest[.int32].DefaultMatrixType`: a type member of an instantiated struct
            base, attr = n.split(".", 1)
            info = self.structs[self.instantiate_struct(base, t.args, t.span)]
            if attr in info.decl.param_comptimes:
                # `CompTest[.int32].SquareMatrixType[10]`: the member alias, expanded in the instance
                mps, value = info.decl.param_comptimes[attr]
                saved_pa = self.param_aliases.get(attr)
                saved = (self.tenv, self.cur_struct)
                self.param_aliases[attr] = (mps, value)
                self.tenv, self.cur_struct = {**self.tenv, **info.tenv}, info.name
                try:
                    ex = self.expand_param_alias(attr, [self.typeref_expr(a) for a in t.margs], t.span)
                    return self.resolve_type(self.type_from_expr(ex), spec_fn)
                finally:
                    self.tenv, self.cur_struct = saved
                    if saved_pa is None:
                        del self.param_aliases[attr]
                    else:
                        self.param_aliases[attr] = saved_pa
            b = info.comptimes.get(attr)
            if isinstance(b, RType) and not t.margs:
                return SPECINT if spec_fn and b == INT else b
            raise err(t.span, f"`{base}[...].{attr}` is not a type member")
        if n in self.generic_structs:
            return RType("struct", self.instantiate_struct(n, t.args, t.span))
        if n == "Variant":
            return self.variant_type([self.resolve_type(a) for a in t.args], t.span)
        if n in ("SIMD", "Scalar"):
            return self.simd_type(t, spec_fn)
        if n == "type_of" and t.expr is not None and self.cur is not None and not t.args:
            tt = self.peek_type(t.expr, self.cur)  # `var y: type_of(x) = ...`
            if tt is None:
                raise err(t.span, "type_of(...) of an expression whose type is not known here")
            return tt
        if n in ("Pointer", "UnsafePointer"):
            return self.pointer_type(t)
        if n == "def":
            return self.thin_type(t, spec_fn)
        if n == "DType" and not t.args and "DType" not in self.structs:
            return RType("dtype")  # a run-time DType value
        if n == "M2vCells" and len(t.args) == 1:
            et_ = self.resolve_type(t.args[0])
            if not et_.is_int:
                raise err(t.span, "an owned Allocation of non-integer elements")
            return RType("cells", "", (et_,))
        if n in ("ThinAllocation", "Allocation") and len(t.args) == 1 and self.memory_imported and n not in self.structs:
            if spec_fn:
                raise err(t.span, f"{n} in a specification (untracked memory)")
            # held in a struct field (or a parameter): untracked memory (locals from `alloc` stay regions)
            return self.raw_of(self.resolve_type(t.args[0]))
        if n in INT_TYPES:
            if t.args:
                raise err(t.span, f"`{n}` takes no parameters")
            return SPECINT if spec_fn and n == "Int" else int_type(n)
        if n == "int":
            return SPECINT
        if n == "nat":
            return SPECNAT
        if n == "Bool":
            return BOOL
        if n == "NoneType":
            return UNIT
        if n == "Error":
            return ERROR
        if n == "List":
            if len(t.args) != 1:
                raise err(t.span, "List needs one type argument")
            if spec_fn:
                # @spec/@proof functions see a List through its view (vstd `Seq`).
                return seq_of(self.resolve_type(t.args[0]))
            et = self.resolve_type(t.args[0])
            if et.kind == "span":
                raise err(t.span, "Spans stored in a List (a Span is only a local or an argument)")
            return list_of(et)
        if n == "Span":
            # `Span[T, _]` / `Span[mut=True, T, _]` / `Span[T, origin_of(v)]`: a window over a List or Array
            mut = False
            elems = []
            for a in t.args:
                if a.name.startswith("mut="):
                    mut = a.name[4:] == "True"
                elif a.name in ("_", "origin_of", "MutAnyOrigin", "ImmutAnyOrigin"):
                    mut = mut or a.name == "MutAnyOrigin"
                elif isinstance(self.tenv.get(a.name), StrConst) and self.tenv[a.name].value == "m2v_origin":
                    pass  # an origin parameter (`Span[Byte, origin]`)
                else:
                    elems.append(a)
            if len(elems) != 1:
                raise err(t.span, "Span types are `Span[T, _]` or `Span[mut=True, T, _]`")
            et = self.resolve_type(elems[0])
            if not (et.is_int or et == BOOL or et == STRING):
                raise err(t.span, f"Spans of {et} (integer, Bool and String elements are modeled)")
            return seq_of(et) if spec_fn else RType("span", "mut" if mut else "imm", (et,))
        if n in ("Array", "InlineArray"):
            if len(t.args) != 2:
                raise err(t.span, f"{n} needs an element type and a size")
            size = t.args[1].name
            if size == "<expr>":
                count = self.const_eval(t.args[1].expr)
            elif size in self.consts:
                count = self.consts[size][1]
            elif size.isdigit():
                count = int(size)
            elif size.isidentifier() and isinstance(self.tenv.get(size), int) and not isinstance(self.tenv.get(size), bool):
                count = self.tenv[size]  # a value parameter (`Array[Int, size]` in `def fixed[size: Int]`)
            else:
                raise err(t.span, f"{n} size must be a literal or a comptime constant")
            et = self.resolve_type(t.args[0])
            return seq_of(et) if spec_fn else array_of(et, count)
        if n in ("Dict", "Set"):
            want = 2 if n == "Dict" else 1
            if len(t.args) != want:
                raise err(t.span, f"{n} needs {want} type argument(s)")
            k = self.resolve_type(t.args[0], spec_fn)
            if spec_fn and k in (SPECINT, SPECNAT):  # `Set[nat]` / `Dict[int, V]` in specs: vstd Set / Map
                if n == "Dict":
                    return RType("map", "", (k, self.spec_type(self.resolve_type(t.args[1], spec_fn))))
                return RType("sset", "", (k,))
            if k.kind == "struct" and not spec_fn:
                # keyed by a struct: a run-time model (the key's own `==`, in insertion order) that never verifies
                kt = RType("kdict", "", (k, self.resolve_type(t.args[1]))) if n == "Dict" else RType("kset", "", (k,))
                self.keyed_types.setdefault(kt.rust(), kt)
                self.key_eq_fn(k, t.span)
                return kt
            if not (k.is_int or k == BOOL or k == STRING):
                raise err(t.span, f"{n} keys must be integers, Bool or String")
            keys = self.dict_keys if n == "Dict" else self.set_keys
            if k.rust() not in keys and k != STRING:  # String keys: the prelude's association lists
                keys.append(k.rust())
            if n == "Dict":
                v = self.resolve_type(t.args[1])
                return RType("map", "", (k, self.spec_type(v))) if spec_fn else RType("dict", "", (k, v))
            return RType("sset", "", (k,)) if spec_fn else RType("set", "", (k,))
        if n == "Optional":
            if len(t.args) != 1:
                raise err(t.span, "Optional needs one type argument")
            # Optionals keep their exec element type in specs too (as `spec_type` does): a spec function's
            # `Optional[Int]` is the `Option<i64>` its body (a field or element read) produces
            return optional_of(self.resolve_type(t.args[0], False))
        if n == "Tuple":
            if not t.args:
                raise err(t.span, "empty Tuple type")
            return tuple_of([self.resolve_type(a, spec_fn) for a in t.args])
        if n == "Self":
            if self.cur_struct is None:
                raise err(t.span, "`Self` outside a struct")
            return RType("struct", self.cur_struct)
        if n in self.tokens:
            return RType("token", n)
        if self.m2v_imported and (n.startswith("PAtomic") or n.startswith("Permission")) \
                and n.replace("PAtomic", "").replace("Permission", "") in self.ATOMIC_SUFFIXES and not t.args:
            suf = n.replace("PAtomic", "").replace("Permission", "")
            vt = BOOL if suf == "Bool" else int_type(self.ATOMIC_SUFFIXES[suf])
            return RType("token", n, (vt,)) if n.startswith("Permission") else RType("patomic", suf, (vt,))
        if n == "AtomicCellId" and self.m2v_imported and not t.args:
            return RType("atomicid")
        if n == "AtomicInvariant" and self.m2v_imported:
            if len(t.args) != 3 or not t.args[2].name.startswith('"'):
                raise err(t.span, 'AtomicInvariant[K, V, "predicate"] (the predicate is a @spec function name)')
            return self.inv_type(t.args[0], t.args[1], t.args[2].name.strip('"'), t.span)
        if n == "TrackedMap" and self.m2v_imported:
            if len(t.args) != 2:
                raise err(t.span, "TrackedMap[K, V] takes a key and a token type")
            kt, vt = self.resolve_type(t.args[0]), self.resolve_type(t.args[1])
            if not (kt.is_integral or kt == BOOL or kt.kind == "pptr"):
                raise err(t.span, f"TrackedMap keys are integers, Bool or PPtr, got {kt}")
            if vt.kind != "token":
                raise err(t.span, f"TrackedMap values are tokens (permissions), got {vt}")
            return RType("tmap", "", (SPECINT if kt.is_integral else kt, vt))
        if n in ("PPtr", "PtrPointsTo") and self.m2v_imported:
            if len(t.args) != 1:
                raise err(t.span, f"{n}[T] takes one element type")
            et = self.resolve_type(t.args[0])
            if not (et.is_int or et == BOOL or et.kind == "struct"):
                raise err(t.span, f"{n} of {et} (integers, Bool and implicitly copyable structs are modeled)")
            return RType("token", "PtrPointsTo", (et,)) if n == "PtrPointsTo" else RType("pptr", "", (et,))
        if n in ("PointsTo", "PCell") and self.m2v_imported:
            if len(t.args) != 1:
                raise err(t.span, f"{n}[T] takes one element type")
            et = self.resolve_type(t.args[0])
            if not (et.is_int or et == BOOL):
                raise err(t.span, f"{n} of {et} (integer and Bool contents are modeled)")
            return RType("token", "PointsTo", (et,)) if n == "PointsTo" else RType("pcell", "", (et,))
        if n in self.decl_only_structs:
            raise err(t.span, f"values of `{n}`: custom copy/move initializers are not supported (the synthesized "
                              "ones are)")
        if n in self.structs or any(isinstance(d, A.StructDef) and d.name == n for d in self.m.decls):
            return RType("struct", n)
        if n in ("Float32", "Float64"):
            if spec_fn:
                raise err(t.span, "floats in @spec/@proof functions (float values are opaque to proofs)")
            return RType("float", n)  # IEEE-754, as Rust's; opaque to Verus (Phase 4c)
        if n in ("Float16", "BFloat16"):
            raise err(t.span, f"`{n}` (Float32 and Float64 are modeled)")
        if n in ("String", "StringLiteral", "StringSlice", "StaticString"):
            # UTF-8 bytes (prelude MString); a StringSlice / StaticString is modeled by a copy of its bytes (P17)
            return SSTR if spec_fn else STRING
        raise err(t.span, f"unsupported type `{t}`")

    DTYPES = {"int": "Int", "uint": "UInt", "bool": "Bool", **{f"{p}{b}": f"{P}{b}" for p, P in (("int", "Int"), ("uint", "UInt"))
                                                                for b in (8, 16, 32, 64, 128)}}

    def dtype(self, t: A.TypeRef) -> RType:
        if t.name.startswith("Self.") and t.name[5:] in self.tenv:
            t = replace(t, name=t.name[5:])  # `Scalar[Self.dtype]` of a struct parameter
        if t.name in self.tenv and not t.args and isinstance(self.tenv[t.name], RType) \
                and (self.tenv[t.name].is_int or self.tenv[t.name] == BOOL  # type: ignore[union-attr]
                     or self.tenv[t.name].kind == "float"):  # type: ignore[union-attr]
            return self.tenv[t.name]  # type: ignore[return-value]  # a DType parameter
        if t.name in ("DType.float32", "DType.float64"):
            return RType("float", "Float32" if t.name.endswith("32") else "Float64")  # opaque IEEE values
        if not t.name.startswith("DType.") or t.name[6:] not in self.DTYPES:
            raise err(t.span, f"unsupported SIMD element type `{t.name}` (integers, Bool, float32 and float64)")
        n = self.DTYPES[t.name[6:]]
        return BOOL if n == "Bool" else int_type(n)

    def simd_type(self, t: A.TypeRef, spec_fn: bool = False) -> RType:
        """`SIMD[dt, w]` is `[T; w]` (Phase 4b); `Scalar[dt]` and width 1 are the scalar type itself."""
        if t.name == "Scalar":
            if len(t.args) != 1:
                raise err(t.span, "Scalar[dt] takes one DType")
            return self.dtype(t.args[0])
        if len(t.args) != 2:
            raise err(t.span, "SIMD[dt, width] takes a DType and a width")
        et = self.dtype(t.args[0])
        wn = t.args[1].name
        if wn == "<expr>":
            w = self.const_eval(t.args[1].expr)  # `SIMD[dt, n * 2]`
            if isinstance(w, bool) or not isinstance(w, int):
                raise err(t.span, "SIMD width must be a compile-time integer")
        elif wn.isdigit():
            w = int(wn)
        elif wn in self.consts:
            w = self.consts[wn][1]
        elif isinstance(self.tenv.get(wn), int) and not isinstance(self.tenv.get(wn), bool):
            w = self.tenv[wn]  # type: ignore[assignment]
        elif self.cur is not None and isinstance(self.cur.cval(wn), int):
            w = self.cur.cval(wn)  # type: ignore[assignment]
        else:
            raise err(t.span, "SIMD width must be a compile-time integer")
        if w < 1 or w & (w - 1):
            raise err(t.span, f"SIMD width {w} is not a power of two (Mojo rejects it)")
        if w == 1:
            if et.kind == "float" and spec_fn:
                raise err(t.span, "floats in @spec/@proof functions (float values are opaque to proofs)")
            return et
        if et.kind == "float" and spec_fn:
            raise err(t.span, "floats in @spec/@proof functions (float values are opaque to proofs)")
        if w > simd_rs.MAX_LANES:
            raise err(t.span, f"SIMD width {w} (at most {simd_rs.MAX_LANES} lanes are modeled)")
        return seq_of(et) if spec_fn else simd_of(et, w)

    def pointer_type(self, t: A.TypeRef, key: str = "?") -> RType:
        """`Pointer[mut=B, T, _]`: an offset into a region; `key` names the region (provenance). With an untracked
        origin (`MutUntrackedOrigin`), an untracked pointer (`raw`: run-time heap, never verified)."""
        if any(a.name in ("MutUntrackedOrigin", "ImmutUntrackedOrigin") for a in t.args):
            elems = [a for a in t.args if not a.name.startswith("mut=") and a.name not in
                     ("MutUntrackedOrigin", "ImmutUntrackedOrigin")]
            if len(elems) != 1:
                raise err(t.span, "pointer types are `Pointer[T, MutUntrackedOrigin]`")
            return self.raw_of(self.resolve_type(elems[0]), any(a.name == "MutUntrackedOrigin" for a in t.args))
        mut = None
        elems = []
        for a in t.args:
            if a.name.startswith("mut="):
                mut = a.name[4:] == "True"
            elif a.name in ("_", "MutAnyOrigin", "ImmutAnyOrigin", "MutExternalOrigin", "ImmutExternalOrigin"):
                if a.name.startswith("Mut"):
                    mut = True
                elif a.name.startswith("Immut"):
                    mut = False
            else:
                elems.append(a)
        if mut is None and len(elems) == 1 and any(a.name == "_" for a in t.args):
            mut = False  # `Pointer[T, _]`: the mutability is inferred; read-only here (writes are rejected)
        if len(elems) != 1 or mut is None:
            raise err(t.span, "pointer types are `Pointer[mut=True|False, T, _]`")
        et = self.resolve_type(elems[0])
        if not (et.is_int or et == BOOL or et.kind == "float"):
            raise err(t.span, f"pointers to {et} (integer, Bool and float elements are modeled)")
        return self.ptr_of(et, mut, key)

    def drop_args(self, t: RType, ctx: Ctx) -> str:
        """The heap arguments of `x.m2v_drop(...)` (a destructor that uses untracked memory)."""
        return ", ".join(self.heap_args(f"{t.name}::m2v_drop", ctx))

    def drop_method(self, info: StructInfo) -> None:
        """`m2v_drop(self)`: the destructor the ASAP destruction calls. An explicit `__deinit__` (whose body
        destroys the fields it does not move out, ASAP: `dl_params`); else the generated one, which destroys the
        fields in declaration order (observed)."""
        d = info.decl
        if info.implicitly_copyable:
            raise err(d.span, f"`{info.name}` has a destructor and is ImplicitlyCopyable (implicit copies, each with its "
                              "own destruction, are not modeled)")
        dein = info.methods.get("__deinit__")
        key = f"{info.name}::m2v_drop"
        hctx = Ctx(None, "exec")
        hctx.hkey = key
        self.line(f"pub fn m2v_drop({', '.join(['self'] + self.heap_params(key))}) {{", d.span)
        if dein:
            self.line(f"    self.{dein[0].rust}({', '.join(self.heap_args(self.fn_key(replace(dein[0], owner=info.name)) or '', hctx))});")
        else:
            for fname, ft in info.fields:
                if self.has_dtor(ft):
                    self.line(f"    self.{rname(fname)}.m2v_drop({', '.join(self.heap_args(f'{ft.name}::m2v_drop', hctx))});")
        self.line("}")

    def cells_op(self, op: str, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """An owned `Allocation[T]` field (lifetimes.owned_allocations): a verified region the struct owns.
        Reads need the cell in bounds and initialized (proof obligations); `fill` initializes every cell."""
        sp = e.span
        p = e.args[0]
        if op == "free":
            # dealloc(self.f^): the field is moved out (Mojo rejects any later use until it is reinitialized), and
            # the memory goes away with the struct value that owns it
            return "()", UNIT
        pt = self.peek_type(p, ctx)
        if pt is None or pt.kind != "cells":
            raise err(sp, "an Allocation operation on something else")
        et = pt.args[0]
        if ctx.in_spec:
            code, _ = self.expr(p, ctx)
            if op == "len":
                return f"{code}@.len()", SPECINT
            if op == "get" and len(e.args) == 2:
                ic = self.spec_coerce(e.args[1], ctx, SPECINT)
                return f"(ptr_get({code}@, 0int, {ic}) as int)", SPECINT
            raise err(sp, "this Allocation operation in a specification")
        if op == "len":
            code, _ = self.expr(p, ctx)
            return f"{code}.count()", INT
        if op == "get" and len(e.args) == 2:
            code, _ = self.expr(p, ctx)
            ic, it = self.expr(e.args[1], ctx, want=INT)
            if it != INT:
                raise err(sp, "Allocation indices are Int")
            return f"{code}.read(0i64, {ic})", et
        if op == "show":
            code, _ = self.expr(p, ctx)
            return f"m2v_cells_fmt(&{code})", STRING
        if op in ("set", "fill"):
            if isinstance(p, A.Attribute) and isinstance(p.value, A.Name) and p.value.id == "self" \
                    and ctx.init is not None and not ctx.init.built and p.attr in ctx.init.assigned:
                place = ctx.init.assigned[p.attr]  # in `__init__`, before the struct is built: the field's local
            else:
                place, _ = self.place(p, ctx)
            if op == "fill":
                vc, vt = self.expr(e.args[1], ctx, want=et)
                if vt != et:
                    raise err(sp, f"filling an Allocation of {et} with {vt}")
                return f"{place}.fill({vc})", UNIT
            ic, it = self.expr(e.args[1], ctx, want=INT)
            vc, vt = self.expr(e.args[2], ctx, want=et)
            if it != INT or vt != et:
                raise err(sp, f"storing {vt} at {it} in an Allocation of {et}")
            iv, vv = ctx.fresh("ci"), ctx.fresh("cv")
            ctx.pre.append((f"let {iv}: i64 = {ic};", sp))
            ctx.pre.append((f"let {vv}: {et.rust()} = {vc};", sp))
            return f"{place}.write(0i64, {iv}, {vv})", UNIT
        raise err(sp, f"Allocation operation {op}")

    cells_fields: set = set()
