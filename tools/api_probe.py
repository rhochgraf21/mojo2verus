"""Probe each stdlib API the gated programs do not use: does the translator accept a small program that uses it?

For every API `docs/STDLIB-COVERAGE.md` lists as missing, untested or opaque-sig, this writes a minimal program
from the API's signature in the vendored source (a receiver of the owner type, arguments by parameter type,
operator syntax for the usual dunders), checks that `mojo build` accepts it (a probe Mojo rejects says nothing),
and translates it with the API logger on (src/mojo2verus/apilog.py). Results go to `docs/api_probes.json`:
- `translates` with the logged level, when the probe translated and the logger recorded this API
- `rejected` with the translator's message (the gap to close)
- `no-probe` (no template for this kind of API) or `bad-probe` (Mojo rejected the probe itself)

    python3 tools/api_probe.py [-j 2] [filter ...]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from mojo2verus import stdlib_names  # noqa: E402

OUT = os.path.join(ROOT, "docs", "api_probes.json")
MOJO = os.environ.get("MOJO", os.path.join(ROOT, ".venv", "bin", "mojo"))

# owner -> (setup lines, receiver expression, element literal for T/K/V)
RECV = {
    "SIMD": (["var x = SIMD[DType.int32, 4](1, 2, 3, 4)"], "x", "Int32(2)"),
    "Int": (["var x = 7"], "x", "3"),
    "UInt": (["var x = UInt(7)"], "x", "UInt(3)"),
    "Bool": (["var x = True"], "x", "False"),
    "String": (["var x = String(\"ab c\")"], "x", "\"z\""),
    "StringSlice": (["var s = String(\"ab c\")", "var x = StringSlice(s)"], "x", "\"z\""),
    "StringSpan": (["var s = String(\"ab c\")", "var x = StringSlice(s)"], "x", "\"z\""),
    "StringLiteral": ([], "\"ab c\"", "\"z\""),
    "IntLiteral": ([], "7", "3"),
    "List": (["var x: List[Int] = [1, 2, 3]"], "x", "2"),
    "Dict": (["var x: Dict[String, Int] = {\"a\": 1}"], "x", "\"a\""),
    "Set": (["var x: Set[Int] = {1, 2}"], "x", "2"),
    "Optional": (["var x = Optional(3)"], "x", "4"),
    "Tuple": (["var x = (1, 2)"], "x", "1"),
    "Array": (["var x = Array[Int, 3](1, 2, 3)"], "x", "2"),
    "Codepoint": (["var x = Codepoint(65)"], "x", "Codepoint(66)"),
    "Variant": (["var x = Variant[Int, Bool](3)"], "x", "3"),
    "DType": (["var x = DType.int32"], "x", "DType.int64"),
    "Span": (["var xs: List[Int] = [1, 2, 3]", "var x = Span(xs)"], "x", "2"),
    "Counter": (["var x = Counter[Int]()"], "x", "1"),
    "Deque": (["var x = Deque[Int]()", "x.append(1)"], "x", "1"),
    "LinkedList": (["var x = LinkedList[Int]()", "x.append(1)"], "x", "1"),
    "BitSet": (["var x = BitSet[64]()"], "x", "1"),
    "InlineArray": (["var x = InlineArray[Int, 3](1, 2, 3)"], "x", "2"),
    "Interval": (["var x = Interval[Int](1, 5)"], "x", "2"),
    "Pointer": (["var v = 3", "var x = Pointer(to=v)"], "x", "3"),
    "ArcPointer": (["var x = ArcPointer(3)"], "x", "3"),
    "OwnedPointer": (["var x = OwnedPointer(3)"], "x", "3"),
    "Path": (["var x = Path(\"a/b.txt\")"], "x", "\"c\""),
    "IndexList": (["var x = IndexList[2](1, 2)"], "x", "1"),
    "StaticTuple": (["var x = StaticTuple[Int, 2](1, 2)"], "x", "1"),
    "Error": (["var x = Error(\"e\")"], "x", "\"e\""),
    "BinaryHeap": (["var x = BinaryHeap[Int]()"], "x", "1"),
    "PythonObject": (["var x = PythonObject(3)"], "x", "PythonObject(2)"),
    "FloatLiteral": ([], "1.5", "2.5"),
    "StringDict": (["var x = StringDict[Int]()", "x[\"a\"] = 1"], "x", "\"a\""),
    "FileHandle": (["var x = open(\"/dev/null\", \"r\")"], "x", "\"a\""),
}
# owner -> the type expression static methods and member aliases are reached through
TYPEX = {"SIMD": "Int32", "List": "List[Int]", "Dict": "Dict[String, Int]", "Set": "Set[Int]", "Optional": "Optional[Int]",
         "Deque": "Deque[Int]", "LinkedList": "LinkedList[Int]", "Counter": "Counter[Int]", "BitSet": "BitSet[64]",
         "FPUtils": "FPUtils[DType.float64]", "Array": "Array[Int, 3]", "InlineArray": "InlineArray[Int, 3]",
         "Interval": "Interval[Int]", "IndexList": "IndexList[2]", "StringSpan": "StringSlice"}
BINOPS = {"__add__": "+", "__sub__": "-", "__mul__": "*", "__floordiv__": "//", "__mod__": "%", "__truediv__": "/",
          "__and__": "&", "__or__": "|", "__xor__": "^", "__lshift__": "<<", "__rshift__": ">>", "__pow__": "**",
          "__eq__": "==", "__ne__": "!=", "__lt__": "<", "__le__": "<=", "__gt__": ">", "__ge__": ">="}
UNOPS = {"__neg__": "-", "__invert__": "~", "__pos__": "+"}
BUILTIN_DUNDER = {"__len__": "len", "__abs__": "abs", "__int__": "Int", "__bool__": "Bool", "__hash__": "hash",
                  "__str__": "String", "__float__": "Float64"}
INT_NAMES = {"Int8", "Int16", "Int32", "Int64", "UInt8", "UInt16", "UInt32", "UInt64", "UInt"}


def args_for(ptype: str, owner: str, elem: str) -> list[str]:
    """Candidate argument expressions for a parameter of this type (the first Mojo accepts is used)."""
    t = re.sub(r"^(var|mut|ref|read|owned)\s+", "", ptype.strip())
    t = t.split("=")[0].strip()
    if t in ("Int", "IntLiteral", "Indexer", "Intable", "IntableRaising"):
        return ["1"]
    if t in INT_NAMES:
        return [f"{t}(1)"]
    if t == "Bool":
        return ["True"]
    if t in ("String", "StaticString", "StringLiteral") or t.startswith(("StringSlice", "StringLiteral")):
        return ["\"a\""]
    if t in ("Float64", "Float32", "FloatLiteral"):
        return ["Float64(1.5)"]
    if t == "Codepoint":
        return ["Codepoint(66)"]
    if t in ("Self", owner) or t.startswith(owner + "["):
        return ["y"]
    if t in ("Self.dtype", "DType", "dtype"):
        return ["DType.int32"]
    if t.startswith(("Scalar[", "SIMD[")):
        return ["Int32(2)", "Float64(2.0)", elem]
    if t.startswith("Optional["):
        return ["None"]
    if t.startswith("List["):
        return ["[1, 2]", "[\"a\"]"]
    if t.startswith(("Span[", "Pointer", "UnsafePointer", "OpaquePointer")) or "Writer" in t or "origin" in t.lower():
        return []
    if re.fullmatch(r"(Self\.)?[A-Z]\w{0,12}", t):
        # a type parameter (`T`, `Self.T`, `Self.Element`), or an unknown simple type
        return [elem, "1", "\"a\""]
    return []


def split_params(sig: str) -> list[tuple[str, str, bool]]:
    """(name, type text, keyword-only) of the declared parameters after `self` without a default."""
    i = sig.find("(") if "[" not in sig.split("(")[0] else sig.find("](") + 1
    if i < 0 or sig[i] != "(":
        return []
    depth, j = 0, i
    for j in range(i, len(sig)):
        depth += sig[j] in "(["
        depth -= sig[j] in ")]"
        if depth == 0:
            break
    out, depth, cur = [], 0, ""
    for ch in sig[i + 1:j]:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    params, kwonly = [], False
    for p in out:
        p = p.strip()
        if not p or p == "/":
            continue
        if p == "*" or p.startswith("*"):
            kwonly = True
            if p != "*" and ":" in p:
                params.append((p.lstrip("*").split(":")[0].strip(), p.split(":", 1)[1].strip(), False))
            continue
        if re.match(r"^(out|mut|deinit|ref|var|read|owned)?\s*self\b", p):
            continue
        if "=" in p:
            continue  # a default: not passed
        if ":" not in p:
            return [("?", "?", False)]
        n, t = p.split(":", 1)
        params.append((n.strip(), t.strip(), kwonly))
    return params


def call_variants(ps: list[tuple[str, str, bool]], owner: str, elem: str, limit: int = 4) -> list[str]:
    """Argument lists (as text) for the parameters, up to `limit` combinations."""
    import itertools
    cands = []
    for n, t, kw in ps:
        c = args_for(t, owner, elem)
        if not c:
            return []
        cands.append([f"{n}={a}" if kw else a for a in c])
    return [", ".join(combo) for combo in itertools.islice(itertools.product(*cands), limit)]


def probe_sources(api: dict) -> list[str]:
    mod, owner, name, kind = api["module"], api["owner"], api["name"], api["kind"]
    std = "std." + mod
    imports = [f"from {std} import {owner or name}"]
    if owner in ("Counter", "Deque", "LinkedList", "BitSet", "BinaryHeap") and mod != f"collections.{owner.lower()}":
        imports.append(f"from std.collections import {owner}")
    if owner == "Interval":
        imports.append("from std.collections.interval import Interval")
    if owner == "StringDict":
        imports.append("from std.collections import StringDict")
    if owner == "PythonObject":
        imports.append("from std.python import PythonObject")
    if owner == "Path":
        imports.append("from std.pathlib import Path")
    if owner == "IndexList":
        imports.append("from std.utils import IndexList")
    if owner == "StaticTuple":
        imports.append("from std.utils import StaticTuple")

    def program(body: list[str]) -> str:
        return "\n".join(imports + ["", "", "def main() raises:"] + ["    " + b for b in body] +
                          ["    print(\"done\")"]) + "\n"
    if kind == "trait":
        return ["\n".join(imports + ["", "", f"def m2v_probe[T: {name}](x: T):", "    pass", "", "", "def main():",
                                     "    pass"]) + "\n"]
    if kind == "struct":
        src = stdlib_names.struct_source(std, name)
        if src is None or "[" in src[0].split("(")[0]:
            return []  # (a generic struct is probed through its methods)
        return ["\n".join(imports + ["", "", f"def m2v_probe(x: {name}):", "    pass", "", "", "def main():",
                                     "    pass"]) + "\n"]
    if kind == "function":
        out = []
        for s in stdlib_names.signatures(std, name) or []:
            ret = "->" in s.split(")")[-1] or "->" in s
            for args in call_variants(split_params(s), "", "Int32(2)"):
                out.append(program([f"_ = {name}({args})" if ret else f"{name}({args})"]))
        return out[:4]
    if kind in ("member alias", "comptime"):
        if kind == "comptime" and not owner:
            return [program([f"comptime m2v_c = {name}", "_ = m2v_c"])]
        tx = TYPEX.get(owner, owner)
        return [program([f"print({tx}.{name})"]), program([f"_ = {tx}.{name}"])]
    if kind != "method":
        return []
    r = RECV.get(owner)
    src = stdlib_names.struct_source(std, owner)
    sigs = []
    for m in (src[1] if src else []):
        if re.match(rf"\s*(?:def|fn)\s+{re.escape(name)}\b", m):
            sigs.append(m)
    # static methods: `Owner.name(args)` (struct_source keeps the signature only, so look for the decorator)
    statics = set()
    f = stdlib_names.module_file(std)
    if f:
        txt = open(f, encoding="utf-8").read()
        for mm in re.finditer(rf"@staticmethod\s*\n(?:\s*@[^\n]*\n)*\s*(?:def|fn)\s+{re.escape(name)}\b", txt):
            statics.add(name)
    out = []
    for s in sigs:
        ps = split_params(s)
        ret = "->" in s
        if name in statics or not re.search(r"\bself\b", s):
            tx = TYPEX.get(owner, owner)
            for args in call_variants(ps, owner, r[2] if r else "1"):
                out.append(program([f"_ = {tx}.{name}({args})" if ret else f"{tx}.{name}({args})"]))
            continue
        if r is None:
            continue
        setup, recv, elem = r
        copy = [f"var y = {recv}.copy()"] if setup and owner not in ("Int", "Bool", "UInt", "SIMD", "DType", "Codepoint",
                                                                    "Pointer") else [f"var y = {recv}"]
        for args in call_variants(ps, owner, elem):
            a = [x.strip() for x in args.split(",")] if args else []
            if name in BINOPS and len(a) == 1:
                use = [f"_ = {recv} {BINOPS[name]} {a[0]}"]
            elif name in UNOPS and not a:
                use = [f"_ = {UNOPS[name]}{recv}"]
            elif name in BUILTIN_DUNDER and not a:
                use = [f"_ = {BUILTIN_DUNDER[name]}({recv})"]
            elif name == "__getitem__" and len(a) == 1:
                use = [f"_ = {recv}[{a[0]}]"]
            elif name == "__setitem__" and len(a) == 2:
                use = [f"{recv}[{a[0]}] = {a[1]}"]
            elif name == "__contains__" and len(a) == 1:
                use = [f"_ = {a[0]} in {recv}"]
            elif name in ("__iter__", "__reversed__") and not a:
                use = [f"for v in {recv}:" if name == "__iter__" else f"for v in reversed({recv}):", "    _ = v"]
            elif name == "__init__":
                tx = TYPEX.get(owner, owner)
                use = [f"_ = {tx}({args})"]
            else:
                use = [f"_ = {recv}.{name}({args})" if ret else f"{recv}.{name}({args})"]
            uses_y = re.search(r"\by\b", " ".join(use)) is not None
            out.append(program(setup + (copy if uses_y else []) + use))
    return out[:4]


def run_one(api: dict, d: str) -> dict:
    srcs = probe_sources(api)
    q = api["qual"]
    if not srcs:
        return {"api": q, "status": "no-probe"}
    path = os.path.join(d, re.sub(r"\W", "_", q) + ".mojo")
    first_err = None
    for src in srcs:
        open(path, "w").write(src)
        b = subprocess.run([MOJO, "build", "-o", os.devnull, path], capture_output=True, text=True, timeout=300)
        if b.returncode == 0:
            break
        err = [ln for ln in b.stderr.splitlines() if "error:" in ln]
        first_err = first_err or (err[0] if err else b.stderr[-300:]).strip()[:300]
    else:
        return {"api": q, "status": "bad-probe", "message": first_err, "source": srcs[0]}
    log = path + ".jsonl"
    env = dict(os.environ, M2V_API_LOG=log, PYTHONPATH=os.path.join(ROOT, "src"))
    t = subprocess.run([sys.executable, "-m", "mojo2verus", "translate", path, "--wrapping"], capture_output=True,
                       text=True, env=env, cwd=ROOT, timeout=600)
    if t.returncode != 0:
        msg = [ln for ln in t.stderr.splitlines() if "error" in ln.lower()]
        return {"api": q, "status": "rejected", "message": (msg[-1] if msg else t.stderr[-300:]).strip()[:300],
                "source": src}
    tier = None
    if os.path.exists(log):
        for ln in open(log):
            h = json.loads(ln)
            if h["api"] == q:
                tier = h["tier"]
    return {"api": q, "status": "translates" if tier else "translates-unlogged", "tier": tier}



def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-j", type=int, default=2)
    ap.add_argument("filter", nargs="*")
    a = ap.parse_args()
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import stdlib_inventory as inv
    apis = [x for x in inv.inventory() if x["status"] in ("missing", "untested", "opaque-sig")]
    if a.filter:
        apis = [x for x in apis if any(f in x["qual"] for f in a.filter)]
    with tempfile.TemporaryDirectory() as d:
        with ThreadPoolExecutor(max_workers=a.j) as ex:
            res = list(ex.map(lambda x: run_one(x, d), apis))
    old = json.load(open(OUT)) if os.path.exists(OUT) and a.filter else {}
    old.update({r["api"]: r for r in res})
    json.dump(dict(sorted(old.items())), open(OUT, "w"), indent=1)
    from collections import Counter
    print(len(res), "probes:", dict(Counter(r["status"] for r in res)))


if __name__ == "__main__":
    main()
