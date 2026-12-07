"""Parse Mojo source into a lib2to3 concrete syntax tree using the vendored mblack grammar."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass

_VENDOR = os.path.join(os.path.dirname(__file__), "_vendor")
if _VENDOR not in sys.path:
    sys.path.insert(0, _VENDOR)

from mblib2to3 import pygram, pytree  # noqa: E402
from mblib2to3.pgen2 import driver, token  # noqa: E402
from mblib2to3.pgen2.parse import ParseError  # noqa: E402

pygram.initialize(None)
_DRIVER = driver.Driver(pygram.mojo_grammar)

Node = pytree.Node
Leaf = pytree.Leaf
NL = pytree.NL


@dataclass(frozen=True)
class Span:
    file: str
    line: int
    col: int  # 0-based column, as lib2to3 reports it

    def __str__(self) -> str:
        return f"{self.file}:{self.line}:{self.col + 1}"


class MojoSyntaxError(Exception):
    def __init__(self, span: Span, msg: str):
        super().__init__(f"{span}: {msg}")
        self.span = span
        self.msg = msg


def parse_source(src: str, filename: str = "<input>") -> NL:
    if not src.endswith("\n"):
        src += "\n"
    try:
        return _DRIVER.parse_string(src, True)
    except ParseError as e:
        fixed = normalize_layout(src)
        if fixed != src:
            try:
                return _DRIVER.parse_string(fixed, True)
            except ParseError:
                pass
        line, col = e.context[1]
        raise MojoSyntaxError(Span(filename, line, col), f"cannot parse ({e.msg})") from e


def _scan(line: str, depth: int, triple: str) -> tuple[str, int, str]:
    """The code part of a physical line (its comment removed), and the bracket depth and open triple-quote
    delimiter after it."""
    code, i, n = [], 0, len(line)
    while i < n:
        if triple:
            j = line.find(triple, i)
            if j < 0:
                code.append(line[i:])
                return "".join(code), depth, triple
            code.append(line[i:j + 3])
            i, triple = j + 3, ""
            continue
        c = line[i]
        if c == "#":
            break
        if line.startswith(('"""', "'''"), i):
            triple = line[i:i + 3]
            code.append(triple)
            i += 3
            continue
        if c in "\"'":
            j = i + 1
            while j < n and line[j] != c:
                j += 2 if line[j] == "\\" else 1
            code.append(line[i:j + 1])
            i = j + 1
            continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth = max(0, depth - 1)
        code.append(c)
        i += 1
    return "".join(code), depth, triple


def normalize_layout(src: str) -> str:
    """Layouts Mojo accepts and the Python grammar does not, rewritten without moving any line:
    - a block with no statement (only comments, or the end of the file): `pass` after its header's colon
    - a line indented deeper than its block after a complete statement: a continuation of that statement
      (`def f() raises` / `    -> Int:`, a line starting with `== x`), joined with an explicit backslash
    - an indented first statement of the file (an indented module docstring): dedented"""
    lines = src.split("\n")
    codes: list[str] = []
    starts: list[bool] = []  # the line begins a logical line (not inside brackets or a triple-quoted string)
    depth, triple = 0, ""
    for ln in lines:
        starts.append(depth == 0 and not triple)
        code, depth, triple = _scan(ln, depth, triple)
        codes.append(code)
    out = list(lines)
    stack = [0]
    prev = None  # index of the previous logical line's last physical line
    prev_header = False
    prev_indent = 0
    first = True
    for k, ln in enumerate(lines):
        code = codes[k]
        if not starts[k] or not code.strip():
            if prev is not None and code.strip():
                prev = k
            continue
        indent = len(code) - len(code.lstrip())
        if first and indent > 0:
            out[k] = ln.lstrip()  # an indented first statement
            indent = 0
        first = False
        if prev is not None and prev_header and indent <= prev_indent:
            out[prev] = _add_pass(out[prev], codes[prev])  # an empty block
            prev_header = False
        if prev is not None and not prev_header and indent > stack[-1]:
            # a deeper line after a complete statement: Mojo continues the statement
            out[prev] = codes[prev].rstrip() + " \\"
            prev = k
            prev_header = code.rstrip().endswith(":")
            continue
        while len(stack) > 1 and indent < stack[-1]:
            stack.pop()
        if prev_header and indent > stack[-1]:
            stack.append(indent)
        prev, prev_header, prev_indent = k, code.rstrip().endswith(":"), indent
    if prev is not None and prev_header:
        out[prev] = _add_pass(out[prev], codes[prev])
    return "\n".join(out)


def _add_pass(line: str, code: str) -> str:
    """`if x:  # c` -> `if x: pass  # c`."""
    c = code.rstrip()
    return c + " pass" + line[len(c):]


def type_name(n: NL) -> str:
    """Grammar symbol name for a node, or token name for a leaf."""
    if isinstance(n, Leaf):
        return token.tok_name.get(n.type, str(n.type))
    return pytree.type_repr(n.type)


def first_leaf(n: NL) -> Leaf:
    while not isinstance(n, Leaf):
        n = n.children[0]
    return n


def span_of(n: NL, filename: str) -> Span:
    leaf = first_leaf(n)
    # Leading indentation/comment tokens can have empty values; skip to the first real leaf.
    for lf in n.leaves():
        if lf.value.strip():
            leaf = lf
            break
    return Span(filename, leaf.lineno, leaf.column)
