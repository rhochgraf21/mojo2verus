"""Types for tests/qa/spec_check.py: resolve Mojo types, generate values, print them from Mojo and parse them back.

A value of a supported type is generated as a Mojo construction recipe (setup lines and an expression) with,
when it can be predicted, its Python value. A struct is built through its own constructor (`@fieldwise_init`
or one of its `__init__` overloads, whose `@requires` must hold), so it is a value the program itself could
create. Every argument is printed from Mojo before the call, and those printed values, not the predictions,
decide whether `@requires` holds.

Python values:
- integers and Bools: int and bool
- String: bytes
- Optional: None or the value
- List, Array and Span: list
- Tuple: tuple
- SIMD: SimdVal
- Variant: VariantVal
- struct: StructVal (a dict of fields)
- Dict: dict
- a function: FuncRef
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, field

from mojo2verus import ast as A

INTS = {"Int": (64, True), "Int8": (8, True), "Int16": (16, True), "Int32": (32, True), "Int64": (64, True),
        "Int128": (128, True), "UInt": (64, False), "UInt8": (8, False), "UInt16": (16, False),
        "UInt32": (32, False), "UInt64": (64, False), "UInt128": (128, False), "Byte": (8, False)}
DTYPES = {"int8": "Int8", "int16": "Int16", "int32": "Int32", "int64": "Int64", "uint8": "UInt8",
          "uint16": "UInt16", "uint32": "UInt32", "uint64": "UInt64", "int128": "Int128", "uint128": "UInt128",
          "bool": "Bool"}
TRIVIAL_TRAITS = {"Copyable", "Movable", "ImplicitlyCopyable", "Equatable", "Comparable", "Deinitable",
                  "Hashable", "KeyElement", "Writable", "Stringable", "Defaultable", "AnyType", "Boolable",
                  "Intable", "Representable", "&"}


class Unknown(Exception):
    """Not supported, or not decidable."""


@dataclass
class Ty:
    kind: str  # int bool str opt list array tuple simd variant struct dict span func
    mojo: str  # the Mojo spelling
    args: tuple = ()  # element / member / field types
    name: str = ""  # int type name, struct name, lane type
    n: int = 0  # Array length, SIMD width
    mut: bool = False  # mutable Span
    fields: tuple = ()  # struct field names
    sig: tuple = ()  # func: (param types, result type)
    targs: tuple = ()  # a generic struct's resolved type arguments
    linear: bool = False  # `not Deinitable`: must be destroyed explicitly (through `destroy`)
    destroy: str = ""  # the struct's `deinit self` method without arguments


@dataclass
class VariantVal:
    idx: int
    member: str  # the member type's Mojo spelling
    val: object

    def __eq__(self, o):
        return isinstance(o, VariantVal) and (self.idx, self.val) == (o.idx, o.val)


@dataclass
class SimdVal:
    lanes: list
    lane: str

    def __eq__(self, o):
        return isinstance(o, SimdVal) and self.lanes == o.lanes


class StructVal(dict):
    def __init__(self, name: str, fields: dict):
        super().__init__(fields)
        self.name = name

    def __eq__(self, o):
        return isinstance(o, StructVal) and self.name == o.name and dict.__eq__(self, o)

    def __hash__(self):
        return id(self)


@dataclass(frozen=True)
class FuncRef:
    name: str


@dataclass(frozen=True)
class HandleVal:
    """An m2v cell, pointer or atomic (by its variable): `perm.patomic() == a.id()` compares these."""
    name: str


@dataclass
class PtrVal:
    """A raw pointer's initialized region as printed (its first elements)."""
    elems: list


@dataclass
class PermVal:
    """An m2v permission bound to a handle: its ghost value is the handle's real contents."""
    handle: str
    kind: str  # atomic | cell | pptr
    content: object  # atomic: the value; cell: None (empty) or the value; pptr: the value (U when unknown)


@dataclass
class Ctx:
    module: A.Module
    structs: dict = field(default_factory=dict)
    aliases: dict = field(default_factory=dict)  # comptime type aliases: name -> Expr
    traits: set = field(default_factory=set)
    funcs: dict = field(default_factory=dict)  # free functions: name -> [FuncDef]
    subst: dict = field(default_factory=dict)  # metaparameter name -> Ty
    resolving: frozenset = frozenset()  # structs whose fields are being resolved (recursive types)

    @staticmethod
    def of(m: A.Module) -> "Ctx":
        c = Ctx(m)
        for d in m.decls:
            if isinstance(d, A.StructDef):
                c.structs[d.name] = d
            elif isinstance(d, A.FuncDef):
                c.funcs.setdefault(d.name, []).append(d)
            elif type(d).__name__ == "TraitDef":
                c.traits.add(d.name)
            elif type(d).__name__ == "ComptimeDecl" and getattr(d, "value", None) is not None:
                c.aliases[d.name] = d.value
        return c


def expr_to_type(e) -> A.TypeRef:
    """A comptime alias's value (an expression) as a type."""
    if isinstance(e, A.Name):
        return A.TypeRef(e.id)
    if isinstance(e, A.Attribute):
        return A.TypeRef(f"{expr_to_type(e.value).name}.{e.attr}")
    if isinstance(e, A.IntLit):
        return A.TypeRef(str(e.value))
    if isinstance(e, A.Subscript) and e.kw is None:
        return A.TypeRef(expr_to_type(e.value).name, [expr_to_type(i) for i in e.index])
    raise Unknown("alias")


def resolve(t: A.TypeRef | None, c: Ctx, depth: int = 0) -> Ty | None:
    if t is None:
        return None
    if depth > 6:
        raise Unknown("type nesting")
    n = t.name
    if "." in n and not n.startswith("DType."):  # an associated type: `T.Unit`, `Self.Output`
        base, member = n.split(".", 1)
        owner = c.subst.get(base)
        if owner is not None and owner.kind == "struct" and "." not in member:
            sd = c.structs[owner.name]
            for cname, cval in sd.comptimes:
                if cname == member:
                    return resolve(expr_to_type(cval), c, depth + 1)
        if base == "Self":
            n = member
        else:
            raise Unknown(f"associated type {n}")
    if n in c.subst and not t.args:
        return c.subst[n]
    if n in c.aliases and not t.args:
        return resolve(expr_to_type(c.aliases[n]), c, depth + 1)
    m = re.fullmatch(r"(PAtomic|Permission)(U8|U16|U32|U64|I8|I16|I32|I64|Bool)", n)
    if m and not t.args:  # m2v atomics: the handle and its permission; the content type
        w = m.group(2)
        cname = "Bool" if w == "Bool" else ("UInt" if w[0] == "U" else "Int") + w[1:]
        content = Ty("bool", "Bool") if w == "Bool" else Ty("int", cname, name=cname)
        return Ty("handle" if m.group(1) == "PAtomic" else "perm", n, (content,), name="atomic")
    if n in ("PCell", "PointsTo", "PPtr", "PtrPointsTo") and len(t.args) == 1:
        if t.args[0].name in c.resolving:  # a recursive structure: the pointer is opaque inside it
            return Ty("opaque", str(t))
        content = resolve(t.args[0], c, depth + 1)
        kind = "handle" if n in ("PCell", "PPtr") else "perm"
        return Ty(kind, f"{n}[{content.mojo}]", (content,), name="cell" if n in ("PCell", "PointsTo") else "pptr")
    if n in INTS and not t.args:
        return Ty("int", n, name=n)
    if n == "Bool" and not t.args:
        return Ty("bool", "Bool")
    if n == "String" and not t.args:
        return Ty("str", "String")
    a = [x for x in t.args if not x.name.startswith("mut=") and x.name != "_" and not x.name.startswith("origin")]
    mut = any(x.name == "mut=True" for x in t.args)
    if n == "Pointer" and len(a) == 1:  # a raw pointer (in-situ only: its initialized region is printed)
        e = resolve(a[0], c, depth + 1)
        return Ty("ptr", str(t), (e,), mut=mut)
    if n == "Optional" and len(a) == 1:
        e = resolve(a[0], c, depth + 1)
        return Ty("opt", f"Optional[{e.mojo}]", (e,))
    if n == "List" and len(a) == 1:
        e = resolve(a[0], c, depth + 1)
        return Ty("list", f"List[{e.mojo}]", (e,))
    if n == "Span" and len(a) == 1:
        e = resolve(a[0], c, depth + 1)
        return Ty("span", f"Span[{e.mojo}]", (e,), mut=mut)
    if n == "Array" and len(a) == 2 and a[1].name.isdigit():
        e = resolve(a[0], c, depth + 1)
        return Ty("array", f"Array[{e.mojo}, {a[1].name}]", (e,), n=int(a[1].name))
    if n == "Tuple" and a:
        es = tuple(resolve(x, c, depth + 1) for x in a)
        return Ty("tuple", f"Tuple[{', '.join(e.mojo for e in es)}]", es)
    if n == "SIMD" and len(a) == 2 and a[0].name.startswith("DType.") and a[1].name.isdigit():
        lane = DTYPES.get(a[0].name[6:])
        if lane is None or lane == "Bool":
            raise Unknown(f"SIMD lane {a[0].name}")
        return Ty("simd", f"SIMD[{a[0].name}, {a[1].name}]", name=lane, n=int(a[1].name))
    if n == "Variant" and a:
        es = tuple(resolve(x, c, depth + 1) for x in a)
        return Ty("variant", f"Variant[{', '.join(e.mojo for e in es)}]", es)
    if n == "Dict" and len(a) == 2:
        k, v = resolve(a[0], c, depth + 1), resolve(a[1], c, depth + 1)
        if k.kind not in ("int", "str", "bool"):
            raise Unknown("Dict key")
        return Ty("dict", f"Dict[{k.mojo}, {v.mojo}]", (k, v))
    if n in ("def", "Some") and (n == "def" or (len(a) == 1 and a[0].name == "def")):
        ft = t if n == "def" else a[0]
        ps = tuple(resolve(x, c, depth + 1) for x in ft.args)
        return Ty("func", str(t), sig=(ps, resolve(ft.ret, c, depth + 1)))
    if n in c.structs:
        sd = c.structs[n]
        linear = any(t2.name.startswith("not ") for t2 in sd.traits) or "explicit_destroy" in sd.decorators
        destroy = destroy_call(sd)
        if linear and not destroy:
            raise Unknown(f"linear struct {n} without a deinit method")
        sub = dict(c.subst)
        mojo = n
        args = []
        if sd.metaparams:
            if len(a) != len(sd.metaparams):
                raise Unknown(f"generic struct {n} without arguments")
            args = [resolve(x, c, depth + 1) for x in a]
            sub.update({mp.name: ty for mp, ty in zip(sd.metaparams, args)})
            mojo = f"{n}[{', '.join(x.mojo for x in args)}]"
        c2 = Ctx(c.module, c.structs, c.aliases, c.traits, c.funcs, sub, c.resolving | {n})
        fts = tuple(resolve(f.type, c2, depth + 1) for f in sd.fields)
        return Ty("struct", mojo, fts, name=n, fields=tuple(f.name for f in sd.fields), targs=tuple(args),
                  linear=linear, destroy=destroy)
    raise Unknown(f"type {t}")


def destroy_call(sd: A.StructDef) -> str:
    """How to destroy a linear token: `{v}` stands for its variable. A `deinit self` method; its arguments come
    from the token's fields when a `@requires(self.f == arg)` relates them, else 0."""
    for m in sd.methods:
        if m.self_convention != "deinit":
            continue
        args = []
        for p in m.params:
            fieldname = None
            for q in m.specs.requires:
                if isinstance(q, A.Compare) and q.ops == ["=="]:
                    for a, b in ((q.left, q.comparators[0]), (q.comparators[0], q.left)):
                        if isinstance(a, A.Attribute) and isinstance(a.value, A.Name) and a.value.id == "self" \
                                and isinstance(b, A.Name) and b.id == p.name:
                            fieldname = a.attr
            if fieldname is None and (p.type is None or p.type.name not in INTS):
                break
            args.append(fieldname)
        else:
            return m.name + "|" + ",".join(a or "" for a in args)
    return ""


def destroy_lines(v: str, ty: "Ty", ind: str) -> list[str]:
    name, _, spec = ty.destroy.partition("|")
    fields = spec.split(",") if spec else []
    out, vals = [], []
    for k, f in enumerate(fields):
        out.append(f"{ind}var {v}_d{k} = {v}.{f}" if f else f"{ind}var {v}_d{k} = 0")
        vals.append(f"{v}_d{k}")
    return out + [f"{ind}{v}^.{name}({', '.join(vals)})"]


def wrap(v: int, name: str) -> int:
    bits, signed = INTS[name]
    v &= (1 << bits) - 1
    return v - (1 << bits) if signed and v >= 1 << (bits - 1) else v


def gen_int(r: random.Random, name: str) -> int:
    bits, signed = INTS[name]
    lo, hi = (-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if signed else (0, (1 << bits) - 1)
    k = r.random()
    if k < 0.55:
        v = r.randint(-3 if signed else 0, 12)
    elif k < 0.7:
        v = r.randint(-100 if signed else 0, 100)
    elif k < 0.85:
        v = r.choice([lo, hi, lo + 1, hi - 1, 0, 1, -1 if signed else 2])
    else:
        v = r.randint(lo, hi)
    return max(lo, min(hi, v))


class Gen:
    """Generates construction recipes. `U` marks a value the generator cannot predict (a constructor with a
    body it cannot interpret); the value printed from Mojo is used instead."""

    def __init__(self, r: random.Random, c: Ctx, ev):
        self.r, self.c, self.ev = r, c, ev
        self.n = 0
        self.pool: list[int] = []  # integers of the current sample's List arguments

    def tmp(self) -> str:
        self.n += 1
        return f"m2v_t{self.n}"

    def value(self, t: Ty, setup: list, depth: int = 0):
        """(Mojo expression, Python value or U)."""
        r = self.r
        if depth > 4:
            raise Unknown("value nesting")
        if t.kind == "int":
            v = gen_int(r, t.name)
            if self.pool and r.random() < 0.4:  # an element of an earlier List argument (`k in xs` style requires)
                lo, hi = (-(1 << (INTS[t.name][0] - 1)), (1 << (INTS[t.name][0] - 1)) - 1) if INTS[t.name][1] \
                    else (0, (1 << INTS[t.name][0]) - 1)
                c = [x for x in self.pool if lo <= x <= hi]
                if c:
                    v = r.choice(c)
            return f"{t.name}({v})", v
        if t.kind == "bool":
            v = r.random() < 0.5
            return ("True" if v else "False"), v
        if t.kind == "str":
            alpha = ["a", "b", " ", ",", "x", "A", "Z", "0", "é", "-"]
            if r.random() < 0.4:  # longer ASCII strings
                alpha = alpha[:-2] + ["q", "."]
                v = "".join(r.choice(alpha) for _ in range(r.randint(0, 24)))
            else:
                v = "".join(r.choice(alpha) for _ in range(r.randint(0, 6)))
            return 'String("' + v + '")', v.encode()
        if t.kind == "opt":
            if r.random() < 0.3 or not generatable(t.args[0]):
                nm = self.tmp()
                setup.append(f"var {nm}: {t.mojo} = None")
                return nm + "^", None
            e, v = self.value(t.args[0], setup, depth + 1)
            nm = self.tmp()
            setup.append(f"var {nm}: {t.mojo} = {e}")
            return nm + "^", v
        if t.kind in ("list", "array", "span"):
            et = t.args[0]
            n = t.n if t.kind == "array" else r.choice([0, 1, 2, 3, 4, 5, 6, 8])
            mode = r.random()
            items = []
            if et.kind == "int" and mode < 0.2:
                vals = sorted(gen_int(r, et.name) for _ in range(n))
                items = [(f"{et.name}({v})", v) for v in vals]
            elif et.kind == "int" and mode < 0.3:
                v = gen_int(r, et.name)
                items = [(f"{et.name}({v})", v)] * n
            elif et.kind == "int" and mode < 0.45:
                vals = [min(r.randint(0, 9), (1 << INTS[et.name][0]) - 1) for _ in range(n)]
                items = [(f"{et.name}({v})", v) for v in vals]
            else:
                items = [self.value(et, setup, depth + 1) for _ in range(n)]
            self.pool += [v for _, v in items if isinstance(v, int) and not isinstance(v, bool)]
            nm = self.tmp()
            ty = t.mojo if t.kind != "span" else f"List[{et.mojo}]"
            setup.append(f"var {nm}: {ty} = [{', '.join(e for e, _ in items)}]")
            vals = [v for _, v in items]
            if t.kind == "span":
                a = r.randint(0, len(vals))
                b = r.randint(a, len(vals))
                return (nm, a, b), vals[a:b] if all(v is not U for v in vals) else U
            return nm + "^", (vals if all(v is not U for v in vals) else U)
        if t.kind == "tuple":
            parts = [self.value(e, setup, depth + 1) for e in t.args]
            nm = self.tmp()
            setup.append(f"var {nm}: {t.mojo} = ({', '.join(e for e, _ in parts)}{',' if len(parts) == 1 else ''})")
            return nm + "^", (tuple(v for _, v in parts) if all(v is not U for _, v in parts) else U)
        if t.kind == "simd":
            vals = [gen_int(r, t.name) for _ in range(t.n)]
            if r.random() < 0.3:
                vals = [vals[0]] * t.n
            return f"{t.mojo}({', '.join(f'{t.name}({v})' for v in vals)})", SimdVal(vals, t.name)
        if t.kind == "variant":
            i = r.randrange(len(t.args))
            e, v = self.value(t.args[i], setup, depth + 1)
            nm = self.tmp()
            setup.append(f"var {nm} = {t.mojo}({e})")
            return nm + "^", (VariantVal(i, t.args[i].mojo, v) if v is not U else U)
        if t.kind == "dict":
            nm = self.tmp()
            setup.append(f"var {nm} = {t.mojo}()")
            d = {}
            for _ in range(r.randint(0, 5)):
                ke, kv = self.value(t.args[0], setup, depth + 1)
                ve, vv = self.value(t.args[1], setup, depth + 1)
                setup.append(f"{nm}[{ke}] = {ve}")
                d[kv] = vv
            return nm + "^", d
        if t.kind == "struct":
            return self.struct(t, setup, depth)
        if t.kind == "func":
            cands = [n for n, ds in self.c.funcs.items() if len(ds) == 1 and not ds[0].metaparams
                     and fits(ds[0], t, self.c)]
            if not cands:
                raise Unknown("no function of this type")
            n = r.choice(cands)
            return n, FuncRef(n)
        raise Unknown(t.kind)

    def struct(self, t: Ty, setup: list, depth: int):
        sd = self.c.structs[t.name]
        sub = dict(zip([mp.name for mp in sd.metaparams], t.targs))
        c2 = Ctx(self.c.module, self.c.structs, self.c.aliases, self.c.traits, self.c.funcs, sub)
        inits = [m for m in sd.methods if m.name == "__init__" and m.self_convention == "out"]
        options = []
        if "fieldwise_init" in sd.decorators:
            options.append(None)
        for m in inits:
            try:
                ps = [resolve(p.type, c2) for p in m.params]
            except Unknown:
                continue
            if all(p.convention in ("read", "var") for p in m.params):
                options.append((m, ps))
        if not options:
            raise Unknown(f"no usable constructor for {t.name}")
        for _ in range(20):
            opt = self.r.choice(options)
            nm = self.tmp()
            if opt is None:
                parts = [self.value(ft, setup, depth + 1) for ft in t.args]
                setup.append(f"var {nm} = {t.mojo}({', '.join(e for e, _ in parts)})")
                if all(v is not U for _, v in parts):
                    return nm + "^", StructVal(t.name, dict(zip(t.fields, (v for _, v in parts))))
                return nm + "^", U
            m, ps = opt
            local: list = []
            parts = [self.value(p, local, depth + 1) for p in ps]
            env = {p.name: v for p, (_, v) in zip(m.params, parts)}
            if any(v is U for v in env.values()) and m.specs.requires:
                continue
            if not all(self.ev.decide(q, env, None) is True for q in m.specs.requires):
                continue
            setup += local
            args = ", ".join(f"{p.name}={e}" if p.kind == "kwonly" else e for p, (e, _) in zip(m.params, parts))
            setup.append(f"var {nm} = {t.mojo}({args})")
            return nm + "^", self.ev.construct(t, m, env)
        raise Unknown(f"no constructor arguments satisfy @requires for {t.name}")


def fits(d: A.FuncDef, t: Ty, c: Ctx) -> bool:
    ps, ret = t.sig
    if d.raises or d.is_async or len(d.params) != len(ps) or d.specs.mode != "exec":
        return False
    try:
        return [resolve(p.type, c).mojo for p in d.params] == [p.mojo for p in ps] and \
            (resolve(d.ret, c).mojo if d.ret else None) == (ret.mojo if ret else None)
    except Unknown:
        return False


U = object()


def dump(expr: str, t: Ty, ind: str, k: list) -> list[str]:
    """Mojo lines printing a value as `M2V ...` lines (read back by `parse`). `k` numbers loop variables."""
    k[0] += 1
    i = f"m2v_i{k[0]}"
    if t.kind in ("int", "bool"):
        return [f'{ind}print("M2V", {expr})']
    if t.kind == "opt":
        return ([f"{ind}if {expr}:", f'{ind}    print("M2V", 1)'] + dump(f"{expr}.value()", t.args[0], ind + "    ", k)
                + [f"{ind}else:", f'{ind}    print("M2V", 0)'])
    if t.kind == "str":
        return [f'{ind}print("M2V", {expr}.byte_length())', f"{ind}for {i} in range({expr}.byte_length()):",
                f'{ind}    print("M2V", {expr}.as_bytes()[{i}])']
    if t.kind in ("list", "array", "span"):
        return ([f'{ind}print("M2V", len({expr}))', f"{ind}for {i} in range(len({expr})):"]
                + dump(f"{expr}[{i}]", t.args[0], ind + "    ", k))
    if t.kind == "tuple":
        out = []
        for j, e in enumerate(t.args):
            out += dump(f"{expr}[{j}]", e, ind, k)
        return out
    if t.kind == "simd":
        return [f"{ind}for {i} in range({t.n}):", f'{ind}    print("M2V", {expr}[{i}])']
    if t.kind == "struct":
        out = []
        for f, ft in zip(t.fields, t.args):
            if dumpable(ft):
                out += dump(f"{expr}.{f}", ft, ind, k)
        return out
    if t.kind == "variant":
        out = []
        for j, m in enumerate(t.args):
            out += [f"{ind}if {expr}.isa[{m.mojo}]():", f'{ind}    print("M2V", {j})']
            out += dump(f"{expr}[{m.mojo}]", m, ind + "    ", k)
        return out
    if t.kind == "dict":
        return ([f'{ind}print("M2V", len({expr}))', f"{ind}for {i} in {expr}.items():"]
                + dump(f"{i}.key", t.args[0], ind + "    ", k) + dump(f"{i}.value", t.args[1], ind + "    ", k))
    raise Unknown(f"dump {t.kind}")


def parse(toks: list[str], t: Ty):
    if t.kind == "int":
        return int(toks.pop(0))
    if t.kind == "bool":
        return toks.pop(0) == "True"
    if t.kind == "opt":
        present = toks.pop(0) == "1"
        return parse(toks, t.args[0]) if present else None
    if t.kind == "str":
        n = int(toks.pop(0))
        return bytes(int(toks.pop(0)) for _ in range(n))
    if t.kind in ("list", "array", "span"):
        n = int(toks.pop(0))
        return [parse(toks, t.args[0]) for _ in range(n)]
    if t.kind == "tuple":
        return tuple(parse(toks, e) for e in t.args)
    if t.kind == "simd":
        return SimdVal([int(toks.pop(0)) for _ in range(t.n)], t.name)
    if t.kind == "struct":
        return StructVal(t.name, {f: (parse(toks, ft) if dumpable(ft) else U) for f, ft in zip(t.fields, t.args)})
    if t.kind == "variant":
        j = int(toks.pop(0))
        return VariantVal(j, t.args[j].mojo, parse(toks, t.args[j]))
    if t.kind == "dict":
        n = int(toks.pop(0))
        d = {}
        for _ in range(n):
            kv = parse(toks, t.args[0])
            d[kv] = parse(toks, t.args[1])
        return d
    raise Unknown(f"parse {t.kind}")


def generatable(t: Ty) -> bool:
    return t.kind not in ("opaque", "handle", "perm", "ptr") and all(generatable(a) for a in t.args)


def dumpable(t: Ty | None) -> bool:
    if t is None or t.kind in ("func", "handle", "perm", "opaque", "ptr"):
        return False
    if t.kind == "struct":
        return True  # fields that cannot be printed are skipped (unknown)
    return all(dumpable(a) for a in t.args) if t.args else True
