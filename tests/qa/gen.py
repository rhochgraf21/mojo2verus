#!/usr/bin/env python3
"""Random Mojo program generator for differential testing (Csmith-style, much smaller).

`generate(seed, features)` returns a well-typed Mojo program inside mojo2verus's supported subset. Every
intermediate value is printed with a label, so a divergence between `mojo run` and the compiled translation points
at the construct. Programs are meant to run with `--wrapping` (Mojo's wrapping integer semantics everywhere), so
no arithmetic overflow is undefined. The generator avoids the remaining undefined or unmodeled behavior by
construction:
- divisors are forced odd (`d | 1`), so never zero; signed divisors also have bit 1 cleared (`(d & -3) | 1`), so
  never -1 (Mojo's `MIN // -1` and `MIN % -1` give context-dependent results, see docs/semantics-facts.md)
- List indices are reduced modulo a known positive length (`i % len(xs)`, Mojo's floor modulo is non-negative)
- shift amounts are masked below the bit width
- `Optional.value()`, `Variant[T]`, Dict lookups and byte slices are guarded or use statically known values

Each program is built from feature generators (`FEATURES`, with inclusion probabilities); the ones used are
listed in the program's `# features:` header line. `python3 gen.py SEED [feature,...]` prints one program.
"""

from __future__ import annotations

import random

INTS = {"Int8": 8, "Int16": 16, "Int32": 32, "Int64": 64, "UInt8": 8, "UInt16": 16, "UInt32": 32, "UInt64": 64,
        "Int": 64, "Int128": 128, "UInt128": 128}
SIGNED = {"Int8", "Int16", "Int32", "Int64", "Int", "Int128"}
DTYPES = {"Int8": "int8", "Int16": "int16", "Int32": "int32", "Int64": "int64", "UInt8": "uint8",
          "UInt16": "uint16", "UInt32": "uint32", "UInt64": "uint64"}

# feature -> probability that a program includes it
FEATURES = {
    "scalar": 0.9, "loops": 0.6, "bools": 0.5, "funcs": 0.6, "args": 0.4, "recursion": 0.3, "errors": 0.4,
    "optional": 0.4, "match": 0.4, "variant": 0.3, "tuples": 0.3, "array": 0.3, "structs": 0.5,
    "generics": 0.3, "traits": 0.3, "closures": 0.3, "simd": 0.4, "lists": 0.6, "comprehension": 0.3,
    "sets": 0.3, "dicts": 0.4, "spans": 0.3, "strings": 0.5, "iterators": 0.2,
    "async_": 0.3, "tasks": 0.3, "pointers": 0.3, "untracked": 0.3,
}


def bounds(t: str) -> tuple[int, int]:
    b = INTS[t]
    return (-(1 << (b - 1)), (1 << (b - 1)) - 1) if t in SIGNED else (0, (1 << b) - 1)


class Gen:
    def __init__(self, seed: int, strict: bool = False, arith: bool = False):
        self.r = random.Random(seed)
        # arith: no bitwise operators and literal divisors, so Verus can compute every value without bit-vector
        # reasoning (tests/qa/prove_fuzz.py)
        self.arith = arith
        self.strict = strict  # for strict (non-wrapping) translation: mostly small values, so overflow is rare
        self.lines: list[str] = []
        self.top: list[str] = []  # top-level definitions
        self.imports: set[str] = set()
        self.ind = 1
        self.n = 0
        self.vars: list[tuple[str, str]] = []  # (name, type) of mutable scalar integer locals in scope
        self.ro: list[tuple[str, str]] = []  # read-only ones (loop variables)
        self.ints = [t for t in INTS if self.r.random() < 0.8] or ["Int"]  # this program's integer types

    def fresh(self, p: str) -> str:
        self.n += 1
        return f"{p}{self.n}"

    def emit(self, s: str) -> None:
        self.lines.append("    " * self.ind + s)

    def block(self, lines: list[str]) -> None:
        for ln in lines:
            self.emit(ln)

    def deftop(self, lines: list[str]) -> None:
        self.top += lines + ["", ""]

    def pick(self, xs):
        return self.r.choice(xs)

    def ity(self) -> str:
        return self.pick(self.ints)

    # ---- scalar expressions
    def lit(self, t: str) -> str:
        lo, hi = bounds(t)
        v = self.pick([lo, hi, 0, 1, -1 if lo < 0 else 2, lo + 1, hi - 1, self.r.randint(lo, hi),
                       self.r.randint(-5 if lo < 0 else 0, 5)])
        if self.strict and self.r.random() < 0.9:
            v = self.r.randint(-5 if lo < 0 else 0, 5)
        v = max(lo, min(hi, v))
        if t == "Int":
            if self.r.random() < 0.6:  # a run-time Int: literal-only expressions are exact (IntLiteral) in Mojo
                return f"Int({v})"
            return str(v) if v >= 0 else f"({v})"
        return f"{t}({v})"

    def lit_small(self, t: str) -> str:
        v = self.r.randint(0, 3)
        return f"Int({v})" if t == "Int" else f"{t}({v})"

    def small(self) -> int:
        return self.r.randint(-9, 9)

    def atom(self, t: str) -> str:
        scope = self.vars + self.ro
        same = [v for v, vt in scope if vt == t]
        if same and self.r.random() < 0.6:
            return self.pick(same)
        if scope and self.r.random() < 0.25:
            v, _ = self.pick(scope)
            return f"{t}({v})"  # a conversion between widths (wraps)
        return self.lit(t)

    def one(self, t: str) -> str:
        return "1" if t == "Int" else f"{t}(1)"

    def divisor(self, t: str, b: str) -> str:
        if self.arith:
            d = self.pick([2, 3, 7, -2, -3, -7] if t in SIGNED else [1, 2, 3, 7])
            return f"Int({d})" if t == "Int" else f"{t}({d})"
        if t in SIGNED:
            m3 = "-3" if t == "Int" else f"{t}(-3)"
            return f"(({b} & {m3}) | {self.one(t)})"
        return f"({b} | {self.one(t)})"

    def expr(self, t: str, depth: int = 0) -> str:
        if depth > 2 or self.r.random() < 0.3:
            return self.atom(t)
        a, b = self.expr(t, depth + 1), self.expr(t, depth + 1)
        op = self.pick(["+", "-", "*", "//", "%", "&", "|", "^", "<<", ">>", "neg", "~", "min", "max", "abs"])
        if self.arith and op in ("&", "|", "^", "<<", ">>", "~"):
            op = self.pick(["+", "-", "*", "min", "max"])
        if self.strict:  # keep values small: no `-` on unsigned values, `*` only by a small literal, no `<<`
            if t not in SIGNED and op in ("-", "neg"):
                op = "|"
            if op == "*":
                b = self.lit_small(t)
            if op == "<<":
                op = ">>"
        if op in ("//", "%"):
            return f"({a} {op} {self.divisor(t, b)})"
        if op in ("<<", ">>"):
            return f"({a} {op} ({b} & {t}({INTS[t] - 1})))"
        if op == "neg":
            return f"(-{a})" if t in SIGNED else f"(~{a})"
        if op == "~":
            return f"(~{a})"
        if op in ("min", "max"):
            return f"{op}({a}, {b})"
        if op == "abs":
            return f"abs({a})" if t in SIGNED else a
        return f"({a} {op} {b})"

    def iexpr(self, depth: int = 1) -> str:
        return self.expr("Int", depth)

    def cond(self, depth: int = 0) -> str:
        t = self.ity()
        a, b = self.expr(t, 1), self.expr(t, 1)
        c = f"({a} {self.pick(['<', '<=', '>', '>=', '==', '!='])} {b})"
        r = self.r.random()
        if r < 0.15 and depth < 2:
            c = f"(not {c})"
        elif r < 0.4 and depth < 2:
            c2 = self.cond(depth + 1) if self.r.random() < 0.6 else self.pick(["True", "False"])
            c = f"({c} {self.pick(['and', 'or'])} {c2})"
        return c

    # ---- scalar statements (feature "scalar", "loops")
    def stmt(self, depth: int = 0, loops: bool = True) -> None:
        kinds = ["decl", "decl", "assign", "aug", "if", "print", "cast"]
        if loops:
            kinds += ["for", "for", "while", "range_step"]
        if depth >= 2:
            kinds = ["decl", "assign", "aug", "print"]
        k = self.pick(kinds)
        if k == "decl" or not self.vars:
            t = self.ity()
            v = self.fresh("v")
            self.emit(f"var {v}: {t} = {self.expr(t)}")
            self.emit(f"print(\"{v}\", {v})")
            self.vars.append((v, t))
        elif k == "assign":
            v, t = self.pick(self.vars)
            self.emit(f"{v} = {self.expr(t)}")
            self.emit(f"print(\"{v}\", {v})")
        elif k == "aug":
            v, t = self.pick(self.vars)
            op = self.pick(["+=", "-=", "*=", "^=", "|=", "&=", "//=", "%=", "<<=", ">>="])
            if self.arith:
                op = self.pick(["+=", "-=", "*=", "//=", "%="])
            if self.strict and op in ("-=", "*=", "<<=", "+="):
                op = self.pick(["^=", "|=", "&=", ">>="])  # accumulating updates overflow quickly
            if op in ("//=", "%="):
                self.emit(f"{v} {op} {self.divisor(t, self.expr(t, 2))}")
            elif op in ("<<=", ">>="):
                self.emit(f"{v} {op} ({self.expr(t, 2)} & {t}({INTS[t] - 1}))")
            else:
                self.emit(f"{v} {op} {self.expr(t, 1)}")
            self.emit(f"print(\"{v}\", {v})")
        elif k == "cast":
            v, _ = self.pick(self.vars)
            t2 = self.ity()
            self.emit(f"print(\"cast {t2}\", {t2}({v}), Int({v}), UInt8({v}), Int128({v}))")
        elif k == "print":
            self.emit(f"print(\"c\", {self.cond()})")
        elif k == "if":
            saved = list(self.vars)
            self.emit(f"if {self.cond()}:")
            self.sub(depth, loops, 1, 3)
            self.vars = list(saved)
            if self.r.random() < 0.4:
                self.emit(f"elif {self.cond()}:")
                self.sub(depth, loops, 1, 2)
                self.vars = list(saved)
            if self.r.random() < 0.7:
                self.emit("else:")
                self.sub(depth, loops, 1, 2)
            self.vars = saved
        elif k == "for":
            saved, saved_ro = list(self.vars), list(self.ro)
            i = self.fresh("i")
            self.emit(f"for {i} in range({self.r.randint(0, 4)}):")
            self.ro.append((i, "Int"))
            self.ind += 1
            self.loop_body(depth, i)
            self.ind -= 1
            self.vars, self.ro = saved, saved_ro  # (no `else`: Mojo 1.2 drops it on range loops, see fuzz.py)
        elif k == "range_step":
            saved, saved_ro = list(self.vars), list(self.ro)
            i = self.fresh("i")
            if self.r.random() < 0.5:
                step = self.pick([-3, -2, -1, 2, 3])
                a, b = self.r.randint(-6, 6), self.r.randint(-6, 6)
                self.emit(f"for {i} in range({a}, {b}, {step}):")
            else:
                st = self.fresh("st")
                self.emit(f"var {st} = (Int({self.atom(self.ity())}) & 3) + 1")
                self.emit(f"for {i} in range({self.r.randint(-3, 2)}, {self.r.randint(0, 9)}, {st}):")
            self.ro.append((i, "Int"))
            self.ind += 1
            self.emit(f"print(\"step\", {i})")
            self.loop_body(depth, i)
            self.ind -= 1
            self.vars, self.ro = saved, saved_ro
        elif k == "while":
            saved, saved_ro = list(self.vars), list(self.ro)
            c = self.fresh("w")
            self.emit(f"var {c} = 0")
            self.emit(f"while {c} < {self.r.randint(0, 4)}:")
            self.ro.append((c, "Int"))
            self.ind += 1
            self.emit(f"{c} += 1")
            self.loop_body(depth, c)
            self.ind -= 1
            self.emit(f"print(\"while-end\", {c})")
            self.vars, self.ro = saved, saved_ro

    def sub(self, depth: int, loops: bool, lo: int, hi: int) -> None:
        self.ind += 1
        for _ in range(self.r.randint(lo, hi)):
            self.stmt(depth + 1, loops)
        self.ind -= 1

    def loop_body(self, depth: int, i: str) -> None:
        for _ in range(self.r.randint(1, 3)):
            self.stmt(depth + 1)
        if self.r.random() < 0.4:
            self.emit(f"if {i} == {self.r.randint(0, 3)}:")
            self.emit(f"    {self.pick(['break', 'continue'])}")

    def f_scalar(self) -> None:
        for _ in range(self.r.randint(3, 8)):
            self.stmt(loops=False)

    def f_loops(self) -> None:
        for _ in range(self.r.randint(2, 4)):
            self.stmt()
        # nested loops with an early exit from the inner one
        i, j, acc = self.fresh("i"), self.fresh("j"), self.fresh("acc")
        self.block([f"var {acc} = 0", f"for {i} in range({self.r.randint(1, 4)}):",
                    f"    for {j} in range({self.r.randint(1, 4)}):",
                    f"        if {j} > {i} + {self.r.randint(-1, 2)}:",
                    f"            {self.pick(['break', 'continue'])}",
                    f"        {acc} = {acc} * 3 + {i} - {j}",
                    f"    print(\"nest\", {i}, {acc})"])

    def f_bools(self) -> None:
        bs = []
        for _ in range(self.r.randint(2, 4)):
            b = self.fresh("b")
            self.emit(f"var {b}: Bool = {self.cond()}")
            bs.append(b)
        for _ in range(self.r.randint(2, 5)):
            a, b = self.pick(bs), self.pick(bs)
            e = self.pick([f"{a} and not {b}", f"{a} or {b}", f"{a} != {b}", f"{a} == {b}",
                           f"({a} and {b}) or not {a}", f"{a} ^ {b}", f"{a} & {b}", f"{a} | {b}"])
            self.emit(f"{self.pick(bs)} = {e}")
        self.emit(f"print(\"bools\", {', '.join(bs)}, Int({bs[0]}))")
        self.emit(f"print(\"sel\", 5 if {bs[0]} else -5)")

    # ---- functions
    def f_funcs(self) -> None:
        for _ in range(self.r.randint(1, 2)):
            t = self.ity()
            name = self.fresh("f")
            body = Gen(self.r.randint(0, 10 ** 9), self.strict, self.arith)
            body.ints = self.ints
            body.vars = [("x", t), ("y", t)]
            for _ in range(self.r.randint(1, 4)):
                k = body.pick(["decl", "assign", "aug", "if", "loop"])
                if k == "decl":
                    v = body.fresh("w")
                    body.emit(f"var {v}: {t} = {body.expr(t)}")
                    body.vars.append((v, t))
                elif k == "if":
                    body.emit(f"if {body.cond()}:")
                    body.emit(f"    x = {body.expr(t, 1)}")
                    if body.r.random() < 0.4:
                        body.emit(f"    return {body.expr(t, 1)}")
                elif k == "loop":
                    i = body.fresh("i")
                    body.emit(f"for {i} in range({body.r.randint(0, 3)}):")
                    body.emit(f"    y = {body.expr(t, 1)} + {t}({i})")
                else:
                    v, _ = body.pick([vv for vv in body.vars if vv[1] == t])
                    body.emit(f"{v} = {body.expr(t)}")
            body.emit(f"return {body.expr(t)}")
            self.deftop([f"def {name}(var x: {t}, var y: {t}) -> {t}:"] + body.lines)
            for _ in range(self.r.randint(1, 2)):
                self.emit(f"print(\"{name}\", {name}({self.expr(t, 1)}, {self.expr(t, 1)}))")

    def f_args(self) -> None:
        t = self.ity()
        m, o, d, g = self.fresh("mutf"), self.fresh("outf"), self.fresh("dflt"), self.fresh("ov")
        self.deftop([f"def {m}(mut a: {t}, b: {t}):", f"    a = (a ^ b) + {self.lit(t)}",
                     f"    if a > b:", f"        a = a - b"])
        self.deftop([f"def {o}(x: {t}, out r: {t}):", f"    r = x * {self.lit(t)} + {self.lit(t)}"])
        self.deftop([f"def {d}(a: Int, /, b: Int = {self.small()}, *, c: Int = {self.small()}) -> Int:",
                     "    return a * 100 + b * 10 + c"])
        self.deftop([f"def {g}(a: Int) -> Int:", "    return a + 1"])
        self.deftop([f"def {g}(a: Int, b: Int) -> Int:", "    return a * b"])
        self.deftop([f"def {g}(a: Bool) -> Int:", "    return 7 if a else -7"])
        v = self.fresh("v")
        self.emit(f"var {v}: {t} = {self.expr(t, 1)}")
        self.emit(f"{m}({v}, {self.expr(t, 1)})")
        self.emit(f"print(\"mut\", {v})")
        self.emit(f"print(\"out\", {o}({v}))")
        a = self.small()
        self.emit(f"print(\"dflt\", {d}({a}), {d}({a}, {self.small()}), {d}({a}, c={self.small()}), "
                  f"{d}({a}, b={self.small()}, c={self.small()}))")
        self.emit(f"print(\"ov\", {g}({self.iexpr()}), {g}({self.small()}, {self.small()}), {g}({self.cond()}))")
        sw1, sw2 = self.fresh("p"), self.fresh("q")
        self.emit(f"var {sw1} = {self.small()}")
        self.emit(f"var {sw2} = {self.small()}")
        self.emit(f"{sw1}, {sw2} = {sw2}, {sw1} * 2")
        self.emit(f"print(\"swap\", {sw1}, {sw2})")

    def f_recursion(self) -> None:
        f, g = self.fresh("rec"), self.fresh("fib")
        k = self.r.randint(2, 5)
        self.deftop([f"def {f}(n: Int, acc: Int) -> Int:", "    if n <= 0:", "        return acc",
                     f"    return {f}(n - 1, acc * {k} + n)"])
        self.deftop([f"def {g}(n: Int) -> Int:", "    if n < 2:", "        return n",
                     f"    return {g}(n - 1) + {g}(n - 2)"])
        for _ in range(self.r.randint(1, 3)):
            self.emit(f"print(\"rec\", {f}({self.r.randint(-1, 8)}, {self.small()}), {g}({self.r.randint(0, 12)}))")

    # ---- errors
    def f_errors(self) -> None:
        may, run, rr = self.fresh("may"), self.fresh("run"), self.fresh("rer")
        th = self.r.randint(-3, 3)
        self.deftop([f"def {may}(x: Int) raises -> Int:", f"    if x < {th}:", f"        raise \"low {may}\"",
                     f"    if x == {th + 2}:", "        raise Error(\"two\")", "    return x * 3"])
        ret_in_try = self.r.randint(-3, 5)
        handler_ret = self.r.random() < 0.5
        lines = [f"def {run}(x: Int) -> Int:", "    try:", "        print(\"body\", x)",
                 f"        var y = {may}(x)", "        print(\"got\", y)",
                 f"        if x == {ret_in_try}:", "            return 100", "    except e:",
                 "        print(\"handler\", e)"]
        if handler_ret:
            lines.append("        return -1")
        if self.r.random() < 0.7:
            lines += ["    else:", "        print(\"else\")"]
        if self.r.random() < 0.8:
            lines += ["    finally:", "        print(\"finally\", x)"]
        lines += ["    print(\"after\")", "    return x"]
        self.deftop(lines)
        self.deftop([f"def {rr}(x: Int) raises -> Int:", "    try:", f"        return {may}(x) + 1",
                     "    except e:", "        print(\"log\", e)", "        raise e", "    finally:",
                     "        print(\"cleanup\")"])
        i = self.fresh("i")
        self.emit(f"for {i} in range({self.r.randint(-4, -1)}, {self.r.randint(2, 6)}):")
        self.emit(f"    print(\"run\", {run}({i}))")
        self.emit("try:")
        self.emit(f"    print(\"rer\", {rr}({self.r.randint(-5, 5)}))")
        self.emit(f"    print(\"rer\", {rr}({self.r.randint(-5, 5)}))")
        self.emit("except e:")
        self.emit("    print(\"outer\", e)")
        # a loop whose body raises and is caught, with break/continue through finally
        j = self.fresh("j")
        self.block([f"for {j} in range(5):", "    try:", f"        if {j} == {self.r.randint(0, 4)}:",
                    f"            {self.pick(['break', 'continue'])}", f"        print(\"try\", {j}, {may}({j} - 2))",
                    "    except e:", f"        print(\"caught\", {j}, e)", "    finally:",
                    f"        print(\"fin\", {j})"])
        if self.r.random() < 0.15:
            self.uncaught = f"_ = {may}({th - 10})"

    # ---- Optional / match / Variant
    def f_optional(self) -> None:
        f = self.fresh("opt")
        th = self.small()
        self.deftop([f"def {f}(x: Int) -> Optional[Int]:", f"    if x > {th}:", "        return x * 2",
                     "    return None"])
        for _ in range(self.r.randint(1, 3)):
            o = self.fresh("o")
            self.emit(f"var {o} = {f}({self.pick([str(self.small()), self.iexpr()])})")
            self.emit(f"print(\"opt\", {o} is None, {o} is not None, {o}.or_else(-7))")
            self.emit(f"if {o}:")
            self.emit(f"    print(\"val\", {o}.value())")
            if self.r.random() < 0.5:
                self.emit(f"{o} = {self.pick(['None', str(self.small())])}")
                self.emit(f"print(\"opt2\", {o}.or_else(-8))")

    def f_match(self) -> None:
        e = self.fresh("m")
        self.emit(f"var {e} = Int({self.atom(self.ity())}) % 5")
        cases = sorted(set(self.r.randint(0, 4) for _ in range(3)))
        self.emit(f"match {e}:")
        self.emit(f"    case {cases[0]}:")
        self.emit(f"        print(\"case\", {cases[0]})")
        if len(cases) > 1:
            self.emit(f"    case {' | '.join(map(str, cases[1:]))}:")
            self.emit(f"        print(\"case-or\", {e})")
        self.emit("    case _:")
        self.emit(f"        print(\"case-any\", {e})")
        b = self.fresh("mb")
        self.emit(f"var {b} = {self.cond()}")
        self.block([f"match {b}:", "    case True:", "        print(\"mt\")", "    case False:",
                    "        print(\"mf\")"])
        o = self.fresh("mo")
        self.emit(f"var {o}: Optional[Int] = {self.pick(['None', str(self.small()), self.iexpr()])}")
        g = self.small()
        self.block([f"match {o}:", f"    case .Some(v) if v > {g}:", "        print(\"big\", v)",
                    "    case .Some(v):", "        print(\"some\", v)", "    case .None:",
                    "        print(\"none\")"])

    def f_variant(self) -> None:
        self.imports.add("from std.utils import Variant")
        v, w = self.fresh("va"), self.fresh("vb")
        self.emit(f"var {v}: Variant[Int, Bool] = {self.pick([str(self.small()), 'True', 'False'])}")
        self.emit(f"var {w} = Variant[Int, Bool]({self.pick([str(self.small()), 'True'])})")
        for _ in range(self.r.randint(2, 4)):
            k = self.pick(["show", "set", "eq", "assign"])
            if k == "show":
                x = self.pick([v, w])
                self.block([f"if {x}.isa[Int]():", f"    print(\"vint\", {x}[Int])", "else:",
                            f"    print(\"vbool\", {x}[Bool])"])
            elif k == "set":
                x = self.pick([v, w])
                if self.r.random() < 0.5:
                    self.emit(f"{x}.set[Bool]({self.cond()})")
                else:
                    self.emit(f"{x}.set[Int]({self.iexpr()})")
            elif k == "eq":
                self.emit(f"print(\"veq\", {v} == {w}, {v} != {w}, {v}.isa[Bool]())")
            else:
                self.emit(f"{self.pick([v, w])} = {self.small()}")

    # ---- tuples, arrays
    def f_tuples(self) -> None:
        t = self.fresh("t")
        self.emit(f"var {t}: Tuple[Int, Bool] = ({self.iexpr()}, {self.cond()})")
        self.emit(f"print(\"tup\", {t}[0], {t}[1])")
        f = self.fresh("pair")
        self.deftop([f"def {f}(a: Int, b: Int) -> Tuple[Int, Int]:", "    return (a + b, a - b)"])
        s, d = self.fresh("s"), self.fresh("d")
        self.emit(f"var {s}, {d} = {f}({self.iexpr()}, {self.small()})")
        self.emit(f"{s}, {d} = {d}, {s}")
        self.emit(f"print(\"tup2\", {s}, {d})")

    def f_array(self) -> None:
        n = self.r.randint(1, 5)
        a = self.fresh("arr")
        self.emit(f"var {a}: Array[Int, {n}] = [{', '.join(str(self.small()) for _ in range(n))}]")
        for _ in range(self.r.randint(1, 3)):
            self.emit(f"{a}[{self.iexpr()} % {n}] = {self.iexpr()}")
        self.emit(f"print(\"arr\", len({a}), {a}[0], {a}[{n - 1}])")
        self.emit(f"for x in {a}:")
        self.emit("    print(\"ax\", x)")

    # ---- structs, traits, generics
    def f_structs(self) -> None:
        name = self.fresh("S")
        fts = [self.ity() for _ in range(self.r.randint(2, 4))]
        fs = [f"f{i}" for i in range(len(fts))]
        args = ", ".join(f"{f}: {t}" for f, t in zip(fs, fts))
        lines = [f"struct {name}(Copyable):"] + [f"    var {f}: {t}" for f, t in zip(fs, fts)] + [""]
        lines += [f"    def __init__(out self, {args}):"] + [f"        self.{f} = {f}" for f in fs] + [""]
        lines += ["    def __init__(out self, v: Int):"]
        lines += [f"        self.{f} = {t}(v * {self.r.randint(1, 7)} + {i})" for i, (f, t) in enumerate(zip(fs, fts))]
        lines += ["", f"    def bump(mut self, d: {fts[0]}):", f"        self.{fs[0]} += d",
                  f"        self.{fs[-1]} = self.{fs[-1]} ^ {fts[-1]}(self.{fs[0]})", "",
                  "    def total(self) -> Int:", "        return " + " + ".join(f"Int(self.{f})" for f in fs), "",
                  "    @staticmethod", "    def zero() -> Self:", "        return Self(0)", "",
                  "    def __eq__(self, other: Self) -> Bool:",
                  "        return " + " and ".join(f"self.{f} == other.{f}" for f in fs)]
        self.deftop(lines)
        a, b, c = self.fresh("sa"), self.fresh("sb"), self.fresh("sc")
        self.emit(f"var {a} = {name}({', '.join(self.expr(t, 2) for t in fts)})")
        self.emit(f"var {b} = {name}({self.iexpr()})")
        self.emit(f"print(\"st\", {', '.join(f'{a}.{f}' for f in fs)}, {b}.total(), {a} == {b})")
        self.emit(f"var {c} = {a}.copy()")
        self.emit(f"{c}.bump({self.expr(fts[0], 1)})")
        self.emit(f"print(\"copy\", {a}.total(), {c}.total(), {a} == {c}, {c} == {c}.copy())")
        if self.r.random() < 0.5:
            d = self.fresh("sd")
            self.emit(f"var {d} = {c}^")
            self.emit(f"{d}.{fs[0]} = {self.expr(fts[0], 1)}")
            self.emit(f"print(\"moved\", {d}.total(), {name}.zero().total())")
        if self.r.random() < 0.5:
            ps = self.fresh("ps")
            self.emit(f"var {ps}: List[{name}] = [{name}({self.small()}), {name}({self.small()})]")
            self.emit(f"{ps}.append({b}.copy())")
            self.emit(f"{ps}[{self.iexpr()} % len({ps})].bump({self.expr(fts[0], 1)})")
            self.emit(f"for p in {ps}:")
            self.emit("    print(\"ps\", p.total())")
        if self.r.random() < 0.4:
            self.emit(f"match {a}:")
            self.emit(f"    case {name}({fs[0]}=var x, {fs[1]}=y):")
            self.emit("        x += 1")
            self.emit("        print(\"pat\", x, y)")

    def f_traits(self) -> None:
        tr, s1, s2, h = self.fresh("Tr"), self.fresh("A"), self.fresh("B"), self.fresh("use")
        k1, k2 = self.small(), self.small()
        self.deftop([f"trait {tr}:", "    def val(self) -> Int:", "        ...", "",
                     "    def twice(self) -> Int:", f"        return self.val() * 2 + {k1}"])
        self.deftop(["@fieldwise_init", f"struct {s1}({tr}, Copyable):", "    var n: Int", "",
                     "    def val(self) -> Int:", f"        return self.n + {k2}"])
        self.deftop(["@fieldwise_init", f"struct {s2}({tr}, Copyable):", "    var a: Int", "    var b: Int", "",
                     "    def val(self) -> Int:", "        return self.a * self.b", "",
                     "    def twice(self) -> Int:", "        return self.a - self.b"])
        self.deftop([f"def {h}[T: {tr}](t: T) -> Int:", "    return t.val() + t.twice() * 10"])
        self.emit(f"print(\"trait\", {h}({s1}({self.iexpr()})), {h}({s2}({self.small()}, {self.small()})))")

    def f_generics(self) -> None:
        g, idt, bx = self.fresh("rep"), self.fresh("ident"), self.fresh("Box")
        k = self.r.randint(0, 3)
        self.deftop([f"def {g}[n: Int](x: Int) -> Int:", "    var s = x", "    comptime for i in range(n):",
                     "        s = s * 2 + i", f"    comptime if n > {k}:", "        s += 1000", "    return s"])
        self.deftop([f"def {idt}[T: Copyable](x: T) -> T:", "    return x.copy()"])
        self.deftop(["@fieldwise_init", f"struct {bx}[T: Copyable & Deinitable](Copyable):", "    var item: Self.T",
                     "", "    def get(self) -> Self.T:", "        return self.item.copy()"])
        for _ in range(self.r.randint(1, 2)):
            self.emit(f"print(\"gen\", {g}[{self.r.randint(0, 4)}]({self.iexpr()}), {idt}({self.iexpr()}), "
                      f"{idt}[Bool]({self.cond()}))")
        t = self.ity()
        self.emit(f"print(\"box\", {bx}[{t}]({self.expr(t, 1)}).get())")
        c = self.fresh("K")
        self.emit(f"comptime {c} = {self.r.randint(-50, 50)} * {self.r.randint(-5, 5)}")
        self.emit(f"print(\"comptime\", {c}, {g}[2]({c}))")

    # ---- closures
    def f_closures(self) -> None:
        k, tot = self.fresh("k"), self.fresh("tot")
        add, acc, lam = self.fresh("addk"), self.fresh("acc"), self.fresh("lam")
        ap, apc = self.fresh("apply"), self.fresh("applyc")
        self.deftop([f"def {ap}[f: def(Int) thin -> Int](x: Int) -> Int:", "    return f(f(x))"])
        self.deftop([f"def {apc}(f: Some[def(Int) -> Int], x: Int) -> Int:", "    return f(x) + 1"])
        dbl = self.fresh("dbl")
        self.deftop([f"def {dbl}(x: Int) -> Int:", f"    return x * {self.r.randint(-3, 3)} + 1"])
        self.emit(f"var {k} = {self.iexpr()}")
        self.emit(f"var {tot} = 0")
        self.emit(f"def {add}(y: Int) {{{k}}} -> Int:")
        self.emit(f"    return y + {k}")
        self.emit(f"def {acc}(y: Int) {{mut {tot}}}:")
        self.emit(f"    {tot} = {tot} * 2 + y")
        for _ in range(self.r.randint(1, 3)):
            self.emit(f"{acc}({self.small()})")
        self.emit(f"print(\"clo\", {add}({self.small()}), {tot})")
        self.emit(f"var {lam} = lambda (z: Int) -> Int: z * {self.r.randint(-3, 3)} + {k}")
        self.emit(f"print(\"lam\", {lam}({self.small()}), {apc}({lam}, {self.small()}), {ap}[{dbl}]({self.small()}))")
        self.emit(f"{k} = {self.iexpr()}")
        self.emit(f"print(\"clo2\", {add}({self.small()}), {lam}({self.small()}))")

    # ---- SIMD
    def f_simd(self) -> None:
        t = self.pick([x for x in self.ints if x in DTYPES] or ["Int32"])
        w = self.pick([4, 8])
        vt = f"SIMD[DType.{DTYPES[t]}, {w}]"
        bits = INTS[t]

        def vec() -> str:
            if self.r.random() < 0.3:
                return f"{vt}({self.lit(t)})"
            return f"{vt}({', '.join(self.lit(t) for _ in range(w))})"
        a, b = self.fresh("sa"), self.fresh("sb")
        self.emit(f"var {a} = {vec()}")
        self.emit(f"var {b} = {vec()}")
        for _ in range(self.r.randint(2, 5)):
            op = self.pick(["+", "-", "*", "&", "|", "^", "//", "%", "<<", ">>", "neg", "lane"])
            x, y = self.pick([a, b]), self.pick([a, b])
            if op in ("//", "%"):
                if t in SIGNED:
                    e = f"{x} {op} (({y} & {vt}(-3)) | {vt}(1))"
                else:
                    e = f"{x} {op} ({y} | {vt}(1))"
            elif op in ("<<", ">>"):
                e = f"{x} {op} ({y} & {vt}({bits - 1}))"
            elif op == "neg":  # (`~` on SIMD is not supported by the translator)
                e = f"-{x}" if t in SIGNED else f"{x} ^ {vt}({bounds(t)[1]})"
            elif op == "lane":
                self.emit(f"{x}[{self.r.randint(0, w - 1)}] = {self.expr(t, 2)}")
                continue
            else:
                e = f"{x} {op} {y}"
            self.emit(f"{self.pick([a, b])} = {e}")
        self.emit(f"print(\"simd\", {a}, {b}, {a}[{self.r.randint(0, w - 1)}])")
        self.emit(f"var m = {a}.{self.pick(['lt', 'le', 'gt', 'ge', 'eq', 'ne'])}({b})")
        self.emit(f"print(\"mask\", m, m.reduce_and(), m.reduce_or(), m.select({a}, {b}))")
        self.emit(f"print(\"red\", {a}.reduce_add(), {a}.reduce_max(), {b}.reduce_min(), {a} == {b})")
        k = self.r.randint(0, w)
        self.emit(f"print(\"shuf\", {a}.shift_left[{k}](), {a}.rotate_left[{self.r.randint(0, w - 1)}](), "
                  f"{b}.shift_right[{self.r.randint(0, w)}](), {b}.reversed())")
        if self.r.random() < 0.3:
            self.emit(f"print(\"rmul\", {a}.reduce_mul())")

    # ---- collections
    def f_lists(self) -> None:
        xs = self.fresh("xs")
        n = self.r.randint(1, 6)
        self.emit(f"var {xs}: List[Int] = [{', '.join(str(self.r.randint(-20, 20)) for _ in range(n))}]")
        for _ in range(self.r.randint(2, 6)):
            k = self.pick(["append", "set", "pop", "sum", "insert", "eq", "nested"])
            if k == "append":
                self.emit(f"{xs}.append({self.iexpr()})")
            elif k == "set":
                self.emit(f"{xs}[{self.iexpr()} % len({xs})] = {self.iexpr()}")
            elif k == "pop":
                self.emit(f"if len({xs}) > 1:")
                self.emit(f"    print(\"pop\", {xs}.pop())")
            elif k == "insert":
                self.emit(f"{xs}.insert({self.r.randint(0, 50)} % (len({xs}) + 1), {self.small()})")
            elif k == "sum":
                t = self.fresh("t")
                self.emit(f"var {t} = 0")
                self.emit(f"for x in {xs}:")
                self.emit(f"    {t} = {t} * 3 + x")
                self.emit(f"print(\"sum\", {t})")
            elif k == "in":
                self.emit(f"print(\"in\", {self.small()} in {xs}, {xs}[0] in {xs})")
            elif k == "reverse":
                self.emit(f"{xs}.reverse()")
            elif k == "eq":
                ys = self.fresh("ys")
                self.emit(f"var {ys} = {xs}.copy()")
                if self.r.random() < 0.5:
                    self.emit(f"{ys}[0] = {self.small()}")
                self.emit(f"print(\"leq\", {xs} == {ys}, {xs} != {ys})")
            elif k == "extend":
                self.emit(f"{xs} += [{self.small()}, {self.small()}]")
            elif k == "nested":
                m = self.fresh("mm")
                self.emit(f"var {m}: List[List[Int]] = [[{self.small()}], [{self.small()}, {self.small()}]]")
                self.emit(f"{m}[{self.r.randint(0, 9)} % len({m})].append({xs}[0])")
                self.emit(f"{m}.append({xs}.copy())")
                self.emit(f"print(\"nested\", len({m}), len({m}[1]), {m}[1][0], len({m}[2]))")
        self.emit(f"print(\"len\", len({xs}))")
        self.emit(f"for x in {xs}:")
        self.emit("    print(\"x\", x)")

    def f_comprehension(self) -> None:
        xs, ys, zs = self.fresh("cx"), self.fresh("cy"), self.fresh("cz")
        self.emit(f"var {xs}: List[Int] = [{', '.join(str(self.small()) for _ in range(self.r.randint(0, 6)))}]")
        self.emit(f"var {ys}: List[Int] = [v * {self.small()} + {self.small()} for v in {xs}]")
        self.emit(f"var {zs}: List[Int] = [v for v in {xs} if v % {self.r.randint(2, 4)} == {self.r.randint(0, 1)}]")
        self.emit(f"print(\"comp\", len({ys}), len({zs}))")
        self.emit(f"for v in {ys}:")
        self.emit("    print(\"cy\", v)")
        self.emit(f"for v in {zs}:")
        self.emit("    print(\"cz\", v)")

    def f_sets(self) -> None:
        self.imports.add("from std.collections import Set")
        s = self.fresh("set")
        self.emit(f"var {s} = Set[Int]()")
        keys = [self.small() for _ in range(self.r.randint(1, 6))]
        for k in keys:
            self.emit(f"{s}.add({k})")
        for _ in range(self.r.randint(0, 3)):
            k = self.pick(keys)
            self.emit(f"if {k} in {s}:")
            self.emit(f"    {s}.remove({k})")
            if self.r.random() < 0.5:
                self.emit(f"{s}.add({self.pick(keys)})")
        self.emit(f"print(\"set\", len({s}), {self.small()} in {s})")
        self.emit(f"for z in {s}:")
        self.emit("    print(\"sz\", z)")

    def f_dicts(self) -> None:
        d = self.fresh("d")
        self.emit(f"var {d} = Dict[Int, Int]()")
        keys = [self.small() for _ in range(self.r.randint(1, 6))]
        for k in keys:
            self.emit(f"{d}[{k}] = {self.iexpr()}")
        for _ in range(self.r.randint(0, 3)):
            k = self.pick(keys)
            self.emit(f"if {k} in {d}:")
            self.emit(f"    print(\"popped\", {d}.pop({k}))")
            if self.r.random() < 0.5:
                self.emit(f"{d}[{k}] = {self.small()}")
        self.emit(f"print(\"dlen\", len({d}), {d}.get({self.small()}).or_else(-1))")
        self.emit(f"for e in {d}.items():")
        self.emit("    print(\"kv\", e.key, e.value)")
        self.emit(f"for k in {d}:")
        self.emit("    print(\"dk\", k)")
        if self.r.random() < 0.4:
            self.emit("try:")
            self.emit(f"    print(\"get\", {d}[{self.small()}])")
            self.emit("except e:")
            self.emit("    print(\"missing\", e)")
        if self.r.random() < 0.5:
            sd = self.fresh("sd")
            ks = ["a", "b", "ab", "", "zz"]
            self.emit(f"var {sd}: Dict[String, Int] = {{\"{self.pick(ks)}\": {self.small()}, \"{self.pick(ks)}\": "
                      f"{self.small()}}}")
            self.emit(f"{sd}[\"{self.pick(ks)}\"] = {self.small()}")
            self.emit(f"print(\"sdict\", len({sd}), \"{self.pick(ks)}\" in {sd})")
            self.emit(f"for e in {sd}.items():")
            self.emit("    print(\"skv\", e.key, e.value)")

    def f_spans(self) -> None:
        xs = self.fresh("sp")
        n = self.r.randint(2, 7)
        self.emit(f"var {xs}: List[Int] = [{', '.join(str(self.small()) for _ in range(n))}]")
        a = self.r.randint(0, n - 1)
        b = self.r.randint(a, n)
        w = self.fresh("win")
        self.emit(f"var {w} = {xs}[{a}:{b}]")
        if b > a:
            self.emit(f"{w}[{self.r.randint(0, b - a - 1)}] = {self.small()}")
        k = self.pick(["fill", "copy", "none"])
        if k == "fill":
            self.emit(f"{w}.fill({self.small()})")
        elif k == "copy" and b > a:
            m = self.r.randint(0, b - a)
            src = self.fresh("src")
            self.emit(f"var {src}: List[Int] = [{', '.join(str(self.small()) for _ in range(m))}]")
            self.emit(f"{w}[0:{m}].copy_from({src})")
        self.emit(f"print(\"span\", len({w}), {self.small()} in {w})")
        self.emit(f"for x in {w}:")
        self.emit("    print(\"wx\", x)")
        self.emit(f"for x in {xs}:")
        self.emit("    print(\"sx\", x)")

    # ---- strings
    WORDS = ["", " ", "a", "ab", "b a", " x ", "aa", ",", "a,b", "a,,b", "  pad  ", "Hello", "MiXeD", "42", "x-y"]

    def f_strings(self) -> None:
        s = self.fresh("s")
        lit = self.pick(self.WORDS) + self.pick(self.WORDS)
        self.emit(f"var {s} = String(\"{lit}\")")
        n = len(lit)
        a = self.r.randint(0, n)
        b = self.r.randint(a, n)
        self.emit(f"print(\"slice[\", {s}[byte={a}:{b}], \"]\", {s}.byte_length())")
        if n > 0:
            self.emit(f"print(\"byte\", {s}.as_bytes()[{self.r.randint(0, n - 1)}])")
        for _ in range(self.r.randint(2, 5)):
            k = self.pick(["strip", "find", "count", "replace", "split", "case", "concat", "cmp", "join", "starts",
                           "num"])
            pat = self.pick(["a", "b", ",", " ", "x", "ab", ""]) if k != "split" else self.pick(["a", ",", " ", "x"])
            if k == "strip":
                self.emit(f"print(\"strip[\", {s}.strip(), \"]\", {s}.lstrip(), \"|\", {s}.rstrip(), \"|\")")
            elif k == "find" and pat:
                self.emit(f"print(\"find\", {s}.find(\"{pat}\"), {s}.rfind(\"{pat}\"), \"{pat}\" in {s})")
            elif k == "count" and pat:
                self.emit(f"print(\"count\", {s}.count(\"{pat}\"))")
            elif k == "replace" and pat:
                self.emit(f"print(\"repl[\", {s}.replace(\"{pat}\", \"{self.pick(['', 'zz', '-'])}\"), \"]\")")
            elif k == "split":
                parts = self.fresh("parts")
                self.emit(f"var {parts} = {s}.split(\"{pat}\")")
                self.emit(f"print(\"parts\", len({parts}))")
                self.emit(f"for p in {parts}:")
                self.emit("    print(\"part[\", p, \"]\")")
                self.emit(f"print(\"joined[\", String(\"{self.pick(['-', '', ', '])}\").join({parts}), \"]\")")
            elif k == "case":
                self.emit(f"print(\"case\", {s}.upper(), {s}.lower(), {s}.isupper(), {s}.islower())")
            elif k == "concat":
                lit2 = self.pick(self.WORDS)
                self.emit(f"{s} = {s} + \"{lit2}\"")
                self.emit(f"print(\"cat[\", {s}, \"]\")")
            elif k == "cmp":
                o = self.pick(self.WORDS)
                self.emit(f"print(\"cmp\", {s} == \"{o}\", {s} < \"{o}\", {s} != \"{o}\")")
            elif k == "join":
                lst = self.fresh("lst")
                self.emit(f"var {lst}: List[String] = [\"{self.pick(self.WORDS)}\", {s}]")
                self.emit(f"print(\"join[\", String(\",\").join({lst}), \"]\")")
            elif k == "starts":
                self.emit(f"print(\"starts\", {s}.startswith(\"{pat}\"), {s}.endswith(\"{pat}\"))")
            elif k == "num":
                self.emit(f"print(\"num[\", String({self.iexpr()}) + \"/\" + String({self.cond()}), \"]\")")
        self.emit("print(\"cp\", String(\"héllo\").count_codepoints(), String(\"héllo\").byte_length())")

    # ---- user iterators
    def f_iterators(self) -> None:
        c, u = self.fresh("Ctr"), self.fresh("Upto")
        self.deftop(["@fieldwise_init", "@wf(self.i >= 0 and self.i <= self.n)", "@measure(self.n - self.i)",
                     f"struct {c}(Iterator, Copyable):", "    comptime Element = Int", "    var i: Int", "    var n: Int",
                     "", "    def __next__(mut self) raises StopIteration -> Int:", "        if self.i >= self.n:",
                     "            raise StopIteration()", "        self.i += 1", "        return self.i - 1"])
        self.deftop(["@fieldwise_init", f"struct {u}(Copyable):", "    var n: Int", "",
                     "    @requires(self.n >= 0)", f"    def __iter__(self) -> {c}:", f"        return {c}(0, self.n)"])
        cnt = self.fresh("cnt")
        self.emit(f"var {cnt} = 0")
        self.emit(f"for x in {u}({self.r.randint(0, 5)}):")
        self.emit("    print(\"it\", x)")
        self.emit(f"    {cnt} += x")
        if self.r.random() < 0.4:
            self.emit(f"    if x == {self.r.randint(0, 4)}:")
            self.emit("        break")
        self.emit("else:")
        self.emit(f"    print(\"it-done\", {cnt})")

    # ---- async functions, tasks, pointers
    def helper_gen(self, params: list[tuple[str, str]], ro: bool = True) -> "Gen":
        """A generator for a helper's body: its expressions see only the helper's parameters."""
        g = Gen(self.r.randint(0, 10 ** 9), self.strict, self.arith)
        g.ints = self.ints
        if ro:
            g.ro = list(params)
        else:
            g.vars = list(params)
        return g

    def f_async_(self) -> None:
        # no print inside async functions (Mojo 1.2 can crash: tests/facts/p4_async_print_crash.mojo); they
        # compute, write their arguments and await each other; `main` prints what `_run` returns
        self.imports.add("from std.runtime._asyncrt import _run")
        t = self.ity()
        f, ap, ac, af = self.fresh("af"), self.fresh("aapp"), self.fresh("achain"), self.fresh("afill")
        g = self.helper_gen([("x", t), ("y", t)])
        # small bodies: Mojo 1.2 cannot lower a bigger async function awaited from another one
        self.deftop([f"__async def {f}(x: {t}, y: {t}) -> {t}:", f"    var w: {t} = {g.expr(t, 1)}",
                     f"    return {g.expr(t, 1)} + w"])
        # one append: Mojo 1.2 cannot compile an async function with two appends that another async function
        # awaits (tests/facts/qa_async_two_appends.mojo)
        self.deftop([f"__async def {ap}(mut xs: List[Int], v: Int) -> Int:",
                     f"    xs.append(v * {self.r.randint(-3, 3)} + {self.r.randint(-5, 5)})", "    return len(xs)"])
        # a lazy coroutine: created, other work, then awaited
        self.deftop([f"__async def {ac}(x: {t}) -> {t}:", f"    var c = {f}(x, {self.lit(t)})",
                     f"    var u = __await {f}(x, x)", "    var b = __await c^", "    return u + b"])
        self.deftop([f"__async def {af}(mut xs: List[Int], k: Int) -> Int:", f"    var c = {ap}(xs, k)",
                     "    _ = __await c^", f"    var n = __await {ap}(xs, k + 1)", "    return n + len(xs)"])
        self.emit(f"print(\"async\", _run({f}({self.expr(t, 1)}, {self.expr(t, 1)})))")
        self.emit(f"print(\"achain\", _run({ac}({self.expr(t, 1)})))")
        xs = self.fresh("axs")
        self.emit(f"var {xs}: List[Int] = [{', '.join(str(self.small()) for _ in range(self.r.randint(0, 3)))}]")
        self.emit(f"print(\"aapp\", _run({ap}({xs}, {self.iexpr()})), len({xs}), {xs}[len({xs}) - 1])")
        self.emit(f"print(\"afill\", _run({af}({xs}, {self.small()})), len({xs}), {xs}[0])")

    def f_tasks(self) -> None:
        # race-free by construction: each task writes its own List element or its own List; tasks share only
        # read-only Lists; everything is printed after the join, and borrowed Lists are used again after it
        self.imports.add("from std.runtime._asyncrt import TaskGroup, create_task")
        sq, tf, ts = self.fresh("tsq"), self.fresh("tfill"), self.fresh("tsum")
        g = self.helper_gen([("i", "Int")])
        self.deftop([f"__async def {sq}(mut out: List[Int], i: Int):", f"    out[i] = {g.expr('Int')}"])
        self.deftop([f"__async def {tf}(mut xs: List[Int], v: Int):", f"    for j in range({self.r.randint(1, 4)}):",
                     f"        xs.append(v * {self.r.randint(1, 3)} + j)"])
        self.deftop([f"__async def {ts}(xs: List[Int]) -> Int:", "    var s = 0", "    for x in xs:",
                     f"        s = s * {self.r.randint(2, 5)} + x", "    return s"])
        m = self.r.randint(1, 8)
        out, tg = self.fresh("tout"), self.fresh("tg")
        self.emit(f"var {out}: List[Int] = [{', '.join('0' for _ in range(m))}]")
        self.emit(f"var {tg} = TaskGroup()")
        i = self.fresh("i")
        self.emit(f"for {i} in range({m}):")
        self.emit(f"    {tg}.create_task({sq}({out}, {i}))")
        self.emit(f"{tg}.wait()")
        self.emit(f"for x in {out}:")
        self.emit("    print(\"tout\", x)")
        a, b, tg2 = self.fresh("ta"), self.fresh("tb"), self.fresh("tg")
        self.emit(f"var {a}: List[Int] = []")
        self.emit(f"var {b}: List[Int] = [{self.small()}]")
        self.emit(f"var {tg2} = TaskGroup()")
        self.emit(f"{tg2}.create_task({tf}({a}, {self.small()}))")
        self.emit(f"{tg2}.create_task({tf}({b}, {self.small()}))")
        self.emit(f"{tg2}.wait()")
        self.emit(f"print(\"tfill\", len({a}), len({b}), {a}[0], {b}[len({b}) - 1])")
        t1, t2 = self.fresh("tt"), self.fresh("tt")
        self.emit(f"var {t1} = create_task({ts}({a}))")
        self.emit(f"var {t2} = create_task({ts}({b}))")
        r1, r2 = self.fresh("tr"), self.fresh("tr")
        self.emit(f"var {r1} = {t1}.wait()")
        self.emit(f"var {r2} = {t2}.wait()")
        self.emit(f"print(\"tsum\", {r1}, {r2}, create_task({ts}({out})).wait())")
        self.emit(f"print(\"tafter\", len({a}), len({b}), len({out}))")  # borrowed Lists used after the joins

    def f_pointers(self) -> None:
        # in bounds and initialized by construction: every element is written before any read, offsets < n, SIMD
        # accesses at offsets <= n - 4, one dealloc at the end
        self.imports.add("from std.memory.alloc import alloc, dealloc, Layout")
        t = self.pick([x for x in self.ints if x in DTYPES] or ["Int32"])
        m = self.r.randint(1, 9)
        a, p = self.fresh("pa"), self.fresh("p")
        pt, pf, pb = self.fresh("ptotal"), self.fresh("pfill"), self.fresh("pbump")
        g = self.helper_gen([("i", "Int")])
        self.deftop([f"def {pt}(p: Pointer[mut=False, {t}, _], n: Int) -> Int:", "    var s = 0",
                     "    for i in range(n):", f"        s = s * {self.r.randint(2, 5)} + Int(p[unsafe_offset=i])",
                     "    return s"])
        self.deftop([f"def {pf}(p: Pointer[mut=True, {t}, _], n: Int):", "    for i in range(n):",
                     f"        p.unsafe_offset(i).unsafe_write({t}({g.expr('Int')}))"])
        self.deftop([f"def {pb}(p: Pointer[mut=True, {t}, _]):", f"    p[] = p[] + {self.lit(t)}"])
        self.emit(f"var {a} = alloc(Layout[{t}](count={m}))")
        self.emit(f"var {p} = {a}.unsafe_ptr()")
        i = self.fresh("i")
        self.emit(f"for {i} in range({m}):")
        self.emit(f"    {p}.unsafe_offset({i}).unsafe_write({t}({i} * {self.r.randint(-4, 4)} + {self.small()}))")
        for _ in range(self.r.randint(1, 4)):
            k = self.r.randrange(m)
            kind = self.pick(["read", "write", "offset", "fill", "bump", "total"])
            if kind == "read":
                self.emit(f"print(\"pread\", {p}[unsafe_offset={k}], {p}.unsafe_offset({k})[])")
            elif kind == "write":
                self.emit(f"{p}.unsafe_offset({k}).unsafe_write({self.expr(t, 1)})")
            elif kind == "offset":
                q = self.fresh("q")
                self.emit(f"var {q} = {p}.unsafe_offset({k})")
                self.emit(f"{q}[] = {q}[] * {self.lit(t)} + {self.lit(t)}")
                self.emit(f"print(\"poff\", {q}[], {p}[unsafe_offset={k}])")
            elif kind == "fill":
                self.emit(f"{pf}({p}, {m})")
            elif kind == "bump":
                self.emit(f"{pb}({p}.unsafe_offset({k}))")
            else:
                self.emit(f"print(\"ptotal\", {pt}({p}, {m}))")
        if m >= 4 and self.r.random() < 0.6:
            v = self.fresh("pv")
            j = self.r.randint(0, m - 4)
            self.emit(f"var {v} = {p}.unsafe_offset({j}).unsafe_load[width=4]()")
            self.emit(f"{p}.unsafe_offset({self.r.randint(0, m - 4)}).unsafe_store({v} * {self.lit(t)})")
            self.emit(f"print(\"psimd\", {v})")
        self.emit(f"for {self.fresh('i')} in range({m}):")
        self.emit(f"    print(\"pcell\", {p}[unsafe_offset={self.r.randrange(m)}])")
        self.emit(f"print(\"ptotal\", {pt}({p}, {m}))")
        self.emit(f"dealloc({a}^)")

    def f_untracked(self) -> None:
        # untracked memory (the ghost heap): a leaked allocation, every cell written before it is read, a helper
        # without heap specifications that writes another block (its contents are then unknown to proofs), reads
        # of the values into typed variables (probed by prove_fuzz), one free per block at the end
        self.imports.add("from std.memory import alloc, dealloc, Layout, ThinAllocation")
        m = self.r.randint(1, 6)
        lay, p, q = self.fresh("ulay"), self.fresh("up"), self.fresh("uq")
        hw = self.fresh("uset")
        self.deftop([f"def {hw}(p: Pointer[Int, MutUntrackedOrigin], v: Int):", "    p.unsafe_write(v)"])
        self.emit(f"var {lay} = Layout[Int](count={m})")
        self.emit(f"var {p} = alloc({lay}).unsafe_leak()")
        self.emit(f"var {q} = alloc(Layout[Int].single()).unsafe_leak()")
        i = self.fresh("i")
        self.emit(f"for {i} in range({m}):")
        self.emit(f"    {p}.unsafe_offset({i}).unsafe_write({i} * {self.r.randint(-4, 4)} + {self.small()})")
        self.emit(f"{q}.unsafe_write({self.small()})")
        for _ in range(self.r.randint(2, 6)):
            k = self.r.randrange(m)
            kind = self.pick(["read", "write", "add", "helper", "readq"])
            if kind == "read":
                v = self.fresh("uv")
                self.emit(f"var {v}: Int = {p}[unsafe_offset={k}]")
                self.emit(f"print(\"{v}\", {v})")
            elif kind == "write":
                self.emit(f"{p}.unsafe_offset({k}).unsafe_write({self.small()})")
            elif kind == "add":
                self.emit(f"{p}.unsafe_offset({k})[] = {p}[unsafe_offset={k}] + {self.small()}")
            elif kind == "helper":
                self.emit(f"{hw}({q}, {self.small()})")
            else:
                v = self.fresh("uq")
                self.emit(f"var {v}: Int = {q}[]")
                self.emit(f"print(\"{v}\", {v})")
        self.emit(f"dealloc(ThinAllocation(unsafe_owned_ptr={p}).unsafe_with_layout({lay}))")
        self.emit(f"dealloc(ThinAllocation(unsafe_owned_ptr={q}).unsafe_with_layout(Layout[Int].single()))")

    def program(self, features: dict[str, float]) -> str:
        self.uncaught = None
        used = [f for f, p in features.items() if self.r.random() < p]
        if not used:
            used = [self.pick(list(features))]
        order = list(used)
        self.r.shuffle(order)
        if "scalar" in order:  # scalar locals first, so later features can use them
            order.remove("scalar")
            order.insert(0, "scalar")
        for f in order:
            getattr(self, f"f_{f}")()
        if self.uncaught:
            self.emit(self.uncaught)
        out = ["# generated by tests/qa/gen.py (run with --wrapping)", f"# features: {' '.join(sorted(used))}"]
        out += sorted(self.imports) + ([""] if self.imports else [])
        out += ["", ""] + self.top if self.top else []
        out.append("def main() raises:")
        out += self.lines or ["    pass"]
        return "\n".join(out) + "\n"


def generate(seed: int, features: dict[str, float] | None = None, strict: bool = False, arith: bool = False) -> str:
    return Gen(seed, strict, arith).program(FEATURES if features is None else features)


if __name__ == "__main__":
    import sys
    feats = None
    if len(sys.argv) > 2:
        feats = {f: 1.0 for f in sys.argv[2].split(",")}
    print(generate(int(sys.argv[1]) if len(sys.argv) > 1 else 0, feats), end="")
