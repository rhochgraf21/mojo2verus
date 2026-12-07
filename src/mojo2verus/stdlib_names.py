"""Name resolution in the vendored Mojo standard library (`third_party/modular-stdlib`, Mojo 1.2.0).

Used to decide what an import binds: `from std.M import N` names the definition `resolve("std.M", N)`, and
`from std.M import *` binds every name `exports("std.M")` lists. The scan reads only module-level `def`/`fn`/
`struct`/`trait`/`comptime` declarations and `from ... import ...` re-exports; anything it cannot follow resolves to
None, which callers treat as unmodeled.
"""
import functools
import os
import re
from typing import Optional

STD = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "third_party",
                   "modular-stdlib", "Mojo", "stdlib", "std")

_DEF = re.compile(r"^(?:struct|trait|def|fn|comptime)\s+([A-Za-z_][A-Za-z_0-9]*)")
_FROM = re.compile(r"^from\s+([.\w]+)\s+import\s+(.*)$")


def module_file(module: str) -> Optional[str]:
    """The source file of `std.a.b`: `std/a/b.mojo` or `std/a/b/__init__.mojo`."""
    parts = module.split(".")
    if parts[0] != "std":
        return None
    base = os.path.join(STD, *parts[1:])
    for f in (base + ".mojo", os.path.join(base, "__init__.mojo")):
        if os.path.isfile(f):
            return f
    return None


def _absolute(module: str, file: str, target: str) -> str:
    if not target.startswith("."):
        return target
    pkg = module if file.endswith("__init__.mojo") else module.rsplit(".", 1)[0]
    dots = len(target) - len(target.lstrip("."))
    for _ in range(dots - 1):
        pkg = pkg.rsplit(".", 1)[0]
    rest = target[dots:]
    return f"{pkg}.{rest}" if rest else pkg


@functools.lru_cache(maxsize=None)
def _scan(module: str) -> Optional[tuple[frozenset, dict, tuple]]:
    """(names defined here, {name: (source module, source name)} re-exported, modules star-imported)."""
    f = module_file(module)
    if f is None:
        return None
    defined: set[str] = set()
    reexp: dict[str, tuple[str, str]] = {}
    stars: list[str] = []
    lines = open(f, encoding="utf-8").read().split("\n")
    i, in_doc = 0, False
    while i < len(lines):
        line = lines[i]
        i += 1
        if line.count('"""') % 2 == 1:
            in_doc = not in_doc
            continue
        if in_doc:
            continue
        m = _DEF.match(line)
        if m:
            defined.add(m.group(1))
            continue
        m = _FROM.match(line)
        if not m:
            continue
        src, items = _absolute(module, f, m.group(1)), m.group(2).split("#")[0].strip()
        if items.startswith("("):
            while ")" not in items and i < len(lines):
                items += " " + lines[i].split("#")[0].strip()
                i += 1
            items = items.strip("() ")
        for it in (x.strip() for x in items.split(",")):
            if not it:
                continue
            if it == "*":
                stars.append(src)
                continue
            parts = it.split()
            name, alias = (parts[0], parts[2]) if len(parts) == 3 and parts[1] == "as" else (parts[0], parts[0])
            reexp[alias] = (src, name)
    return frozenset(defined), reexp, tuple(stars)


@functools.lru_cache(maxsize=None)
def resolve(module: str, name: str, depth: int = 0) -> Optional[tuple[str, str]]:
    """The defining (module, name) of `name` as seen from `module`; None if unknown."""
    s = _scan(module)
    if s is None or depth > 20:
        return None
    defined, reexp, stars = s
    if name in defined:
        return (module, name)
    if name in reexp:
        src, n = reexp[name]
        r = resolve(src, n, depth + 1)
        if r is None and module_file(f"{src}.{n}") is not None:
            return (f"{src}.{n}", "")  # `from pkg import submodule`
        return r
    for src in stars:
        r = resolve(src, name, depth + 1)
        if r is not None:
            return r
    return None


@functools.lru_cache(maxsize=None)
def exports(module: str, depth: int = 0) -> Optional[frozenset]:
    """Every name `from module import *` may bind (private names included, as a superset); None if unknown."""
    s = _scan(module)
    if s is None or depth > 20:
        return None
    defined, reexp, stars = s
    out = set(defined) | set(reexp)
    for src in stars:
        sub = exports(src, depth + 1)
        if sub is None:
            return None
        out |= sub
    return frozenset(out)


def is_prelude(module: str, name: str) -> bool:
    """`from module import name` names the same definition as the automatically imported `name`."""
    r = resolve(module, name)
    return r is not None and r == resolve("std.prelude", name)


def signatures(module: str, name: str) -> list[str]:
    """The source of every module-level `def name` (overloads included) of `module`, as a declaration with an
    empty body (`...`): the signature lines only, up to the colon that ends them."""
    f = module_file(module)
    if f is None:
        return []
    lines = open(f, encoding="utf-8").read().split("\n")
    out = []
    for i, line in enumerate(lines):
        if not re.match(rf"^(def|fn)\s+{re.escape(name)}\b", line):
            continue
        sig, depth, j = [], 0, i
        while j < len(lines):
            text = lines[j].split("#")[0]
            sig.append(lines[j])
            depth += text.count("(") + text.count("[") - text.count(")") - text.count("]")
            if depth <= 0 and text.rstrip().endswith(":"):
                break
            j += 1
        out.append("\n".join(sig) + "\n    ...\n")
    return out


def _signature_at(lines: list[str], i: int) -> tuple[str, int]:
    """The signature starting at line `i` (up to the colon that ends it, brackets balanced); the next line."""
    sig, depth = [], 0
    while i < len(lines):
        text = lines[i].split("#")[0]
        sig.append(lines[i])
        depth += text.count("(") + text.count("[") - text.count(")") - text.count("]")
        i += 1
        if depth <= 0 and text.rstrip().endswith(":"):
            break
    return "\n".join(sig), i


def struct_fields(module: str, name: str) -> list[tuple[str, str]]:
    """A struct's public stored fields `var name: T`, as (name, type text) in declaration order."""
    f = module_file(module)
    if f is None:
        return []
    lines = open(f, encoding="utf-8").read().split("\n")
    start = next((i for i, line in enumerate(lines) if re.match(rf"^struct\s+{re.escape(name)}\b", line)), None)
    if start is None:
        return []
    out: list[tuple[str, str]] = []
    for line in lines[start + 1:]:
        if line and not line[0].isspace():
            break
        m = re.match(r"^    var\s+([A-Za-z]\w*)\s*:\s*([^=#]+?)\s*(#.*)?$", line)
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def _strip_comment(line: str) -> str:
    """The line without a trailing `# comment` (a `#` inside a string literal is kept)."""
    m = re.match(r'^((?:""".*?"""|"(?:[^"\\\n]|\\.)*"|[^"#])*)', line)
    return m.group(1) if m else line


def struct_source(module: str, name: str) -> Optional[tuple[str, list[str], list[str]]]:
    """A struct's header (`struct Name[...](Traits):`), the signatures of its methods, and its one-line
    `comptime` members, as written in the source; None if `module` defines no such struct."""
    f = module_file(module)
    if f is None:
        return None
    lines = open(f, encoding="utf-8").read().split("\n")
    start = next((i for i, line in enumerate(lines) if re.match(rf"^struct\s+{re.escape(name)}\b", line)), None)
    if start is None:
        return None
    header, i = _signature_at(lines, start)
    methods: list[str] = []
    comptimes: list[str] = []
    in_doc = False
    while i < len(lines) and (not lines[i] or lines[i][0].isspace()):
        line = lines[i]
        if in_doc:
            in_doc = '"""' not in line
            i += 1
            continue
        if re.match(r'^\s+"""', line) and line.count('"""') == 1:
            in_doc = True
            i += 1
            continue
        if re.match(r"^    (def|fn)\s", line):
            sig, j = _signature_at(lines, i)
            k = i - 1
            while k > 0 and re.match(r"^    @", lines[k]):
                k -= 1
            if not any(re.match(r"^    @deprecated\b", lines[x]) for x in range(k + 1, i)):
                methods.append(sig)  # (a deprecated method is left out: Mojo 1.2 rejects some of them)
            i = j
            continue
        text = _strip_comment(line)
        if re.match(r"^    comptime\s+\w+(\s*:[^=]*)?\s*=", text) \
                and text.count("(") + text.count("[") == text.count(")") + text.count("]"):
            comptimes.append(text.rstrip())
        i += 1
    return header, methods, comptimes

def method_sources(module: str, owner: str, name: str) -> list[str]:
    """The full source (signature and body, dedented to the method's level) of each overload of method `name` of
    struct `owner` in `module`, without its decorators; [] if there is none."""
    f = module_file(module)
    if f is None:
        return []
    lines = open(f, encoding="utf-8").read().split("\n")
    start = next((i for i, line in enumerate(lines) if re.match(rf"^struct\s+{re.escape(owner)}\b", line)), None)
    if start is None:
        return []
    out = []
    _, i = _signature_at(lines, start)
    while i < len(lines) and (not lines[i] or lines[i][0].isspace()):
        if re.match(rf"^    (def|fn)\s+{re.escape(name)}\b", lines[i]):
            sig, j = _signature_at(lines, i)
            body = []
            while j < len(lines) and (not lines[j].strip() or lines[j].startswith("        ")):
                body.append(lines[j])
                j += 1
            while body and not body[-1].strip():
                body.pop()
            out.append("\n".join([sig] + body))
            i = j
            continue
        i += 1
    return out

def function_sources(module: str, name: str) -> list[str]:
    """The full source of each overload of module-level function `name` in `module` (signature and body)."""
    f = module_file(module)
    if f is None:
        return []
    lines = open(f, encoding="utf-8").read().split("\n")
    out = []
    i = 0
    while i < len(lines):
        if re.match(rf"^(def|fn)\s+{re.escape(name)}\b", lines[i]):
            sig, j = _signature_at(lines, i)
            body = []
            while j < len(lines) and (not lines[j].strip() or lines[j].startswith("    ")):
                body.append(lines[j])
                j += 1
            while body and not body[-1].strip():
                body.pop()
            out.append("\n".join([sig] + body))
            i = j
            continue
        i += 1
    return out



def string_constants(module: str, owner: str) -> dict[str, str]:
    """The struct's `comptime NAME = ...` members whose value is a concatenation of string literals and other
    such members (`Self.NAME`), evaluated (String.ASCII_LETTERS and the like). Others are left out."""
    import ast as _ast
    src = struct_source(module, owner)
    out: dict[str, str] = {}
    for text in (src[2] if src else []):
        m = re.match(r"^    comptime\s+([A-Z_][A-Z0-9_]*)\s*=\s*(.+)$", text)
        if not m:
            continue
        val, ok = "", True
        for part in re.findall(r'""".*?"""|"(?:[^"\\]|\\.)*"|Self\.\w+|\S', m.group(2)):
            if part == "+":
                continue
            if part.startswith('"'):
                try:
                    v = _ast.literal_eval(part)
                except (ValueError, SyntaxError):
                    ok = False
                    break
                if not isinstance(v, str) or not v.isascii():
                    ok = False
                    break
                val += v
            elif part.startswith("Self.") and part[5:] in out:
                val += out[part[5:]]
            else:
                ok = False
                break
        if ok:
            out[m.group(1)] = val
    return out
