#!/usr/bin/env python3
"""Runtime spec checking: do verified functions satisfy their specifications when Mojo runs them?

    python3 tests/qa/spec_check.py [-j 2] [--samples 30] [--resume] [filter ...]

The corpus is every function and method that verifies with `@ensures` (or `@raises_if`): tests/pass, tests/diff
and the Verus ports whose verdict is `ok`. Supported types and calls:
- types: integers, Bool, String, Optional, List, Array, Span, Tuple, SIMD, Variant, Dict, structs
- calls: methods (the receiver is built with the struct's own constructors), static methods, generic functions
  (instantiated with concrete types and values), function-valued arguments (functions of the program), `out`
  arguments, async functions (run with `_run`)

For each one:
1. Inputs are generated (biased toward edge values, sorted and constant lists). They are kept when `@requires`
   and the arguments' struct invariants (`@wf`) hold.
2. A harness program (the spec-erased file plus a generated `main`) calls the function on each input under
   `mojo run`. It prints the arguments before and after the call and the result.
3. The `@ensures` and `@raises_if` clauses are evaluated in Python, exactly. Specs use mathematical integers, so
   Mojo-side evaluation would overflow. `@requires` and `@wf` are checked again on the printed arguments (the
   values Mojo actually built); a sample that fails this check is discarded.

Verification proved every clause for every input satisfying `@requires`. So a clause that evaluates to false is a
soundness bug with a concrete counterexample: outcome VIOLATION. A crash on such an input is one too, unless it
is resource exhaustion, which proofs do not cover:
- out of memory, a kill signal or a timeout
- a crash in a function that can reach recursion (Mojo reports a stack overflow like any other crash)

The evaluator is three-valued. Anything it cannot model is unknown and reported as unchecked, never as a
violation: ghost values, out-of-range spec indexing, unbounded `exists`, unsupported calls. `forall` is checked on
a finite domain: exact when the `implies(lo <= i and i < hi, ...)` antecedent bounds the variable, a window around
the data otherwise. A counterexample on any domain is a real one.

Functions this cannot call (ghost permissions, pointers, atomics, tokens, async raising, closures defined inside
functions) are listed per reason. Results: out/qa/spec_check.jsonl and a summary.
"""

from __future__ import annotations

import concurrent.futures
import dataclasses
import glob
import json
import os
import random
import re
import shutil
import subprocess
import sys
import traceback
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

from mojo2verus import ast as A  # noqa: E402
from mojo2verus.build import build_module  # noqa: E402
from mojo2verus.cli import MOJO_LIB, find_tool  # noqa: E402
from mojo2verus.erase import erase_source  # noqa: E402
from spec_types import (INTS, TRIVIAL_TRAITS, U, Ctx, FuncRef, Gen, HandleVal, PermVal, PtrVal, SimdVal,  # noqa: E402
                        StructVal, Ty, Unknown, VariantVal, destroy_lines, dump, dumpable, expr_to_type, parse,
                        resolve, wrap)

OUT = os.path.join(ROOT, "out", "qa", "spec_check")
RESULTS = os.path.join(ROOT, "out", "qa", "spec_check.jsonl")


def limit_memory() -> None:
    """3 GB of address space per harness: a huge generated input (a List of 2^32 elements) fails inside Mojo
    instead of exhausting the machine. Running out of memory is outside what proofs claim."""
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30))


# ---------------------------------------------------------------- the spec evaluator

UNKNOWN_WHY: dict[str, int] = {}  # why clauses came out unknown (for the summary)


@dataclass(frozen=True)
class TypeName:
    """A type used as a value in a spec: `Self` or a type parameter (`Self.SCALE`, `T.SCALE`, `Self.Output()`)."""
    name: str


class Eval:
    """Evaluates spec expressions with Python integers; raises Unknown when it cannot decide."""

    def __init__(self, c: Ctx):
        self.c = c
        self.funcs = {n: ds[0] for n, ds in c.funcs.items() if len(ds) == 1}
        self.fuel = 0
        self.memo: dict = {}

    def decide(self, e, env, old) -> bool | None:
        self.fuel = 2000000
        try:
            return self.truth(e, env, old)
        except Unknown as ex:
            r = str(ex)
            UNKNOWN_WHY[r] = UNKNOWN_WHY.get(r, 0) + 1
            return None
        except (RecursionError, TypeError, ValueError, OverflowError, MemoryError, AttributeError,
                KeyError, IndexError, ZeroDivisionError) as ex:
            r = type(ex).__name__
            UNKNOWN_WHY[r] = UNKNOWN_WHY.get(r, 0) + 1
            return None

    def tick(self) -> None:
        self.fuel -= 1
        if self.fuel < 0:
            raise Unknown("fuel")

    def truth(self, e, env, old) -> bool:
        v = self.ev(e, env, old)
        if not isinstance(v, bool):
            raise Unknown("not a Bool")
        return v

    def type_of(self, e) -> str:
        """The Mojo spelling of a type written in a spec (`isa[Pt]`, `v[List[Int]]`)."""
        return resolve(expr_to_type(e), self.c).mojo

    def ev(self, e, env: dict, old: dict | None):
        self.tick()
        if isinstance(e, A.IntLit):
            return e.value
        if isinstance(e, A.BoolLit):
            return e.value
        if isinstance(e, A.NoneLit):
            return None
        if isinstance(e, A.StrLit):
            return e.value.encode()
        if isinstance(e, A.Name):
            if e.id in env:
                v = env[e.id]
                if v is U:
                    raise Unknown(f"{e.id} unknown")
                return v
            if e.id in self.c.funcs and len(self.c.funcs[e.id]) == 1:
                return FuncRef(e.id)
            if e.id in self.c.aliases:  # a module `comptime` value
                return self.ev(self.c.aliases[e.id], {}, None)
            raise Unknown(f"name {e.id}")
        if isinstance(e, A.BoolOp):
            unknown = False
            for x in e.values:
                try:
                    v = self.truth(x, env, old)
                except Unknown:
                    unknown = True
                    continue
                if e.op == "and" and not v:
                    return False
                if e.op == "or" and v:
                    return True
            if unknown:
                raise Unknown("bool op")
            return e.op == "and"
        if isinstance(e, A.UnaryOp):
            if e.op == "not":
                return not self.truth(e.operand, env, old)
            v = self.ev(e.operand, env, old)
            if isinstance(v, SimdVal) and e.op == "-":
                return SimdVal([wrap(-x, v.lane) for x in v.lanes], v.lane)
            if not isinstance(v, int) or isinstance(v, bool):
                raise Unknown("unary")
            return {"-": -v, "+": v, "~": ~v}[e.op]
        if isinstance(e, A.BinOp):
            return self.binop(e, env, old)
        if isinstance(e, A.Compare):
            left = self.ev(e.left, env, old)
            for op, c in zip(e.ops, e.comparators):
                right = self.ev(c, env, old)
                if not self.compare(op, left, right):
                    return False
                left = right
            return True
        if isinstance(e, A.IfExp):
            return self.ev(e.body, env, old) if self.truth(e.test, env, old) else self.ev(e.orelse, env, old)
        if isinstance(e, A.Attribute):
            base = self.ev(e.value, env, old)
            if isinstance(base, StructVal) and e.attr in base:
                v = base[e.attr]
                if v is U:
                    raise Unknown("field unknown")
                return v
            sname = base.name if isinstance(base, (StructVal, TypeName)) else None
            if sname in self.c.structs:  # a struct's comptime member (`Self.SCALE`, `t.SCALE`, `T.SCALE`)
                for cname, cval in self.c.structs[sname].comptimes:
                    if cname == e.attr:
                        if isinstance(cval, A.Name) and cval.id in self.c.structs:
                            return TypeName(cval.id)
                        return self.ev(cval, {}, None)
            raise Unknown(f"attribute {e.attr}")
        if isinstance(e, A.Subscript):
            return self.subscript(e, env, old)
        if isinstance(e, A.TupleLit):
            return tuple(self.ev(x, env, old) for x in e.elts)
        if isinstance(e, A.ListLit):
            return [self.ev(x, env, old) for x in e.elts]
        if isinstance(e, A.Call):
            return self.call(e, env, old)
        raise Unknown(type(e).__name__)

    def binop(self, e: A.BinOp, env, old):
        a, b = self.ev(e.left, env, old), self.ev(e.right, env, old)
        if isinstance(a, bool) or isinstance(b, bool):
            if e.op in ("&", "|", "^") and isinstance(a, bool) and isinstance(b, bool):
                return {"&": a and b, "|": a or b, "^": a != b}[e.op]
            raise Unknown("bool arithmetic")
        if isinstance(a, list) and isinstance(b, list) and e.op == "+":
            return a + b
        if isinstance(a, bytes) and isinstance(b, bytes) and e.op == "+":
            return a + b
        if isinstance(a, SimdVal) or isinstance(b, SimdVal):
            raise Unknown("SIMD arithmetic in a spec")
        if not isinstance(a, int) or not isinstance(b, int):
            raise Unknown("binop operands")
        if e.op in ("//", "%") and b == 0:
            raise Unknown("division by zero in a spec")
        if e.op in ("<<", ">>") and (b < 0 or b > 4096):
            raise Unknown("shift")
        if e.op == "**" and (b < 0 or b > 4096):
            raise Unknown("power")
        ops = {"+": lambda: a + b, "-": lambda: a - b, "*": lambda: a * b, "//": lambda: a // b,
               "%": lambda: a % b, "&": lambda: a & b, "|": lambda: a | b, "^": lambda: a ^ b,
               "<<": lambda: a << b, ">>": lambda: a >> b, "**": lambda: a ** b}
        if e.op not in ops:
            raise Unknown(f"op {e.op}")
        return ops[e.op]()

    def subscript(self, e: A.Subscript, env, old):
        base = self.ev(e.value, env, old)
        if e.kw == "byte" and isinstance(base, bytes) and len(e.index) == 1 and isinstance(e.index[0], A.Slice):
            ix = e.index[0]
            lo = 0 if ix.lo is None else self.ev(ix.lo, env, old)
            hi = len(base) if ix.hi is None else self.ev(ix.hi, env, old)
            if not (isinstance(lo, int) and isinstance(hi, int) and 0 <= lo <= hi <= len(base)):
                raise Unknown("byte slice bounds")
            return base[lo:hi]
        if isinstance(base, PtrVal):  # `p[]` or `p[unsafe_offset=k]`, inside the printed region only
            if not e.index:
                k = 0
            elif e.kw == "unsafe_offset" and len(e.index) == 1:
                k = self.ev(e.index[0], env, old)
            else:
                raise Unknown("pointer subscript")
            if not isinstance(k, int) or not 0 <= k < len(base.elems):
                raise Unknown("outside the printed region")
            return base.elems[k]
        if e.kw is not None or len(e.index) != 1:
            raise Unknown("subscript")
        ix = e.index[0]
        if isinstance(base, VariantVal):
            return base.val if self.type_of(ix) == base.member else self._unknown("inactive Variant member")
        if isinstance(ix, A.Slice):
            if not isinstance(base, (list, bytes)):
                raise Unknown("slice")
            lo = 0 if ix.lo is None else self.ev(ix.lo, env, old)
            hi = len(base) if ix.hi is None else self.ev(ix.hi, env, old)
            if not (isinstance(lo, int) and isinstance(hi, int) and 0 <= lo <= hi <= len(base)):
                raise Unknown("slice bounds")
            return base[lo:hi]
        i = self.ev(ix, env, old)
        if isinstance(base, dict):
            if i not in base:
                raise Unknown("missing key")
            return base[i]
        seq = base.lanes if isinstance(base, SimdVal) else base
        if not isinstance(seq, (list, tuple)) or not isinstance(i, int) or isinstance(i, bool) \
                or not 0 <= i < len(seq):
            raise Unknown("spec index out of range (unspecified in Verus)")
        return seq[i]

    @staticmethod
    def _unknown(why: str):
        raise Unknown(why)

    @staticmethod
    def compare(op: str, a, b) -> bool:
        if op in ("is", "is not"):
            if b is not None:
                raise Unknown("is")
            return (a is None) == (op == "is")
        if op in ("in", "not in"):
            if isinstance(b, dict):
                return (a in b) == (op == "in")
            if isinstance(b, (list, tuple)):
                return (a in b) == (op == "in")
            if isinstance(b, bytes) and isinstance(a, bytes):
                return (a in b) == (op == "in")
            raise Unknown("in")
        if op in ("==", "!="):
            num = (int,)
            if isinstance(a, bool) != isinstance(b, bool) and isinstance(a, num) and isinstance(b, num):
                raise Unknown("Bool == Int")
            if type(a) is not type(b) and not (isinstance(a, int) and isinstance(b, int)) \
                    and a is not None and b is not None:
                raise Unknown("== on different kinds")
            return (a == b) == (op == "==")
        if isinstance(a, bytes) and isinstance(b, bytes):
            return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]
        if isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, int) or not isinstance(b, int):
            raise Unknown("ordering")
        return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]

    def bounds(self, var: str, cond, env, old) -> tuple[int | None, int | None]:
        """Bounds [lo, hi) of `var` implied by a conjunction of comparisons."""
        lo = hi = None
        conj = cond.values if isinstance(cond, A.BoolOp) and cond.op == "and" else [cond]
        for c in conj:
            if not isinstance(c, A.Compare):
                continue
            terms = [c.left] + c.comparators
            for k, op in enumerate(c.ops):
                a, b = terms[k], terms[k + 1]
                try:
                    if isinstance(b, A.Name) and b.id == var and not (isinstance(a, A.Name) and a.id == var):
                        v = self.ev(a, env, old)
                        if op == "<=":
                            lo = v if lo is None else max(lo, v)
                        elif op == "<":
                            lo = v + 1 if lo is None else max(lo, v + 1)
                        elif op == ">":
                            hi = v if hi is None else min(hi, v)
                        elif op == ">=":
                            hi = v + 1 if hi is None else min(hi, v + 1)
                    elif isinstance(a, A.Name) and a.id == var:
                        v = self.ev(b, env, old)
                        if op == "<":
                            hi = v if hi is None else min(hi, v)
                        elif op == "<=":
                            hi = v + 1 if hi is None else min(hi, v + 1)
                        elif op == ">=":
                            lo = v if lo is None else max(lo, v)
                        elif op == ">":
                            lo = v + 1 if lo is None else max(lo, v + 1)
                except (Unknown, TypeError):
                    continue
        return lo, hi

    def intervals(self, names: list[str], cond, env, old) -> dict:
        """Bounds [lo, hi) of each quantified variable implied by the antecedent's comparisons, propagated
        through comparisons between the variables (`0 <= i and i <= j and j < n`). These are necessary
        conditions of the antecedent, so a binding outside them cannot matter."""
        conj, todo = [], [cond]
        while todo:
            x = todo.pop()
            if isinstance(x, A.BoolOp) and x.op == "and":
                todo += x.values
            elif isinstance(x, A.Compare):
                terms = [x.left] + x.comparators
                conj += [(terms[k], op, terms[k + 1]) for k, op in enumerate(x.ops)]
        iv = {n: [None, None] for n in names}  # inclusive lo, exclusive hi

        def val(t):
            if isinstance(t, A.Name) and t.id in iv:
                return None
            try:
                v = self.ev(t, env, old)
            except (Unknown, TypeError):
                return None
            return v if isinstance(v, int) and not isinstance(v, bool) else None
        consts = [(a, op, b, val(a), val(b)) for a, op, b in conj]
        flip = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}
        for _ in range(4):
            for a, op, b, va, vb in consts:
                for x, o, y, vy in ((a, op, b, vb), (b, flip.get(op), a, va)):
                    if o is None or not (isinstance(x, A.Name) and x.id in iv):
                        continue
                    if isinstance(y, A.Name) and y.id in iv:
                        ylo, yhi = iv[y.id]  # y in [ylo, yhi)
                        up = dn = None
                        if yhi is not None and o in ("<", "<="):
                            up = yhi - 1 if o == "<" else yhi  # x < y <= yhi - 1, or x <= y <= yhi - 1
                        if ylo is not None and o in (">", ">="):
                            dn = ylo + 1 if o == ">" else ylo
                    elif vy is not None:
                        up = vy if o == "<" else vy + 1 if o == "<=" else None
                        dn = vy + 1 if o == ">" else vy if o == ">=" else None
                    else:
                        continue
                    if up is not None:
                        iv[x.id][1] = up if iv[x.id][1] is None else min(iv[x.id][1], up)
                    if dn is not None:
                        iv[x.id][0] = dn if iv[x.id][0] is None else max(iv[x.id][0], dn)
        return {n: tuple(b) for n, b in iv.items()}

    def quantifier(self, kind: str, e: A.Call, env, old):
        if len(e.args) != 2 or not isinstance(e.args[1], A.Lambda) or not e.args[1].params:
            raise Unknown("quantifier shape")
        lam = e.args[1]
        names = [p[0] for p in lam.params]
        body = lam.body
        cond = None
        if isinstance(body, A.Call) and isinstance(body.func, A.Name) and body.func.id == "implies" \
                and len(body.args) == 2:
            cond = body.args[0]
        elif kind == "exists":
            cond = body  # `exists(lambda i: 0 <= i and i < n and P)`: the conjunction bounds i
        sizes = [len(v) for v in list(env.values()) + list((old or {}).values()) if isinstance(v, (list, bytes, dict))]
        size = 4 + max(sizes + [0])
        state = {"unknown": False, "exact": True, "count": 0}

        static = self.intervals(names, cond, env, old) if cond is not None else {}

        def domain(var: str, benv: dict) -> range:
            lo, hi = self.bounds(var, cond, benv, old) if cond is not None else (None, None)
            slo, shi = static.get(var, (None, None))
            lo = slo if lo is None else (lo if slo is None else max(lo, slo))
            hi = shi if hi is None else (hi if shi is None else min(hi, shi))
            if lo is None or hi is None:  # a window around the data: enough to find counterexamples of forall
                state["exact"] = False
                lo = lo if lo is not None else -size
                hi = hi if hi is not None else size
            if hi - lo > 20000:
                raise Unknown("quantifier domain too large")
            return range(lo, hi)

        def search(k: int, benv: dict):
            """True/False when decided by some binding (a counterexample / a witness), None otherwise."""
            if k == len(names):
                state["count"] += 1
                if state["count"] > 200000:
                    raise Unknown("quantifier too large")
                try:
                    v = self.truth(body, benv, old)
                except Unknown:
                    state["unknown"] = True
                    return None
                if kind == "forall" and not v:
                    return False
                if kind == "exists" and v:
                    return True
                return None
            for i in domain(names[k], benv):
                r = search(k + 1, {**benv, names[k]: i})
                if r is not None:
                    return r
            return None
        r = search(0, dict(env))
        if r is not None:
            return r
        if state["unknown"] or not state["exact"]:
            raise Unknown("quantifier not decided")
        return kind == "forall"

    def call(self, e: A.Call, env, old):
        f = e.func
        if isinstance(f, A.Attribute):
            return self.method(f, e, env, old)
        if not isinstance(f, A.Name):
            raise Unknown("call")
        n = f.id
        args = e.args
        if n == "old" and len(args) == 1:
            if old is None:
                raise Unknown("old() outside an ensures")
            return self.ev(args[0], old, None)
        if n == "implies" and len(args) == 2:
            try:
                a = self.truth(args[0], env, old)
            except Unknown:
                if self.truth(args[1], env, old):
                    return True
                raise
            return self.truth(args[1], env, old) if a else True
        if n == "iff" and len(args) == 2:
            return self.truth(args[0], env, old) == self.truth(args[1], env, old)
        if n in ("forall", "exists"):
            return self.quantifier(n, e, env, old)
        if n == "trigger" and len(args) == 1:
            return self.ev(args[0], env, old)
        if n == "len" and len(args) == 1:
            v = self.ev(args[0], env, old)
            if isinstance(v, (list, tuple, dict)):
                return len(v)
            if isinstance(v, SimdVal):
                return len(v.lanes)
            raise Unknown("len")
        if n == "initialized" and len(args) == 2:
            pv, k = self.ev(args[0], env, old), self.ev(args[1], env, old)
            if isinstance(pv, PtrVal) and isinstance(k, int) and 0 <= k <= len(pv.elems):
                return True  # inside the region the spec itself declared initialized and that was printed
            raise Unknown("initialized")
        if n in ("abs", "min", "max"):
            vs = [self.ev(a, env, old) for a in args]
            if not all(isinstance(v, int) and not isinstance(v, bool) for v in vs):
                raise Unknown(n)
            return abs(vs[0]) if n == "abs" else (min(vs) if n == "min" else max(vs))
        if n in INTS and len(args) == 1:
            v = self.ev(args[0], env, old)
            if isinstance(v, bool):
                return int(v)
            if not isinstance(v, int):
                raise Unknown("cast")
            return wrap(v, n)
        if n == "String" and len(args) == 1:
            v = self.ev(args[0], env, old)
            if isinstance(v, bytes):
                return v
            if isinstance(v, bool):
                return b"True" if v else b"False"
            if isinstance(v, int):
                return str(v).encode()
            raise Unknown("String()")
        if n in ("map", "filter") and len(args) == 2 and isinstance(args[1], A.Lambda) and len(args[1].params) == 1:
            seq = self.ev(args[0], env, old)
            if not isinstance(seq, list):
                raise Unknown(n)
            var = args[1].params[0][0]
            if n == "map":
                return [self.ev(args[1].body, {**env, var: x}, old) for x in seq]
            return [x for x in seq if self.truth(args[1].body, {**env, var: x}, old)]
        if n in env and isinstance(env[n], FuncRef):
            return self.apply_name(env[n].name, [self.ev(a, env, old) for a in args], e)
        if n in self.c.structs:
            return self.struct_value(n, e, env, old)
        if n in self.funcs:
            return self.apply(self.funcs[n], [self.ev(a, env, old) for a in args], e)
        raise Unknown(f"call {n}")

    def method(self, f: A.Attribute, e: A.Call, env, old):
        if isinstance(f.value, A.Name) and isinstance(env.get(f.value.id), TypeName):
            t = self.ev(A.Attribute(f.span, f.value, f.attr), env, old)  # `Self.Output()`: a type member
            if isinstance(t, TypeName):
                return self.struct_value(t.name, e, env, old)
        if f.attr == "requires" and isinstance(f.value, A.Name):
            fr = self.ev(f.value, env, old)
            if isinstance(fr, FuncRef) and fr.name in self.funcs:
                d = self.funcs[fr.name]
                vals = [self.ev(a, env, old) for a in e.args]
                fenv = {p.name: v for p, v in zip(d.params, vals)}
                return all(self.truth(q, fenv, None) for q in d.specs.requires)
            raise Unknown("requires of an unknown function")
        base = self.ev(f.value, env, old)
        a = f.attr
        if isinstance(base, PermVal) and not e.args:
            if a in ("patomic", "pptr", "id"):
                return HandleVal(base.handle)
            if base.content is U:
                raise Unknown("permission contents not read")
            if a == "value":
                if base.kind == "cell" and base.content is None:
                    raise Unknown("value() of an empty cell")
                return base.content
            if a in ("is_init", "is_uninit") and base.kind == "cell":
                return (base.content is not None) == (a == "is_init")
            if a in ("is_init", "is_uninit") and base.kind == "pptr":
                # contents are read only where the spec says the memory is initialized (or right after
                # `PPtr(perm, v)`), so contents that were read are initialized memory
                return a == "is_init"
            raise Unknown(f"permission method {a}")
        if isinstance(base, HandleVal) and a == "id" and not e.args:
            return base
        if a == "value" and not e.args:
            if base is None or isinstance(base, (list, bytes, bool, dict)):
                raise Unknown("value() of None")
            return base
        if a == "or_else" and len(e.args) == 1:
            return self.ev(e.args[0], env, old) if base is None else base
        if a == "copy" and not e.args:
            return base
        if a == "byte_length" and isinstance(base, bytes):
            return len(base)
        if a == "as_bytes" and isinstance(base, bytes) and not e.args:
            return list(base)
        if a == "count_codepoints" and isinstance(base, bytes) and not e.args:
            return sum(1 for b in base if b & 0xC0 != 0x80)
        if a == "isa" and len(e.params) == 1 and isinstance(base, VariantVal):
            return self.type_of(e.params[0]) == base.member
        if a == "get" and isinstance(base, dict) and len(e.args) == 1:
            k = self.ev(e.args[0], env, old)
            return base.get(k)
        if isinstance(base, SimdVal) and not e.args:
            ls = base.lanes
            red = {"reduce_add": lambda: wrap(sum(ls), base.lane), "reduce_max": lambda: max(ls),
                   "reduce_min": lambda: min(ls)}
            if a in red:
                return red[a]()
            if a == "reduce_mul":
                p = 1
                for x in ls:
                    p *= x
                return wrap(p, base.lane)
        raise Unknown(f"method {a}")

    def struct_value(self, n: str, e: A.Call, env, old):
        sd = self.c.structs[n]
        if "fieldwise_init" not in sd.decorators or sd.metaparams:
            raise Unknown("struct construction in a spec")
        names = [f.name for f in sd.fields]
        vals = dict(zip(names, (self.ev(a, env, old) for a in e.args)))
        for k, x in e.kwargs:
            vals[k] = self.ev(x, env, old)
        if set(vals) != set(names):
            raise Unknown("struct fields")
        return StructVal(n, vals)

    def apply_name(self, n: str, args: list, e):
        if n not in self.funcs:
            raise Unknown(f"function {n}")
        return self.apply(self.funcs[n], args, e)

    def apply(self, d: A.FuncDef, args: list, e):
        """A user function used in a spec: a `@spec` function, or a pure function's spec twin."""
        if len(args) != len(d.params) or d.metaparams or getattr(e, "kwargs", None) or getattr(e, "params", None):
            raise Unknown("call shape")
        try:
            key = (id(d), tuple(args))
            hash(key)
        except TypeError:
            key = None
        if key is not None and key in self.memo:  # spec functions are pure: `fib` becomes linear
            return self.memo[key]
        env = {p.name: v for p, v in zip(d.params, args)}
        try:
            self.run(d.body, env)
        except _Return as r:
            if key is not None:
                self.memo[key] = r.value
            return r.value
        raise Unknown(f"no return in {d.name}")

    def construct(self, t: Ty, m: A.FuncDef, env: dict):
        """The value a struct's `__init__` builds, by running its body (U when it cannot)."""
        self.fuel = 50000
        fields = {}
        try:
            self.run(m.body, dict(env), self_fields=fields)
        except _Return:
            pass
        except Exception:  # noqa: BLE001 - anything unusual: the value printed from Mojo decides
            return U
        if set(fields) != set(t.fields):
            return U
        return StructVal(t.name, fields)

    def run(self, body: list, env: dict, self_fields: dict | None = None) -> None:
        for s in body:
            self.tick()
            if isinstance(s, A.Return):
                raise _Return(None if s.value is None else self.ev(s.value, env, None))
            if isinstance(s, A.If):
                self.run(s.body if self.truth(s.test, env, None) else s.orelse, env, self_fields)
            elif isinstance(s, A.VarDecl) and s.value is not None and not s.is_ref:
                env[s.name] = self.ev(s.value, env, None)
            elif isinstance(s, A.Assign) and isinstance(s.target, A.Name):
                env[s.target.id] = self.ev(s.value, env, None)
            elif isinstance(s, A.Assign) and self_fields is not None and isinstance(s.target, A.Attribute) \
                    and isinstance(s.target.value, A.Name) and s.target.value.id == "self":
                v = self.ev(s.value, env, None)
                self_fields[s.target.attr] = v
                env["self"] = StructVal("?", dict(self_fields))
            elif isinstance(s, A.AugAssign) and isinstance(s.target, A.Name):
                env[s.target.id] = self.ev(A.BinOp(s.span, s.op, s.target, s.value), env, None)
            elif isinstance(s, A.While):
                while self.truth(s.test, env, None):
                    self.tick()
                    try:
                        self.run(s.body, env, self_fields)
                    except _Break:
                        break
                    except _Continue:
                        continue
            elif isinstance(s, A.For) and isinstance(s.iter, A.Call) and isinstance(s.iter.func, A.Name) \
                    and s.iter.func.id == "range" and not s.orelse:
                rargs = [self.ev(a, env, None) for a in s.iter.args]
                for i in range(*rargs):
                    self.tick()
                    env[s.target] = i
                    try:
                        self.run(s.body, env, self_fields)
                    except _Break:
                        break
                    except _Continue:
                        continue
            elif isinstance(s, A.Pass) or isinstance(s, A.SpecStmt):
                pass
            elif type(s).__name__ == "Break":
                raise _Break()
            elif type(s).__name__ == "Continue":
                raise _Continue()
            else:
                raise Unknown(f"statement {type(s).__name__}")


class _Return(Exception):
    def __init__(self, value):
        self.value = value


class _Break(Exception):
    pass


class _Continue(Exception):
    pass


# ---------------------------------------------------------------- what to call

@dataclass
class Target:
    d: A.FuncDef
    owner: Ty | None = None  # the struct of a method
    metas: list = field(default_factory=list)  # (name, Mojo text, Python value or Ty) per metaparameter
    params: list = field(default_factory=list)  # (Param, Ty)
    ret: Ty | None = None
    out_param: str | None = None
    label: str = ""

    @property
    def static(self) -> bool:
        return self.owner is not None and (self.d.is_static or self.d.self_convention is None)

    @property
    def ctor(self) -> bool:
        """An `__init__(out self, ...)`: called as `S(...)`, its @ensures speak about `self`, the new value."""
        return self.owner is not None and self.d.self_convention == "out"


def instantiations(d: A.FuncDef, c: Ctx, r: random.Random) -> list[list]:
    """Up to two concrete choices for the metaparameters: [(name, Mojo text, Python value, Ty or None)]."""
    if not d.metaparams:
        return [[]]
    out = []
    for _ in range(4):
        choice = []
        for mp in d.metaparams:
            k = mp.kind
            if k.name in ("Int", "UInt") and not k.args:
                v = r.randint(0, 4)
                choice.append((mp.name, str(v), v, None))
            elif k.name == "Bool":
                v = r.random() < 0.5
                choice.append((mp.name, "True" if v else "False", v, None))
            elif k.name == "def":
                ft = resolve(k, c)
                cands = [n for n, ds in c.funcs.items() if len(ds) == 1 and not ds[0].metaparams
                         and _fits(ds[0], ft, c)]
                if not cands:
                    raise Unknown("no function for a function parameter")
                n = r.choice(cands)
                choice.append((mp.name, n, FuncRef(n), None))
            else:
                parts = [x.name for x in k.args] if k.name == "&" else [k.name]
                user = [p for p in parts if p in c.traits]
                if not user and all(p in TRIVIAL_TRAITS or p == "&" for p in parts):
                    ty = r.choice([Ty("int", "Int", name="Int")])
                elif user:
                    impl = [n for n, sd in c.structs.items() if all(p in [t.name for t in sd.traits] for p in user)
                            and not sd.metaparams]
                    if not impl:
                        raise Unknown("no struct implements the trait")
                    ty = resolve(A.TypeRef(r.choice(impl)), c)
                else:
                    raise Unknown(f"bound {k}")
                choice.append((mp.name, ty.mojo, ty, ty))
        if choice not in out:
            out.append(choice)
        if len(out) == 2:
            break
    return out


def _fits(d, ft, c) -> bool:
    from spec_types import fits
    return fits(d, ft, c)


def targets(m: A.Module, c: Ctx, r: random.Random) -> tuple[list[Target], dict]:
    out, skipped = [], {}

    def skip(why: str) -> None:
        skipped[why] = skipped.get(why, 0) + 1

    items = [(d, None) for d in m.decls if isinstance(d, A.FuncDef)]
    for sd in m.decls:
        if isinstance(sd, A.StructDef):
            items += [(fd, sd) for fd in sd.methods]
    for d, sd in items:
        if d.specs.mode != "exec" or not (d.specs.ensures or d.specs.raises_if) or d.name == "main":
            continue
        if d.captures is not None or "trusted" in d.specs.flags:
            skip("closure or trusted")
            continue
        if d.is_async and d.raises:
            skip("raising async")
            continue
        if any(p.convention not in ("read", "mut", "var", "out", "ref") for p in d.params):
            skip("argument convention " + ",".join(sorted({p.convention for p in d.params})))
            continue
        if sum(p.convention == "out" for p in d.params) > 1:
            skip("several out arguments")
            continue
        try:
            insts = instantiations(d, c, r)
        except Unknown as ex:
            skip(f"generic: {ex}")
            continue
        for inst in insts:
            sub = {name: ty for name, _, _, ty in inst if ty is not None}
            c2 = Ctx(c.module, c.structs, c.aliases, c.traits, c.funcs, {**c.subst, **sub})
            try:
                owner = None
                if sd is not None:
                    if sd.metaparams:
                        owner = resolve(A.TypeRef(sd.name, [A.TypeRef("Int") for _ in sd.metaparams]), c2)
                        c2 = Ctx(c.module, c.structs, c.aliases, c.traits, c.funcs,
                                 {**c2.subst, **{mp.name: Ty("int", "Int", name="Int") for mp in sd.metaparams},
                                  "Self": owner})
                    else:
                        owner = resolve(A.TypeRef(sd.name), c2)
                        c2 = Ctx(c.module, c.structs, c.aliases, c.traits, c.funcs, {**c2.subst, "Self": owner})
                ps = [(p, resolve(p.type, c2)) for p in d.params]
                ret = resolve(d.ret, c2)
            except Unknown as ex:
                skip(f"type: {str(ex)[:60]}")
                break
            outp = [p.name for p, _ in ps if p.convention == "out"]
            t = Target(d, owner, [(n, txt, v) for n, txt, v, _ in inst], ps, ret, outp[0] if outp else None,
                       f"{sd.name + '.' if sd else ''}{d.name}{'[' + ', '.join(x[1] for x in inst) + ']' if inst else ''}")
            if t.owner is not None and not t.static and d.self_convention not in ("read", "mut", "deinit", "var",
                                                                                   "out"):
                skip(f"self convention {d.self_convention}")
                break
            out.append(t)
    return out, skipped


def recv_consumed(t: "Target") -> bool:
    """The receiver is moved into the call (`deinit self`, or `var self` of a linear token)."""
    return t.d.self_convention == "deinit" or (t.d.self_convention == "var" and t.owner is not None and t.owner.linear)


def arg_moved(p: A.Param, ty: Ty) -> bool:
    """A linear value passed as `var` is moved into the call (it cannot be copied)."""
    return p.convention == "var" and ty.kind == "struct" and ty.linear


def mentions(exprs: list, var: str, method: str) -> bool:
    """Whether some expression calls `var.method(...)` (used for `perm.is_init()`)."""
    found = False

    def walk(x) -> None:
        nonlocal found
        if isinstance(x, (list, tuple)):
            for y in x:
                walk(y)
            return
        if isinstance(x, A.Call) and isinstance(x.func, A.Attribute) and x.func.attr == method \
                and isinstance(x.func.value, A.Name) and x.func.value.id == var:
            found = True
        if dataclasses.is_dataclass(x) and not isinstance(x, A.Span):
            for f in dataclasses.fields(x):
                walk(getattr(x, f.name))
    walk(exprs)
    return found


def init_count(exprs: list, var: str) -> str | None:
    """The `n` of an `initialized(var, n)` in these clauses (a parameter name or a literal), as Mojo text."""
    found = None

    def walk(x) -> None:
        nonlocal found
        if isinstance(x, (list, tuple)):
            for y in x:
                walk(y)
            return
        if isinstance(x, A.Call) and isinstance(x.func, A.Name) and x.func.id == "initialized" and len(x.args) == 2 \
                and isinstance(x.args[0], A.Name) and x.args[0].id == var:
            n = x.args[1]
            if isinstance(n, A.IntLit):
                found = str(n.value)
            elif isinstance(n, A.Name):
                found = n.id
        if dataclasses.is_dataclass(x) and not isinstance(x, A.Span):
            for f in dataclasses.fields(x):
                walk(getattr(x, f.name))
    walk(exprs)
    return found


def perm_bindings(d: A.FuncDef) -> dict[str, str]:
    """permission argument -> handle argument, from `@requires` clauses `perm.patomic() == a.id()`,
    `perm.pptr() == p`, `perm.id() == cell.id()`."""
    out: dict[str, str] = {}

    def side(x):
        if isinstance(x, A.Name):
            return ("name", x.id)
        if isinstance(x, A.Call) and isinstance(x.func, A.Attribute) and isinstance(x.func.value, A.Name) \
                and not x.args:
            return (x.func.attr, x.func.value.id)
        return None

    def walk(x) -> None:
        if isinstance(x, (list, tuple)):
            for y in x:
                walk(y)
            return
        if isinstance(x, A.Compare) and x.ops == ["=="]:
            a, b = side(x.left), side(x.comparators[0])
            for u, v in ((a, b), (b, a)):
                if u and v and u[0] in ("patomic", "pptr", "id") and v[0] in ("id", "name"):
                    out.setdefault(u[1], v[1])
        if dataclasses.is_dataclass(x) and not isinstance(x, A.Span):
            for f in dataclasses.fields(x):
                walk(getattr(x, f.name))
    walk(d.specs.requires)
    return out


def content_expr(handle: str, hty: Ty) -> tuple[str, Ty]:
    """A Mojo expression for a handle's real contents, and its type."""
    content = hty.args[0]
    if hty.name == "atomic":
        return f"{handle}.cell[].load()", content
    if hty.name == "cell":
        return f"{handle}.slot", Ty("opt", f"Optional[{content.mojo}]", (content,))
    return f"{handle}.addr[]", content


# ---------------------------------------------------------------- crashes in recursive code

def calls_of(node, names: set[str]) -> set[str]:
    """Module functions called anywhere inside an AST node."""
    out: set[str] = set()

    def walk(x) -> None:
        if isinstance(x, (list, tuple)):
            for y in x:
                walk(y)
            return
        if isinstance(x, A.Call) and isinstance(x.func, A.Name) and x.func.id in names:
            out.add(x.func.id)
        if isinstance(x, A.Call) and isinstance(x.func, A.Attribute) and x.func.attr in names:
            out.add(x.func.attr)
        if dataclasses.is_dataclass(x) and not isinstance(x, A.Span):
            for f in dataclasses.fields(x):
                walk(getattr(x, f.name))
    walk(node)
    return out


def recursive_functions(m: A.Module) -> set[str]:
    """Functions and methods that can reach a call cycle: their stack depth is not bounded by the code, so a
    crash on a large input may be stack exhaustion (outside what proofs claim)."""
    defs = {}
    for d in m.decls:
        if isinstance(d, A.FuncDef):
            defs.setdefault(d.name, []).append(d)
        elif isinstance(d, A.StructDef):
            for fd in d.methods:
                defs.setdefault(fd.name, []).append(fd)
    graph = {n: set().union(*(calls_of(d.body, set(defs)) for d in ds)) for n, ds in defs.items()}

    def reach(n: str) -> set[str]:
        seen, todo = set(), list(graph[n])
        while todo:
            x = todo.pop()
            if x not in seen:
                seen.add(x)
                todo += graph.get(x, ())
        return seen
    rec = {n for n in graph if n in reach(n)}
    return {n for n in graph if (reach(n) | {n}) & rec}


# ---------------------------------------------------------------- one file

def run_file(path: str, samples: int) -> dict:
    rel = os.path.relpath(path, ROOT)
    res: dict = {"file": rel}
    src = open(path).read()
    try:
        m = build_module(src, rel)
    except Exception as ex:  # noqa: BLE001
        return {**res, "outcome": "skip", "why": f"parse: {str(ex)[:80]}"}
    c = Ctx.of(m)
    ev = Eval(c)
    r = random.Random(rel)
    tgts, skipped = targets(m, c, r)
    res["skipped_functions"] = skipped
    if not tgts:
        return {**res, "outcome": "skip", "why": "no callable functions"}
    gen = Gen(r, c, ev)
    plan = []  # (id, target, setup lines, call args, receiver, predicted pre env)
    no_inputs = []
    for t in tgts:
        got = tries = 0
        while got < samples and tries < samples * 40:
            tries += 1
            setup: list[str] = []
            gen.pool = []
            pre: dict = {name: (TypeName(v.name or v.mojo) if isinstance(v, Ty) else v) for name, _, v in t.metas}
            if t.owner is not None:
                pre["Self"] = TypeName(t.owner.name)
            try:
                recv = None
                if t.owner is not None and not t.static and not t.ctor:
                    e, v = gen.value(t.owner, setup)
                    recv = "m2v_self"
                    setup.append(f"var m2v_self = {e}")
                    pre["self"] = v
                args = []
                binds = perm_bindings(t.d)
                tys = {p.name: ty for p, ty in t.params}
                made: dict[str, tuple] = {}  # handle name -> (variable, permission variable, content value)
                for i, (p, ty) in enumerate(t.params):
                    if p.convention == "out":
                        continue
                    if ty.kind in ("perm", "handle"):
                        # a permission and its handle are built together: `PermissionU64()` then `PAtomicU64(perm, v)`
                        hname = binds.get(p.name) if ty.kind == "perm" else p.name
                        pname = p.name if ty.kind == "perm" else next((k for k, v in binds.items() if v == p.name), None)
                        if hname is None or pname is None or tys.get(hname) is None or tys[hname].kind != "handle":
                            raise Unknown("a permission without its handle")
                        hty = tys[hname]
                        if hname not in made:
                            hv, pv = f"m2v_h{i}", f"m2v_p{i}"
                            ptyp = tys[pname].mojo
                            setup.append(f"var {pv} = {ptyp}()")
                            if hty.name == "atomic":
                                ce, cv = gen.value(hty.args[0], setup)
                                setup.append(f"var {hv} = {hty.mojo}({pv}, {ce})")
                            elif hty.name == "cell":
                                setup.append(f"var {hv} = {hty.mojo}({pv})")
                                cv = None
                                if r.random() < 0.7:
                                    ce, cv = gen.value(hty.args[0], setup)
                                    setup.append(f"{hv}.put({pv}, {ce})")
                            else:
                                ce, cv = gen.value(hty.args[0], setup)
                                setup.append(f"var {hv} = {hty.mojo}({pv}, {ce})")
                            made[hname] = (hv, pv, cv)
                        hv, pv, cv = made[hname]
                        if ty.kind == "perm":
                            args.append((p, ty, pv, ("perm", hv, tys[hname])))
                            pre[p.name] = PermVal(hname, tys[hname].name, cv)
                        else:
                            args.append((p, ty, hv, ("handle", hv)))
                            pre[p.name] = HandleVal(hname)
                        continue
                    e, v = gen.value(ty, setup)
                    if ty.kind == "span":
                        base, a, b = e
                        args.append((p, ty, f"{base}[{a}:{b}]", (base, a, b)))
                    elif ty.kind == "func":
                        args.append((p, ty, e, None))
                    else:
                        nm = f"m2v_a{i}"
                        setup.append(f"var {nm}: {ty.mojo} = {e}")
                        args.append((p, ty, nm, nm))
                    pre[p.name] = v
            except Unknown as ex:
                no_inputs.append(f"{t.label}: {str(ex)[:60]}")
                break
            known = all(v is not U for v in pre.values())
            if known and not all(ev.decide(q, pre, None) is True for q in t.d.specs.requires):
                continue
            plan.append((len(plan), t, setup, args, recv, pre))
            got += 1
    if not plan:
        return {**res, "outcome": "skip", "why": "no inputs satisfy @requires", "functions": len(tgts),
                "no_inputs": no_inputs[:5]}
    # the harness: the erased program without its main, plus one function per sample
    erased = erase_source(src, rel)
    erased = re.sub(r"^def main\(", "def m2v_orig_main(", erased, flags=re.M)
    head = []
    if any(t.d.is_async for t in tgts) and "_run" not in erased:
        head.append("from std.runtime._asyncrt import _run")
    lines = head + [erased.rstrip("\n"), "", ""]
    kk = [0]
    for k, t, setup, args, recv, pre in plan:
        d = t.d
        lines.append(f"def m2v_sample{k}() raises:")
        lines.append(f'    print("M2V_CALL", {k})')
        lines += ["    " + s for s in setup]
        pre_lines, post_lines = [], []
        live = []  # linear values the sample must destroy at its end
        if recv:
            pre_lines += dump(recv, t.owner, "    ", kk)
            if not recv_consumed(t):
                post_lines += dump(recv, t.owner, "", kk)
                if t.owner.linear:
                    live.append((recv, t.owner))
        for p, ty, expr, info in args:
            if ty.kind in ("func", "handle"):
                continue
            if ty.kind == "span":  # print the base List; Python takes the window
                base, a, b = info
                lt = Ty("list", f"List[{ty.args[0].mojo}]", (ty.args[0],))
                pre_lines += dump(base, lt, "    ", kk)
                post_lines += dump(base, lt, "", kk)
            elif ty.kind == "perm":
                _, hv, hty = info
                ce, cty = content_expr(hv, hty)
                pre_ok = hty.name != "pptr" or mentions(d.specs.requires, p.name, "is_init")
                post_ok = hty.name != "pptr" or mentions(d.specs.ensures, p.name, "is_init")
                pre_lines += dump(ce, cty, "    ", kk) if pre_ok else ['    print("M2V", "-")']
                post_lines += dump(ce, cty, "", kk) if post_ok else ['print("M2V", "-")']
            else:
                pre_lines += dump(info, ty, "    ", kk)
                if arg_moved(p, ty):
                    continue
                post_lines += dump(info, ty, "", kk)
                if ty.kind == "struct" and ty.linear:
                    live.append((info, ty))
        lines += pre_lines
        callargs = []
        for p, ty, expr, info in args:
            if arg_moved(p, ty):
                a = f"{expr}^"
            elif p.convention == "var" and ty.kind not in ("int", "bool", "simd", "func", "span", "handle", "perm"):
                a = f"{expr}.copy()"
            else:
                a = expr
            callargs.append(f"{p.name}={a}" if p.kind == "kwonly" else a)
        meta = f"[{', '.join(txt for _, txt, _ in t.metas)}]" if t.metas else ""
        if t.ctor:
            fn = t.owner.mojo
        elif t.owner is None:
            fn = f"{d.name}{meta}"
        elif t.static:
            fn = f"{t.owner.mojo}.{d.name}{meta}"
        elif d.self_convention == "deinit":
            fn = f"{recv}^.{d.name}{meta}"
        elif d.self_convention == "var" and t.owner.linear:
            fn = f"{recv}^.{d.name}{meta}"
        elif d.self_convention == "var":  # an owned copy: the caller's receiver is unchanged
            fn = f"{recv}.copy().{d.name}{meta}"
        else:
            fn = f"{recv}.{d.name}{meta}"
        call = f"{fn}({', '.join(callargs)})"
        if d.is_async:
            call = f"_run({call})"
        has_result = t.ret is not None or t.out_param is not None or t.ctor
        rty = t.owner if t.ctor else (t.ret if t.ret is not None else
                                      dict((p.name, ty) for p, ty in t.params).get(t.out_param))
        body = [f"var m2v_r = {call}" if has_result else call, 'print("M2V_RET")'] + post_lines
        if has_result and rty is not None and dumpable(rty):
            body += dump("m2v_r", rty, "", kk)
        if has_result and rty is not None and rty.kind == "struct" and rty.linear:
            body += destroy_lines("m2v_r", rty, "")
        destroys = [x for v, ty in live for x in destroy_lines(v, ty, "")]
        if d.raises:
            lines.append("    try:")
            lines += ["        " + b for b in body]
            lines.append("    except m2v_e:")
            lines.append('        print("M2V_RAISED")')
            lines += ["        " + b for b in post_lines]
            lines += ["    " + x for x in destroys]
        else:
            lines += ["    " + b for b in body + destroys]
        lines += ["", ""]
    d0 = os.path.join(OUT, rel.replace("/", "__")[:-5])
    if os.path.exists(d0):
        shutil.rmtree(d0)
    os.makedirs(d0)
    harness = os.path.join(d0, "harness.mojo")
    recs: dict[int, dict] = {}
    first = 0
    for _ in range(6):  # after a crash, run the remaining samples again in a new process
        main = ["def main() raises:"] + [f"    m2v_sample{k}()" for k, *_ in plan if k >= first]
        open(harness, "w").write("\n".join(lines + main) + "\n")
        try:
            p = subprocess.run([find_tool("mojo", "MOJO"), "run", "-I", MOJO_LIB, harness], capture_output=True,
                               text=True, timeout=180, preexec_fn=limit_memory)
            out, code, err = p.stdout, p.returncode, p.stderr
        except subprocess.TimeoutExpired as ex:
            out = ex.stdout.decode() if isinstance(ex.stdout, bytes) else (ex.stdout or "")
            code, err = -999, "timeout"
        if code != 0 and re.search(r"\.mojo:\d+:\d+: error:", err):
            return {**res, "outcome": "harness", "why": err[-1500:], "functions": len(tgts)}
        cur = None
        for ln in out.split("\n"):
            if ln.startswith("M2V_CALL "):
                cur = {"pre": [], "post": [], "kind": None, "code": code, "err": err}
                recs[int(ln.split()[1])] = cur
            elif cur is not None and ln in ("M2V_RET", "M2V_RAISED"):
                cur["kind"] = ln[4:].lower()
            elif cur is not None and ln.startswith("M2V "):
                (cur["post"] if cur["kind"] else cur["pre"]).append(ln[4:])
        crashed = [k for k, r0 in recs.items() if r0["kind"] is None and k >= first]
        if code == 0 or not crashed:
            break
        first = max(crashed) + 1
        if first >= len(plan):
            break
    deep = recursive_functions(m)
    checked = unchecked = discarded = 0
    violations, resource = [], []
    per_target: dict[str, int] = {}
    for k, t, setup, args, recv, pre_pred in plan:
        d = t.d
        rec = recs.get(k)
        if rec is None:
            unchecked += 1
            continue
        try:
            pre, post = dict(pre_pred), dict(pre_pred)
            toks = list(rec["pre"])
            ptoks = list(rec["post"])
            if recv:
                pre["self"] = parse(toks, t.owner)
                if rec["kind"] and not recv_consumed(t):
                    post["self"] = parse(ptoks, t.owner)
            for p, ty, expr, info in args:
                if ty.kind in ("func", "handle"):
                    continue
                if ty.kind == "perm":
                    _, hv, hty = info
                    _, cty = content_expr(hv, hty)
                    hname = pre[p.name].handle

                    def content(tk):
                        if tk and tk[0] == "-":
                            tk.pop(0)
                            return U
                        return parse(tk, cty)
                    pre[p.name] = PermVal(hname, hty.name, content(toks))
                    if rec["kind"]:
                        after = content(ptoks)
                        if after is U and p.convention == "read":  # a read-only permission: memory unchanged
                            after = pre[p.name].content
                        post[p.name] = PermVal(hname, hty.name, after)
                    continue
                if arg_moved(p, ty):
                    pre[p.name] = parse(toks, ty)
                    continue
                if ty.kind == "span":
                    base, a, b = info
                    lt = Ty("list", "", (ty.args[0],))
                    pre[p.name] = parse(toks, lt)[a:b]
                    if rec["kind"]:
                        post[p.name] = parse(ptoks, lt)[a:b]
                else:
                    pre[p.name] = parse(toks, ty)
                    if rec["kind"]:
                        post[p.name] = parse(ptoks, ty)
            result = U
            rty = t.owner if t.ctor else (t.ret if t.ret is not None else
                                          dict((p.name, ty) for p, ty in t.params).get(t.out_param))
            if rec["kind"] == "ret" and rty is not None and dumpable(rty):
                result = parse(ptoks, rty)
        except (IndexError, ValueError, Unknown):
            unchecked += 1
            continue
        # the inputs Mojo built must satisfy @requires and the struct invariants (else the sample is discarded)
        ok = all(ev.decide(q, pre, None) is True for q in d.specs.requires)
        for name, ty in ([("self", t.owner)] if recv else []) + [(p.name, ty) for p, ty, _, _ in args]:
            if ty is not None and ty.kind == "struct":
                sd = c.structs[ty.name]
                ok = ok and all(ev.decide(w, {"self": pre[name]}, None) is True for w in sd.wf)
        if not ok:
            discarded += 1
            continue
        if rec["kind"] is None:
            if rec["code"] < 0 or re.search(r"out of memory|alloc|Killed|bad_alloc", rec["err"], re.I) \
                    or d.name in deep or "partial" in d.specs.flags:
                resource.append({"function": t.label, "input": repr(pre)[:120], "code": rec["code"]})
            else:
                violations.append({"function": t.label, "input": repr(pre)[:300],
                                   "clause": "crashed (verified code aborted)", "stderr": rec["err"][-400:]})
            continue
        env = dict(post)
        if t.ret is not None:
            env["result"] = result
        if t.out_param:
            env[t.out_param] = result
        if t.ctor:
            env["self"] = result
        if rec["kind"] == "ret" and d.self_convention == "deinit":
            env.pop("self", None)
        per_target.setdefault(t.label, 0)
        decided0 = checked
        clauses = [("ensures", q) for q in d.specs.ensures] if rec["kind"] == "ret" else []
        for q in d.specs.raises_if:  # raises exactly when the condition holds on the inputs
            v = ev.decide(q, pre, None)
            if v is None:
                unchecked += 1
            elif v != (rec["kind"] == "raised"):
                violations.append({"function": t.label, "input": repr(pre)[:300], "clause": "raises_if",
                                   "raised": rec["kind"] == "raised"})
            else:
                checked += 1
        for kind, q in clauses:
            v = ev.decide(q, env, pre)
            if v is None:
                unchecked += 1
            elif v:
                checked += 1
            else:
                violations.append({"function": t.label, "input": repr(pre)[:300],
                                   "clause": f"{kind} at {q.span.line}:{q.span.col}",
                                   "post": repr(post)[:300], "result": repr(result)[:200]})
        per_target[t.label] += checked - decided0  # clause checks decided (passed) on this function
    res.update({"functions": len(tgts), "samples": len(plan), "checked": checked, "unchecked": unchecked,
                "discarded": discarded, "run": per_target, "no_inputs": no_inputs[:5]})
    if resource:
        res["resource"] = resource[:5]
    if violations:
        return {**res, "outcome": "VIOLATION", "violations": violations[:5]}
    shutil.rmtree(d0)
    return {**res, "outcome": "ok"}


# ---------------------------------------------------------------- in-situ mode: the program's own calls

def returns_in(body: list) -> list:
    """Return statements of a function body (not of nested functions)."""
    out = []

    def walk(x) -> None:
        if isinstance(x, (list, tuple)):
            for y in x:
                walk(y)
            return
        if isinstance(x, A.Return):
            out.append(x)
        if isinstance(x, (A.NestedDef, A.Lambda)):
            return
        if dataclasses.is_dataclass(x) and isinstance(x, A.Stmt):
            for f in dataclasses.fields(x):
                v = getattr(x, f.name)
                if isinstance(v, list):
                    walk(v)
    walk(body)
    return out


def balanced(text: str) -> bool:
    depth = 0
    for ch in text:
        depth += ch in "([{"
        depth -= ch in ")]}"
    return depth == 0 and not text.rstrip().endswith(("\\", ","))


def insitu_file(path: str) -> dict:
    """Instrument every verified function (entry: its arguments; each return: arguments and result) and run the
    program's own `main`; check each completed call's @ensures. Arguments that cannot be printed (ghost
    permissions, pointers, generic types) are unknown, so clauses about them stay unchecked."""
    rel = os.path.relpath(path, ROOT)
    res: dict = {"file": rel, "mode": "insitu"}
    src = open(path).read()
    if not re.search(r"^def main\(", src, re.M):
        return {**res, "outcome": "skip", "why": "no main"}
    try:
        m = build_module(src, rel)
    except Exception as ex:  # noqa: BLE001
        return {**res, "outcome": "skip", "why": f"parse: {str(ex)[:80]}"}
    c = Ctx.of(m)
    ev = Eval(c)
    lines = erase_source(src, rel).split("\n")
    items = [(d, None) for d in m.decls if isinstance(d, A.FuncDef)]
    for sd in m.decls:
        if isinstance(sd, A.StructDef):
            items += [(fd, sd) for fd in sd.methods]
    edits = []  # (line index, replace count, new lines)
    infos = {}
    ptrs_of: dict[str, list] = {}
    kk = [0]
    for d, sd in items:
        if d.specs.mode != "exec" or not (d.specs.ensures or d.specs.raises_if) or d.name == "main" \
                or d.captures is not None or not d.body or d.metaparams or d.is_async:
            continue
        label = f"{sd.name + '.' if sd else ''}{d.name}@{d.span.line}"
        c2 = c
        owner = None
        if sd is not None:
            try:
                owner = resolve(A.TypeRef(sd.name), c) if not sd.metaparams else None
            except Unknown:
                owner = None
            c2 = Ctx(c.module, c.structs, c.aliases, c.traits, c.funcs, {**c.subst, "Self": owner} if owner else c.subst)
        vals = []  # (name, Ty) printed at entry and exit
        if owner is not None and d.self_convention in ("read", "mut", "var", "out", "deinit") and dumpable(owner):
            vals.append(("self", owner))
        ptrs = []  # (name, element Ty, count expression at entry or None, at exit or None)
        for p in d.params:
            try:
                ty = resolve(p.type, c2)
            except Unknown:
                continue
            if ty.kind == "ptr" and ty.args[0].kind in ("int", "bool"):
                ptrs.append((p.name, ty.args[0], init_count(d.specs.requires, p.name), init_count(d.specs.ensures, p.name)))
            elif dumpable(ty) and ty.kind != "span":
                vals.append((p.name, ty))
        try:
            rty = resolve(d.ret, c2)
        except Unknown:
            rty = None
        rets = returns_in(d.body)
        first = d.body[0].span
        ind = " " * first.col
        if any(not balanced(lines[r.span.line - 1][r.span.col:]) for r in rets):
            continue  # a return statement over several lines: not instrumented
        conv = {p.name: p.convention for p in d.params}
        conv["self"] = d.self_convention

        def block(indent: str, value: str | None, exit_: bool) -> list[str]:
            out = [f'{indent}print("{"M2V_EXIT" if exit_ else "M2V_ENTER"}", "{label}")']
            for name, ty in vals:
                if not exit_ and conv.get(name) == "out":
                    out.append(f'{indent}print("M2V", "-")')  # not initialized at entry
                    continue
                if exit_ and conv.get(name) == "deinit":
                    out.append(f'{indent}print("M2V", "-")')
                    continue
                out += dump(name, ty, indent, kk)
            for name, ety, at_entry, at_exit in ptrs:
                cnt = at_exit if exit_ else at_entry
                if cnt is None:
                    out.append(f'{indent}print("M2V", "-")')
                    continue
                kk[0] += 1
                out += [f'{indent}print("M2V", {cnt})', f"{indent}for m2v_q{kk[0]} in range({cnt}):",
                        f'{indent}    print("M2V", {name}[unsafe_offset=m2v_q{kk[0]}])']
            if exit_ and value is not None and rty is not None and dumpable(rty):
                out += dump(value, rty, indent, kk)
            return out
        ty_names = {n: t for n, t in vals}
        edits.append((first.line - 1, 0, block(ind, None, False)))
        for r in rets:
            ln = lines[r.span.line - 1]
            rind = " " * r.span.col
            if r.value is None:
                edits.append((r.span.line - 1, 1, block(rind, None, True) + [ln]))
            else:
                expr = ln[r.span.col + len("return"):].strip()
                rv = f"m2v_rv{kk[0]}"
                kk[0] += 1
                decl = f"var {rv}: {rty.mojo} = {expr}" if rty is not None else f"var {rv} = {expr}"
                edits.append((r.span.line - 1, 1, [f"{rind}{decl}"] + block(rind, rv, True)
                              + [f"{rind}return {rv}^"]))
        # falling off the end of the body (no return value)
        if d.ret is None:
            j = first.line - 1
            dind = len(ind)
            end = j
            while end + 1 < len(lines) and (not lines[end + 1].strip() or
                                             len(lines[end + 1]) - len(lines[end + 1].lstrip()) >= dind):
                end += 1
            while end > j and not lines[end].strip():
                end -= 1
            edits.append((end + 1, 0, block(ind, None, True)))
        infos[label] = (d, sd, owner, vals, rty)
        ptrs_of[label] = ptrs
    if not infos:
        return {**res, "outcome": "skip", "why": "no instrumentable functions"}
    for idx, cnt, new in sorted(edits, key=lambda e: (e[0], -e[1]), reverse=True):
        lines[idx:idx + cnt] = new
    d0 = os.path.join(OUT, "insitu__" + rel.replace("/", "__")[:-5])
    if os.path.exists(d0):
        shutil.rmtree(d0)
    os.makedirs(d0)
    prog = os.path.join(d0, "prog.mojo")
    open(prog, "w").write("\n".join(lines) + "\n")
    try:
        p = subprocess.run([find_tool("mojo", "MOJO"), "run", "-I", MOJO_LIB, prog], capture_output=True, text=True,
                           timeout=180, preexec_fn=limit_memory)
        out, code, err = p.stdout, p.returncode, p.stderr
    except subprocess.TimeoutExpired:
        return {**res, "outcome": "TIMEOUT"}
    if code != 0 and re.search(r"\.mojo:\d+:\d+: error:", err):
        return {**res, "outcome": "harness", "why": err[-1500:]}
    # pair entries and exits as a call stack; an exit that skips entries means those calls raised
    stack, calls = [], []
    cur = None
    for ln in out.split("\n"):
        if ln.startswith("M2V_ENTER "):
            cur = {"label": ln.split(" ", 1)[1], "pre": [], "post": [], "kind": None}
            stack.append(cur)
        elif ln.startswith("M2V_EXIT "):
            lab = ln.split(" ", 1)[1]
            while stack and stack[-1]["label"] != lab:
                x = stack.pop()
                x["kind"] = "raised"
                calls.append(x)
            if stack:
                cur = stack.pop()
                cur["kind"] = "ret"
                calls.append(cur)
        elif ln.startswith("M2V ") and cur is not None:
            (cur["post"] if cur["kind"] == "ret" else cur["pre"]).append(ln[4:])
    for x in stack:
        x["kind"] = "raised" if code == 0 else "crashed"
        calls.append(x)
    deep = recursive_functions(m)
    checked = unchecked = discarded = 0
    violations, run = [], {}
    for call in calls:
        d, sd, owner, vals, rty = infos[call["label"]]
        try:
            pre, post = {}, {}
            if sd is not None:
                pre["Self"] = post["Self"] = TypeName(sd.name)
            toks, ptoks = list(call["pre"]), list(call["post"])
            for name, ty in vals:
                if toks and toks[0] == "-":
                    toks.pop(0)
                    pre[name] = U
                else:
                    pre[name] = parse(toks, ty)
                if call["kind"] == "ret":
                    if ptoks and ptoks[0] == "-":
                        ptoks.pop(0)
                        post[name] = U
                    else:
                        post[name] = parse(ptoks, ty)
            for name, ety, _, _ in ptrs_of[call["label"]]:
                for tk, env_ in ((toks, pre), (ptoks, post)):
                    if env_ is post and call["kind"] != "ret":
                        continue
                    if tk and tk[0] == "-":
                        tk.pop(0)
                        env_[name] = U
                    else:
                        cnt = int(tk.pop(0))
                        env_[name] = PtrVal([parse(tk, ety) for _ in range(cnt)])
            result = parse(ptoks, rty) if call["kind"] == "ret" and ptoks and rty is not None else U
        except (IndexError, ValueError, Unknown):
            unchecked += 1
            continue
        for p in d.params:
            pre.setdefault(p.name, U)
            post.setdefault(p.name, U)
        if not all(ev.decide(q, pre, None) is True for q in d.specs.requires):
            discarded += 1  # @requires not decidable on the printed values (ghost arguments)
            if d.specs.requires:
                pass
        if call["kind"] == "crashed":
            if d.name not in deep and "partial" not in d.specs.flags and code > 0:
                violations.append({"function": call["label"], "input": repr(pre)[:300],
                                   "clause": "crashed (verified code aborted)", "stderr": err[-400:]})
            continue
        run.setdefault(call["label"], 0)
        decided0 = checked
        env = dict(post)
        env["result"] = result
        if d.self_convention == "out":
            env["self"] = post.get("self", U)
        clauses = [q for q in d.specs.ensures] if call["kind"] == "ret" else []
        for q in d.specs.raises_if:
            v = ev.decide(q, pre, None)
            if v is None:
                unchecked += 1
            elif v != (call["kind"] == "raised"):
                violations.append({"function": call["label"], "input": repr(pre)[:300], "clause": "raises_if"})
            else:
                checked += 1
        for q in clauses:
            v = ev.decide(q, env, pre)
            if v is None:
                unchecked += 1
            elif v:
                checked += 1
            else:
                violations.append({"function": call["label"], "input": repr(pre)[:300],
                                   "clause": f"ensures at {q.span.line}:{q.span.col}", "post": repr(post)[:300],
                                   "result": repr(result)[:200]})
        run[call["label"]] += checked - decided0
    res.update({"functions": len(infos), "samples": len(calls), "checked": checked, "unchecked": unchecked,
                "run": run})
    if violations:
        return {**res, "outcome": "VIOLATION", "violations": violations[:5]}
    shutil.rmtree(d0)
    return {**res, "outcome": "ok"}


def corpus(only: list[str]) -> list[str]:
    files = sorted(glob.glob(os.path.join(ROOT, "tests", "pass", "*.mojo")) +
                   glob.glob(os.path.join(ROOT, "tests", "diff", "*.mojo")))
    res = os.path.join(ROOT, "out", "verus_port_results.json")
    if os.path.exists(res):
        for r in json.load(open(res)):
            if r["expect"] == "ok" and r["got"] == "ok" and r["ok"]:
                files.append(os.path.join(ROOT, "tests", "verus_port", r["file"]))
    return [f for f in files if not only or any(o in f for o in only)]


def main() -> int:
    # recursive spec functions (`fib`, `triangle`) recurse deeply in the evaluator: a deep Python stack
    import threading
    sys.setrecursionlimit(200000)
    threading.stack_size(512 << 20)
    args = sys.argv[1:]
    jobs, samples, resume = 2, 30, False
    while args and args[0] in ("-j", "--samples", "--resume"):
        if args[0] == "--resume":
            resume, args = True, args[1:]
            continue
        if args[0] == "-j":
            jobs = int(args[1])
        else:
            samples = int(args[1])
        args = args[2:]
    files = corpus(args)
    os.makedirs(OUT, exist_ok=True)
    results = []
    if resume and os.path.exists(RESULTS):  # continue an interrupted run: files with both results are done
        seen: dict[str, list] = {}
        for line in open(RESULTS):
            r = json.loads(line)
            seen.setdefault(r["file"], []).append(r)
        done = {f for f, rs in seen.items() if len(rs) >= 2}
        results = [r for f in done for r in seen[f]]
        files = [f for f in files if os.path.relpath(f, ROOT) not in done]
        with open(RESULTS, "w") as fh:
            for r in results:
                fh.write(json.dumps(r) + "\n")
    elif os.path.exists(RESULTS):
        os.remove(RESULTS)

    def one(f: str) -> list[dict]:
        out = []
        for fn in (run_file, insitu_file):
            try:
                out.append(fn(f, samples) if fn is run_file else fn(f))
            except Exception:  # noqa: BLE001
                out.append({"file": os.path.relpath(f, ROOT), "mode": fn.__name__, "outcome": "CRASH",
                            "why": traceback.format_exc()[-1500:]})
        return out
    with concurrent.futures.ThreadPoolExecutor(jobs) as ex:
        for rs in ex.map(one, files):
            for r in rs:
                results.append(r)
                with open(RESULTS, "a") as fh:
                    fh.write(json.dumps(r) + "\n")
                if r["outcome"] not in ("ok", "skip"):
                    print(f"{r['outcome']} {r.get('mode', 'random')} {r['file']}: "
                          f"{r.get('violations', r.get('why', ''))}"[:600], flush=True)
    summary(results)
    return int(not any(r.get("checked") for r in results) or
               any(r["outcome"] in {"VIOLATION", "CRASH", "TIMEOUT"} for r in results))


def summary(results: list[dict]) -> None:
    counts: dict[str, int] = {}
    for r in results:
        counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    def key(r, k):
        return f"{r['file']}:{k.split('@')[0].split('[')[0]}"
    ran = {key(r, k) for r in results for k in r.get("run", {})}
    decided = {key(r, k) for r in results for k, n in r.get("run", {}).items() if n > 0}
    insitu = {key(r, k) for r in results if r.get("mode") == "insitu" for k, n in r.get("run", {}).items() if n > 0}
    rnd = {key(r, k) for r in results if r.get("mode") != "insitu" for k, n in r.get("run", {}).items() if n > 0}
    print(f"functions run: {len(ran)}; with at least one decided clause check: {len(decided)} "
          f"({len(rnd)} on generated inputs, {len(insitu)} on the program's own calls); "
          f"run but every clause unknown: {sorted(ran - decided)}")
    sm = sum(r.get("samples", 0) for r in results)
    ck = sum(r.get("checked", 0) for r in results)
    uc = sum(r.get("unchecked", 0) for r in results)
    dc = sum(r.get("discarded", 0) for r in results)
    print(f"{len(results)} files: {counts}; {len(decided)} functions checked on {sm} inputs ({dc} discarded); "
          f"{ck} clause checks passed, {uc} unchecked (unknown to the evaluator)")
    sk: dict[str, int] = {}
    for r in results:
        for k, v in r.get("skipped_functions", {}).items():
            sk[k] = sk.get(k, 0) + v
        for x in r.get("no_inputs", []):
            k = "no inputs: " + x.split(": ", 1)[-1]
            sk[k] = sk.get(k, 0) + 1
    for k, v in sorted(sk.items(), key=lambda x: -x[1])[:25]:
        print(f"  not checked x{v}: {k}")
    for k, v in sorted(UNKNOWN_WHY.items(), key=lambda x: -x[1])[:15]:
        print(f"  unknown x{v}: {k}")


if __name__ == "__main__":
    sys.exit(main())
