"""Generated SIMD lane helpers (Phase 4b): `SIMD[dt, w]` is a Rust array `[T; w]`.

Each operation used by a program gets one straight-line, verified helper per element type and width. Its
specification states every lane explicitly and also in `forall` form, so concrete vectors need no fuel and
generic proofs can quantify over lanes. Lane semantics are the scalar ones: strict mode requires no overflow
(and a nonzero divisor) in every lane; `@wrapping` wraps each lane exactly as Mojo does.
"""

from __future__ import annotations

from .types import IntInfo

MAX_LANES = 64

ARITH = {"+": "add", "-": "sub", "*": "mul", "//": "floordiv", "%": "floormod"}
BITS = {"&": "and", "|": "or", "^": "xor"}
SHIFTS = {"<<": "shl", ">>": "shr"}
CMPS = {"eq": "==", "ne": "!=", "lt": "<", "le": "<=", "gt": ">", "ge": ">="}


def _lanes(w: int, f) -> str:
    return ", ".join(f(k) for k in range(w))


def _post(w: int, lane) -> list[str]:
    """`forall` form plus one explicit fact per lane."""
    # triggered on the result's lanes, so facts flow through chained operations (`a * 2 + b`)
    body = lane("k", False)
    body = body.replace("r@[k]", "#[trigger] r@[k]", 1) if "r@[k]" in body else lane("k", True)
    out = [f"forall|k: int| 0 <= k < {w} ==> {body}"]
    out += [lane(str(k), False) for k in range(w)]
    return out


def _fn(name: str, params: str, ret: str, requires: list[str], ensures: list[str], body: str) -> str:
    lines = [f"pub fn {name}({params}) -> (r: {ret})"]
    if requires:
        lines.append("    requires")
        lines += [f"        {r}," for r in requires]
    lines.append("    ensures")
    lines += [f"        {e}," for e in ensures]
    lines += ["{", f"    {body}", "}", ""]
    return "\n".join(lines)


def binop(op: str, t: str, info: IntInfo | None, w: int, wrapping: bool) -> tuple[str, str]:
    """Lane-wise `a op b` for `[t; w]` (info is None for Bool lanes)."""
    arr = f"[{t}; {w}]"
    a = lambda k, q: f"#[trigger] a@[{k}]" if q else f"a@[{k}]"  # noqa: E731
    if op in BITS:
        name = f"simd_{BITS[op]}_{t}_{w}"
        body = "[" + _lanes(w, lambda k: f"a[{k}] {op} b[{k}]") + "]"
        sop = {"&": "&&", "|": "||", "^": "!="}[op] if info is None else op  # Bool lanes: logic in specs
        ens = _post(w, lambda k, q: f"r@[{k}] == ({a(k, q)} {sop} b@[{k}])")
        return name, _fn(name, f"a: {arr}, b: {arr}", arr, [], ens, body)
    assert info is not None
    lo, hi = f"{t}::MIN as int", f"{t}::MAX as int"
    if op in SHIFTS:
        name = f"simd_{SHIFTS[op]}_{t}_{w}"
        req = [f"forall|k: int| 0 <= k < {w} ==> 0 <= #[trigger] b@[k] < {info.bits}"]
        body = "[" + _lanes(w, lambda k: f"mojo_{SHIFTS[op]}_{t}(a[{k}], b[{k}])") + "]"
        return name, _fn(name, f"a: {arr}, b: {arr}", arr, req, ["true"], body)
    kind = ARITH[op]
    wrap = f"wrap_{'i' if info.signed else 'u'}{info.bits}"
    if kind in ("add", "sub", "mul"):
        rel = lambda k, q: f"{a(k, q)} as int {op} b@[{k}] as int"  # noqa: E731
    else:
        rel = lambda k, q: f"{kind}({a(k, q)} as int, b@[{k}] as int)"  # noqa: E731
    if wrapping:
        name = f"simd_w{kind}_{t}_{w}"
        body = "[" + _lanes(w, lambda k: f"mojo_wrapping_{kind}_{t}(a[{k}], b[{k}])") + "]"
        ens = _post(w, lambda k, q: f"r@[{k}] as int == {wrap}({rel(k, q)})")
        req = []
        if info.signed and kind in ("floordiv", "floormod"):  # unreliable in Mojo even when wrapping
            req.append(f"forall|k: int| 0 <= k < {w} ==> !(#[trigger] a@[k] == {t}::MIN && b@[k] == -1)")
        return name, _fn(name, f"a: {arr}, b: {arr}", arr, req, ens, body)
    name = f"simd_{kind}_{t}_{w}"
    if kind in ("add", "sub", "mul"):
        req = [f"forall|k: int| 0 <= k < {w} ==> {lo} <= {rel('k', True)} <= {hi}"]
        body = "[" + _lanes(w, lambda k: f"a[{k}] {op} b[{k}]") + "]"
    else:
        req = [f"forall|k: int| 0 <= k < {w} ==> #[trigger] b@[k] != 0"]
        if info.signed:
            req.append(f"forall|k: int| 0 <= k < {w} ==> !(#[trigger] a@[k] == {t}::MIN && b@[k] == -1)")
        body = "[" + _lanes(w, lambda k: f"mojo_{kind}_{t}(a[{k}], b[{k}])") + "]"
    ens = _post(w, lambda k, q: f"r@[{k}] as int == {rel(k, q)}")
    return name, _fn(name, f"a: {arr}, b: {arr}", arr, req, ens, body)


def neg(t: str, info: IntInfo, w: int, wrapping: bool) -> tuple[str, str]:
    arr = f"[{t}; {w}]"
    wrap = f"wrap_i{info.bits}"
    if wrapping:
        name = f"simd_wneg_{t}_{w}"
        body = "[" + _lanes(w, lambda k: f"mojo_wrapping_neg_{t}(a[{k}])") + "]"
        ens = _post(w, lambda k, q: f"r@[{k}] as int == {wrap}(-({'#[trigger] ' if q else ''}a@[{k}] as int))")
        return name, _fn(name, f"a: {arr}", arr, [], ens, body)
    name = f"simd_neg_{t}_{w}"
    req = [f"forall|k: int| 0 <= k < {w} ==> #[trigger] a@[k] != {t}::MIN"]
    body = "[" + _lanes(w, lambda k: f"-a[{k}]") + "]"
    ens = _post(w, lambda k, q: f"r@[{k}] as int == -({'#[trigger] ' if q else ''}a@[{k}] as int)")
    return name, _fn(name, f"a: {arr}", arr, req, ens, body)


def invert(t: str, w: int) -> tuple[str, str]:
    """Lane-wise `~a` (bitwise not; logical not for Bool lanes)."""
    arr = f"[{t}; {w}]"
    name = f"simd_inv_{t}_{w}"
    body = "[" + _lanes(w, lambda k: f"!a[{k}]") + "]"
    ens = _post(w, lambda k, q: f"r@[{k}] == !({'#[trigger] ' if q else ''}a@[{k}])")
    return name, _fn(name, f"a: {arr}", arr, [], ens, body)


def compare(cmp: str, t: str, w: int) -> tuple[str, str]:
    """Lane-wise `a.eq(b)` etc.: a mask."""
    arr = f"[{t}; {w}]"
    op = CMPS[cmp]
    name = f"simd_{cmp}_{t}_{w}"
    body = "[" + _lanes(w, lambda k: f"a[{k}] {op} b[{k}]") + "]"
    ens = _post(w, lambda k, q: f"r@[{k}] == ({'#[trigger] ' if q else ''}a@[{k}] {op} b@[{k}])")
    return name, _fn(name, f"a: {arr}, b: {arr}", f"[bool; {w}]", [], ens, body)


def all_eq(t: str, w: int) -> tuple[str, str]:
    """`a == b`: one Bool, every lane equal."""
    arr = f"[{t}; {w}]"
    name = f"simd_alleq_{t}_{w}"
    body = " && ".join(f"a[{k}] == b[{k}]" for k in range(w))
    ens = [f"r == (forall|k: int| 0 <= k < {w} ==> #[trigger] a@[k] == b@[k])",
           "r == (" + " && ".join(f"a@[{k}] == b@[{k}]" for k in range(w)) + ")"]
    return name, _fn(name, f"a: {arr}, b: {arr}", "bool", [], ens, body)


def select(t: str, w: int) -> tuple[str, str]:
    arr = f"[{t}; {w}]"
    name = f"simd_select_{t}_{w}"
    body = "[" + _lanes(w, lambda k: f"if m[{k}] {{ a[{k}] }} else {{ b[{k}] }}") + "]"
    ens = _post(w, lambda k, q: f"r@[{k}] == if {'#[trigger] ' if q else ''}m@[{k}] {{ a@[{k}] }} else {{ b@[{k}] }}")
    return name, _fn(name, f"m: [bool; {w}], a: {arr}, b: {arr}", arr, [], ens, body)


def splat(t: str, w: int) -> tuple[str, str]:
    """A scalar broadcast to every lane."""
    name = f"simd_splat_{t}_{w}"
    body = "[" + ", ".join(["x"] * w) + "]"
    return name, _fn(name, f"x: {t}", f"[{t}; {w}]", [], _post(w, lambda k, q: f"r@[{k}] == x"), body)


def lane_sum_spec(w: int) -> str:
    return " + ".join(f"a@[{k}] as int" for k in range(w))


def reduce(kind: str, t: str, info: IntInfo | None, w: int, wrapping: bool) -> tuple[str, str]:
    """`reduce_add/max/min` on integer lanes, `reduce_and/or` on masks."""
    arr = f"[{t}; {w}]"
    if kind in ("and", "or"):
        name = f"simd_r{kind}_{w}"
        j = " && " if kind == "and" else " || "
        body = j.join(f"a[{k}]" for k in range(w))
        q = "forall" if kind == "and" else "exists"
        ens = [f"r == ({q}|k: int| 0 <= k < {w} {'==>' if kind == 'and' else '&&'} #[trigger] a@[k])",
               "r == (" + j.join(f"a@[{k}]" for k in range(w)) + ")"]
        return name, _fn(name, f"a: {arr}", "bool", [], ens, body)
    assert info is not None
    if kind == "add":
        total = lane_sum_spec(w)
        acc = " + ".join(f"(a[{k}] as i128)" for k in range(w))
        wrap = f"wrap_{'i' if info.signed else 'u'}{info.bits}"
        if wrapping:
            name = f"simd_wradd_{t}_{w}"
            body = f"mojo_cast_i128_{t}({acc})"
            return name, _fn(name, f"a: {arr}", t, [], [f"r as int == {wrap}({total})"], body)
        name = f"simd_radd_{t}_{w}"
        body = f"({acc}) as {t}"
        return name, _fn(name, f"a: {arr}", t, [f"{t}::MIN as int <= {total} <= {t}::MAX as int"],
                         [f"r as int == {total}"], body)
    # max / min: a left fold of comparisons
    op = ">=" if kind == "max" else "<="
    name = f"simd_r{kind}_{t}_{w}"
    lines = ["let mut m = a[0];"]
    for k in range(1, w):
        lines.append(f"if !(m {op} a[{k}]) {{ m = a[{k}]; }}")
    lines.append("m")
    ens = [f"forall|k: int| 0 <= k < {w} ==> r {op} #[trigger] a@[k]",
           f"exists|k: int| 0 <= k < {w} && r == #[trigger] a@[k]"]
    body = "\n    ".join(lines)
    return name, _fn(name, f"a: {arr}", t, [], ens, body)


def region_load(t: str, w: int) -> tuple[str, str]:
    """`p.unsafe_load[width=w]()`: w consecutive initialized slots as a vector."""
    name = f"region_load_{t}_{w}"
    body = "[" + ", ".join(f"rg.read(off, {k})" for k in range(w)) + "]"
    ens = _post(w, lambda k, q: f"r@[{k}] == ptr_get(rg@, off as int, {k})")
    return name, _fn(name, f"rg: &MRegion<{t}>, off: i64", f"[{t}; {w}]",
                     [f"region_init(rg@, off as int, {w})"], ens, body)


def region_store(t: str, w: int) -> tuple[str, str]:
    """`p.unsafe_store(v)`: w consecutive in-bounds slots (initialized afterwards)."""
    name = f"region_store_{t}_{w}"
    body = "\n    ".join(f"rg.write(off, {k}, v[{k}]);" for k in range(w))
    ens = [f"final(rg)@.len() == old(rg)@.len()",
           f"forall|k: int| 0 <= k < {w} ==> #[trigger] ptr_get(final(rg)@, off as int, k) == v@[k]",
           f"forall|k: int| 0 <= k < {w} ==> #[trigger] ptr_is_init(final(rg)@, off as int, k)",
           f"forall|o: int, j: int| 0 <= o + j < old(rg)@.len() ==> #[trigger] ptr_is_init(final(rg)@, o, j) == "
           f"(off <= o + j < off + {w} || ptr_is_init(old(rg)@, o, j))",
           f"forall|o: int, j: int| 0 <= o + j < old(rg)@.len() ==> #[trigger] ptr_get(final(rg)@, o, j) == "
           f"if off <= o + j < off + {w} {{ v@[o + j - off] }} else {{ ptr_get(old(rg)@, o, j) }}"]
    ens += [f"ptr_get(final(rg)@, off as int, {k}) == v@[{k}]" for k in range(w)]
    lines = [f"pub fn {name}(rg: &mut MRegion<{t}>, off: i64, v: [{t}; {w}])",
             "    requires", f"        region_valid(old(rg)@, off as int, {w}),", "    ensures"]
    lines += [f"        {e}," for e in ens]
    lines += ["{", f"    {body}", "}", ""]
    return name, "\n".join(lines)


def region_strided_load(t: str, w: int) -> tuple[str, str]:
    """`p.unsafe_strided_load[width=w](stride)`: the slots `off + k * stride` (each in bounds and initialized)."""
    name = f"region_sload_{t}_{w}"
    body = "[" + ", ".join(f"rg.read(off, {k}i64 * s)" for k in range(w)) + "]"
    req = [f"0 <= off + {k} * s < rg@.len() && ptr_is_init(rg@, off as int, {k} * s)" for k in range(w)]
    req += ["0 <= off <= rg@.len()", "rg@.len() <= i64::MAX"]
    ens = [f"r@[{k}] == ptr_get(rg@, off as int, {k} * s)" for k in range(w)]
    return name, _fn(name, f"rg: &MRegion<{t}>, off: i64, s: i64", f"[{t}; {w}]", req, ens, body)


def region_strided_store(t: str, w: int) -> tuple[str, str]:
    """`p.unsafe_strided_store[width=w](v, stride)`: lane k to `off + k * stride` (a positive stride, so the lanes
    are distinct slots, each in bounds)."""
    name = f"region_sstore_{t}_{w}"
    body = "\n    ".join(f"rg.write(off, {k}i64 * s, v[{k}]);" for k in range(w))
    hit = " || ".join(f"o + j == off + {k} * s" for k in range(w))
    val = "ptr_get(old(rg)@, o, j)"
    for k in range(w):
        val = f"if o + j == off + {k} * s {{ v@[{k}] }} else {{ {val} }}"
    ens = [f"final(rg)@.len() == old(rg)@.len()",
           f"forall|o: int, j: int| 0 <= o + j < old(rg)@.len() ==> #[trigger] ptr_is_init(final(rg)@, o, j) == "
           f"({hit} || ptr_is_init(old(rg)@, o, j))",
           f"forall|o: int, j: int| 0 <= o + j < old(rg)@.len() ==> #[trigger] ptr_get(final(rg)@, o, j) == {val}"]
    ens += [f"ptr_get(final(rg)@, off as int, {k} * s) == v@[{k}]" for k in range(w)]
    ens += [f"ptr_is_init(final(rg)@, off as int, {k} * s)" for k in range(w)]
    req = ["s >= 1", "0 <= off", f"off + {w - 1} * s < old(rg)@.len()", "old(rg)@.len() <= i64::MAX"]
    lines = [f"pub fn {name}(rg: &mut MRegion<{t}>, off: i64, s: i64, v: [{t}; {w}])", "    requires"]
    lines += [f"        {r}," for r in req]
    lines += ["    ensures"] + [f"        {e}," for e in ens]
    lines += ["{", f"    {body}", "}", ""]
    return name, "\n".join(lines)


def shuffle(kind: str, n: int, t: str, w: int) -> tuple[str, str]:
    """`shift_left[n]`, `shift_right[n]` (zero fill), `rotate_left[n]`, `rotate_right[n]`, `reversed()`."""
    zero = "false" if t == "bool" else f"0{t}"

    def src(k: int):
        if kind == "shl":
            return k + n if k + n < w else None
        if kind == "shr":
            return k - n if k >= n else None
        if kind == "rotl":
            return (k + n) % w
        if kind == "rotr":
            return (k - n) % w
        return w - 1 - k
    name = f"simd_{kind}{n if kind != 'rev' else ''}_{t}_{w}"
    body = "[" + ", ".join(f"a[{src(k)}]" if src(k) is not None else zero for k in range(w)) + "]"
    ens = [f"r@[{k}] == a@[{src(k)}]" if src(k) is not None else f"r@[{k}] == {zero}" for k in range(w)]
    if kind == "rev":
        ens.insert(0, f"forall|k: int| 0 <= k < {w} ==> #[trigger] r@[k] == a@[{w} - 1 - k]")
    return name, _fn(name, f"a: [{t}; {w}]", f"[{t}; {w}]", [], ens, body)


def reduce_fold(kind: str, t: str, info: IntInfo, w: int, wrapping: bool) -> tuple[str, str]:
    """`reduce_mul` (and `reduce_add` on 128-bit lanes) as a left fold. Strict mode requires every partial
    result in range (stronger than Mojo, which wraps; the final value then equals the exact one). With
    @wrapping each step wraps, which equals Mojo's value: the operations are associative and commutative
    modulo 2^bits, whatever order Mojo's reduction tree uses."""
    op, fn = ("*", "mul") if kind == "mul" else ("+", "add")
    wrap = f"wrap_{'i' if info.signed else 'u'}{info.bits}"
    name = f"simd_{'w' if wrapping else ''}r{kind}_{t}_{w}"
    lines, spec = ["let r0 = a[0];"], "(a@[0] as int)"
    req = []
    for k in range(1, w):
        if wrapping:
            lines.append(f"let r{k} = mojo_wrapping_{fn}_{t}(r{k - 1}, a[{k}]);")
            spec = f"{wrap}({spec} {op} (a@[{k}] as int))"
        else:
            spec = f"({spec} {op} (a@[{k}] as int))"
            req.append(f"{t}::MIN as int <= {spec} <= {t}::MAX as int")
            lines.append(f"let r{k} = r{k - 1} {op} a[{k}];")
    lines.append(f"r{w - 1}")
    return name, _fn(name, f"a: [{t}; {w}]", t, req, [f"r as int == {spec}"], "\n    ".join(lines))


# ---------------------------------------------------------------- float lanes (opaque to proofs, exact IEEE at run time)
FLOAT_ARITH = {"+": "add", "-": "sub", "*": "mul", "/": "div"}


def _ext(name: str, params: str, ret: str, body: str) -> str:
    """An unverified helper: float results are opaque to Verus (no postcondition), executed with Rust's IEEE ops."""
    return f"#[verifier::external_body]\npub fn {name}({params}) -> {ret} {{\n    {body}\n}}\n"


def fbinop(op: str, t: str, w: int) -> tuple[str, str]:
    arr = f"[{t}; {w}]"
    name = f"simd_f{FLOAT_ARITH[op]}_{t}_{w}"
    return name, _ext(name, f"a: {arr}, b: {arr}", arr, "[" + _lanes(w, lambda k: f"a[{k}] {op} b[{k}]") + "]")


def fneg(t: str, w: int) -> tuple[str, str]:
    arr = f"[{t}; {w}]"
    name = f"simd_fneg_{t}_{w}"
    return name, _ext(name, f"a: {arr}", arr, "[" + _lanes(w, lambda k: f"-a[{k}]") + "]")


def fcompare(cmp: str, t: str, w: int) -> tuple[str, str]:
    arr = f"[{t}; {w}]"
    name = f"simd_f{cmp}_{t}_{w}"
    return name, _ext(name, f"a: {arr}, b: {arr}", f"[bool; {w}]",
                      "[" + _lanes(w, lambda k: f"a[{k}] {CMPS[cmp]} b[{k}]") + "]")


def fall_eq(t: str, w: int) -> tuple[str, str]:
    arr = f"[{t}; {w}]"
    name = f"simd_falleq_{t}_{w}"
    return name, _ext(name, f"a: {arr}, b: {arr}", "bool", " && ".join(f"a[{k}] == b[{k}]" for k in range(w)))


def freduce(kind: str, t: str, w: int) -> tuple[str, str]:
    """`reduce_add` / `reduce_mul` / `reduce_max` / `reduce_min` in Mojo's order: the upper half is combined into the
    lower half lane by lane until one lane is left (observed: [1e16, 1, -1e16, 1].reduce_add() == 2.0)."""
    f = {"add": "x + y", "mul": "x * y", "max": "x.max(y)", "min": "x.min(y)"}[kind]
    name = f"simd_freduce_{kind}_{t}_{w}"
    body = (f"let mut v: Vec<{t}> = a.to_vec();\n    while v.len() > 1 {{\n        let h = v.len() / 2;\n"
            f"        v = (0..h).map(|k| {{ let (x, y) = (v[k], v[k + h]); {f} }}).collect();\n    }}\n    v[0]")
    return name, _ext(name, f"a: [{t}; {w}]", t, body)
